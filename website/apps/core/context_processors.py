from django.conf import settings
from django.core.cache import cache


def _nav_data():
    data = cache.get("nav_data")
    if data is None:
        from apps.locations.models import City
        from apps.properties.models import PropertyType
        cities = list(City.objects.filter(is_active=True).select_related("state"))
        types = list(PropertyType.objects.filter(is_active=True))
        data = {"cities": cities, "types": types}
        cache.set("nav_data", data, 600)
    return data


def site(request):
    from apps.cms.models import SEOMeta, SiteSetting

    nav = _nav_data()
    ctx = {
        "site": SiteSetting.load(),
        "nav_cities": nav["cities"],
        "nav_types": nav["types"],
        "residential_types": [t for t in nav["types"] if t.category == "residential"],
        "commercial_types": [t for t in nav["types"] if t.category == "commercial"],
        "selected_city": next((c for c in nav["cities"] if c.slug == getattr(request, "selected_city", "")), None),
        "SITE_URL": settings.SITE_URL.rstrip("/"),
        "GA4_ID": settings.GA4_ID,
        "ADMIN_URL": settings.ADMIN_URL,
        "DEBUG": settings.DEBUG,
        # defaults so templates can use them as filter arguments; views override these
        "meta_title": "", "meta_description": "", "canonical": "", "og_image": "",
    }
    seo = SEOMeta.objects.filter(path=request.path).first()
    if seo:
        ctx["seo_override"] = seo

    compare_ids = request.session.get("compare", []) if hasattr(request, "session") else []
    ctx["compare_ids"] = compare_ids
    if request.user.is_authenticated:
        ctx["favorite_ids"] = set(request.user.favorites.values_list("property_id", flat=True))
        ctx["unread_count"] = request.user.notifications.filter(is_read=False).count()
    else:
        ctx["favorite_ids"] = set()
    return ctx
