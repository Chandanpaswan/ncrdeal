from django.urls import path

from apps.properties.views import post_property

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.home, name="home"),
    path("favourites/", views.favorites, name="favorites"),
    path("saved-searches/", views.saved_searches, name="saved_searches"),
    path("enquiries/", views.my_enquiries, name="enquiries"),
    path("recently-viewed/", views.recently_viewed, name="recent"),
    path("notifications/", views.notifications, name="notifications"),
    path("settings/", views.settings_view, name="settings"),
    path("listings/", views.listings, name="listings"),
    path("listings/<int:pk>/edit/", post_property, name="listing_edit"),
    path("listings/<int:pk>/action/", views.listing_action, name="listing_action"),
    path("leads/", views.lister_leads, name="leads"),
    path("leads/<int:pk>/update/", views.lister_lead_update, name="lead_update"),
    path("profile/", views.public_profile, name="profile"),
    path("projects/", views.builder_projects, name="projects"),
    path("projects/new/", views.builder_project_form, name="project_new"),
    path("projects/<int:pk>/edit/", views.builder_project_form, name="project_edit"),
    path("admin/", views.admin_overview, name="admin"),
    path("admin/approvals/", views.approvals, name="approvals"),
    path("admin/properties/", views.all_properties, name="admin_properties"),
    path("admin/leads/", views.admin_leads, name="admin_leads"),
    path("admin/leads/<int:pk>/", views.admin_lead_detail, name="admin_lead"),
    path("admin/users/", views.admin_users, name="admin_users"),
    path("admin/reports/", views.admin_reports, name="admin_reports"),
    path("admin/analytics/", views.admin_analytics, name="admin_analytics"),
]
