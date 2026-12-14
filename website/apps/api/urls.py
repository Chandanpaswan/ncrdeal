from django.urls import path

from . import views

app_name = "api"

urlpatterns = [
    path("properties/", views.PropertyListCreate.as_view(), name="properties"),
    path("properties/<int:pk>/", views.PropertyDetail.as_view(), name="property"),
    path("properties/<int:pk>/images/", views.PropertyImages.as_view(), name="property_images"),
    path("locations/autocomplete/", views.autocomplete, name="autocomplete"),
    path("localities/", views.localities, name="localities"),
    path("projects/", views.projects, name="projects"),
    path("projects/<slug:slug>/", views.project_detail, name="project"),
    path("enquiries/", views.enquiries, name="enquiries"),
    path("favorites/<int:property_id>/", views.favorite, name="favorite"),
    path("saved-searches/", views.saved_searches, name="saved_searches"),
    path("auth/otp/send/", views.otp_send, name="otp_send"),
    path("auth/otp/verify/", views.otp_verify, name="otp_verify"),
    path("dashboard/stats/", views.dashboard_stats, name="dashboard_stats"),
    path("leads/", views.LeadList.as_view(), name="leads"),
    path("leads/<int:pk>/", views.LeadDetail.as_view(), name="lead"),
    path("tools/emi/", views.tools_emi, name="tools_emi"),
]
