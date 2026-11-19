from django.urls import path

from . import views

app_name = "favorites"

urlpatterns = [
    path("favorite/<int:pk>/", views.toggle_favorite, name="toggle"),
    path("compare/", views.compare, name="compare"),
    path("compare/<int:pk>/", views.toggle_compare, name="toggle_compare"),
    path("saved-searches/new/", views.save_search, name="save_search"),
]
