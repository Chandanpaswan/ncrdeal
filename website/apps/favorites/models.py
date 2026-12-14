import builtins

from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class Favorite(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorites")
    property = models.ForeignKey("properties.Property", on_delete=models.CASCADE, related_name="favorited_by")
    price_at_save = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "property"], name="uniq_favorite")]
        ordering = ["-created_at"]

    @builtins.property
    def price_dropped(self):
        return bool(self.price_at_save and self.property.price < self.price_at_save)


class SavedSearch(TimeStampedModel):
    class Frequency(models.TextChoices):
        INSTANT = "instant", "Instant"
        DAILY = "daily", "Daily"
        WEEKLY = "weekly", "Weekly"
        OFF = "off", "Off"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_searches")
    name = models.CharField(max_length=150)
    query_params = models.JSONField(default=dict)
    alert_frequency = models.CharField(max_length=8, choices=Frequency.choices, default=Frequency.DAILY)
    last_sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    @property
    def querystring(self):
        from urllib.parse import urlencode
        return urlencode(self.query_params, doseq=True)


class CompareList(TimeStampedModel):
    MAX_ITEMS = 4
    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE, related_name="compare_list")
    session_key = models.CharField(max_length=40, blank=True, db_index=True)
    properties = models.ManyToManyField("properties.Property", blank=True)
