"""Location hierarchy: State → City → Locality → Landmark (tab 04 · locations app)."""
from django.contrib.contenttypes.fields import GenericRelation
from django.db import models
from django.urls import reverse

from apps.core.models import SEOModel, TimeStampedModel


class State(TimeStampedModel):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True)
    code = models.CharField(max_length=4, unique=True, help_text="DL, UP, HR")

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class City(TimeStampedModel, SEOModel):
    state = models.ForeignKey(State, on_delete=models.PROTECT, related_name="cities")
    name = models.CharField(max_length=80)
    slug = models.SlugField(max_length=90, unique=True, help_text="Used in URLs, e.g. 'gurgaon'")
    description = models.TextField(blank=True, help_text="400–800 words of guide content (HTML allowed)")
    image = models.ImageField(upload_to="cities/", blank=True)
    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    faqs = GenericRelation("cms.FAQ")

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "cities"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("locations:city", args=[self.slug])


class Locality(TimeStampedModel, SEOModel):
    class LocalityType(models.TextChoices):
        SECTOR = "sector", "Sector"
        COLONY = "colony", "Colony"
        VILLAGE = "village", "Village"
        HIGHWAY = "highway", "Highway / expressway"
        TOWNSHIP = "township", "Township"

    city = models.ForeignKey(City, on_delete=models.PROTECT, related_name="localities")
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=130)
    locality_type = models.CharField(max_length=10, choices=LocalityType.choices, default=LocalityType.SECTOR)
    description = models.TextField(blank=True, help_text="Overview (HTML allowed)")
    connectivity = models.TextField(blank=True)
    pros = models.TextField(blank=True, help_text="One point per line")
    cons = models.TextField(blank=True, help_text="One point per line")
    avg_price_sqft = models.PositiveIntegerField("average price / sq ft (₹)", null=True, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    pincode = models.CharField(max_length=6, blank=True)
    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    faqs = GenericRelation("cms.FAQ")

    class Meta:
        ordering = ["city__name", "name"]
        verbose_name_plural = "localities"
        constraints = [models.UniqueConstraint(fields=["city", "slug"], name="unique_locality_slug_per_city")]

    def __str__(self):
        return f"{self.name}, {self.city.name}"

    def get_absolute_url(self):
        return reverse("locations:locality", args=[self.city.slug, self.slug])

    @property
    def pros_list(self):
        return [p.strip() for p in self.pros.splitlines() if p.strip()]

    @property
    def cons_list(self):
        return [c.strip() for c in self.cons.splitlines() if c.strip()]


class Landmark(TimeStampedModel):
    class LandmarkType(models.TextChoices):
        METRO = "metro", "Metro station"
        SCHOOL = "school", "School"
        HOSPITAL = "hospital", "Hospital"
        MALL = "mall", "Mall"
        IT_PARK = "it_park", "IT park"
        AIRPORT = "airport", "Airport"

    ICONS = {"metro": "bi-train-front", "school": "bi-mortarboard", "hospital": "bi-hospital",
             "mall": "bi-bag", "it_park": "bi-buildings", "airport": "bi-airplane"}

    locality = models.ForeignKey(Locality, on_delete=models.CASCADE, related_name="landmarks")
    name = models.CharField(max_length=150)
    landmark_type = models.CharField(max_length=10, choices=LandmarkType.choices)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    distance_km = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)

    class Meta:
        ordering = ["landmark_type", "distance_km"]

    def __str__(self):
        return self.name

    @property
    def icon(self):
        return self.ICONS.get(self.landmark_type, "bi-geo-alt")
