from django.conf import settings
from django.db import models
from django.urls import reverse

from apps.core.models import SEOModel, TimeStampedModel
from apps.core.utils import format_inr, unique_slug


class Builder(TimeStampedModel, SEOModel):
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, unique=True, blank=True)
    logo = models.ImageField(upload_to="builders/", blank=True)
    description = models.TextField(blank=True)
    established_year = models.PositiveSmallIntegerField(null=True, blank=True)
    total_projects = models.PositiveSmallIntegerField(default=0)
    website = models.URLField(blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="builders")
    is_verified = models.BooleanField(default=False)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.name, max_length=160)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("projects:builder", args=[self.slug])

    @property
    def initials(self):
        return "".join(w[0] for w in self.name.split()[:2]).upper()


class ProjectQuerySet(models.QuerySet):
    def public(self):
        return self.filter(is_active=True, is_approved=True)


class Project(TimeStampedModel, SEOModel):
    class Type(models.TextChoices):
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
    project_type = models.CharField(max_length=12, choices=Type.choices, default=Type.RESIDENTIAL)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.UNDER_CONSTRUCTION, db_index=True)
    rera_id = models.CharField(max_length=60, blank=True)
    launch_date = models.DateField(null=True, blank=True)
    possession_date = models.DateField(null=True, blank=True)
    total_units = models.PositiveIntegerField(null=True, blank=True)
    total_towers = models.PositiveSmallIntegerField(null=True, blank=True)
    land_area = models.CharField(max_length=40, blank=True, help_text="e.g. 12 acres")
    min_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    max_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    description = models.TextField(blank=True)
    location_advantages = models.TextField(blank=True, help_text="One point per line")
    amenities = models.ManyToManyField("properties.Amenity", blank=True)
    brochure = models.FileField(upload_to="brochures/", blank=True)
    video_url = models.URLField(blank=True)
    art = models.CharField(max_length=20, default="skyline")
    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_approved = models.BooleanField(default=True, help_text="Builder submissions wait for approval")

    objects = ProjectQuerySet.as_manager()

    class Meta:
        ordering = ["-is_featured", "name"]
        constraints = [models.UniqueConstraint(fields=["city", "slug"], name="uniq_project_city_slug")]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.name, qs=Project.objects.filter(city_id=self.city_id), max_length=160)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("projects:detail", args=[self.city.slug, self.slug])

    @property
    def price_range_display(self):
        if self.min_price and self.max_price and self.min_price != self.max_price:
            return f"{format_inr(self.min_price)} – {format_inr(self.max_price).replace('₹', '')}"
        if self.min_price:
            return format_inr(self.min_price) + " onwards"
        return "Price on request"

    @property
    def bhk_summary(self):
        units = sorted({c.unit_type for c in self.configurations.all()})
        return ", ".join(units)

    @property
    def has_photo(self):
        return any(i.image for i in self.images.all())

    @property
    def cover_url(self):
        from apps.core.utils import fallback_photo_url
        imgs = [i for i in self.images.all() if i.image]
        if imgs:
            return imgs[0].image.url
        return fallback_photo_url(self.art, self.pk)

    def lines(self, field):
        return [l.strip() for l in getattr(self, field).splitlines() if l.strip()]


class ProjectConfiguration(TimeStampedModel):
    class Availability(models.TextChoices):
        AVAILABLE = "available", "Available"
        FEW_LEFT = "few_left", "Few units left"
        SOLD_OUT = "sold_out", "Sold out"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="configurations")
    unit_type = models.CharField(max_length=40, help_text="2 BHK, 3 BHK + Study, Office")
    super_area = models.PositiveIntegerField(null=True, blank=True, help_text="sq ft")
    carpet_area = models.PositiveIntegerField(null=True, blank=True, help_text="sq ft")
    price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    availability = models.CharField(max_length=10, choices=Availability.choices, default=Availability.AVAILABLE)

    class Meta:
        ordering = ["price", "unit_type"]

    def __str__(self):
        return f"{self.project} – {self.unit_type}"

    @property
    def price_display(self):
        return format_inr(self.price) if self.price else "On request"


class FloorPlan(TimeStampedModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="floor_plans")
    configuration = models.ForeignKey(ProjectConfiguration, null=True, blank=True, on_delete=models.SET_NULL, related_name="floor_plans")
    title = models.CharField(max_length=100)
    image = models.ImageField(upload_to="floorplans/", blank=True)
    area = models.CharField(max_length=40, blank=True)

    def __str__(self):
        return self.title


class ProjectImage(TimeStampedModel):
    class Type(models.TextChoices):
        EXTERIOR = "exterior", "Exterior"
        INTERIOR = "interior", "Interior"
        SITE_PLAN = "site_plan", "Site plan"
        LOCATION = "location", "Location map"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="projects/")
    image_type = models.CharField(max_length=10, choices=Type.choices, default=Type.EXTERIOR)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
