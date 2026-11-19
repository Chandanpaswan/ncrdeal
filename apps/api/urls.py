from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

app_name = "api"

router = DefaultRouter()
router.register("properties", views.PropertyViewSet, basename="property")
router.register("projects", views.ProjectViewSet, basename="project")
router.register("saved-searches", views.SavedSearchViewSet, basename="saved-search")
router.register("leads", views.LeadViewSet, basename="lead")

urlpatterns = [
    path("locations/autocomplete/", views.autocomplete, name="autocomplete"),
    path("localities/", views.LocalityList.as_view(), name="localities"),
    path("enquiries/", views.enquiries, name="enquiries"),
    path("favorites/<int:property_id>/", views.favorite, name="favorite"),
    path("auth/otp/send/", views.otp_send, name="otp_send"),
    path("auth/otp/verify/", views.otp_verify, name="otp_verify"),
    path("dashboard/stats/", views.dashboard_stats, name="dashboard_stats"),
    path("tools/emi/", views.tools_emi, name="tools_emi"),
    path("", include(router.urls)),
]
