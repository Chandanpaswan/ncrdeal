from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps import views as sitemap_views
from django.urls import include, path

from apps.core.sitemaps import sitemaps

admin.site.site_header = "NCR Deal back office"
admin.site.site_title = "NCR Deal"
admin.site.index_title = "Masters, content and settings"

handler404 = "apps.core.views.error_404"
handler500 = "apps.core.views.error_500"

urlpatterns = [
    path(settings.ADMIN_URL, admin.site.urls),
    path("sitemap.xml", sitemap_views.index, {"sitemaps": sitemaps, "sitemap_url_name": "sitemaps"}),
    path("sitemap-<section>.xml", sitemap_views.sitemap, {"sitemaps": sitemaps}, name="sitemaps"),
    path("api/v1/", include("apps.api.urls")),
    path("accounts/", include("apps.accounts.urls")),
    path("dashboard/", include("apps.dashboard.urls")),
    path("blog/", include("apps.blog.urls")),
    path("tools/", include("apps.tools.urls")),
    path("", include("apps.core.urls")),
    path("", include("apps.cms.urls")),
    path("", include("apps.properties.urls")),
    path("", include("apps.projects.urls")),
    # Must stay last: /{city}/ and /{city}/{locality}/
    path("", include("apps.locations.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
