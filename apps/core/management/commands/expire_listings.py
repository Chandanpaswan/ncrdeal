"""Nightly job (cron / Celery Beat): expire listings after 90 days and send 7-day and 1-day reminders (tab 05)."""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.notifications.services import notify
from apps.properties.models import Property


class Command(BaseCommand):
    help = "Expire listings past expires_at and remind listers before expiry."

    def handle(self, *args, **opts):
        now = timezone.now()
        expired = list(Property.objects.filter(status=Property.Status.APPROVED, expires_at__lt=now))
        for prop in expired:
            prop.status = Property.Status.EXPIRED
            prop.save(update_fields=["status", "updated_at"])
            notify(prop.lister, "Your listing has expired", prop.title, "/dashboard/listings/",
                   notif_type="listing_expired")
        reminders = 0
        for days in (7, 1):
            day = (now + timedelta(days=days)).date()
            for prop in Property.objects.filter(status=Property.Status.APPROVED, expires_at__date=day,
                                                is_sample=False).select_related("lister"):
                notify(prop.lister, f"Your listing expires in {days} day{'s' if days > 1 else ''}", prop.title,
                       "/dashboard/listings/", notif_type="listing_expiring",
                       email_template="emails/expiry_reminder.txt", context={"property": prop})
                reminders += 1
        self.stdout.write(f"Expired {len(expired)} listing(s); sent {reminders} reminder(s).")
