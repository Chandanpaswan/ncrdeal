"""Public pages, lead capture endpoints and the staff dashboard."""

import csv
import json
from datetime import timedelta
from functools import wraps
from urllib.parse import quote

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.cache import cache
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST

from .forms import (
    ContactForm,
    EnquiryForm,
    PropertySearchForm,
    PropertySubmissionForm,
    VisitForm,
)
from .models import (
    AgentProfile,
    ClickEvent,
    Enquiry,
    FAQ,
    Guide,
    Location,
    Property,
    PropertyCategory,
    PropertyVisit,
    SiteConfig,
)

PUBLIC_PROPERTIES = (
    Property.objects.public()
    .select_related("category", "location")
    .prefetch_related("images", "amenities")
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def is_rate_limited(request, bucket, limit=None, window=None):
    key = f"form-rate:{bucket}:{client_ip(request)}"
    window = window or settings.FORM_RATE_WINDOW
    limit = limit or settings.FORM_RATE_LIMIT
    count = cache.get(key)
    if count is None:
        cache.set(key, 1, window)
        return False
    if count >= limit:
        return True
    try:
        cache.incr(key)
    except ValueError:
        cache.set(key, 1, window)
    return False


def add_form_messages(request, form):
    for field_name, errors in form.errors.items():
        label = field_name
        if field_name in form.fields:
            label = form.fields[field_name].label or field_name
        for error in errors:
            messages.error(request, f"{label}: {error}")


def safe_schema(data):
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def absolute_static(request, path):
    return request.build_absolute_uri(static(path))


def paginate(request, queryset, per_page=9):
    return Paginator(queryset, per_page).get_page(request.GET.get("page"))


def public_filter_q():
    return Q(
        properties__approval_status=Property.ApprovalStatus.APPROVED,
        properties__listing_status=Property.ListingStatus.ACTIVE,
        properties__published_at__isnull=False,
    )


def build_meta(
    request,
    title,
    description,
    *,
    image=None,
    canonical=None,
    noindex=False,
):
    if not image:
        image = absolute_static(request, "img/hero.jpg")
    return {
        "meta_title": title,
        "meta_description": description[:320],
        "meta_image": image,
        "canonical_url": canonical or request.build_absolute_uri(request.path),
        "noindex": noindex,
    }


def home_context(request):
    base = PUBLIC_PROPERTIES
    featured = list(base.filter(is_featured=True)[:3])
    if not featured:
        featured = list(base[:3])
    latest = list(base[:6])
    locations = (
        Location.objects.filter(is_active=True)
        .annotate(listing_count=Count("properties", filter=public_filter_q()))
        .filter(listing_count__gt=0)
        .order_by("-listing_count", "city", "locality")[:6]
    )
    categories = (
        PropertyCategory.objects.filter(is_active=True)
        .annotate(listing_count=Count("properties", filter=public_filter_q()))
        .filter(listing_count__gt=0)
        .order_by("order", "name")[:8]
    )
    new_projects = list(
        base.filter(
            possession_status__in=[
                Property.Possession.NEW_LAUNCH,
                Property.Possession.UNDER_CONSTRUCTION,
            ]
        )[:3]
    )
    guides = list(Guide.objects.filter(is_published=True)[:3])
    faqs = list(FAQ.objects.filter(is_active=True)[:6])
    stats = {
        "properties": base.count(),
        "locations": Location.objects.filter(
            is_active=True, properties__in=base
        ).distinct().count(),
        "guides": Guide.objects.filter(is_published=True).count(),
    }
    config = SiteConfig.load()
    schema = {
        "@context": "https://schema.org",
        "@type": "RealEstateAgent",
        "name": config.brand_name,
        "url": request.build_absolute_uri("/"),
        "telephone": config.phone,
        "email": config.email,
        "areaServed": ["Delhi NCR", "Gurugram", "Noida", "Greater Noida", "Ghaziabad", "Faridabad"],
        "address": {
            "@type": "PostalAddress",
            "addressLocality": "Gurugram",
            "addressRegion": "Haryana",
            "addressCountry": "IN",
        },
    }
    return {
        "search_form": PropertySearchForm(),
        "featured_properties": featured,
        "latest_properties": latest,
        "locations": locations,
        "categories": categories,
        "new_projects": new_projects,
        "guides": guides,
        "faqs": faqs,
        "stats": stats,
        "schema_json": safe_schema(schema),
        "faq_schema_json": safe_schema(
            {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": faq.question,
                        "acceptedAnswer": {"@type": "Answer", "text": faq.answer},
                    }
                    for faq in faqs
                ],
            }
        )
        if faqs
        else "",
    }


