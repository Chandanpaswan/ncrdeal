from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import F
from django.http import Http404, HttpResponseForbidden, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.decorators.http import require_POST

from apps.cms.models import FAQ
from apps.core.utils import client_ip, emi, ip_hash, rate_limited
from apps.leads.forms import EnquiryForm, QuickLeadForm
from apps.leads.models import ContactClick, Enquiry
from apps.leads.services import create_enquiry, record_click
from apps.locations.models import City, Locality
from apps.notifications.services import notify, send_email, team_emails

from .forms import PropertyForm, ReportForm
from .models import Property, PropertyImage, PropertyType, PropertyView
from .search import (SearchParams, filter_options, landing_heading, landing_url, parse_landing, search)


def _is_ajax(request):
    return request.headers.get("x-requested-with") == "fetch" or request.GET.get("partial") == "1"


def _paginate(request, qs):
    paginator = Paginator(qs, settings.SEARCH_PAGE_SIZE)
    return paginator.get_page(request.GET.get("page"))


def _empty_state_suggestions(request, params):
    """'No 3 BHK in this budget — see 2 BHK or raise budget' (tab 02). Returns (label, querystring|None)."""
    def qs(**changes):
        q = request.GET.copy()
        for key in ("page", "partial"):
            q.pop(key, None)
        for key, value in changes.items():
            if value:
                q.setlist(key, value if isinstance(value, list) else [value])
            else:
                q.pop(key, None)
        return q.urlencode()

    tips = []
    if params.bhk:
        lower = [str(int(b.rstrip("+")) - 1) for b in params.bhk if b.rstrip("+").isdigit() and int(b.rstrip("+")) > 1]
        if lower:
            tips.append(("See " + "/".join(lower) + " BHK", qs(bhk=lower)))
    if params.budget_max:
        tips.append(("Raise budget by 20%", qs(budget_max=str(int(params.budget_max * Decimal("1.2"))))))
    if params.locality and "locality" in request.GET:
        tips.append(("Search the whole city", qs(locality="")))
    if params.active_filter_count > 2:
        tips.append(("Clear all filters", None))
    return tips


def _render_results(request, params, base_context, template="properties/search.html"):
    qs = search(params)
    page_obj = _paginate(request, qs)
    favourite_ids = set()
    if request.user.is_authenticated:
        favourite_ids = set(request.user.favorites.values_list("property_id", flat=True))
    view_mode = request.GET.get("view", "list") if request.GET.get("view") in ("list", "grid", "map") else "list"
    context = {
        **base_context,
        "params": params,
        "page_obj": page_obj,
        "results": page_obj.object_list,
        "total": page_obj.paginator.count,
        "favourite_ids": favourite_ids,
        "options": filter_options(),
        "suggestions": _empty_state_suggestions(request, params) if not page_obj.paginator.count else [],
        "view_mode": view_mode,
        "map_points": [
            {"lat": float(p.latitude), "lng": float(p.longitude), "title": p.title, "price": p.price_label,
             "url": p.get_absolute_url()} for p in page_obj.object_list if p.latitude and p.longitude
        ],
    }
    if _is_ajax(request):
        html = render_to_string("properties/_results.html", context, request=request)
        return JsonResponse({"html": html, "total": context["total"], "title": context.get("heading", "")})
    return render(request, template, context)


def search_view(request):
    params = SearchParams.from_querydict(request.GET)
    city = City.objects.filter(slug=params.city).first() if params.city else None
    locality = Locality.objects.filter(slug=params.locality, city=city).first() if params.locality and city else None
    noun = {"rent": "for Rent", "pg": "PG / Co-living", "sale": "for Sale"}.get(params.listing, "")
    cat = "Commercial Property" if params.category == "commercial" else "Property"
    where = f" in {locality.name}, {city.name}" if locality else (f" in {city.name}" if city else " in Delhi NCR")
    heading = f"{cat} {noun}{where}".replace("  ", " ")
    extra_params = len([k for k in request.GET.keys() if k not in ("page", "sort", "view", "partial")])
    return _render_results(request, params, {
        "heading": heading,
        "city": city, "locality": locality,
        "noindex": extra_params > 2 or bool(request.GET.get("q")),
        "canonical_path": request.path,
    })


