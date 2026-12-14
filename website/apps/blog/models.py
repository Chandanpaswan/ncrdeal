import math
import re

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

from apps.core.models import SEOModel, TimeStampedModel
from apps.core.utils import unique_slug


class BlogCategory(TimeStampedModel, SEOModel):
    name = models.CharField(max_length=80)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "blog categories"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("blog:detail", args=[self.slug])


class Tag(TimeStampedModel):
    name = models.CharField(max_length=60)
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.name


class BlogPostQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status=BlogPost.Status.PUBLISHED, published_at__lte=timezone.now())


class BlogPost(TimeStampedModel, SEOModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SCHEDULED = "scheduled", "Scheduled"
        PUBLISHED = "published", "Published"

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="posts")
    category = models.ForeignKey(BlogCategory, on_delete=models.PROTECT, related_name="posts")
    tags = models.ManyToManyField(Tag, blank=True, related_name="posts")
    featured_image = models.ImageField(upload_to="blog/", blank=True)
    art = models.CharField(max_length=30, default="skyline-light-1")
    excerpt = models.TextField(max_length=300, blank=True)
    content = models.TextField(help_text="HTML")
    related_localities = models.ManyToManyField("locations.Locality", blank=True, related_name="posts")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    published_at = models.DateTimeField(default=timezone.now)
    views = models.PositiveIntegerField(default=0)
    og_image = models.ImageField(upload_to="blog/og/", blank=True)

    objects = BlogPostQuerySet.as_manager()

    class Meta:
        ordering = ["-published_at"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.title)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("blog:detail", args=[self.slug])

    @property
    def reading_time(self):
        words = len(re.sub(r"<[^>]+>", " ", self.content).split())
        return max(1, math.ceil(words / 220))

    @property
    def image_url(self):
        from apps.core.utils import fallback_photo_url
        return self.featured_image.url if self.featured_image else fallback_photo_url(self.art, self.pk)