# ---------------------------------------------------------------------------
# Public pages
# ---------------------------------------------------------------------------


@require_GET
def home(request):
    context = home_context(request)
    context.update(
        build_meta(
            request,
            f"Property for sale and rent in Delhi NCR | {settings.SITE_NAME}",
            "Explore residential and commercial properties for sale and rent across "
            "Noida, Greater Noida, Ghaziabad, Gurugram, Faridabad and Delhi NCR.",
        )
    )
    context["page_name"] = "home"
    return render(request, "home.html", context)


@require_GET
def property_list(request):
    base = PUBLIC_PROPERTIES
    form = PropertySearchForm(request.GET or None)
    if form.is_bound and form.is_valid():
        queryset = form.apply(base)
        active_filters = form.has_active_filters()
    else:
        queryset = base
        active_filters = False

    page_obj = paginate(request, queryset)
    listing_type = form.cleaned_data.get("listing_type") if form.is_valid() else ""
    if listing_type == Property.ListingType.RENT:
        heading = "Properties for rent in Delhi NCR"
    elif listing_type == Property.ListingType.SALE:
        heading = "Properties for sale in Delhi NCR"
    elif form.is_valid() and form.cleaned_data.get("commercial"):
        heading = "Commercial property in Delhi NCR"
    else:
        heading = "Property search across Delhi NCR"

    context = {
        "form": form,
        "page_obj": page_obj,
        "total_count": queryset.count(),
        "active_filters": active_filters,
        "show_location": True,
        "show_category": True,
        "heading": heading,
        "view_mode": form.cleaned_data.get("view", "grid")
        if form.is_valid()
        else request.GET.get("view", "grid"),
    }
    context.update(
        build_meta(
            request,
            f"{heading} | {settings.SITE_NAME}",
            "Search verified property details, compare localities and budgets, and "
            "enquire about homes and commercial spaces across Delhi NCR.",
            noindex=bool(request.GET),
        )
    )
    context["breadcrumbs"] = [
        {"label": "Home", "url": reverse("properties:home")},
        {"label": "Properties", "url": None},
    ]
    return render(request, "property_list.html", context)


def _detail_context(request, prop, enquiry_form=None, visit_form=None):
    images = list(prop.images.all())
    similar_pool = PUBLIC_PROPERTIES.exclude(pk=prop.pk).filter(
        listing_type=prop.listing_type
    )
    similar = list(
        similar_pool.filter(Q(category=prop.category) | Q(location=prop.location)).distinct()[:3]
    )
    if not similar:
        similar = list(similar_pool.order_by("-is_featured", "-published_at")[:3])
    config = SiteConfig.load()
    share_url = request.build_absolute_uri(prop.get_absolute_url())
    whatsapp_text = (
        f"Hello {config.brand_name}, I am interested in {prop.title} "
        f"({prop.location.full_name}). {share_url}"
    )
    image_url = (
        request.build_absolute_uri(images[0].image.url)
        if images
        else absolute_static(request, "img/hero.jpg")
    )
    map_query = ", ".join(
        part for part in [prop.address, prop.location.full_name, "India"] if part
    )
    schema = {
        "@context": "https://schema.org",
        "@type": "RealEstateListing",
        "name": prop.title,
        "description": prop.description[:500],
        "url": share_url,
        "image": [request.build_absolute_uri(img.image.url) for img in images],
        "datePosted": prop.published_at.isoformat() if prop.published_at else None,
        "dateModified": prop.updated_at.isoformat(),
        "address": {
            "@type": "PostalAddress",
            "streetAddress": prop.address,
            "addressLocality": prop.location.locality or prop.location.city,
            "addressRegion": prop.location.city,
            "addressCountry": "IN",
        },
        "offers": {
            "@type": "Offer",
            "price": str(prop.price),
            "priceCurrency": "INR",
            "availability": "https://schema.org/InStock",
            "url": share_url,
        },
        "floorSize": {
            "@type": "QuantitativeValue",
            "value": str(prop.area),
            "unitText": prop.area_unit.upper(),
        },
    }
    if prop.bedrooms:
        schema["numberOfRooms"] = prop.bedrooms
    breadcrumb_schema = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": 1,
                "name": "Home",
                "item": request.build_absolute_uri("/"),
            },
            {
                "@type": "ListItem",
                "position": 2,
                "name": "Properties",
                "item": request.build_absolute_uri(reverse("properties:list")),
            },
            {
                "@type": "ListItem",
                "position": 3,
                "name": prop.title,
                "item": share_url,
            },
        ],
    }
    return {
        "property": prop,
        "images": images,
        "similar_properties": similar,
        "enquiry_form": enquiry_form or EnquiryForm(property=prop),
        "visit_form": visit_form or VisitForm(property=prop),
        "whatsapp_url": (
            f"https://wa.me/{config.whatsapp}?text={quote(whatsapp_text)}"
            if config.whatsapp
            else ""
        ),
        "map_query": map_query,
        "share_url": share_url,
        "schema_json": safe_schema(schema),
        "breadcrumb_json": safe_schema(breadcrumb_schema),
        "breadcrumbs": [
            {"label": "Home", "url": reverse("properties:home")},
            {"label": "Properties", "url": reverse("properties:list")},
            {"label": prop.title, "url": None},
        ],
    }


