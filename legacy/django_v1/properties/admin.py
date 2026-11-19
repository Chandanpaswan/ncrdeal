"""Django admin configuration and bulk approval actions."""

from django.contrib import admin, messages

from .models import (
    AgentProfile,
    Amenity,
    ClickEvent,
    Enquiry,
    FAQ,
    Guide,
    Location,
    Property,
    PropertyCategory,
    PropertyImage,
    PropertyVisit,
    SiteConfig,
)

admin.site.site_header = "NCRDeal.in administration"
admin.site.site_title = "NCRDeal.in"
admin.site.index_title = "Property, lead and content management"


class PropertyImageInline(admin.TabularInline):
    model = PropertyImage
    extra = 1
    fields = ("image", "caption", "alt_text", "order")


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "listing_type",
        "category",
        "location",
        "price_display_admin",
        "approval_status",
        "listing_status",
        "is_featured",
        "is_sample",
        "updated_at",
    )
    list_filter = (
        "listing_type",
        "approval_status",
        "listing_status",
        "category",
        "possession_status",
        "is_featured",
        "is_verified",
        "is_sample",
    )
    search_fields = (
        "title",
        "description",
        "address",
        "location__city",
        "location__locality",
        "contact_name",
        "contact_phone",
    )
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("amenities",)
    inlines = [PropertyImageInline]
    readonly_fields = ("published_at", "created_at", "updated_at")
    date_hierarchy = "created_at"
    actions = ("approve_listings", "reject_listings", "feature_listings", "unfeature_listings")

    @admin.display(description="Price", ordering="price")
    def price_display_admin(self, obj):
        return obj.price_display

    @admin.action(description="Approve selected listings")
    def approve_listings(self, request, queryset):
        updated = 0
        for prop in queryset:
            prop.approval_status = Property.ApprovalStatus.APPROVED
            prop.listing_status = Property.ListingStatus.ACTIVE
            prop.save()
            updated += 1
        self.message_user(request, f"{updated} listing(s) approved.", messages.SUCCESS)

    @admin.action(description="Reject selected listings")
    def reject_listings(self, request, queryset):
        updated = queryset.update(approval_status=Property.ApprovalStatus.REJECTED)
        self.message_user(request, f"{updated} listing(s) rejected.", messages.WARNING)

    @admin.action(description="Feature selected listings")
    def feature_listings(self, request, queryset):
        updated = 0
        for prop in queryset:
            prop.is_featured = True
            prop.save(update_fields=["is_featured", "updated_at"])
            updated += 1
        self.message_user(request, f"{updated} listing(s) featured.", messages.SUCCESS)

    @admin.action(description="Remove feature flag")
    def unfeature_listings(self, request, queryset):
        updated = queryset.update(is_featured=False)
        self.message_user(request, f"{updated} listing(s) unfeatured.", messages.SUCCESS)


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "phone",
        "enquiry_type",
        "property",
        "status",
        "assigned_to",
        "created_at",
    )
    list_filter = ("status", "enquiry_type", "assigned_to", "created_at")
    search_fields = ("name", "phone", "email", "message", "property__title")
    readonly_fields = ("created_at", "updated_at", "source_url")
    list_editable = ("status", "assigned_to")
    actions = ("mark_contacted", "assign_to_me")

    @admin.action(description="Mark selected enquiries as contacted")
    def mark_contacted(self, request, queryset):
        updated = queryset.update(status=Enquiry.Status.CONTACTED)
        self.message_user(request, f"{updated} enquiry(ies) marked contacted.", messages.SUCCESS)

    @admin.action(description="Assign selected enquiries to me")
    def assign_to_me(self, request, queryset):
        updated = queryset.update(assigned_to=request.user)
        self.message_user(request, f"{updated} enquiry(ies) assigned to you.", messages.SUCCESS)


@admin.register(PropertyVisit)
class PropertyVisitAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "property",
        "preferred_date",
        "time_window",
        "status",
        "assigned_agent",
        "created_at",
    )
    list_filter = ("status", "time_window", "assigned_agent", "preferred_date")
    search_fields = ("name", "phone", "email", "property__title")
    readonly_fields = ("created_at", "updated_at")
    actions = ("confirm_visits", "cancel_visits")

    @admin.action(description="Confirm selected visit requests")
    def confirm_visits(self, request, queryset):
        confirmed = 0
        for visit in queryset:
            visit.status = PropertyVisit.Status.CONFIRMED
            try:
                visit.full_clean()
                visit.save()
                confirmed += 1
            except Exception as exc:  # show a useful message instead of a 500
                self.message_user(
                    request,
                    f"{visit}: {exc}",
                    messages.ERROR,
                )
        self.message_user(request, f"{confirmed} visit(s) confirmed.", messages.SUCCESS)

    @admin.action(description="Cancel selected visit requests")
    def cancel_visits(self, request, queryset):
        updated = queryset.update(status=PropertyVisit.Status.CANCELLED)
        self.message_user(request, f"{updated} visit(s) cancelled.", messages.WARNING)


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ("full_name", "city", "locality", "is_active", "property_count")
    list_filter = ("city", "is_active")
    search_fields = ("city", "locality", "intro")
    prepopulated_fields = {"slug": ("city", "locality")}

    @admin.display(description="Listings")
    def property_count(self, obj):
        return obj.properties.count()


@admin.register(PropertyCategory)
class PropertyCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_commercial", "order", "is_active", "property_count")
    list_filter = ("is_commercial", "is_active")
    search_fields = ("name", "intro")
    prepopulated_fields = {"slug": ("name",)}

    @admin.display(description="Listings")
    def property_count(self, obj):
        return obj.properties.count()


@admin.register(Amenity)
class AmenityAdmin(admin.ModelAdmin):
    list_display = ("name", "icon", "order")
    search_fields = ("name",)


@admin.register(Guide)
class GuideAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "is_published", "published_at", "updated_at")
    list_filter = ("is_published", "category")
    search_fields = ("title", "excerpt", "body")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("published_at", "created_at", "updated_at")


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ("question", "order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("question", "answer")


@admin.register(SiteConfig)
class SiteConfigAdmin(admin.ModelAdmin):
    list_display = ("brand_name", "phone", "email", "updated_at")
    fieldsets = (
        ("Brand", {"fields": ("brand_name", "tagline", "address", "office_hours")}),
        ("Contact", {"fields": ("phone", "phone_link", "whatsapp", "email")}),
        ("Legal", {"fields": ("disclaimer",)}),
    )

    def has_add_permission(self, request):
        return not SiteConfig.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AgentProfile)
class AgentProfileAdmin(admin.ModelAdmin):
    list_display = ("display_name", "user", "role", "phone", "is_active")
    list_filter = ("role", "is_active")
    search_fields = ("display_name", "user__username", "user__email", "phone")


@admin.register(ClickEvent)
class ClickEventAdmin(admin.ModelAdmin):
    list_display = ("channel", "property", "page_url", "created_at")
    list_filter = ("channel", "created_at")
    search_fields = ("page_url", "property__title")
    date_hierarchy = "created_at"
    readonly_fields = ("channel", "property", "page_url", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
