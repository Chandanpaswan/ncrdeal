"""Root URLs. Order matters: catch-all city/locality guides come last (tab 07)."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps import views as sitemap_views
from django.urls import include, path

from apps.accounts import views as account_views
from apps.core.sitemaps import SITEMAPS

admin.site.site_header = "NCR Deal back office"
admin.site.site_title = "NCR Deal admin"
admin.site.index_title = "Administration"

handler404 = "apps.core.views.error_404"
handler500 = "apps.core.views.error_500"
handler403 = "apps.core.views.error_403"

urlpatterns = [
    path(settings.ADMIN_URL, admin.site.urls),
    path("sitemap.xml", sitemap_views.index, {"sitemaps": SITEMAPS, "sitemap_url_name": "sitemap-section"}),
    path("sitemap-<section>.xml", sitemap_views.sitemap, {"sitemaps": SITEMAPS}, name="sitemap-section"),
    path("api/v1/", include("apps.api.urls")),
    path("account/", include("apps.accounts.urls")),
    path("dashboard/", include("apps.dashboard.urls")),
    path("blog/", include("apps.blog.urls")),
    path("tools/", include("apps.tools.urls")),
    path("agents/", account_views.agent_list, name="agent_list"),
    path("agents/<slug:slug>/", account_views.agent_detail, name="agent_detail"),
    path("", include("apps.core.urls")),
    path("", include("apps.favorites.urls")),
    path("", include("apps.properties.urls")),
    path("", include("apps.projects.urls")),
    path("", include("apps.locations.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
