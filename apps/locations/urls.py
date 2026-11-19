from django.urls import path

from . import views

app_name = "locations"

urlpatterns = [
    path("localities/", views.city_index, name="index"),
    # Catch-all city and locality guides — included last in config/urls.py.
    path("<slug:city_slug>/", views.city_detail, name="city"),
    path("<slug:city_slug>/<slug:locality_slug>/", views.locality_detail, name="locality"),
]
