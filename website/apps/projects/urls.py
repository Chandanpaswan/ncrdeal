from django.urls import path, re_path

from . import views

app_name = "projects"

urlpatterns = [
    path("projects/", views.project_list, name="list"),
    re_path(r"^new-projects-in-(?P<city_slug>[a-z0-9-]+)/$", views.project_list, name="city"),
    path("projects/<slug:city_slug>/<slug:slug>/", views.project_detail, name="detail"),
    path("builders/", views.builder_list, name="builders"),
    path("builders/<slug:slug>/", views.builder_detail, name="builder"),
]
