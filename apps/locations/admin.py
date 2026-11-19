from django.contrib import admin
from django.contrib.contenttypes.admin import GenericStackedInline

from apps.cms.models import FAQ

from .models import City, Landmark, Locality, State


class FAQInline(GenericStackedInline):
    model = FAQ
    extra = 0
    fields = ["question", "answer", "order", "is_active"]


class LandmarkInline(admin.TabularInline):
    model = Landmark
    extra = 1


@admin.register(State)
class StateAdmin(admin.ModelAdmin):
    list_display = ["name", "code"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ["name", "state", "slug", "is_featured", "is_active"]
    list_filter = ["state", "is_featured", "is_active"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ["name"]}
    inlines = [FAQInline]


@admin.register(Locality)
class LocalityAdmin(admin.ModelAdmin):
    list_display = ["name", "city", "locality_type", "avg_price_sqft", "pincode", "is_featured", "is_active"]
    list_filter = ["city", "locality_type", "is_featured", "is_active"]
    search_fields = ["name", "pincode"]
    prepopulated_fields = {"slug": ["name"]}
    autocomplete_fields = ["city"]
    inlines = [LandmarkInline, FAQInline]
    fieldsets = (
        (None, {"fields": ("city", "name", "slug", "locality_type", "pincode", "is_featured", "is_active")}),
        ("Guide content", {"fields": ("description", "connectivity", "pros", "cons", "avg_price_sqft")}),
        ("Map", {"fields": ("latitude", "longitude")}),
        ("SEO", {"fields": ("meta_title", "meta_description")}),
    )
