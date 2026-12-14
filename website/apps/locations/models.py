from django.db import models
from django.urls import reverse

from apps.core.models import SEOModel, TimeStampedModel


class State(TimeStampedModel):
    name = models.CharField(max_length=80)
    slug = models.SlugField(unique=True)
    code = models.CharField(max_length=4, help_text="DL, UP, HR")

    def __str__(self):
        return self.name


class City(TimeStampedModel, SEOModel):
    state = models.ForeignKey(State, on_delete=models.PROTECT, related_name="cities")
    name = models.CharField(max_length=80)
    slug = models.SlugField(unique=True)
    tagline = models.CharField(max_length=160, blank=True)
    description = models.TextField(blank=True, help_text="City guide (HTML allowed)")
    image = models.ImageField(upload_to="cities/", blank=True)
    art = models.CharField(max_length=40, blank=True, help_text="Fallback illustration name")
    is_featured = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name_plural = "cities"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("locations:city", args=[self.slug])


class Locality(TimeStampedModel, SEOModel):
    class Type(models.TextChoices):
        SECTOR = "sector", "Sector"
        COLONY = "colony", "Colony"
        VILLAGE = "village", "Village"
        HIGHWAY = "highway", "Highway / Expressway"
        AREA = "area", "Area"

    city = models.ForeignKey(City, on_delete=models.PROTECT, related_name="localities")
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140)
    locality_type = models.CharField(max_length=10, choices=Type.choices, default=Type.SECTOR)
    description = models.TextField(blank=True, help_text="Overview (HTML allowed)")
    connectivity = models.TextField(blank=True, help_text="One point per line")
    pros = models.TextField(blank=True, help_text="One point per line")
    cons = models.TextField(blank=True, help_text="One point per line")
    avg_price_sqft = models.PositiveIntegerField(null=True, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    pincode = models.CharField(max_length=6, blank=True)
    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "localities"
        constraints = [models.UniqueConstraint(fields=["city", "slug"], name="uniq_locality_city_slug")]

    def __str__(self):
        return f"{self.name}, {self.city.name}"

    def get_absolute_url(self):
        return reverse("locations:locality", args=[self.city.slug, self.slug])

    def lines(self, field):
        return [l.strip() for l in getattr(self, field).splitlines() if l.strip()]


class Landmark(TimeStampedModel):
    class Type(models.TextChoices):
        METRO = "metro", "Metro station"
        SCHOOL = "school", "School"
        HOSPITAL = "hospital", "Hospital"
        MALL = "mall", "Mall"
        IT_PARK = "it_park", "IT park"
        AIRPORT = "airport", "Airport"

    ICONS = {"metro": "bi-train-front", "school": "bi-mortarboard", "hospital": "bi-hospital",
             "mall": "bi-bag", "it_park": "bi-building", "airport": "bi-airplane"}

    locality = models.ForeignKey(Locality, on_delete=models.CASCADE, related_name="landmarks")
    name = models.CharField(max_length=150)
    landmark_type = models.CharField(max_length=10, choices=Type.choices)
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