def landing_view(request, seo):
    parsed = parse_landing(seo)
    if parsed is None:
        raise Http404("No such search page")
    params, ctx = parsed
    # Additional filters from the query string narrow the landing page further.
    if request.GET:
        extra = SearchParams.from_querydict(request.GET)
        for attr in ("bhk", "furnishing", "posted_by", "amenities", "possession", "age"):
            if getattr(extra, attr):
                setattr(params, attr, getattr(extra, attr))
        for attr in ("budget_min", "budget_max", "area_min", "area_max", "q"):
            if getattr(extra, attr):
                setattr(params, attr, getattr(extra, attr))
        params.verified, params.photos, params.sort = extra.verified, extra.photos, extra.sort
    heading = landing_heading(ctx, params.listing)
    related = []
    city, locality, ptype = ctx["city"], ctx["locality"], ctx["ptype"]
    for t in PropertyType.objects.filter(is_active=True, category="residential").exclude(pk=getattr(ptype, "pk", None))[:4]:
        related.append((f"{t.plural_name} for sale in {locality.name if locality else city.name}",
                        landing_url("sale", city, locality, t)))
    if locality:
        related.append((f"Property for sale in {city.name}", landing_url("sale", city)))
        for nl in Locality.objects.filter(city=city, is_featured=True).exclude(pk=locality.pk)[:4]:
            related.append((f"{ptype.plural_name if ptype else 'Property'} in {nl.name}",
                            landing_url(params.listing or "sale", city, nl, ptype)))
    extra_params = len([k for k in request.GET.keys() if k not in ("page", "sort", "view", "partial")])
    return _render_results(request, params, {
        "heading": heading, "city": city, "locality": locality, "ptype": ptype, "landing": True,
        "related_searches": related, "noindex": extra_params > 2, "canonical_path": request.path,
        "seo_text": (locality.description if locality else city.description),
    })


def detail_view(request, slug, pk):
    prop = get_object_or_404(Property.objects.with_related().prefetch_related("amenities"), pk=pk)
    user = request.user
    can_preview = user.is_authenticated and (user == prop.lister or user.is_team)
    if (prop.status not in Property.PUBLIC_STATUSES or prop.is_deleted) and not can_preview:
        raise Http404
    if slug != prop.slug:
        return HttpResponseRedirect(prop.get_absolute_url())

    # Count one view per session; record for "recently viewed" and nightly analytics.
    seen = request.session.get("seen", [])
    if prop.pk not in seen and not can_preview:
        Property.objects.filter(pk=prop.pk).update(views_count=F("views_count") + 1)
        PropertyView.objects.create(property=prop, user=user if user.is_authenticated else None,
                                    ip_hash=ip_hash(request))
        request.session["seen"] = (seen + [prop.pk])[-200:]

    price_band = (prop.price * Decimal("0.8"), prop.price * Decimal("1.2"))
    similar = (Property.objects.live().with_related()
               .filter(locality=prop.locality, property_type=prop.property_type, listing_type=prop.listing_type,
                       price__range=price_band).exclude(pk=prop.pk)[:4])
    if len(similar) < 4:
        similar = (Property.objects.live().with_related()
                   .filter(city=prop.city, property_type=prop.property_type, listing_type=prop.listing_type)
                   .exclude(pk=prop.pk)[:4])
    more_in_project = []
    if prop.project_id:
        more_in_project = Property.objects.live().with_related().filter(project=prop.project).exclude(pk=prop.pk)[:4]

    loan = prop.price * Decimal("0.8") if prop.listing_type == Property.ListingType.SALE else 0
    initial = {}
    if user.is_authenticated:
        initial = {"name": user.get_full_name(), "phone": user.phone or "", "email": user.email}
    context = {
        "property": prop,
        "images": list(prop.images.all()),
        "amenities": prop.amenities.all(),
        "landmarks": prop.locality.landmarks.all()[:10],
        "similar": similar,
        "more_in_project": more_in_project,
        "enquiry_form": EnquiryForm(initial=initial, prefix="enq"),
        "reveal_form": QuickLeadForm(initial=initial, prefix="rev"),
        "report_form": ReportForm(prefix="rep"),
        "emi_estimate": emi(loan, 8.5, 240) if loan else 0,
        "emi_loan": int(loan),
        "is_favourite": user.is_authenticated and user.favorites.filter(property=prop).exists(),
        "in_compare": prop.pk in request.session.get("compare", []),
        "breadcrumb_type_url": landing_url(prop.listing_type if prop.listing_type != "pg" else "rent",
                                           prop.city, None, prop.property_type),
        "locality_url": landing_url(prop.listing_type if prop.listing_type != "pg" else "rent",
                                    prop.city, prop.locality, prop.property_type),
        "is_preview": prop.status not in Property.PUBLIC_STATUSES,
    }
    lat = prop.latitude or prop.locality.latitude
    lng = prop.longitude or prop.locality.longitude
    if lat and lng:
        lat, lng = float(lat), float(lng)
        context["map"] = {"lat": lat, "lng": lng,
                          "bbox": f"{lng - 0.012:.6f}%2C{lat - 0.008:.6f}%2C{lng + 0.012:.6f}%2C{lat + 0.008:.6f}"}
    context["listing_schema"] = _listing_schema(request, prop, context["images"], lat, lng)
    return render(request, "properties/detail.html", context)


