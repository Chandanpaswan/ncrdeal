from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "properties"

urlpatterns = [
    path("", views.home, name="home"),
    path("properties/", views.property_list, name="list"),
    path("properties/<slug:slug>/", views.property_detail, name="detail"),
    path(
        "properties/<slug:slug>/enquire/",
        views.property_enquire,
        name="property_enquire",
    ),
    path(
        "properties/<slug:slug>/visit/",
        views.property_visit,
        name="property_visit",
    ),
    path("locations/<slug:slug>/", views.location_detail, name="location"),
    path("categories/<slug:slug>/", views.category_detail, name="category"),
    path("contact/", views.contact, name="contact"),
    path("contact/submit/", views.contact_submit, name="contact_submit"),
    path("submit-property/", views.submit_property, name="submit_property"),
    path(
        "submit-property/submit/",
        views.submit_property_submit,
        name="submit_property_submit",
    ),
    path("about/", views.about, name="about"),
    path("privacy/", views.privacy, name="privacy"),
    path("guides/", views.guide_list, name="guide_list"),
    path("guides/<slug:slug>/", views.guide_detail, name="guide_detail"),
    path("track/click/", views.track_click, name="track_click"),
    path("robots.txt", views.robots_txt, name="robots_txt"),
    # Dashboard
    path("dashboard/", views.dashboard_home, name="dashboard"),
    path(
        "dashboard/login/",
        views.DashboardLoginView.as_view(),
        name="dashboard_login",
    ),
    path(
        "dashboard/logout/",
        LogoutView.as_view(next_page="properties:dashboard_login"),
        name="dashboard_logout",
    ),
    path("dashboard/leads/", views.dashboard_leads, name="dashboard_leads"),
    path(
        "dashboard/leads/export/",
        views.export_leads,
        name="export_leads",
    ),
    path(
        "dashboard/leads/<int:pk>/update/",
        views.dashboard_lead_update,
        name="dashboard_lead_update",
    ),
    path("dashboard/visits/", views.dashboard_visits, name="dashboard_visits"),
    path(
        "dashboard/visits/<int:pk>/update/",
        views.dashboard_visit_update,
        name="dashboard_visit_update",
    ),
    path(
        "dashboard/properties/",
        views.dashboard_properties,
        name="dashboard_properties",
    ),
    path(
        "dashboard/properties/<int:pk>/update/",
        views.dashboard_property_update,
        name="dashboard_property_update",
    ),
]
