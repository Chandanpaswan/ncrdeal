from django.contrib import admin

from .models import ContactClick, Enquiry, Lead, LeadActivity


class LeadActivityInline(admin.TabularInline):
    model = LeadActivity
    extra = 1
    readonly_fields = ["created_at"]


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = ["name", "phone", "enquiry_type", "source", "property", "project", "is_duplicate", "created_at"]
    list_filter = ["enquiry_type", "source", "is_duplicate", "consent"]
    search_fields = ["name", "phone", "email"]
    readonly_fields = ["ip_address", "user_agent", "source_url", "created_at"]
    raw_id_fields = ["property", "project", "user"]


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ["id", "enquiry", "status", "priority", "assigned_to", "next_follow_up", "created_at"]
    list_filter = ["status", "priority", "assigned_to"]
    search_fields = ["enquiry__name", "enquiry__phone"]
    raw_id_fields = ["enquiry"]
    inlines = [LeadActivityInline]


@admin.register(ContactClick)
class ContactClickAdmin(admin.ModelAdmin):
    list_display = ["channel", "property", "project", "created_at"]
    list_filter = ["channel"]
