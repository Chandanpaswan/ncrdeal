from django.conf import settings
from django.db import connection
from django.db.models import Count, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import cache_page

from apps.blog.models import BlogPost
from apps.cms.models import Banner, SiteSetting, Testimonial
from apps.locations.models import City, Locality
from apps.projects.models import Project
from apps.properties.models import Property, PropertyType
from apps.properties.search import SALE_BUDGETS, seo_url


def home(request):
    live = Property.objects.available()
    city = next((c for c in City.objects.filter(is_active=True) if c.slug == request.selected_city), None)
    featured = live.with_related().filter(is_featured=True)
    if city:
        featured = featured.filter(city=city)
    featured = list(featured[:12])
    if len(featured) < 4:
        featured = list(live.with_related()[:12])
    flats = PropertyType.objects.filter(plural_slug="flats").first()
    pop_city = city or City.objects.filter(is_active=True).first()
    localities = (Locality.objects.filter(is_featured=True, is_active=True).select_related("city")
                  .annotate(n=Count("properties", filter=Q(properties__status="approved"))))
    if city:
        localities = localities.filter(city=city)
    stats = {
        "listings": live.count(),
        "projects": Project.objects.public().count(),
        "localities": Locality.objects.filter(is_active=True).count(),
        "cities": City.objects.filter(is_active=True).count(),
    }
    ctx = {
        "featured": featured,
        "projects": Project.objects.public().filter(is_featured=True).select_related("builder", "city", "locality").prefetch_related("configurations", "images")[:6],
        "localities": localities.order_by("-n")[:8],
        "testimonials": Testimonial.objects.filter(is_active=True)[:6],
        "posts": BlogPost.objects.published().select_related("category")[:3],
        "banners": Banner.current("home_strip")[:1],
        "stats": stats,
        "pop_city": pop_city,
        "bhk_links": [(f"{b} BHK", seo_url("sale", flats, pop_city, bhk=b)) for b in (1, 2, 3, 4)] if pop_city and flats else [],
        "budget_links": [(lbl, seo_url("sale", flats, pop_city, budget=v)) for lbl, v in
                         (("Under ₹50 L", 5000000), ("Under ₹1 Cr", 10000000), ("Under ₹2 Cr", 20000000))] if pop_city and flats else [],
        "sale_budgets": SALE_BUDGETS,
        "is_home": True,
    }
    return render(request, "core/home.html", ctx)


def robots_txt(request):
    s = SiteSetting.load()
    if s.robots_txt.strip():
        body = s.robots_txt.strip()
    else:
        body = "\n".join([
            "User-agent: *",
            "Disallow: /account/", "Disallow: /accounts/", "Disallow: /dashboard/", "Disallow: /api/",
            "Disallow: /compare/", "Disallow: /search/?*&*&*&",
            f"Disallow: /{settings.ADMIN_URL}",
            "",
            f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}",
        ])
    return HttpResponse(body + "\n", content_type="text/plain")


def health(request):
    try:
        with connection.cursor() as c:
            c.execute("SELECT 1")
        return JsonResponse({"status": "ok"})
    except Exception:
        return JsonResponse({"status": "error"}, status=503)


def error_404(request, exception=None):
    return render(request, "404.html", {"meta_title": "Page not found | NCR Deal", "noindex": True}, status=404)


def error_500(request):
    return render(request, "500.html", status=500)


def set_city(request, slug):
    from django.shortcuts import redirect
    from django.utils.http import url_has_allowed_host_and_scheme
    nxt = request.GET.get("next", "/")
    if not url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        nxt = "/"
    resp = redirect(nxt)
    if slug == "all":
        resp.delete_cookie("ncr_city")
    elif City.objects.filter(slug=slug).exists():
        resp.set_cookie("ncr_city", slug, max_age=60 * 60 * 24 * 180, samesite="Lax")
    return resp


def csrf_failure(request, reason=""):
    """Friendly page for an expired/missing CSRF token (e.g. a login form left open for hours)."""
    back = request.path if request.path.startswith("/") else "/"
    return render(request, "csrf_failure.html", {"back": back, "reason": reason if settings.DEBUG else ""}, status=403)