@require_GET
def property_detail(request, slug):
    prop = get_object_or_404(PUBLIC_PROPERTIES, slug=slug)
    context = _detail_context(request, prop)
    context.update(
        build_meta(
            request,
            prop.seo_title_value,
            prop.get_meta_description(),
            image=request.build_absolute_uri(prop.primary_image.image.url)
            if prop.primary_image
            else None,
            noindex=prop.is_sample,
        )
    )
    context["page_name"] = "property"
    return render(request, "property_detail.html", context)


@require_POST
def property_enquire(request, slug):
    prop = get_object_or_404(PUBLIC_PROPERTIES, slug=slug)
    if is_rate_limited(request, "property-enquiry"):
        messages.error(request, "Too many submissions. Please try again shortly.")
        return redirect(prop.get_absolute_url() + "#enquiry")

    form = EnquiryForm(
        request.POST, property=prop, enquiry_type=Enquiry.Type.PROPERTY
    )
    if form.is_valid():
        enquiry = form.save(source_url=request.build_absolute_uri(prop.get_absolute_url()))
        messages.success(
            request,
            "Thank you. Your enquiry has been saved and our team will respond during "
            "office hours. Nothing has been sent automatically.",
        )
        if request.user.is_staff:
            messages.info(request, f"Enquiry #{enquiry.pk} created.")
    else:
        add_form_messages(request, form)

    context = _detail_context(request, prop, enquiry_form=form)
    context.update(
        build_meta(
            request,
            prop.seo_title_value,
            prop.get_meta_description(),
            image=request.build_absolute_uri(prop.primary_image.image.url)
            if prop.primary_image
            else None,
        )
    )
    return render(request, "property_detail.html", context)


@require_POST
def property_visit(request, slug):
    prop = get_object_or_404(PUBLIC_PROPERTIES, slug=slug)
    if is_rate_limited(request, "property-visit"):
        messages.error(request, "Too many submissions. Please try again shortly.")
        return redirect(prop.get_absolute_url() + "#visit")

    form = VisitForm(request.POST, property=prop)
    if form.is_valid():
        try:
            form.save()
            messages.success(
                request,
                "Your visit request has been received. It is not confirmed yet; our "
                "team will contact you to confirm the date and time.",
            )
        except ValidationError as exc:
            form.add_error(None, exc)
            add_form_messages(request, form)
    else:
        add_form_messages(request, form)

    context = _detail_context(request, prop, visit_form=form)
    context.update(
        build_meta(
            request,
            prop.seo_title_value,
            prop.get_meta_description(),
            image=request.build_absolute_uri(prop.primary_image.image.url)
            if prop.primary_image
            else None,
        )
    )
    return render(request, "property_detail.html", context)


