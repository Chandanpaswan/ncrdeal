from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import OTPCode, Profile, User


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    filter_horizontal = ["localities_served"]
    autocomplete_fields = ["city"]


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ["-date_joined"]
    list_display = ["email", "first_name", "last_name", "phone", "role", "is_phone_verified", "is_active", "date_joined"]
    list_filter = ["role", "is_active", "is_staff", "is_phone_verified", "is_email_verified"]
    search_fields = ["email", "phone", "first_name", "last_name"]
    inlines = [ProfileInline]
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal", {"fields": ("first_name", "last_name", "phone", "avatar", "role", "email_alerts")}),
        ("Verification", {"fields": ("is_phone_verified", "is_email_verified", "last_login_ip")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "phone", "role", "password1", "password2")}),)
    readonly_fields = ["last_login_ip", "last_login", "date_joined"]


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ["public_name", "user", "rera_number", "city", "is_verified"]
    list_filter = ["is_verified", "user__role", "city"]
    search_fields = ["company_name", "user__email", "rera_number"]
    actions = ["mark_verified"]

    @admin.action(description="Mark selected profiles as verified")
    def mark_verified(self, request, queryset):
        queryset.update(is_verified=True)


@admin.register(OTPCode)
class OTPCodeAdmin(admin.ModelAdmin):
    list_display = ["phone", "purpose", "created_at", "expires_at", "attempts", "is_used"]
    readonly_fields = ["phone", "code_hash", "purpose", "expires_at", "attempts", "is_used"]
    search_fields = ["phone"]
