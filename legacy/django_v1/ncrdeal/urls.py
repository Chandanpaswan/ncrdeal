from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path
from django.views.generic import RedirectView

from properties import views
from properties.sitemaps import (
    CategorySitemap,
    GuideSitemap,
    LocationSitemap,
    PropertySitemap,
    StaticViewSitemap,
)

sitemaps = {
    "static": StaticViewSitemap,
    "properties": PropertySitemap,
    "locations": LocationSitemap,
    "categories": CategorySitemap,
    "guides": GuideSitemap,
}

# Legacy static-site URLs are permanently redirected so old links and search
# results keep working after the migration to Django.
legacy_redirects = [
    path(
        "index.html",
        RedirectView.as_view(pattern_name="properties:home", permanent=True),
    ),
    path(
        "properties.html",
        RedirectView.as_view(pattern_name="properties:list", permanent=True),
    ),
    path(
        "property-detail.html",
        views.legacy_property_redirect,
        name="legacy_property_detail",
    ),
    path(
        "about.html",
        RedirectView.as_view(pattern_name="properties:about", permanent=True),
    ),
    path(
        "blog.html",
        RedirectView.as_view(pattern_name="properties:guide_list", permanent=True),
    ),
    path(
        "contact.html",
        RedirectView.as_view(pattern_name="properties:contact", permanent=True),
    ),
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("properties.urls")),
    path(
        "sitemap.xml",
        sitemap,
        {"sitemaps": sitemaps},
        name="django.contrib.sitemaps.views.sitemap",
    ),
    *legacy_redirects,
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler403 = "properties.views.handler403"
handler404 = "properties.views.handler404"
