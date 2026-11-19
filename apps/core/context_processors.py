from django.conf import settings
from django.core.cache import cache


def site(request):
    """Site settings, header cities, compare list, SEO overrides and Organization schema for every page."""
    from apps.cms.models import SEOMeta, SiteSetting
    from apps.locations.models import City

    nav_cities = cache.get("nav_cities")
    if nav_cities is None:
        nav_cities = list(City.objects.filter(is_active=True).order_by("-is_featured", "name")[:8])
        cache.set("nav_cities", nav_cities, 600)

    seo_override = None
    if request.method == "GET" and not request.path.startswith(("/dashboard", "/api", "/account")):
        seo_override = SEOMeta.objects.filter(path=request.path).first()

    site_settings = SiteSetting.load()
    base = f"{request.scheme}://{request.get_host()}"
    org_schema = [
        {
            "@context": "https://schema.org", "@type": "RealEstateAgent", "name": site_settings.site_name,
            "url": base + "/", "telephone": site_settings.phone_link, "email": site_settings.email,
            "address": {"@type": "PostalAddress", "streetAddress": site_settings.address, "addressCountry": "IN"},
            "areaServed": ["Delhi", "Noida", "Greater Noida", "Gurugram", "Ghaziabad", "Faridabad"],
            "sameAs": [u for u in (site_settings.facebook, site_settings.instagram, site_settings.youtube,
                                   site_settings.linkedin, site_settings.x_twitter) if u],
        },
        {
            "@context": "https://schema.org", "@type": "WebSite", "name": site_settings.site_name, "url": base + "/",
            "potentialAction": {"@type": "SearchAction", "target": base + "/search/?q={search_term_string}",
                                "query-input": "required name=search_term_string"},
        },
    ]
    compare_ids = request.session.get("compare", []) if hasattr(request, "session") else []
    unread_count = 0
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated and request.path.startswith("/dashboard"):
        unread_count = user.notifications.filter(is_read=False).count()
    return {
        "unread_count": unread_count,
        "site": site_settings,
        "nav_cities": nav_cities,
        "seo_override": seo_override,
        "org_schema": org_schema,
        "compare_ids": compare_ids,
        "compare_count": len(compare_ids),
        "admin_url": settings.ADMIN_URL,
        "GA4_ID": settings.GA4_ID,
    }
