"""Template context shared by every public page."""

from django.db import DatabaseError
from django.templatetags.static import static

from .models import Location, PropertyCategory, SiteConfig


def site_context(request):
    try:
        config = SiteConfig.load()
        categories = list(
            PropertyCategory.objects.filter(is_active=True).order_by("order", "name")
        )
        popular_locations = list(
            Location.objects.filter(is_active=True).order_by("city", "locality")[:12]
        )
    except DatabaseError:
        config = None
        categories = []
        popular_locations = []

    return {
        "site_config": config,
        "nav_categories": categories,
        "popular_locations": popular_locations,
        "canonical_url": request.build_absolute_uri(request.path)
        if request
        else "",
        "default_meta_image": request.build_absolute_uri(static("img/hero.jpg"))
        if request
        else "",
    }
