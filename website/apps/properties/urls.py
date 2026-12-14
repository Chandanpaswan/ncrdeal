from django.urls import path, re_path

from . import views

app_name = "properties"

urlpatterns = [
    path("search/", views.search, name="search"),
    path("property/<slug:slug>-<int:pk>/", views.detail, name="detail"),
    path("property/<int:pk>/report/", views.report, name="report"),
    path("post-property/", views.post_property, name="post"),
    path("compare/", views.compare, name="compare"),
    path("compare/toggle/<int:pk>/", views.compare_toggle, name="compare_toggle"),
    path("agents/", views.agents, name="agents"),
    path("agents/<slug:slug>/", views.agent_profile, name="agent_profile"),
    re_path(r"^(?P<slug>[a-z0-9-]+-(?:for-sale|for-rent|under-\d+(?:\.\d+)?-(?:lakh|crore|cr))-in-[a-z0-9-]+)/$",
            views.seo_listing, name="seo_listing"),
]
