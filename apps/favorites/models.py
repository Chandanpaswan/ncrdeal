"""Wishlist, saved searches and compare (tab 04 · favorites app)."""
from django.conf import settings
from django.db import models
from django.http import QueryDict

from apps.core.models import TimeStampedModel


class Favorite(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorites")
    property = models.ForeignKey("properties.Property", on_delete=models.CASCADE, related_name="favorited_by")

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["user", "property"], name="unique_favorite")]


class SavedSearch(TimeStampedModel):
    class Frequency(models.TextChoices):
        INSTANT = "instant", "Instant"
        DAILY = "daily", "Daily"
        WEEKLY = "weekly", "Weekly"
        OFF = "off", "Off"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_searches")
    name = models.CharField(max_length=120)
    query_params = models.JSONField(default=dict)
    alert_frequency = models.CharField(max_length=8, choices=Frequency.choices, default=Frequency.DAILY)
    last_sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "saved searches"

    def __str__(self):
        return self.name

    @property
    def querystring(self):
        q = QueryDict(mutable=True)
        for key, value in self.query_params.items():
            if isinstance(value, list):
                q.setlist(key, value)
            else:
                q[key] = value
        return q.urlencode()


class CompareList(TimeStampedModel):
    """Persisted comparison for logged-in users; visitors use the session (max 4)."""

    session_key = models.CharField(max_length=40, blank=True, db_index=True)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE,
                                related_name="compare_list")
    properties = models.ManyToManyField("properties.Property", blank=True)
