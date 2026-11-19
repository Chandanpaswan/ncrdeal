from django.urls import path, re_path

from . import views

app_name = "properties"

urlpatterns = [
    path("search/", views.search_view, name="search"),
    re_path(r"^property/(?P<slug>[-a-z0-9]+)-(?P<pk>\d+)/$", views.detail_view, name="detail"),
    path("property/<int:pk>/enquire/", views.enquiry_view, name="enquire"),
    path("property/<int:pk>/reveal/", views.reveal_number, name="reveal"),
    path("property/<int:pk>/report/", views.report_view, name="report"),
    path("track/<str:channel>/<int:pk>/", views.track_click, name="track"),
    path("post-property/", views.post_property_landing, name="post_landing"),
    path("post-property/new/", views.post_property, name="post_form"),
    path("post-property/<int:pk>/edit/", views.edit_property, name="edit"),
    # SEO landing pages (tab 07): /flats-for-sale-in-noida/, /3-bhk-flats-for-sale-in-sector-150-noida/,
    # /flats-for-rent-in-dlf-phase-3-gurgaon/, /flats-under-50-lakh-in-greater-noida-west/
    re_path(r"^(?P<seo>[a-z0-9-]+-(?:for-sale|for-rent|under-[0-9.]+-(?:lakh|lac|crore|cr))-in-[a-z0-9-]+)/$",
            views.landing_view, name="landing"),
]