@require_GET
def location_detail(request, slug):
    location = get_object_or_404(Location, slug=slug, is_active=True)
    base = PUBLIC_PROPERTIES.filter(location=location)
    form = PropertySearchForm(request.GET or None)
    form.fields.pop("location", None)
    if form.is_bound and form.is_valid():
        queryset = form.apply(base)
    else:
        queryset = base
    page_obj = paginate(request, queryset)
    intro = location.intro or (
        f"Browse property listings in {location.full_name}. Compare prices, sizes and "
        "configurations, then contact the NCRDeal.in team for more information."
    )
    title = location.seo_title or f"Properties in {location.full_name} | {settings.SITE_NAME}"
    description = location.seo_description or (
        f"Explore property listings in {location.full_name}, Delhi NCR. "
        "Compare homes, plots and commercial spaces on NCRDeal.in."
    )
    context = {
        "location": location,
        "form": form,
        "page_obj": page_obj,
        "total_count": queryset.count(),
        "intro": intro,
        "show_location": False,
        "show_category": True,
        "related_locations": Location.objects.filter(
            is_active=True, city=location.city
        ).exclude(pk=location.pk)[:6],
        "breadcrumbs": [
            {"label": "Home", "url": reverse("properties:home")},
            {"label": "Locations", "url": reverse("properties:list")},
            {"label": location.full_name, "url": None},
        ],
    }
    context.update(build_meta(request, title, description))
    return render(request, "location_detail.html", context)


@require_GET
def category_detail(request, slug):
    category = get_object_or_404(PropertyCategory, slug=slug, is_active=True)
    base = PUBLIC_PROPERTIES.filter(category=category)
    form = PropertySearchForm(request.GET or None)
    form.fields.pop("category", None)
    if form.is_bound and form.is_valid():
        queryset = form.apply(base)
    else:
        queryset = base
    page_obj = paginate(request, queryset)
    intro = category.intro or (
        f"Find {category.name.lower()} listings across Delhi NCR with clear pricing, "
        "sizes and locality details."
    )
    title = category.seo_title or f"{category.name} in Delhi NCR | {settings.SITE_NAME}"
    description = category.seo_description or intro
    context = {
        "category": category,
        "form": form,
        "page_obj": page_obj,
        "total_count": queryset.count(),
        "intro": intro,
        "show_location": True,
        "show_category": False,
        "related_categories": PropertyCategory.objects.filter(
            is_active=True
        ).exclude(pk=category.pk)[:6],
        "breadcrumbs": [
            {"label": "Home", "url": reverse("properties:home")},
            {"label": "Properties", "url": reverse("properties:list")},
            {"label": category.name, "url": None},
        ],
    }
    context.update(build_meta(request, title, description))
    return render(request, "category_detail.html", context)


@require_GET
def contact(request):
    config = SiteConfig.load()
    initial = {}
    property_slug = request.GET.get("property")
    subject = request.GET.get("subject")
    related_property = None
    if property_slug:
        related_property = Property.objects.public().filter(slug=property_slug).first()
    if related_property:
        initial["message"] = (
            "I would like to report or ask about this listing: "
            f"{related_property.title} ({request.build_absolute_uri(related_property.get_absolute_url())})."
        )
    elif subject:
        initial["message"] = f"Subject: {subject}"
    form = ContactForm(initial=initial)
    return render(
        request,
        "contact.html",
        {
            "form": form,
            "related_property": related_property,
            "breadcrumbs": [
                {"label": "Home", "url": reverse("properties:home")},
                {"label": "Contact", "url": None},
            ],
            **build_meta(
                request,
                f"Contact {config.brand_name}",
                "Contact NCRDeal.in about buying, renting, selling or listing a "
                "property in Delhi NCR.",
            ),
        },
    )


@require_POST
def contact_submit(request):
    config = SiteConfig.load()
    if is_rate_limited(request, "contact"):
        messages.error(request, "Too many submissions. Please try again shortly.")
        return redirect("properties:contact")

    form = ContactForm(request.POST)
    if form.is_valid():
        form.save(source_url=request.build_absolute_uri(reverse("properties:contact")))
        messages.success(
            request,
            "Your message has been saved. Our team will respond during office hours.",
        )
        return redirect("properties:contact")

    add_form_messages(request, form)
    return render(
        request,
        "contact.html",
        {
            "form": form,
            "breadcrumbs": [
                {"label": "Home", "url": reverse("properties:home")},
                {"label": "Contact", "url": None},
            ],
            **build_meta(
                request,
                f"Contact {config.brand_name}",
                "Contact NCRDeal.in about buying, renting, selling or listing a "
                "property in Delhi NCR.",
            ),
        },
    )


