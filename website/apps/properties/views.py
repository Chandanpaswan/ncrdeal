import hashlib
from datetime import date
from decimal import Decimal

from django.conf import settings

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import F, Q
from django.http import Http404, HttpResponseGone, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.decorators.http import require_POST

from apps.accounts.models import Profile, User
from apps.core.utils import client_ip
from apps.locations.models import City, Locality
from apps.notifications.services import notify, send_email

from .forms import EnquiryForm, PropertyForm, ReportForm
from .images import to_webp
from .models import Property, PropertyImage, PropertyType, PropertyView
from .search import (BHK_CHOICES, SORTS, budget_choices, build_heading, filter_amenities, filter_properties,
                     params_from_querydict, parse_seo_slug, seo_url)

FILTER_KEYS_IGNORED_FOR_NOINDEX = {"page", "sort", "partial"}


def _related_searches(params, city, locality, ptype):
    links = []
    lt = params.get("listing_type", "sale")
    if not city:
        for c in City.objects.filter(is_active=True)[:6]:
            links.append((f"Property for {'rent' if lt == 'rent' else 'sale'} in {c.name}", seo_url(lt, None, c)))
        return links
    types = PropertyType.objects.filter(is_active=True, category="residential")[:5]
    for t in types:
        if ptype and t.pk == ptype.pk:
            continue
        links.append((f"{t.plural_name} for {'Rent' if lt == 'rent' else 'Sale'} in {(locality or city).name}",
                      seo_url(lt, t, city, locality)))
    other = "rent" if lt == "sale" else "sale"
    links.append((f"{(ptype.plural_name if ptype else 'Property')} for {other.title()} in {(locality or city).name}",
                  seo_url(other, ptype, city, locality)))
    if ptype is None or ptype.has_bedrooms:
        for b in ("1", "2", "3", "4"):
            if params.get("bhk") == [b]:
                continue
            links.append((f"{b} BHK {(ptype.plural_name if ptype else 'Flats')} for {'Rent' if lt == 'rent' else 'Sale'} in {(locality or city).name}",
                          seo_url(lt, ptype or PropertyType.objects.filter(plural_slug="flats").first(), city, locality, bhk=b)))
    if locality:
        for near in Locality.objects.filter(city=city, is_active=True, is_featured=True).exclude(pk=locality.pk)[:4]:
            links.append((f"Property in {near.name}, {city.name}", seo_url(lt, ptype, city, near)))
    return links[:14]


def _empty_suggestions(params, base_url):
    """'No 3 BHK in this budget – see 2 BHK or raise budget'."""
    sug = []
    q = dict(params)
    if q.get("bhk"):
        b = int(q["bhk"][0])
        if b > 1:
            sug.append((f"See {b - 1} BHK instead", {**q, "bhk": [str(b - 1)]}))
        sug.append(("Any BHK", {k: v for k, v in q.items() if k != "bhk"}))
    if q.get("max_price"):
        sug.append(("Raise budget by 25%", {**q, "max_price": str(int(Decimal(q["max_price"]) * Decimal("1.25")))}))
    if q.get("locality"):
        sug.append(("Search the whole city", {k: v for k, v in q.items() if k != "locality"}))
    if len(q) > 2:
        sug.append(("Clear all filters", {k: v for k, v in q.items() if k in ("listing_type", "city")}))
    from urllib.parse import urlencode
    return [(label, base_url + "?" + urlencode(p, doseq=True)) for label, p in sug]


def render_search(request, params, *, city=None, locality=None, ptype=None, canonical=None, seo_page=False):
    qs = filter_properties(params)
    paginator = Paginator(qs, 20)
    page = paginator.get_page(request.GET.get("page"))
    heading, city, locality, ptype = build_heading(params, city, locality, ptype)
    count = paginator.count
    lt = params.get("listing_type", "")
    extra = [k for k in request.GET.keys() if k not in FILTER_KEYS_IGNORED_FOR_NOINDEX]
    title = f"{heading} | {count}+ Listings | NCR Deal" if count else f"{heading} | NCR Deal"
    ctx = {
        "page_obj": page,
        "properties": page.object_list,
        "count": count,
        "heading": heading,
        "meta_title": title,
        "meta_description": f"Find {count or ''} verified {heading.lower()}. Compare prices, photos and amenities, and contact owners, agents and builders directly on NCR Deal.".replace("  ", " "),
        "params": params,
        "city": city,
        "locality": locality,
        "ptype": ptype,
        "listing_type": lt,
        "cities": City.objects.filter(is_active=True),
        "localities": Locality.objects.filter(city=city, is_active=True) if city else [],
        "types": PropertyType.objects.filter(is_active=True),
        "amenities": filter_amenities(),
        "budgets": budget_choices(lt),
        "bhk_choices": BHK_CHOICES,
        "sorts": SORTS,
        "related_searches": _related_searches(params, city, locality, ptype),
        "canonical": canonical or request.path,
        "noindex": len(extra) > 2 or (not seo_page and count == 0),
        "action_url": reverse("properties:search") if seo_page else request.path,
        "empty_suggestions": _empty_suggestions(params, request.path) if count == 0 else [],
        "seo_page": seo_page,
        "view": request.GET.get("view", "list"),
    }
    if request.headers.get("X-Requested-With") == "fetch":
        html = render_to_string("properties/_results.html", ctx, request)
        return JsonResponse({"html": html, "count": count, "heading": heading, "title": title})
    return render(request, "properties/search.html", ctx)