def _listing_schema(request, prop, images, lat, lng):
    """RealEstateListing + Offer + Place + GeoCoordinates + ImageObject (tab 07). Only real fields."""
    base = f"{request.scheme}://{request.get_host()}"
    place = {"@type": "Place", "name": f"{prop.locality.name}, {prop.city.name}",
             "address": {"@type": "PostalAddress", "addressLocality": prop.locality.name,
                         "addressRegion": prop.city.state.name if prop.city.state_id else "",
                         "postalCode": prop.pincode or prop.locality.pincode, "addressCountry": "IN"}}
    if lat and lng:
        place["geo"] = {"@type": "GeoCoordinates", "latitude": lat, "longitude": lng}
    data = {
        "@context": "https://schema.org", "@type": "RealEstateListing", "name": prop.title,
        "url": base + prop.get_absolute_url(), "description": prop.description[:500],
        "datePosted": prop.published_at.date().isoformat() if prop.published_at else None,
        "image": [{"@type": "ImageObject", "url": base + i.image.url, "caption": i.alt} for i in images[:6]],
        "offers": {"@type": "Offer", "price": int(prop.price), "priceCurrency": "INR",
                   "availability": "https://schema.org/SoldOut" if prop.is_closed else "https://schema.org/InStock",
                   "businessFunction": "http://purl.org/goodrelations/v1#" +
                                       ("Sell" if prop.listing_type == Property.ListingType.SALE else "LeaseOut")},
        "contentLocation": place,
    }
    return {k: v for k, v in data.items() if v not in (None, "", [])}


def _form_rate_limited(request):
    return rate_limited(f"form:{client_ip(request)}", settings.FORM_RATE_LIMIT, settings.FORM_RATE_WINDOW)


@require_POST
def enquiry_view(request, pk):
    prop = get_object_or_404(Property.objects.public(), pk=pk)
    form = EnquiryForm(request.POST, prefix="enq")
    ajax = _is_ajax(request)
    if _form_rate_limited(request):
        msg = "Too many submissions. Please try again in a few minutes."
        return JsonResponse({"ok": False, "message": msg}, status=429) if ajax else _flash_back(request, prop, msg, error=True)
    if not form.is_valid():
        if ajax:
            return JsonResponse({"ok": False, "errors": form.errors}, status=400)
        messages.error(request, "Please correct the highlighted fields.")
        return redirect(prop.get_absolute_url() + "#enquire")
    d = form.cleaned_data
    create_enquiry(request, name=d["name"], phone=d["phone"], email=d["email"], message=d["message"],
                   enquiry_type=d["enquiry_type"], source=Enquiry.Source.PROPERTY_PAGE, property=prop,
                   consent=True, preferred_date=d.get("preferred_date"))
    msg = "Enquiry sent. The lister or our team will contact you shortly."
    if ajax:
        return JsonResponse({"ok": True, "message": msg})
    return _flash_back(request, prop, msg)


def _flash_back(request, prop, msg, error=False):
    (messages.error if error else messages.success)(request, msg)
    return redirect(prop.get_absolute_url())


@require_POST
def reveal_number(request, pk):
    """Phone reveal requires name + mobile and creates a lead (tab 05, tab 09 anti-scraping)."""
    prop = get_object_or_404(Property.objects.public().select_related("lister__profile"), pk=pk)
    form = QuickLeadForm(request.POST, prefix="rev")
    if _form_rate_limited(request):
        return JsonResponse({"ok": False, "message": "Too many requests. Please try again later."}, status=429)
    if not form.is_valid():
        return JsonResponse({"ok": False, "errors": form.errors}, status=400)
    d = form.cleaned_data
    create_enquiry(request, name=d["name"], phone=d["phone"], enquiry_type=Enquiry.EnquiryType.NUMBER_REVEAL,
                   source=Enquiry.Source.CALL_CLICK, property=prop, consent=True)
    phone = prop.lister.phone or ""
    return JsonResponse({"ok": True, "phone": f"+91 {phone[:5]} {phone[5:]}" if phone else "",
                         "tel": f"+91{phone}" if phone else "", "name": prop.lister_name})


@require_POST
def track_click(request, channel, pk):
    if channel not in ContactClick.Channel.values:
        raise Http404
    prop = Property.objects.public().filter(pk=pk).first()
    if prop and not rate_limited(f"click:{ip_hash(request)}:{pk}:{channel}", 3, 3600):
        record_click(request, channel, property=prop)
    return JsonResponse({"ok": True})