@require_GET
def submit_property(request):
    success = request.session.pop("submission_success", None)
    return render(
        request,
        "submit_property.html",
        {
            "form": PropertySubmissionForm(),
            "success": success,
            "breadcrumbs": [
                {"label": "Home", "url": reverse("properties:home")},
                {"label": "List your property", "url": None},
            ],
            **build_meta(
                request,
                f"List your property | {settings.SITE_NAME}",
                "Submit your property for review. Listings are checked before they "
                "are published on NCRDeal.in.",
            ),
        },
    )


@require_POST
def submit_property_submit(request):
    if is_rate_limited(request, "property-submission"):
        messages.error(request, "Too many submissions. Please try again later.")
        return redirect("properties:submit_property")

    form = PropertySubmissionForm(request.POST, request.FILES)
    if form.is_valid():
        prop = form.save()
        request.session["submission_success"] = {
            "reference": prop.pk,
            "title": prop.title,
        }
        messages.success(
            request,
            "Your property has been submitted for review. It is not public until an "
            "administrator approves it.",
        )
        return redirect("properties:submit_property")

    add_form_messages(request, form)
    return render(
        request,
        "submit_property.html",
        {
            "form": form,
            "breadcrumbs": [
                {"label": "Home", "url": reverse("properties:home")},
                {"label": "List your property", "url": None},
            ],
            **build_meta(
                request,
                f"List your property | {settings.SITE_NAME}",
                "Submit your property for review. Listings are checked before they "
                "are published on NCRDeal.in.",
            ),
        },
    )


@require_GET
def about(request):
    return render(
        request,
        "about.html",
        {
            "breadcrumbs": [
                {"label": "Home", "url": reverse("properties:home")},
                {"label": "About", "url": None},
            ],
            **build_meta(
                request,
                f"About {settings.SITE_NAME}",
                "NCRDeal.in helps buyers, tenants, owners and investors navigate the "
                "Delhi NCR property market with clear listings and direct enquiries.",
            ),
        },
    )


@require_GET
def privacy(request):
    return render(
        request,
        "privacy.html",
        {
            "breadcrumbs": [
                {"label": "Home", "url": reverse("properties:home")},
                {"label": "Privacy", "url": None},
            ],
            **build_meta(
                request,
                f"Privacy policy | {settings.SITE_NAME}",
                "How NCRDeal.in handles enquiry details, uploaded property "
                "information and basic site preferences.",
            ),
        },
    )


@require_GET
def guide_list(request):
    guides = Guide.objects.filter(is_published=True)
    category = request.GET.get("category", "")
    if category:
        guides = guides.filter(category=category)
    page_obj = paginate(request, guides, per_page=9)
    categories = (
        Guide.objects.filter(is_published=True)
        .values_list("category", flat=True)
        .distinct()
    )
    return render(
        request,
        "guides.html",
        {
            "page_obj": page_obj,
            "categories": categories,
            "active_category": category,
            "breadcrumbs": [
                {"label": "Home", "url": reverse("properties:home")},
                {"label": "Guides", "url": None},
            ],
            **build_meta(
                request,
                f"Property guides for Delhi NCR | {settings.SITE_NAME}",
                "Practical guides on buying, renting, documentation and investment "
                "for the Delhi NCR property market.",
            ),
        },
    )


@require_GET
def guide_detail(request, slug):
    guide = get_object_or_404(Guide, slug=slug, is_published=True)
    related = Guide.objects.filter(is_published=True).exclude(pk=guide.pk)[:3]
    image_url = (
        request.build_absolute_uri(guide.image.url)
        if guide.image
        else absolute_static(request, "img/hero.jpg")
    )
    schema = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": guide.title,
        "description": guide.excerpt,
        "datePublished": guide.published_at.isoformat()
        if guide.published_at
        else None,
        "dateModified": guide.updated_at.isoformat(),
        "author": {"@type": "Organization", "name": settings.SITE_NAME},
        "publisher": {"@type": "Organization", "name": settings.SITE_NAME},
        "mainEntityOfPage": request.build_absolute_uri(guide.get_absolute_url()),
        "image": image_url,
    }
    return render(
        request,
        "guide_detail.html",
        {
            "guide": guide,
            "related_guides": related,
            "schema_json": safe_schema(schema),
            "breadcrumbs": [
                {"label": "Home", "url": reverse("properties:home")},
                {"label": "Guides", "url": reverse("properties:guide_list")},
                {"label": guide.title, "url": None},
            ],
            **build_meta(
                request,
                guide.seo_title or f"{guide.title} | {settings.SITE_NAME}",
                guide.seo_description or guide.excerpt,
                image=image_url,
            ),
        },
    )


