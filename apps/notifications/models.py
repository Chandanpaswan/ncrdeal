from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class Notification(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=150)
    message = models.TextField(blank=True)
    link = models.CharField(max_length=300, blank=True)
    notif_type = models.CharField(max_length=30, default="general")
    is_read = models.BooleanField(default=False, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class EmailLog(models.Model):
    to = models.CharField(max_length=500)
    subject = models.CharField(max_length=200)
    template = models.CharField(max_length=100)
    status = models.CharField(max_length=10, default="sent")
    error = models.TextField(blank=True)
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-sent_at"]


class NewsletterSubscriber(TimeStampedModel):
    email = models.EmailField(unique=True)
    city = models.ForeignKey("locations.City", null=True, blank=True, on_delete=models.SET_NULL)
    is_active = models.BooleanField(default=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.email
