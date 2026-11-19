from django.contrib import admin, messages

from .models import Amenity, Property, PropertyImage, PropertyReport, PropertyType


class PropertyImageInline(admin.TabularInline):
    model = PropertyImage
    extra = 1
    fields = ["image", "caption", "is_cover", "order"]


@admin.register(PropertyType)
class PropertyTypeAdmin(admin.ModelAdmin):
    list_display = ["name", "url_slug", "category", "has_bedrooms", "order", "is_active"]
    list_editable = ["order", "is_active"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(Amenity)
class AmenityAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "icon", "is_filterable"]
    list_filter = ["category", "is_filterable"]
    list_editable = ["is_filterable"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = ["id", "title", "listing_type", "city", "locality", "price", "status", "is_featured",
                    "is_verified", "is_sample", "lister", "updated_at"]
    list_filter = ["status", "listing_type", "category", "city", "property_type", "is_featured", "is_verified",
                   "is_sample", "posted_by_type"]
    search_fields = ["title", "id", "lister__email", "locality__name", "society_name"]
    autocomplete_fields = ["lister", "city", "locality", "project", "approved_by"]
    filter_horizontal = ["amenities"]
    readonly_fields = ["price_per_sqft", "area_sqft", "views_count", "enquiries_count", "published_at", "created_at"]
    inlines = [PropertyImageInline]
    actions = ["approve", "mark_featured", "mark_verified", "expire"]
    list_per_page = 50

    @admin.action(description="Approve and publish selected listings")
    def approve(self, request, queryset):
        for prop in queryset.exclude(status=Property.Status.APPROVED):
            prop.approve(request.user)
        self.message_user(request, "Selected listings approved.", messages.SUCCESS)

    @admin.action(description="Mark as featured")
    def mark_featured(self, request, queryset):
        queryset.update(is_featured=True)

    @admin.action(description="Mark as verified")
    def mark_verified(self, request, queryset):
        queryset.update(is_verified=True)

    @admin.action(description="Expire selected listings")
    def expire(self, request, queryset):
        queryset.update(status=Property.Status.EXPIRED)


@admin.register(PropertyReport)
class PropertyReportAdmin(admin.ModelAdmin):
    list_display = ["property", "reason", "status", "created_at"]
    list_filter = ["status", "reason"]
    autocomplete_fields = ["property", "reporter"]
