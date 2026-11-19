"""Blog posts, categories and tags (tab 04 · blog app)."""
import math
import re

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

from apps.core.models import SEOModel, TimeStampedModel
from apps.core.utils import unique_slug


class BlogCategory(TimeStampedModel, SEOModel):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True)
    description = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name_plural = "blog categories"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("blog:resolve", args=[self.slug])


class Tag(models.Model):
    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=70, unique=True)

    def __str__(self):
        return self.name


class BlogPostQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status__in=["published", "scheduled"], published_at__lte=timezone.now())


class BlogPost(TimeStampedModel, SEOModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SCHEDULED = "scheduled", "Scheduled"
        PUBLISHED = "published", "Published"

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=210, unique=True, blank=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="posts")
    category = models.ForeignKey(BlogCategory, on_delete=models.PROTECT, related_name="posts")
    tags = models.ManyToManyField(Tag, blank=True, related_name="posts")
    featured_image = models.ImageField(upload_to="blog/%Y/%m/", blank=True)
    excerpt = models.TextField(max_length=300, blank=True)
    content = models.TextField(help_text="HTML. Only trusted staff can edit posts.")
    related_localities = models.ManyToManyField("locations.Locality", blank=True, related_name="posts")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT, db_index=True)
    published_at = models.DateTimeField(null=True, blank=True, db_index=True)
    views = models.PositiveIntegerField(default=0)
    og_image = models.ImageField(upload_to="blog/og/", blank=True)

    objects = BlogPostQuerySet.as_manager()

    class Meta:
        ordering = ["-published_at", "-created_at"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.title)
        if self.status == self.Status.PUBLISHED and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("blog:resolve", args=[self.slug])

    @property
    def reading_minutes(self):
        words = len(re.sub(r"<[^>]+>", " ", self.content).split())
        return max(1, math.ceil(words / 200))