@require_POST
def report_view(request, pk):
    prop = get_object_or_404(Property.objects.public(), pk=pk)
    form = ReportForm(request.POST, prefix="rep")
    if _form_rate_limited(request) or not form.is_valid():
        messages.error(request, "We could not submit your report. Please check the form and try again.")
        return redirect(prop.get_absolute_url())
    report = form.save(commit=False)
    report.property = prop
    report.reporter = request.user if request.user.is_authenticated else None
    report.save()
    send_email(team_emails(), f"[NCR Deal] Listing reported: {prop.title}", "emails/report.txt",
               {"report": report, "property": prop})
    messages.success(request, "Thanks — our team will review this listing.")
    return redirect(prop.get_absolute_url())


# --- Post / edit property ---------------------------------------------------
def _can_post(user):
    if not user.is_lister:
        return False, "Switch your account to Owner, Agent or Builder in settings to post a property."
    if user.role == user.Role.OWNER:
        active = user.listings.filter(is_deleted=False, status__in=["pending", "approved"]).count()
        if active >= settings.OWNER_MAX_ACTIVE_LISTINGS:
            return False, f"Owners can have up to {settings.OWNER_MAX_ACTIVE_LISTINGS} active listings."
    return True, ""


def _save_photos(prop, photos, start_order=0):
    has_cover = prop.images.filter(is_cover=True).exists()
    for i, upload in enumerate(photos):
        PropertyImage.objects.create(property=prop, image=upload, order=start_order + i,
                                     is_cover=(not has_cover and i == 0))


def post_property_landing(request):
    if request.user.is_authenticated:
        return redirect("properties:post_form")
    return render(request, "properties/post_landing.html")


@login_required
def post_property(request):
    allowed, reason = _can_post(request.user)
    if not allowed:
        messages.warning(request, reason)
        return redirect("dashboard:settings")
    form = PropertyForm(request.POST or None, request.FILES or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            prop = form.save(commit=False)
            prop.lister = request.user
            prop.status = Property.Status.DRAFT if request.POST.get("action") == "draft" else Property.Status.PENDING
            if request.user.is_team and request.POST.get("action") == "publish":
                prop.save()
                prop.approve(request.user)
            prop.save()
            form.save_m2m()
            _save_photos(prop, form.cleaned_data.get("photos", []))
        if prop.status == Property.Status.PENDING:
            _notify_pending(prop, new=True)
            messages.success(request, "Thanks! Your listing has been submitted and will go live after review "
                                      "(usually within 24 hours).")
        elif prop.status == Property.Status.DRAFT:
            messages.info(request, "Draft saved. You can finish and submit it from your dashboard.")
        else:
            messages.success(request, "Listing published.")
        return redirect("dashboard:listings")
    if request.method == "POST":
        messages.error(request, "Please correct the highlighted fields.")
    return render(request, "properties/post_form.html", {"form": form, "is_edit": False})


@login_required
def edit_property(request, pk):
    prop = get_object_or_404(Property, pk=pk, is_deleted=False)
    if prop.lister != request.user and not request.user.is_team:
        return HttpResponseForbidden("You can only edit your own listings.")
    was_live = prop.status == Property.Status.APPROVED
    form = PropertyForm(request.POST or None, request.FILES or None, instance=prop, user=request.user)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            prop = form.save(commit=False)
            if request.POST.get("action") == "draft" and not was_live:
                prop.status = Property.Status.DRAFT
            elif not request.user.is_team:
                prop.status = Property.Status.PENDING  # edits by listers go back to the approval queue
            prop.save()
            form.save_m2m()
            remove_ids = request.POST.getlist("remove_image")
            if remove_ids:
                prop.images.filter(pk__in=remove_ids).delete()
            cover_id = request.POST.get("cover_image")
            if cover_id and prop.images.filter(pk=cover_id).exists():
                prop.images.update(is_cover=False)
                prop.images.filter(pk=cover_id).update(is_cover=True)
            _save_photos(prop, form.cleaned_data.get("photos", []), start_order=prop.images.count())
        if prop.status == Property.Status.PENDING:
            _notify_pending(prop, new=False)
            messages.success(request, "Changes saved and sent for review." if was_live else "Listing submitted for review.")
        else:
            messages.success(request, "Changes saved.")
        return redirect("dashboard:listings")
    return render(request, "properties/post_form.html", {"form": form, "is_edit": True, "property": prop})


def _notify_pending(prop, new):
    title = f"{'New' if new else 'Edited'} listing awaiting approval: {prop.title}"
    send_email(team_emails(), f"[NCR Deal] {title}", "emails/listing_pending.txt",
               {"property": prop, "new": new})
    notify(prop.lister, "Listing submitted for review", prop.title, reverse("dashboard:listings"),
           notif_type="listing_pending")
