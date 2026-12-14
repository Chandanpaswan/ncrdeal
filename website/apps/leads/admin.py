from django.contrib import admin

from .models import Enquiry, Lead, LeadActivity


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = ["name", "phone", "enquiry_type", "source", "property", "project", "created_at"]
    list_filter = ["enquiry_type", "source", "is_spam"]
    search_fields = ["name", "phone", "email"]
    raw_id_fields = ["property", "project", "user"]


class ActivityInline(admin.TabularInline):
    model = LeadActivity
    extra = 0


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ["id", "enquiry", "status", "priority", "assigned_to", "next_follow_up", "created_at"]
    list_filter = ["status", "priority", "assigned_to"]
    raw_id_fields = ["enquiry"]
    inlines = [ActivityInline]