def search(request):
    params = params_from_querydict(request.GET)
    if "listing_type" not in request.GET and not params.get("category") and not params.get("q"):
        params["listing_type"] = "sale"
    return render_search(request, params)


def seo_listing(request, slug):
    parsed = parse_seo_slug(slug)
    if not parsed:
        raise Http404
    params = parsed["params"]
    overrides = params_from_querydict(request.GET)
    params.update(overrides)
    return render_search(request, params, city=parsed["city"], locality=parsed["locality"], ptype=parsed["ptype"],
                         canonical=request.path, seo_page=True)


def detail(request, slug, pk):
    prop = get_object_or_404(Property.objects.with_related().prefetch_related("amenities"), pk=pk)
    owner_or_team = request.user.is_authenticated and (prop.lister_id == request.user.id or request.user.is_team)
    if prop.status in (Property.Status.DRAFT, Property.Status.PENDING, Property.Status.REJECTED) and not owner_or_team:
        raise Http404
    if prop.display_status == "expired" and not owner_or_team:
        return HttpResponseGone(render_to_string("410.html", {"property": prop}, request))
    if slug != prop.slug:
        return redirect(prop.get_absolute_url(), permanent=True)

    seen = request.session.get("viewed", [])
    if pk not in seen:
        Property.objects.filter(pk=pk).update(views_count=F("views_count") + 1)
        PropertyView.objects.create(property=prop, user=request.user if request.user.is_authenticated else None,
                                    ip_hash=hashlib.sha256((client_ip(request) or "").encode()).hexdigest())
    request.session["viewed"] = ([pk] + [i for i in seen if i != pk])[:20]

    price = Decimal(prop.price)
    similar = (Property.objects.available().with_related()
               .filter(locality=prop.locality, property_type=prop.property_type, listing_type=prop.listing_type,
                       price__gte=price * Decimal("0.8"), price__lte=price * Decimal("1.2"))
               .exclude(pk=prop.pk)[:8])
    if len(similar) < 4:
        similar = (Property.objects.available().with_related()
                   .filter(city=prop.city, property_type=prop.property_type, listing_type=prop.listing_type)
                   .exclude(pk=prop.pk)[:8])
    from_project = []
    if prop.project_id:
        from_project = Property.objects.available().with_related().filter(project=prop.project).exclude(pk=prop.pk)[:4]

    images = list(prop.images.all())
    lister_profile = getattr(prop.lister, "profile", None)
    abs_url = request.build_absolute_uri(prop.get_absolute_url())
    schema = {
        "@context": "https://schema.org",
        "@type": "RealEstateListing",
        "name": prop.title,
        "url": abs_url,
        "datePosted": (prop.published_at or prop.created_at).date().isoformat(),
        "description": (prop.description or prop.title)[:300],
        "image": [request.build_absolute_uri(prop.cover_url)],
        "offers": {"@type": "Offer", "price": int(prop.price), "priceCurrency": "INR",
                   "availability": "https://schema.org/SoldOut" if prop.is_closed else "https://schema.org/InStock",
                   "businessFunction": "http://purl.org/goodrelations/v1#LeaseOut" if prop.listing_type != "sale" else "http://purl.org/goodrelations/v1#Sell"},
        "contentLocation": {
            "@type": "Place", "name": prop.location_label,
            "address": {"@type": "PostalAddress", "addressLocality": prop.locality.name, "addressRegion": prop.city.state.name,
                        "postalCode": prop.pincode or prop.locality.pincode, "addressCountry": "IN"},
        },
    }
    lat, lng = prop.latitude or prop.locality.latitude, prop.longitude or prop.locality.longitude
    if lat and lng:
        schema["contentLocation"]["geo"] = {"@type": "GeoCoordinates", "latitude": float(lat), "longitude": float(lng)}
    breadcrumbs = [
        ("Home", "/"),
        (prop.city.name, prop.city.get_absolute_url()),
        (prop.locality.name, prop.locality.get_absolute_url()),
        (f"{prop.property_type.plural_name} for {'Rent' if prop.listing_type != 'sale' else 'Sale'}",
         seo_url(prop.listing_type, prop.property_type, prop.city, prop.locality)),
        (prop.title, None),
    ]
    wa_text = f"Hi, I am interested in {prop.title} ({prop.price_display}) on NCR Deal: {abs_url}"
    ctx = {
        "property": prop,
        "images": images,
        "similar": similar,
        "from_project": from_project,
        "landmarks": prop.locality.landmarks.all()[:12],
        "amenities": prop.amenities.all(),
        "lister_profile": lister_profile,
        "enquiry_form": EnquiryForm(initial=_enquiry_initial(request)),
        "report_form": ReportForm(),
        "schema": schema,
        "breadcrumbs": breadcrumbs,
        "wa_text": wa_text,
        "map_lat": lat, "map_lng": lng,
        "meta_title": f"{prop.title} – {prop.price_display} | NCR Deal",
        "meta_description": f"{prop.title}: {prop.area_display}, {prop.get_furnishing_display() or ''} {prop.get_possession_status_display().lower()}. "
                            f"Price {prop.price_display}. View photos, amenities and contact the {prop.get_posted_by_type_display().lower()} on NCR Deal.",
        "og_image": request.build_absolute_uri(prop.cover_url),
        "noindex": bool(prop.is_closed and prop.closed_at and (date.today() - prop.closed_at.date()).days > 60),
        "owner_or_team": owner_or_team,
        "is_favorite": request.user.is_authenticated and prop.favorited_by.filter(user=request.user).exists(),
    }
    return render(request, "properties/detail.html", ctx)