@require_GET
def track_click(request):
    channel = request.GET.get("channel")
    if channel not in dict(ClickEvent.Channel.choices):
        return JsonResponse({"ok": False}, status=400)
    if is_rate_limited(request, f"click-{channel}", limit=120, window=60):
        return JsonResponse({"ok": True})
    prop = None
    slug = request.GET.get("property")
    if slug:
        prop = Property.objects.public().filter(slug=slug).first()
    page_url = request.GET.get("page", "")[:200]
    ClickEvent.objects.create(channel=channel, property=prop, page_url=page_url)
    return JsonResponse({"ok": True})


@require_GET
def robots_txt(request):
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin/",
        "Disallow: /dashboard/",
        "Disallow: /track/",
        "",
        f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")


def legacy_property_redirect(request):
    """Send old property-detail.html?id=N links to the new slug-based page."""
    raw_id = request.GET.get("id", "")
    if raw_id.isdigit():
        prop = Property.objects.public().filter(pk=int(raw_id)).first()
        if prop:
            return redirect(prop.get_absolute_url(), permanent=True)
    return redirect("properties:list", permanent=True)


def handler403(request, exception):
    return render(
        request,
        "403.html",
        {
            "breadcrumbs": [
                {"label": "Home", "url": reverse("properties:home")},
                {"label": "Access denied", "url": None},
            ],
            **build_meta(
                request,
                f"Access denied | {settings.SITE_NAME}",
                "This page is restricted to authorised team members.",
                noindex=True,
            ),
        },
        status=403,
    )


def handler404(request, exception):
    latest = PUBLIC_PROPERTIES[:3]
    return render(
        request,
        "404.html",
        {
            "latest_properties": latest,
            **build_meta(
                request,
                f"Page not found | {settings.SITE_NAME}",
                "The page you requested could not be found. Browse current property "
                "listings or return to the NCRDeal.in homepage.",
                noindex=True,
            ),
        },
        status=404,
    )


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------


def agent_profile_for(user):
    try:
        profile = user.agent_profile
    except AgentProfile.DoesNotExist:
        return None
    return profile if profile.is_active else None


def dashboard_access_required(view_func):
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if request.user.is_staff or agent_profile_for(request.user):
            return view_func(request, *args, **kwargs)
        raise PermissionDenied

    return wrapper


def staff_required(view_func):
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return wrapper


def dashboard_base_context(request):
    return {
        "breadcrumbs": [
            {"label": "Home", "url": reverse("properties:home")},
            {"label": "Dashboard", "url": reverse("properties:dashboard")},
        ],
        "meta_title": "Dashboard | NCRDeal.in",
        "noindex": True,
    }


@dashboard_access_required
@require_GET
def dashboard_home(request):
    is_staff = request.user.is_staff
    enquiries = Enquiry.objects.all()
    visits = PropertyVisit.objects.all()
    if not is_staff:
        enquiries = enquiries.filter(assigned_to=request.user)
        visits = visits.filter(assigned_agent=request.user)
    week_ago = timezone.now() - timedelta(days=7)
    context = {
        **dashboard_base_context(request),
        "new_enquiries": enquiries.filter(status=Enquiry.Status.NEW).count(),
        "open_enquiries": enquiries.exclude(
            status__in=[Enquiry.Status.CONVERTED, Enquiry.Status.CLOSED]
        ).count(),
        "requested_visits": visits.filter(
            status=PropertyVisit.Status.REQUESTED
        ).count(),
        "pending_properties": Property.objects.filter(
            approval_status=Property.ApprovalStatus.PENDING
        ).count()
        if is_staff
        else 0,
        "published_properties": Property.objects.public().count(),
        "week_clicks": ClickEvent.objects.filter(created_at__gte=week_ago).count(),
        "recent_enquiries": enquiries[:6],
        "recent_visits": visits[:6],
        "is_staff": is_staff,
        "active_nav": "overview",
    }
    return render(request, "dashboard/index.html", context)


