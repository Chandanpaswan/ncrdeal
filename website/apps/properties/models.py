from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from apps.core.models import SEOModel, TimeStampedModel
from apps.core.utils import emi, format_inr


class PropertyType(TimeStampedModel):
    class Category(models.TextChoices):
        RESIDENTIAL = "residential", "Residential"
        COMMERCIAL = "commercial", "Commercial"
        AGRICULTURAL = "agricultural", "Agricultural"

    name = models.CharField(max_length=60)
    plural_name = models.CharField(max_length=60, help_text="Used in titles: Flats, Villas, Plots")
    slug = models.SlugField(unique=True)
    plural_slug = models.SlugField(unique=True, help_text="Used in SEO URLs: flats, villas, plots")
    category = models.CharField(max_length=15, choices=Category.choices, default=Category.RESIDENTIAL)
    icon = models.CharField(max_length=40, default="bi-house", help_text="Bootstrap Icons class")
    art = models.CharField(max_length=20, default="apartments", help_text="Fallback illustration")
    has_bedrooms = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return self.name


class Amenity(TimeStampedModel):
    class Category(models.TextChoices):
        BASIC = "basic", "Basic"
        SOCIETY = "society", "Society"
        SAFETY = "safety", "Safety"
        LEISURE = "leisure", "Leisure"

    name = models.CharField(max_length=60)
    slug = models.SlugField(unique=True)
    icon = models.CharField(max_length=40, default="bi-check2-circle")
    category = models.CharField(max_length=10, choices=Category.choices, default=Category.BASIC)
    is_filter = models.BooleanField(default=False, help_text="Show in search filters")

    class Meta:
        ordering = ["category", "name"]
        verbose_name_plural = "amenities"

    def __str__(self):
        return self.name


class PropertyQuerySet(models.QuerySet):
    def live(self):
        now = timezone.now()
        return self.filter(status__in=[Property.Status.APPROVED, Property.Status.SOLD, Property.Status.RENTED]).filter(
            models.Q(expires_at__isnull=True) | models.Q(expires_at__gt=now)
        )

    def available(self):
        return self.live().filter(status=Property.Status.APPROVED)

    def with_related(self):
        return self.select_related("city", "locality", "property_type", "project", "lister", "lister__profile").prefetch_related("images")


