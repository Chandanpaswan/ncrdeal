from django.contrib import admin

from .models import EmailLog, NewsletterSubscriber, Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["user", "title", "notif_type", "is_read", "created_at"]


@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):
    list_display = ["to", "subject", "status", "sent_at"]


admin.site.register(NewsletterSubscriber)
