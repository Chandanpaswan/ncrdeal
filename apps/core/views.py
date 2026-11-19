from django.conf import settings
from django.contrib import messages
from django.db import connection
from django.db.models import Count, Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import cache_page
from django.views.decorators.http import require_GET, require_POST

from apps.blog.models import BlogPost
from apps.cms.models import FAQ, Banner, Page, SiteSetting, Testimonial
from apps.core.utils import client_ip, rate_limited
from apps.leads.forms import ContactForm
from apps.leads.models import Enquiry
from apps.leads.services import create_enquiry
from apps.locations.models import City, Locality
from apps.notifications.models import NewsletterSubscriber
from apps.projects.models import Project
from apps.properties.models import Property, PropertyType
from apps.properties.search import RENT_BUDGETS, SALE_BUDGETS


def home(request):
    live = Property.objects.live().with_related()
    context = {
        "hero_banner": Banner.objects.current(Banner.Position.HOME_HERO).first(),
        "featured": live.filter(is_featured=True)[:8] or live[:8],
        "recent_rentals": live.filter(listing_type=Property.ListingType.RENT)[:4],
        "projects": Project.objects.public().select_related("builder", "city", "locality")
                                          .prefetch_related("images").filter(is_featured=True)[:6],
        "popular_localities": Locality.objects.filter(is_active=True, is_featured=True).select_related("city")
                                      .annotate(n=Count("properties", filter=Q(properties__status="approved")))[:12],
        "cities": City.objects.filter(is_active=True).annotate(
            n=Count("properties", filter=Q(properties__status="approved"))),
        "types": PropertyType.objects.filter(is_active=True),
        "testimonials": Testimonial.objects.filter(is_active=True)[:6],
        "posts": BlogPost.objects.published().select_related("category")[:3],
        "stats": {
            "listings": Property.objects.live().count(),
            "verified": Property.objects.live().filter(is_verified=True).count(),
            "localities": Locality.objects.filter(is_active=True).count(),
            "projects": Project.objects.public().count(),
        },
        "sale_budgets": SALE_BUDGETS, "rent_budgets": RENT_BUDGETS,
        "faqs": FAQ.objects.filter(is_active=True, content_type__isnull=True, category="Home")[:6],
    }
    return render(request, "core/home.html", context)


def page(request, slug):
    obj = Page.objects.filter(slug=slug, is_active=True).first()
    if obj is None:
        raise Http404
    return render(request, "core/page.html", {"page": obj})


def contact(request):
    form = ContactForm(request.POST or None)
    if request.method == "POST":
        if rate_limited(f"form:{client_ip(request)}", settings.FORM_RATE_LIMIT, settings.FORM_RATE_WINDOW):
            messages.error(request, "Too many submissions. Please try again in a few minutes.")
        elif form.is_valid():
            d = form.cleaned_data
            create_enquiry(request, name=d["name"], phone=d["phone"], email=d["email"], message=d["message"],
                           enquiry_type=d["enquiry_type"], source=Enquiry.Source.CONTACT_PAGE, consent=True)
            messages.success(request, "Thank you — our team will call you back within one working day.")
            return redirect("core:contact")
    s = SiteSetting.load()
    local_business = {
        "@context": "https://schema.org", "@type": "LocalBusiness", "name": s.site_name,
        "url": request.build_absolute_uri("/"), "telephone": s.phone_link, "email": s.email,
        "address": {"@type": "PostalAddress", "streetAddress": s.address, "addressCountry": "IN"},
        "openingHours": s.opening_hours,
    }
    return render(request, "core/contact.html", {"form": form, "local_business": local_business})


def faqs(request):
    items = FAQ.objects.filter(is_active=True, content_type__isnull=True).order_by("category", "order")
    groups = {}
    for f in items:
        groups.setdefault(f.category, []).append(f)
    return render(request, "core/faqs.html", {"groups": groups, "faqs": list(items)})


@require_POST
def newsletter(request):
    email = request.POST.get("email", "").strip().lower()
    from django.core.validators import validate_email

    try:
        validate_email(email)
    except Exception:  # noqa: BLE001
        messages.error(request, "Please enter a valid email address.")
    else:
        NewsletterSubscriber.objects.get_or_create(email=email)
        messages.success(request, "Subscribed. You'll get new listings and market news by email.")
    return redirect(request.META.get("HTTP_REFERER") or "core:home")


@require_GET
def robots_txt(request):
    custom = SiteSetting.load().robots_txt.strip()
    lines = custom or "\n".join([
        "User-agent: *",
        "Disallow: /account/",
        "Disallow: /dashboard/",
        "Disallow: /api/",
        f"Disallow: /{settings.ADMIN_URL}",
        "Disallow: /search/?*&*&*",
        "Disallow: /track/",
        "Disallow: /compare/",
    ])
    return HttpResponse(f"{lines}\n\nSitemap: {request.build_absolute_uri('/sitemap.xml')}\n",
                        content_type="text/plain")


@require_GET
def health(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return JsonResponse({"status": "ok"})


def error_404(request, exception=None):
    return render(request, "404.html", {"popular": Locality.objects.filter(is_featured=True)
                                        .select_related("city")[:8]}, status=404)


def error_500(request):
    return render(request, "500.html", status=500)


def error_403(request, exception=None):
    return render(request, "403.html", status=403)
