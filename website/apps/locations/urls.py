from django.urls import path

from . import views

app_name = "locations"

urlpatterns = [
    path("localities/", views.localities_index, name="index"),
    path("<slug:city_slug>/", views.city_page, name="city"),
    path("<slug:city_slug>/<slug:locality_slug>/", views.locality_page, name="locality"),
]
