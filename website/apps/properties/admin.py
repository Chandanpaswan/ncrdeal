from django.contrib import admin

from .models import Amenity, Property, PropertyImage, PropertyReport, PropertyType


@admin.register(PropertyType)
class PropertyTypeAdmin(admin.ModelAdmin):
    list_display = ["name", "plural_slug", "category", "has_bedrooms", "order", "is_active"]
    list_editable = ["order", "is_active"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(Amenity)
class AmenityAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "icon", "is_filter"]
    list_editable = ["is_filter"]
    list_filter = ["category"]
    prepopulated_fields = {"slug": ["name"]}


class ImageInline(admin.TabularInline):
    model = PropertyImage
    extra = 0


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = ["id", "title", "listing_type", "city", "price", "status", "is_featured", "is_verified", "created_at"]
    list_filter = ["status", "listing_type", "city", "property_type", "is_featured", "is_verified", "posted_by_type"]
    search_fields = ["title", "lister__email", "locality__name"]
    list_editable = ["status", "is_featured", "is_verified"]
    raw_id_fields = ["lister", "locality", "project", "approved_by"]
    filter_horizontal = ["amenities"]
    inlines = [ImageInline]
    readonly_fields = ["price_per_sqft", "area_sqft", "views_count", "enquiries_count"]


@admin.register(PropertyReport)
class ReportAdmin(admin.ModelAdmin):
    list_display = ["property", "reason", "status", "created_at"]
    list_filter = ["status", "reason"]