class Property(TimeStampedModel, SEOModel):
    class ListingType(models.TextChoices):
        SALE = "sale", "Sale"
        RENT = "rent", "Rent"
        PG = "pg", "PG / Co-living"

    class PostedBy(models.TextChoices):
        OWNER = "owner", "Owner"
        AGENT = "agent", "Agent"
        BUILDER = "builder", "Builder"

    class Facing(models.TextChoices):
        N = "N", "North"
        S = "S", "South"
        E = "E", "East"
        W = "W", "West"
        NE = "NE", "North-East"
        NW = "NW", "North-West"
        SE = "SE", "South-East"
        SW = "SW", "South-West"

    class Furnishing(models.TextChoices):
        UNFURNISHED = "unfurnished", "Unfurnished"
        SEMI = "semi", "Semi-furnished"
        FULLY = "fully", "Fully furnished"

    class Possession(models.TextChoices):
        READY = "ready", "Ready to move"
        UNDER_CONSTRUCTION = "under_construction", "Under construction"

    class Age(models.TextChoices):
        NEW = "0-1", "0-1 years"
        A1 = "1-5", "1-5 years"
        A5 = "5-10", "5-10 years"
        A10 = "10+", "10+ years"

    class Ownership(models.TextChoices):
        FREEHOLD = "freehold", "Freehold"
        LEASEHOLD = "leasehold", "Leasehold"
        COOP = "cooperative", "Co-operative society"
        POA = "poa", "Power of attorney"

    class Parking(models.TextChoices):
        NONE = "none", "None"
        OPEN = "open", "Open"
        COVERED = "covered", "Covered"
        BOTH = "both", "Open + covered"

    class AreaUnit(models.TextChoices):
        SQFT = "sqft", "sq ft"
        SQYD = "sqyd", "sq yd"
        SQM = "sqm", "sq m"
        ACRE = "acre", "acre"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING = "pending", "Pending approval"
        APPROVED = "approved", "Live"
        REJECTED = "rejected", "Rejected"
        SOLD = "sold", "Sold"
        RENTED = "rented", "Rented"
        EXPIRED = "expired", "Expired"

    TO_SQFT = {"sqft": Decimal(1), "sqyd": Decimal(9), "sqm": Decimal("10.7639"), "acre": Decimal(43560)}

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, blank=True)
    listing_type = models.CharField(max_length=5, choices=ListingType.choices, default=ListingType.SALE)
    property_type = models.ForeignKey(PropertyType, on_delete=models.PROTECT, related_name="properties")
    category = models.CharField(max_length=15, choices=PropertyType.Category.choices, default="residential")
    lister = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="properties")
    posted_by_type = models.CharField(max_length=8, choices=PostedBy.choices, default=PostedBy.OWNER)
    project = models.ForeignKey("projects.Project", null=True, blank=True, on_delete=models.SET_NULL, related_name="units")
    society_name = models.CharField(max_length=150, blank=True, help_text="If the project is not in our list")
    city = models.ForeignKey("locations.City", on_delete=models.PROTECT, related_name="properties")
    locality = models.ForeignKey("locations.Locality", on_delete=models.PROTECT, related_name="properties")
    address = models.CharField(max_length=255, blank=True)
    landmark = models.CharField(max_length=150, blank=True)
    pincode = models.CharField(max_length=6, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    price = models.DecimalField(max_digits=14, decimal_places=2, help_text="Sale price or monthly rent (₹)")
    price_negotiable = models.BooleanField(default=False)
    maintenance_charges = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    security_deposit = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    price_per_sqft = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, editable=False)

    bedrooms = models.PositiveSmallIntegerField(null=True, blank=True, db_index=True)
    bathrooms = models.PositiveSmallIntegerField(null=True, blank=True)
    balconies = models.PositiveSmallIntegerField(null=True, blank=True)
    super_area = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    carpet_area = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    plot_area = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    area_unit = models.CharField(max_length=5, choices=AreaUnit.choices, default=AreaUnit.SQFT)
    area_sqft = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, editable=False,
                                    help_text="Main area normalised to sq ft for filtering")
    floor_number = models.SmallIntegerField(null=True, blank=True)
    total_floors = models.SmallIntegerField(null=True, blank=True)
    facing = models.CharField(max_length=2, choices=Facing.choices, blank=True)
    furnishing = models.CharField(max_length=12, choices=Furnishing.choices, blank=True)
    possession_status = models.CharField(max_length=20, choices=Possession.choices, default=Possession.READY)
    possession_date = models.DateField(null=True, blank=True)
    age_of_property = models.CharField(max_length=5, choices=Age.choices, blank=True)
    ownership = models.CharField(max_length=12, choices=Ownership.choices, blank=True)
    parking = models.CharField(max_length=8, choices=Parking.choices, blank=True)
    description = models.TextField(blank=True)
    amenities = models.ManyToManyField(Amenity, blank=True, related_name="properties")
    video_url = models.URLField(blank=True)
    virtual_tour_url = models.URLField(blank=True)
    rera_id = models.CharField(max_length=60, blank=True)

    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT, db_index=True)
    rejection_reason = models.TextField(blank=True)
    is_featured = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    views_count = models.PositiveIntegerField(default=0)
    enquiries_count = models.PositiveIntegerField(default=0)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    published_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    objects = PropertyQuerySet.as_manager()

    class Meta:
        ordering = ["-is_featured", "-published_at", "-created_at"]
        verbose_name_plural = "properties"
        indexes = [
            models.Index(fields=["status", "listing_type", "city"]),
            models.Index(fields=["locality", "property_type"]),
            models.Index(fields=["price"]),
        ]

    def __str__(self):
        return self.title

    # ---------- derived values ----------
    def suggested_title(self):
        bhk = f"{self.bedrooms} BHK " if self.bedrooms and self.property_type.has_bedrooms else ""
        loc = f"{self.locality.name}, {self.city.name}" if self.locality_id else self.city.name
        name = self.property_type.name
        if self.listing_type == self.ListingType.PG:
            return f"{name} in {loc}" if "PG" in name else f"{bhk}{name} for PG / Co-living in {loc}"
        return f"{bhk}{name} for {self.get_listing_type_display().split(' ')[0]} in {loc}"

    def main_area(self):
        return self.super_area or self.carpet_area or self.plot_area

    def save(self, *args, **kwargs):
        if not self.title:
            self.title = self.suggested_title()
        self.slug = slugify(self.title)[:180] or "property"
        if self.property_type_id:
            self.category = self.property_type.category
        area = self.main_area()
        if area:
            self.area_sqft = (Decimal(area) * self.TO_SQFT.get(self.area_unit, 1)).quantize(Decimal("0.01"))
        else:
            self.area_sqft = None
        if self.listing_type == self.ListingType.SALE and self.area_sqft:
            self.price_per_sqft = (Decimal(self.price) / self.area_sqft).quantize(Decimal("0.01"))
        else:
            self.price_per_sqft = None
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("properties:detail", kwargs={"slug": self.slug, "pk": self.pk})

    # ---------- workflow ----------
    def approve(self, user):
        now = timezone.now()
        self.status = self.Status.APPROVED
        self.rejection_reason = ""
        self.approved_by = user
        self.published_at = self.published_at or now
        self.expires_at = now + timedelta(days=settings.LISTING_EXPIRY_DAYS)
        self.save()

    def renew(self):
        self.expires_at = timezone.now() + timedelta(days=settings.LISTING_EXPIRY_DAYS)
        if self.status == self.Status.EXPIRED:
            self.status = self.Status.APPROVED
        self.save()

    @property
    def is_live(self):
        return self.status == self.Status.APPROVED and (not self.expires_at or self.expires_at > timezone.now())

    @property
    def is_closed(self):
        return self.status in (self.Status.SOLD, self.Status.RENTED)

    @property
    def display_status(self):
        if self.status == self.Status.APPROVED and self.expires_at and self.expires_at <= timezone.now():
            return "expired"
        return self.status

    # ---------- display ----------
    @property
    def price_display(self):
        txt = format_inr(self.price)
        return txt + ("/month" if self.listing_type != self.ListingType.SALE else "")

    @property
    def price_per_sqft_display(self):
        return f"₹{int(self.price_per_sqft):,}/sq ft" if self.price_per_sqft else ""

    @property
    def area_display(self):
        a = self.main_area()
        if not a:
            return ""
        return f"{Decimal(a).normalize():f} {self.get_area_unit_display()}"

    @property
    def emi_estimate(self):
        if self.listing_type != self.ListingType.SALE:
            return None
        return emi(Decimal(self.price) * Decimal("0.8"), 8.5, 240)

    @property
    def emi_display(self):
        e = self.emi_estimate
        return format_inr(e, short=False) if e else ""

    @property
    def cover(self):
        imgs = list(self.images.all())
        for i in imgs:
            if i.is_cover:
                return i
        return imgs[0] if imgs else None

    @property
    def art_url(self):
        """Representative stock photo used when the listing has no photos."""
        from apps.core.utils import fallback_photo_url
        art = self.property_type.art if self.property_type_id else "apartments"
        return fallback_photo_url(art, self.pk)

    @property
    def has_photo(self):
        c = self.cover
        return bool(c and c.image)

    @property
    def cover_url(self):
        c = self.cover
        if c and c.image:
            return c.image.url
        return self.art_url

    @property
    def location_label(self):
        return f"{self.locality.name}, {self.city.name}"

    @property
    def project_label(self):
        return self.project.name if self.project_id else self.society_name

    @property
    def floor_display(self):
        if self.floor_number is None:
            return ""
        f = "Ground" if self.floor_number == 0 else str(self.floor_number)
        return f"{f} of {self.total_floors}" if self.total_floors else f

    def key_facts(self):
        facts = []
        if self.bedrooms:
            facts.append(("bi-door-open", "Bedrooms", f"{self.bedrooms} BHK"))
        if self.bathrooms:
            facts.append(("bi-droplet", "Bathrooms", self.bathrooms))
        if self.super_area:
            facts.append(("bi-aspect-ratio", "Super area", f"{Decimal(self.super_area).normalize():f} {self.get_area_unit_display()}"))
        if self.carpet_area:
            facts.append(("bi-bounding-box", "Carpet area", f"{Decimal(self.carpet_area).normalize():f} {self.get_area_unit_display()}"))
        if self.plot_area:
            facts.append(("bi-map", "Plot area", f"{Decimal(self.plot_area).normalize():f} {self.get_area_unit_display()}"))
        if self.floor_display:
            facts.append(("bi-building", "Floor", self.floor_display))
        if self.facing:
            facts.append(("bi-compass", "Facing", self.get_facing_display()))
        if self.furnishing:
            facts.append(("bi-lamp", "Furnishing", self.get_furnishing_display()))
        facts.append(("bi-calendar-check", "Possession", self.get_possession_status_display()
                      + (f" ({self.possession_date:%b %Y})" if self.possession_date and self.possession_status != "ready" else "")))
        if self.age_of_property:
            facts.append(("bi-hourglass-split", "Age", self.get_age_of_property_display()))
        if self.ownership:
            facts.append(("bi-file-earmark-text", "Ownership", self.get_ownership_display()))
        if self.parking:
            facts.append(("bi-car-front", "Parking", self.get_parking_display()))
        if self.maintenance_charges:
            facts.append(("bi-tools", "Maintenance", f"{format_inr(self.maintenance_charges, short=False)}/month"))
        if self.security_deposit:
            facts.append(("bi-safe", "Deposit", format_inr(self.security_deposit)))
        return facts


def property_photo_path(instance, filename):
    return f"properties/{instance.property_id}/{filename}"


class PropertyImage(TimeStampedModel):
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to=property_photo_path)
    caption = models.CharField(max_length=150, blank=True)
    is_cover = models.BooleanField(default=False)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["-is_cover", "order", "id"]


class PropertyView(models.Model):
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="view_logs")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    ip_hash = models.CharField(max_length=64, blank=True)
    viewed_at = models.DateTimeField(auto_now_add=True, db_index=True)


class PropertyReport(TimeStampedModel):
    class Reason(models.TextChoices):
        FAKE = "fake", "Fake listing"
        SOLD = "sold", "Already sold / rented"
        PRICE = "price", "Wrong price"
        DETAILS = "details", "Wrong details or photos"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        RESOLVED = "resolved", "Resolved"
        DISMISSED = "dismissed", "Dismissed"

    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="reports")
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    reason = models.CharField(max_length=10, choices=Reason.choices)
    details = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
