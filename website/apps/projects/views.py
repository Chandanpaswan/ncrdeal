from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render

from apps.cms.models import FAQ
from apps.locations.models import City
from apps.properties.forms import EnquiryForm
from apps.properties.models import Property
from apps.properties.views import _enquiry_initial

from .models import Builder, Project


def _project_qs():
    return Project.objects.public().select_related("builder", "city", "locality").prefetch_related("configurations", "images")


def project_list(request, city_slug=None):
    city = get_object_or_404(City, slug=city_slug, is_active=True) if city_slug else None
    qs = _project_qs()
    if city:
        qs = qs.filter(city=city)
    elif request.GET.get("city"):
        qs = qs.filter(city__slug=request.GET["city"])
    status = request.GET.get("status")
    if status in dict(Project.Status.choices):
        qs = qs.filter(status=status)
    if request.GET.get("type") in dict(Project.Type.choices):
        qs = qs.filter(project_type=request.GET["type"])
    page = Paginator(qs, 12).get_page(request.GET.get("page"))
    where = city.name if city else "Delhi NCR"
    return render(request, "projects/list.html", {
        "page_obj": page, "city": city, "cities": City.objects.filter(is_active=True), "statuses": Project.Status.choices,
        "heading": f"New Projects in {where}",
        "meta_title": f"New Projects in {where} – RERA Registered Launches & Prices | NCR Deal",
        "meta_description": f"Browse new launch, under-construction and ready-to-move projects in {where} with prices, floor plans, RERA IDs and possession dates.",
        "breadcrumbs": [("Home", "/"), ("New projects", "/projects/")] + ([(city.name, None)] if city else []),
    })


def project_detail(request, city_slug, slug):
    project = get_object_or_404(_project_qs().prefetch_related("amenities", "floor_plans"), city__slug=city_slug, slug=slug)
    faqs = list(FAQ.objects.filter(project=project, is_active=True))
    units = Property.objects.available().with_related().filter(project=project)[:6]
    abs_url = request.build_absolute_uri(project.get_absolute_url())
    schema = {
        "@context": "https://schema.org", "@type": "ApartmentComplex" if project.project_type == "residential" else "Place",
        "name": project.name, "url": abs_url, "description": project.description[:300],
        "image": request.build_absolute_uri(project.cover_url),
        "address": {"@type": "PostalAddress", "streetAddress": project.address, "addressLocality": project.locality.name,
                    "addressRegion": project.city.state.name, "addressCountry": "IN"},
    }
    if project.min_price:
        schema["offers"] = {"@type": "AggregateOffer", "priceCurrency": "INR", "lowPrice": int(project.min_price),
                            "highPrice": int(project.max_price or project.min_price)}
    if project.latitude:
        schema["geo"] = {"@type": "GeoCoordinates", "latitude": float(project.latitude), "longitude": float(project.longitude)}
    faq_schema = None
    if faqs:
        faq_schema = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": f.question, "acceptedAnswer": {"@type": "Answer", "text": f.answer}} for f in faqs]}
    similar = _project_qs().filter(city=project.city).exclude(pk=project.pk)[:3]
    return render(request, "projects/detail.html", {
        "project": project, "faqs": faqs, "faq_schema": faq_schema, "schema": schema, "units": units, "similar": similar,
        "enquiry_form": EnquiryForm(initial=_enquiry_initial(request)),
        "brochure_unlocked": project.pk in request.session.get("brochures", []),
        "meta_title": project.meta_title or f"{project.name} by {project.builder.name} – {project.locality.name}, {project.city.name} | Price, Floor Plans",
        "meta_description": project.meta_description or f"{project.name} in {project.locality.name}, {project.city.name}: {project.bhk_summary} from {project.price_range_display}. RERA {project.rera_id or 'details'}, floor plans, amenities and brochure.",
        "og_image": request.build_absolute_uri(project.cover_url),
        "breadcrumbs": [("Home", "/"), ("New projects", "/projects/"), (project.city.name, f"/new-projects-in-{project.city.slug}/"), (project.name, None)],
        "wa_text": f"Hi, I am interested in {project.name} ({project.locality.name}, {project.city.name}) on NCR Deal: {abs_url}",
    })


def builder_list(request):
    return render(request, "projects/builders.html", {
        "builders": Builder.objects.all().prefetch_related("projects"),
        "meta_title": "Builders & Developers in Delhi NCR | NCR Deal",
        "meta_description": "Profiles of real estate developers active in Delhi NCR with their ongoing and completed projects.",
        "breadcrumbs": [("Home", "/"), ("Builders", None)],
    })


def builder_detail(request, slug):
    builder = get_object_or_404(Builder, slug=slug)
    return render(request, "projects/builder_detail.html", {
        "builder": builder, "projects": _project_qs().filter(builder=builder),
        "meta_title": builder.meta_title or f"{builder.name} – Projects in Delhi NCR | NCR Deal",
        "meta_description": builder.meta_description or f"All {builder.name} projects in Delhi NCR: prices, floor plans, RERA details and possession dates.",
        "breadcrumbs": [("Home", "/"), ("Builders", "/builders/"), (builder.name, None)],
    })
