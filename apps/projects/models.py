"""Builders and new projects (tab 04 · projects app)."""
from django.conf import settings
from django.contrib.contenttypes.fields import GenericRelation
from django.db import models
from django.urls import reverse

from apps.core.models import SEOModel, TimeStampedModel
from apps.core.utils import short_price, unique_slug


class Builder(TimeStampedModel, SEOModel):
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, unique=True, blank=True)
    logo = models.ImageField(upload_to="builders/", blank=True)
    description = models.TextField(blank=True)
    established_year = models.PositiveSmallIntegerField(null=True, blank=True)
    total_projects = models.PositiveSmallIntegerField(default=0)
    website = models.URLField(blank=True)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="builder")
    is_verified = models.BooleanField(default=False)
    is_sample = models.BooleanField(default=False)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.name, max_length=150)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("projects:builder_detail", args=[self.slug])


class ProjectQuerySet(models.QuerySet):
    def public(self):
        return self.filter(is_active=True)


class Project(TimeStampedModel, SEOModel):
    class ProjectType(models.TextChoices):
        RESIDENTIAL = "residential", "Residential"
        COMMERCIAL = "commercial", "Commercial"
        MIXED = "mixed", "Mixed use"

    class Status(models.TextChoices):
        UPCOMING = "upcoming", "Upcoming"
        NEW_LAUNCH = "new_launch", "New launch"
        UNDER_CONSTRUCTION = "under_construction", "Under construction"
        READY = "ready", "Ready to move"

    builder = models.ForeignKey(Builder, on_delete=models.PROTECT, related_name="projects")
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, blank=True)
    city = models.ForeignKey("locations.City", on_delete=models.PROTECT, related_name="projects")
    locality = models.ForeignKey("locations.Locality", on_delete=models.PROTECT, related_name="projects")
    address = models.CharField(max_length=255, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    project_type = models.CharField(max_length=12, choices=ProjectType.choices, default=ProjectType.RESIDENTIAL)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.UNDER_CONSTRUCTION)
    rera_id = models.CharField("RERA ID", max_length=60, blank=True)
    launch_date = models.DateField(null=True, blank=True)
    possession_date = models.DateField(null=True, blank=True)
    total_units = models.PositiveIntegerField(null=True, blank=True)
    total_towers = models.PositiveSmallIntegerField(null=True, blank=True)
    land_area = models.CharField(max_length=50, blank=True, help_text="e.g. '12 acres'")
    min_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    max_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    description = models.TextField(blank=True)
    location_advantages = models.TextField(blank=True, help_text="One point per line")
    amenities = models.ManyToManyField("properties.Amenity", blank=True, related_name="projects")
    brochure = models.FileField(upload_to="brochures/", blank=True)
    video_url = models.URLField(blank=True)
    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_sample = models.BooleanField(default=False, help_text="Demonstration project — never indexed")
    faqs = GenericRelation("cms.FAQ")

    objects = ProjectQuerySet.as_manager()

    class Meta:
        ordering = ["-is_featured", "name"]
        constraints = [models.UniqueConstraint(fields=["city", "slug"], name="unique_project_slug_per_city")]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.name, max_length=150)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("projects:detail", args=[self.city.slug, self.slug])

    @property
    def price_range(self):
        if self.min_price and self.max_price and self.min_price != self.max_price:
            return f"{short_price(self.min_price)} – {short_price(self.max_price)}"
        if self.min_price:
            return f"From {short_price(self.min_price)}"
        return "Price on request"

    @property
    def advantages_list(self):
        return [a.strip() for a in self.location_advantages.splitlines() if a.strip()]

    @property
    def cover_image(self):
        return self.images.first()


class ProjectConfiguration(TimeStampedModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="configurations")
    unit_type = models.CharField(max_length=50, help_text="e.g. '3 BHK' or 'Retail shop'")
    super_area = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    carpet_area = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    availability = models.CharField(max_length=40, default="Available")

    class Meta:
        ordering = ["price", "unit_type"]

    def __str__(self):
        return f"{self.project.name} — {self.unit_type}"


class FloorPlan(TimeStampedModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="floor_plans")
    configuration = models.ForeignKey(ProjectConfiguration, null=True, blank=True, on_delete=models.SET_NULL,
                                      related_name="floor_plans")
    title = models.CharField(max_length=100)
    image = models.ImageField(upload_to="floorplans/%Y/%m/")
    area = models.CharField(max_length=40, blank=True)

    def __str__(self):
        return self.title


class ProjectImage(TimeStampedModel):
    class ImageType(models.TextChoices):
        EXTERIOR = "exterior", "Exterior"
        INTERIOR = "interior", "Interior"
        SITE_PLAN = "site_plan", "Site plan"
        LOCATION_MAP = "location_map", "Location map"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="projects/%Y/%m/")
    image_type = models.CharField(max_length=12, choices=ImageType.choices, default=ImageType.EXTERIOR)
    caption = models.CharField(max_length=150, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
