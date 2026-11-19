from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.home, name="home"),
    path("favourites/", views.favorites, name="favorites"),
    path("saved-searches/", views.saved_searches, name="saved_searches"),
    path("enquiries/", views.my_enquiries, name="enquiries"),
    path("recently-viewed/", views.recently_viewed, name="recent"),
    path("notifications/", views.notifications, name="notifications"),
    path("settings/", views.account_settings, name="settings"),
    path("listings/", views.listings, name="listings"),
    path("listings/<int:pk>/<str:action>/", views.listing_action, name="listing_action"),
    path("leads/", views.leads, name="leads"),
    path("leads/<int:pk>/", views.lead_detail, name="lead_detail"),
    path("approvals/", views.approvals, name="approvals"),
    path("properties/", views.all_properties, name="properties"),
    path("users/", views.users, name="users"),
    path("reported/", views.reported, name="reported"),
    path("reports/", views.reports, name="reports"),
]