@dashboard_access_required
@require_GET
def dashboard_leads(request):
    staff = request.user.is_staff
    enquiries = Enquiry.objects.select_related("property", "assigned_to")
    if not staff:
        enquiries = enquiries.filter(assigned_to=request.user)
    status = request.GET.get("status", "")
    enquiry_type = request.GET.get("type", "")
    q = request.GET.get("q", "").strip()
    if status:
        enquiries = enquiries.filter(status=status)
    if enquiry_type:
        enquiries = enquiries.filter(enquiry_type=enquiry_type)
    if q:
        enquiries = enquiries.filter(
            Q(name__icontains=q)
            | Q(phone__icontains=q)
            | Q(email__icontains=q)
            | Q(property__title__icontains=q)
        )
    page_obj = paginate(request, enquiries, per_page=20)
    return render(
        request,
        "dashboard/leads.html",
        {
            **dashboard_base_context(request),
            "page_obj": page_obj,
            "status_choices": Enquiry.Status.choices,
            "type_choices": Enquiry.Type.choices,
            "active_status": status,
            "active_type": enquiry_type,
            "query": q,
            "is_staff": staff,
            "agents": AgentProfile.objects.filter(is_active=True).select_related("user")
            if staff
            else [],
            "active_nav": "leads",
        },
    )


@dashboard_access_required
@require_POST
def dashboard_lead_update(request, pk):
    staff = request.user.is_staff
    lead = get_object_or_404(Enquiry, pk=pk)
    if not staff and lead.assigned_to_id != request.user.id:
        raise PermissionDenied
    status = request.POST.get("status", "")
    if status not in dict(Enquiry.Status.choices):
        messages.error(request, "Unknown lead status.")
        return redirect("properties:dashboard_leads")
    lead.status = status
    if staff:
        agent_user_id = request.POST.get("assigned_to", "")
        if agent_user_id:
            assigned_user = get_object_or_404(get_user_model(), pk=agent_user_id)
            if not (assigned_user.is_staff or agent_profile_for(assigned_user)):
                messages.error(request, "That user is not an active team member.")
                return redirect("properties:dashboard_leads")
            lead.assigned_to = assigned_user
        elif agent_user_id == "":
            lead.assigned_to = None
    notes = request.POST.get("internal_notes")
    if notes is not None:
        lead.internal_notes = notes.strip()[:5000]
    lead.save()
    messages.success(request, f"Lead #{lead.pk} updated.")
    next_url = request.POST.get("next", "")
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(next_url)
    return redirect("properties:dashboard_leads")


@dashboard_access_required
@require_GET
def dashboard_visits(request):
    staff = request.user.is_staff
    visits = PropertyVisit.objects.select_related("property", "assigned_agent")
    if not staff:
        visits = visits.filter(assigned_agent=request.user)
    status = request.GET.get("status", "")
    if status:
        visits = visits.filter(status=status)
    page_obj = paginate(request, visits, per_page=20)
    return render(
        request,
        "dashboard/visits.html",
        {
            **dashboard_base_context(request),
            "page_obj": page_obj,
            "status_choices": PropertyVisit.Status.choices,
            "active_status": status,
            "is_staff": staff,
            "agents": AgentProfile.objects.filter(is_active=True).select_related("user")
            if staff
            else [],
            "active_nav": "visits",
        },
    )


@dashboard_access_required
@require_POST
def dashboard_visit_update(request, pk):
    staff = request.user.is_staff
    visit = get_object_or_404(PropertyVisit, pk=pk)
    if not staff and visit.assigned_agent_id != request.user.id:
        raise PermissionDenied
    action = request.POST.get("action", "")
    if action == "confirm":
        visit.status = PropertyVisit.Status.CONFIRMED
    elif action == "cancel":
        visit.status = PropertyVisit.Status.CANCELLED
    elif action == "complete":
        visit.status = PropertyVisit.Status.COMPLETED
    elif action == "reschedule":
        visit.status = PropertyVisit.Status.RESCHEDULED
    else:
        messages.error(request, "Unknown visit action.")
        return redirect("properties:dashboard_visits")

    if staff:
        agent_user_id = request.POST.get("assigned_agent", "")
        if agent_user_id:
            assigned_user = get_object_or_404(get_user_model(), pk=agent_user_id)
            if not (assigned_user.is_staff or agent_profile_for(assigned_user)):
                messages.error(request, "That user is not an active team member.")
                return redirect("properties:dashboard_visits")
            visit.assigned_agent = assigned_user
        else:
            visit.assigned_agent = None
    notes = request.POST.get("notes")
    if notes is not None:
        visit.notes = notes.strip()[:5000]
    try:
        visit.full_clean()
        visit.save()
        messages.success(request, f"Visit request #{visit.pk} updated.")
    except ValidationError as exc:
        messages.error(request, "Could not update visit: " + "; ".join(exc.messages))
    return redirect("properties:dashboard_visits")


