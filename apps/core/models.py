"""Abstract base models shared by every app (tab 04 · Database Design)."""
from django.db import models


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class SEOModel(models.Model):
    """Unique slug plus overridable meta tags for public models."""

    meta_title = models.CharField(max_length=70, blank=True, help_text="Leave blank to use the generated title.")
    meta_description = models.CharField(max_length=170, blank=True)

    class Meta:
        abstract = True
