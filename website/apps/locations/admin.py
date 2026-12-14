from django.contrib import admin

from .models import City, Landmark, Locality, State


@admin.register(State)
class StateAdmin(admin.ModelAdmin):
    list_display = ["name", "code"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ["name", "state", "is_featured", "is_active", "order"]
    list_editable = ["is_featured", "is_active", "order"]
    prepopulated_fields = {"slug": ["name"]}


class LandmarkInline(admin.TabularInline):
    model = Landmark
    extra = 1


@admin.register(Locality)
class LocalityAdmin(admin.ModelAdmin):
    list_display = ["name", "city", "locality_type", "avg_price_sqft", "is_featured", "is_active"]
    list_filter = ["city", "locality_type", "is_featured", "is_active"]
    list_editable = ["is_featured", "is_active"]
    search_fields = ["name", "pincode"]
    prepopulated_fields = {"slug": ["name"]}
    inlines = [LandmarkInline]
    fieldsets = (
        (None, {"fields": ("city", "name", "slug", "locality_type", "pincode", "latitude", "longitude", "is_featured", "is_active")}),
        ("Guide content", {"fields": ("description", "connectivity", "pros", "cons", "avg_price_sqft")}),
        ("SEO", {"fields": ("meta_title", "meta_description")}),
    )