@staff_required
@require_GET
def dashboard_properties(request):
    status = request.GET.get("approval", "")
    properties = Property.objects.select_related("category", "location").prefetch_related(
        "images"
    )
    if status:
        properties = properties.filter(approval_status=status)
    else:
        properties = properties.order_by("approval_status", "-created_at")
    page_obj = paginate(request, properties, per_page=20)
    return render(
        request,
        "dashboard/properties.html",
        {
            **dashboard_base_context(request),
            "page_obj": page_obj,
            "status_choices": Property.ApprovalStatus.choices,
            "active_status": status,
            "active_nav": "properties",
        },
    )


@staff_required
@require_POST
def dashboard_property_update(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    action = request.POST.get("action", "")
    if action == "approve":
        prop.approval_status = Property.ApprovalStatus.APPROVED
        prop.listing_status = Property.ListingStatus.ACTIVE
        prop.save()
        messages.success(request, f"{prop.title} approved and published.")
    elif action == "reject":
        prop.approval_status = Property.ApprovalStatus.REJECTED
        prop.save()
        messages.warning(request, f"{prop.title} rejected.")
    elif action == "feature":
        prop.is_featured = True
        prop.save()
        messages.success(request, f"{prop.title} marked as featured.")
    elif action == "unfeature":
        prop.is_featured = False
        prop.save()
        messages.success(request, f"{prop.title} removed from featured.")
    elif action == "archive":
        prop.listing_status = Property.ListingStatus.ARCHIVED
        prop.save()
        messages.warning(request, f"{prop.title} archived.")
    else:
        messages.error(request, "Unknown property action.")
    return redirect("properties:dashboard_properties")


def _lead_export_queryset(request):
    enquiries = Enquiry.objects.select_related("property", "assigned_to")
    status = request.GET.get("status", "")
    enquiry_type = request.GET.get("type", "")
    q = request.GET.get("q", "").strip()
    if status:
        enquiries = enquiries.filter(status=status)
    if enquiry_type:
        enquiries = enquiries.filter(enquiry_type=enquiry_type)
    if q:
        enquiries = enquiries.filter(
            Q(name__icontains=q)
            | Q(phone__icontains=q)
            | Q(email__icontains=q)
            | Q(property__title__icontains=q)
        )
    return enquiries


def _csv_safe(value):
    text = "" if value is None else str(value)
    if text[:1] in {"=", "+", "-", "@"}:
        text = "'" + text
    return text


@staff_required
@require_GET
def export_leads(request):
    response = HttpResponse(content_type="text/csv")
    filename = f"ncrdeal-leads-{timezone.localdate().isoformat()}.csv"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(
        [
            "ID",
            "Created",
            "Name",
            "Phone",
            "Email",
            "Type",
            "Status",
            "Property",
            "Message",
            "Source URL",
            "Assigned to",
            "Internal notes",
        ]
    )
    for lead in _lead_export_queryset(request):
        writer.writerow(
            [
                lead.pk,
                timezone.localtime(lead.created_at).strftime("%Y-%m-%d %H:%M"),
                _csv_safe(lead.name),
                _csv_safe(lead.phone),
                _csv_safe(lead.email),
                lead.get_enquiry_type_display(),
                lead.get_status_display(),
                _csv_safe(lead.property.title if lead.property else ""),
                _csv_safe(lead.message),
                _csv_safe(lead.source_url),
                _csv_safe(lead.assigned_to.get_username() if lead.assigned_to else ""),
                _csv_safe(lead.internal_notes),
            ]
        )
    return response


class DashboardLoginView(LoginView):
    template_name = "registration/login.html"
    redirect_authenticated_user = True
