from django.contrib import admin

from .models import EmailLog, NewsletterSubscriber, Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["title", "user", "notif_type", "is_read", "created_at"]
    list_filter = ["notif_type", "is_read"]
    raw_id_fields = ["user"]


@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):
    list_display = ["subject", "to", "template", "status", "sent_at"]
    list_filter = ["status", "template"]
    readonly_fields = [f.name for f in EmailLog._meta.fields]


@admin.register(NewsletterSubscriber)
class NewsletterSubscriberAdmin(admin.ModelAdmin):
    list_display = ["email", "city", "is_active", "created_at"]
    list_filter = ["is_active", "city"]