def _enquiry_initial(request):
    if request.user.is_authenticated:
        u = request.user
        return {"name": u.get_full_name(), "phone": u.phone or "", "email": u.email}
    return {}


@require_POST
def report(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    form = ReportForm(request.POST)
    if form.is_valid():
        r = form.save(commit=False)
        r.property = prop
        r.reporter = request.user if request.user.is_authenticated else None
        r.save()
        return JsonResponse({"ok": True, "message": "Thanks. Our team will review this listing."})
    return JsonResponse({"error": {"code": "invalid", "message": "Please choose a reason.", "fields": form.errors}}, status=400)


# ---------------- Post / edit property ----------------

@login_required
def post_property(request, pk=None):
    user = request.user
    instance = None
    if pk:
        instance = get_object_or_404(Property, pk=pk) if user.is_team else get_object_or_404(Property, pk=pk, lister=user)
    form = PropertyForm(request.POST or None, request.FILES or None, instance=instance, user=user,
                        initial={"city": request.GET.get("city") and City.objects.filter(slug=request.GET["city"]).values_list("id", flat=True).first()})
    if request.method == "POST" and form.is_valid():
        action = request.POST.get("action", "submit")
        prop = form.save(commit=False)
        is_new = prop.pk is None
        if is_new:
            prop.lister = user
        if not form.cleaned_data.get("title"):
            prop.title = ""
        old_status = instance.status if instance else None
        if action == "draft" and (is_new or old_status in ("draft", "rejected")):
            prop.status = Property.Status.DRAFT
        elif user.is_team:
            prop.status = Property.Status.APPROVED
        else:
            prop.status = Property.Status.PENDING
        prop.save()
        if prop.status == Property.Status.APPROVED and not prop.published_at:
            prop.approve(user)
        form.save_m2m()

        for img in prop.images.filter(pk__in=request.POST.getlist("delete_images")):
            img.image.delete(save=False)
            img.delete()
        start = prop.images.count()
        for i, f in enumerate(form.cleaned_data.get("photos") or []):
            PropertyImage.objects.create(property=prop, image=to_webp(f), order=start + i)
        cover = request.POST.get("cover_image")
        if cover:
            prop.images.update(is_cover=False)
            prop.images.filter(pk=cover).update(is_cover=True)
        elif not prop.images.filter(is_cover=True).exists() and prop.images.exists():
            first = prop.images.order_by("order", "id").first()
            first.is_cover = True
            first.save(update_fields=["is_cover"])

        if user.role == "buyer" and not user.is_team:
            user.role = form.cleaned_data.get("posted_by_type") or "owner"
            user.save(update_fields=["role"])

        if prop.status == Property.Status.PENDING:
            send_email(settings.ADMIN_NOTIFY_EMAIL, f"Listing awaiting approval: {prop.title}",
                       "listing_pending", {"property": prop})
            for staff in User.objects.filter(Q(role__in=["staff", "admin"]) | Q(is_staff=True), is_active=True)[:10]:
                notify(staff, "Listing awaiting approval", prop.title, "/dashboard/admin/approvals/", "approval")
            messages.success(request, "Thanks! Your listing has been sent for approval. We usually review within a few hours.")
        elif prop.status == Property.Status.DRAFT:
            messages.info(request, "Draft saved. You can finish it any time from My listings.")
        else:
            messages.success(request, "Listing published.")
        return redirect("dashboard:listings")
    error_step = 1
    if form.errors:
        step_fields = [
            {"listing_type", "property_type", "posted_by_type"},
            {"city", "locality", "project", "society_name", "address", "landmark", "pincode"},
            {"bedrooms", "bathrooms", "balconies", "super_area", "carpet_area", "plot_area", "area_unit", "floor_number", "total_floors",
             "facing", "furnishing", "age_of_property", "possession_status", "possession_date", "ownership", "parking", "amenities",
             "price", "price_negotiable", "maintenance_charges", "security_deposit", "title", "description"},
        ]
        error_step = 4
        for i, fields in enumerate(step_fields, start=1):
            if fields & set(form.errors.keys()):
                error_step = i
                break
    return render(request, "properties/post.html", {
        "form": form, "instance": instance, "error_step": error_step,
        "type_meta": {t.pk: {"bed": t.has_bedrooms, "cat": t.category, "slug": t.slug} for t in PropertyType.objects.all()},
        "meta_title": "Post Property for Free – Sell or Rent in Delhi NCR | NCR Deal",
        "noindex": bool(instance),
    })


# ---------------- Compare ----------------

def _compare_ids(request):
    return [int(i) for i in request.session.get("compare", [])][:4]


@require_POST
def compare_toggle(request, pk):
    ids = _compare_ids(request)
    if pk in ids:
        ids.remove(pk)
        added = False
    else:
        if len(ids) >= 4:
            return JsonResponse({"error": {"code": "limit", "message": "You can compare up to 4 properties. Remove one first."}}, status=400)
        get_object_or_404(Property, pk=pk)
        ids.append(pk)
        added = True
    request.session["compare"] = ids
    return JsonResponse({"ids": ids, "count": len(ids), "added": added})


def compare(request):
    if request.method == "POST" and request.POST.get("clear"):
        request.session["compare"] = []
        return redirect("properties:compare")
    ids = _compare_ids(request)
    props = {p.pk: p for p in Property.objects.with_related().prefetch_related("amenities").filter(pk__in=ids)}
    items = [props[i] for i in ids if i in props]
    all_amenities = sorted({a for p in items for a in p.amenities.all()}, key=lambda a: a.name)
    rows = [
        ("Price", [p.price_display for p in items]),
        ("Price per sq ft", [p.price_per_sqft_display or "–" for p in items]),
        ("Type", [p.property_type.name for p in items]),
        ("BHK", [f"{p.bedrooms} BHK" if p.bedrooms else "–" for p in items]),
        ("Area", [p.area_display or "–" for p in items]),
        ("Floor", [p.floor_display or "–" for p in items]),
        ("Furnishing", [p.get_furnishing_display() or "–" for p in items]),
        ("Possession", [p.get_possession_status_display() for p in items]),
        ("Facing", [p.get_facing_display() or "–" for p in items]),
        ("Posted by", [p.get_posted_by_type_display() for p in items]),
        ("Locality", [p.location_label for p in items]),
    ]
    amenity_rows = [(a.name, [a in p.amenities.all() for p in items]) for a in all_amenities]
    return render(request, "properties/compare.html", {"items": items, "rows": rows, "amenity_rows": amenity_rows,
                                                       "meta_title": "Compare Properties | NCR Deal", "noindex": True})


# ---------------- Agents ----------------

def agents(request):
    profiles = Profile.objects.filter(user__role="agent", user__is_active=True, slug__isnull=False).select_related("user", "city")
    city = request.GET.get("city")
    if city:
        profiles = profiles.filter(city__slug=city)
    return render(request, "properties/agents.html", {
        "profiles": profiles.order_by("-is_verified", "company_name"),
        "meta_title": "Real Estate Agents in Delhi NCR | Verified Brokers | NCR Deal",
        "meta_description": "Find verified real estate agents and channel partners in Delhi, Noida, Gurugram, Greater Noida, Ghaziabad and Faridabad.",
    })


def agent_profile(request, slug):
    profile = get_object_or_404(Profile.objects.select_related("user", "city"), slug=slug, user__role="agent", user__is_active=True)
    listings = Property.objects.available().with_related().filter(lister=profile.user)
    page = Paginator(listings, 12).get_page(request.GET.get("page"))
    return render(request, "properties/agent_profile.html", {
        "profile": profile, "page_obj": page, "listing_count": listings.count(),
        "meta_title": f"{profile.public_name} – Real Estate Agent | NCR Deal",
        "meta_description": f"{profile.public_name}: {listings.count()} active listings. {profile.bio[:120]}",
        "enquiry_form": EnquiryForm(initial=_enquiry_initial(request)),
    })
