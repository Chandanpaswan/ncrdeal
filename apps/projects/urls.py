from django.urls import path

from . import views

app_name = "projects"

urlpatterns = [
    path("projects/", views.project_list, name="list"),
    path("new-projects-in-<slug:city_slug>/", views.project_list, name="city_list"),
    path("projects/enquire/<int:pk>/", views.project_enquiry, name="enquire"),
    path("projects/<slug:city_slug>/<slug:slug>/", views.project_detail, name="detail"),
    path("builders/", views.builder_list, name="builder_list"),
    path("builders/<slug:slug>/", views.builder_detail, name="builder_detail"),
]
