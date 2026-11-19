from django.conf import settings
from django.core.paginator import Paginator
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from apps.core.utils import client_ip, rate_limited
from apps.leads.forms import EnquiryForm, QuickLeadForm
from apps.leads.models import Enquiry
from apps.leads.services import create_enquiry
from apps.locations.models import City
from apps.properties.models import Property

from .models import Builder, Project


def _projects():
    return Project.objects.public().select_related("builder", "city", "locality").prefetch_related("images")


def project_list(request, city_slug=None):
    qs = _projects()
    city = None
    if city_slug:
        city = get_object_or_404(City, slug=city_slug, is_active=True)
        qs = qs.filter(city=city)
    status = request.GET.get("status")
    if status in Project.Status.values:
        qs = qs.filter(status=status)
    page_obj = Paginator(qs, 12).get_page(request.GET.get("page"))
    return render(request, "projects/list.html", {
        "page_obj": page_obj, "city": city, "statuses": Project.Status.choices, "status": status,
        "cities": City.objects.filter(is_active=True), "noindex": bool(status),
    })


def project_detail(request, city_slug, slug):
    project = get_object_or_404(_projects().prefetch_related("configurations", "floor_plans", "amenities"),
                                city__slug=city_slug, slug=slug)
    initial = {}
    if request.user.is_authenticated:
        initial = {"name": request.user.get_full_name(), "phone": request.user.phone or "", "email": request.user.email}
    base = f"{request.scheme}://{request.get_host()}"
    schema = {
        "@context": "https://schema.org", "@type": "ApartmentComplex" if project.project_type == "residential" else "Place",
        "name": project.name, "url": base + project.get_absolute_url(), "description": project.description[:500],
        "address": {"@type": "PostalAddress", "addressLocality": project.locality.name,
                    "addressRegion": project.city.name, "addressCountry": "IN"},
    }
    if project.latitude and project.longitude:
        schema["geo"] = {"@type": "GeoCoordinates", "latitude": float(project.latitude),
                         "longitude": float(project.longitude)}
    if project.min_price:
        schema["offers"] = {"@type": "AggregateOffer", "priceCurrency": "INR", "lowPrice": int(project.min_price),
                            "highPrice": int(project.max_price or project.min_price)}
    return render(request, "projects/detail.html", {
        "project_schema": schema,
        "project": project,
        "images": list(project.images.all()),
        "configurations": project.configurations.all(),
        "floor_plans": project.floor_plans.select_related("configuration"),
        "units": Property.objects.live().with_related().filter(project=project)[:8],
        "faqs": project.faqs.filter(is_active=True),
        "similar": _projects().filter(city=project.city).exclude(pk=project.pk)[:3],
        "enquiry_form": EnquiryForm(initial=initial, prefix="enq"),
        "brochure_form": QuickLeadForm(initial=initial, prefix="bro"),
    })


@require_POST
def project_enquiry(request, pk):
    project = get_object_or_404(Project.objects.public(), pk=pk)
    brochure = request.POST.get("kind") == "brochure"
    form = QuickLeadForm(request.POST, prefix="bro") if brochure else EnquiryForm(request.POST, prefix="enq")
    if rate_limited(f"form:{client_ip(request)}", settings.FORM_RATE_LIMIT, settings.FORM_RATE_WINDOW):
        return JsonResponse({"ok": False, "message": "Too many submissions. Please try again later."}, status=429)
    if not form.is_valid():
        return JsonResponse({"ok": False, "errors": form.errors}, status=400)
    d = form.cleaned_data
    create_enquiry(request, name=d["name"], phone=d["phone"], email=d.get("email", ""), message=d.get("message", ""),
                   enquiry_type=Enquiry.EnquiryType.BROCHURE if brochure else d["enquiry_type"],
                   source=Enquiry.Source.PROJECT_PAGE, project=project, consent=True,
                   preferred_date=d.get("preferred_date"))
    data = {"ok": True, "message": "Thank you — our project advisor will call you shortly."}
    if brochure:
        data["brochure"] = project.brochure.url if project.brochure else ""
        if not project.brochure:
            data["message"] = "Thanks! The brochure will be shared with you on WhatsApp shortly."
    return JsonResponse(data)


def builder_list(request):
    builders = Builder.objects.all()
    return render(request, "projects/builder_list.html", {"builders": builders})


def builder_detail(request, slug):
    builder = get_object_or_404(Builder, slug=slug)
    return render(request, "projects/builder_detail.html", {
        "builder": builder, "projects": _projects().filter(builder=builder),
    })
