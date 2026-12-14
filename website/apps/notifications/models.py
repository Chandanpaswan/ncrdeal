from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class Notification(TimeStampedModel):
    class Type(models.TextChoices):
        ENQUIRY = "enquiry", "New enquiry"
        APPROVAL = "approval", "Listing approved"
        REJECTION = "rejection", "Listing rejected"
        EXPIRY = "expiry", "Listing expiring"
        MATCH = "match", "Saved search match"
        PRICE_DROP = "price_drop", "Price drop"
        LEAD = "lead", "Lead assigned"
        SYSTEM = "system", "System"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=150)
    message = models.TextField(blank=True)
    link = models.CharField(max_length=255, blank=True)
    notif_type = models.CharField(max_length=12, choices=Type.choices, default=Type.SYSTEM)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]


class EmailLog(models.Model):
    to = models.CharField(max_length=255)
    subject = models.CharField(max_length=255)
    template = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=10, default="sent")
    error = models.TextField(blank=True)
    sent_at = models.DateTimeField(auto_now_add=True)


class NewsletterSubscriber(TimeStampedModel):
    email = models.EmailField(unique=True)
    city = models.ForeignKey("locations.City", null=True, blank=True, on_delete=models.SET_NULL)
    is_active = models.BooleanField(default=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
