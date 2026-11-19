"""Property listings (tab 04 · properties app)."""
import builtins
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from apps.core.models import SEOModel, TimeStampedModel
from apps.core.utils import short_price


class PropertyType(TimeStampedModel):
    class Category(models.TextChoices):
        RESIDENTIAL = "residential", "Residential"
        COMMERCIAL = "commercial", "Commercial"
        AGRICULTURAL = "agricultural", "Agricultural"

    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=70, unique=True)
    url_slug = models.SlugField(max_length=70, unique=True,
                                help_text="Plural used in SEO URLs, e.g. 'flats' in /flats-for-sale-in-noida/")
    plural_name = models.CharField(max_length=70, help_text="e.g. 'Flats'")
    category = models.CharField(max_length=15, choices=Category.choices, default=Category.RESIDENTIAL)
    icon = models.CharField(max_length=40, default="bi-house", help_text="Bootstrap Icons class")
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

    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=70, unique=True)
    icon = models.CharField(max_length=40, default="bi-check2-circle")
    category = models.CharField(max_length=10, choices=Category.choices, default=Category.BASIC)
    is_filterable = models.BooleanField(default=False, help_text="Show as a search filter")

    class Meta:
        ordering = ["category", "name"]
        verbose_name_plural = "amenities"

    def __str__(self):
        return self.name


class PropertyQuerySet(models.QuerySet):
    def public(self):
        """Listings visitors may open: live plus recently closed (kept for SEO)."""
        return self.filter(status__in=Property.PUBLIC_STATUSES, is_deleted=False)

    def live(self):
        now = timezone.now()
        return self.filter(status=Property.Status.APPROVED, is_deleted=False).filter(
            models.Q(expires_at__isnull=True) | models.Q(expires_at__gt=now))

    def with_related(self):
        return self.select_related("city", "locality", "property_type", "project", "lister__profile") \
            .prefetch_related("images")


class Property(TimeStampedModel, SEOModel):
    class ListingType(models.TextChoices):
        SALE = "sale", "Sale"
        RENT = "rent", "Rent"
        PG = "pg", "PG / co-living"

    class PostedBy(models.TextChoices):
        OWNER = "owner", "Owner"
        AGENT = "agent", "Agent"
        BUILDER = "builder", "Builder"

    class AreaUnit(models.TextChoices):
        SQFT = "sqft", "sq ft"
        SQYD = "sqyd", "sq yd"
        SQM = "sqm", "sq m"
        ACRE = "acre", "acre"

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
        NEW = "0-1", "0–1 years"
        RECENT = "1-5", "1–5 years"
        MID = "5-10", "5–10 years"
        OLD = "10+", "10+ years"

    class Ownership(models.TextChoices):
        FREEHOLD = "freehold", "Freehold"
        LEASEHOLD = "leasehold", "Leasehold"
        COOPERATIVE = "cooperative", "Co-operative society"
        POA = "poa", "Power of attorney"

    class Parking(models.TextChoices):
        NONE = "none", "None"
        OPEN = "open", "Open"
        COVERED = "covered", "Covered"
        BOTH = "both", "Open + covered"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING = "pending", "Pending approval"
        APPROVED = "approved", "Live"
        REJECTED = "rejected", "Rejected"
        SOLD = "sold", "Sold"
        RENTED = "rented", "Rented"
        EXPIRED = "expired", "Expired"

    PUBLIC_STATUSES = (Status.APPROVED, Status.SOLD, Status.RENTED)
    AREA_TO_SQFT = {"sqft": Decimal("1"), "sqyd": Decimal("9"), "sqm": Decimal("10.7639"), "acre": Decimal("43560")}

    title = models.CharField(max_length=200, blank=True)
    slug = models.SlugField(max_length=200, blank=True)
    listing_type = models.CharField(max_length=5, choices=ListingType.choices, default=ListingType.SALE)
    property_type = models.ForeignKey(PropertyType, on_delete=models.PROTECT, related_name="properties")
    category = models.CharField(max_length=15, choices=PropertyType.Category.choices,
                                default=PropertyType.Category.RESIDENTIAL)
    lister = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="listings")
    posted_by_type = models.CharField(max_length=8, choices=PostedBy.choices, default=PostedBy.OWNER)
    project = models.ForeignKey("projects.Project", null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="units")
    society_name = models.CharField(max_length=150, blank=True, help_text="If the project is not in our database")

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

    bedrooms = models.PositiveSmallIntegerField(null=True, blank=True)
    bathrooms = models.PositiveSmallIntegerField(null=True, blank=True)
    balconies = models.PositiveSmallIntegerField(null=True, blank=True)
    super_area = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    carpet_area = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    plot_area = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    area_unit = models.CharField(max_length=5, choices=AreaUnit.choices, default=AreaUnit.SQFT)
    area_sqft = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, editable=False,
                                    help_text="Primary area normalised to sq ft for filtering")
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
    rera_id = models.CharField("RERA ID", max_length=60, blank=True)

    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True)
    rejection_reason = models.TextField(blank=True)
    is_featured = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    is_sample = models.BooleanField(default=False, help_text="Demonstration listing — never indexed")
    is_deleted = models.BooleanField(default=False, help_text="Soft delete")
    views_count = models.PositiveIntegerField(default=0)
    enquiries_count = models.PositiveIntegerField(default=0)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="approved_listings")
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
            models.Index(fields=["bedrooms"]),
            models.Index(fields=["area_sqft"]),
        ]

    def __str__(self):
        return self.title or f"Property #{self.pk}"

    # --- derived values ---------------------------------------------------
    def suggested_title(self):
        bhk = f"{self.bedrooms} BHK " if self.bedrooms and self.property_type.has_bedrooms else ""
        where = f"{self.locality.name}, {self.city.name}" if self.locality_id else self.city.name
        prefix = "for Rent in" if self.listing_type != self.ListingType.SALE else "in"
        return f"{bhk}{self.property_type.name} {prefix} {where}"

    @property
    def primary_area(self):
        return self.super_area or self.carpet_area or self.plot_area

    def save(self, *args, **kwargs):
        if not self.title:
            self.title = self.suggested_title()
        self.slug = slugify(self.title)[:190] or "property"
        if self.property_type_id:
            self.category = self.property_type.category
        area = self.primary_area
        if area:
            self.area_sqft = (Decimal(area) * self.AREA_TO_SQFT.get(self.area_unit, 1)).quantize(Decimal("0.01"))
            if self.listing_type == self.ListingType.SALE and self.price:
                self.price_per_sqft = (Decimal(self.price) / self.area_sqft).quantize(Decimal("0.01"))
            else:
                self.price_per_sqft = None
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("properties:detail", kwargs={"slug": self.slug, "pk": self.pk})

    # --- lifecycle --------------------------------------------------------
    def approve(self, by):
        now = timezone.now()
        self.status = self.Status.APPROVED
        self.approved_by = by
        self.rejection_reason = ""
        self.published_at = self.published_at or now
        self.expires_at = now + timedelta(days=settings.LISTING_EXPIRY_DAYS)
        self.save()

    def reject(self, by, reason):
        self.status = self.Status.REJECTED
        self.approved_by = by
        self.rejection_reason = reason
        self.save()

    def renew(self):
        self.expires_at = timezone.now() + timedelta(days=settings.LISTING_EXPIRY_DAYS)
        if self.status == self.Status.EXPIRED:
            self.status = self.Status.APPROVED
        self.save()

    def mark_closed(self):
        self.status = self.Status.RENTED if self.listing_type != self.ListingType.SALE else self.Status.SOLD
        self.closed_at = timezone.now()
        self.save()

    # --- display ----------------------------------------------------------
    @property
    def price_label(self):
        label = short_price(self.price)
        return f"{label}/month" if self.listing_type != self.ListingType.SALE else label

    @property
    def is_closed(self):
        return self.status in (self.Status.SOLD, self.Status.RENTED)

    @property
    def is_noindex(self):
        """Sample listings and listings closed for more than 60 days are not indexed (tab 05)."""
        if self.is_sample:
            return True
        return bool(self.is_closed and self.closed_at and self.closed_at < timezone.now() - timedelta(days=60))

    @property
    def cover_image(self):
        images = list(self.images.all())
        for img in images:
            if img.is_cover:
                return img
        return images[0] if images else None

    @property
    def lister_name(self):
        profile = getattr(self.lister, "profile", None)
        return profile.public_name if profile else self.lister.display_name


def property_image_path(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    return f"properties/{timezone.now():%Y/%m}/{instance.property.slug[:60]}-{instance.property_id}.{ext}"


class PropertyImage(TimeStampedModel):
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to=property_image_path)
    caption = models.CharField(max_length=150, blank=True)
    is_cover = models.BooleanField(default=False)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["-is_cover", "order", "id"]

    def __str__(self):
        return self.caption or f"Photo of {self.property}"

    @builtins.property
    def alt(self):
        return self.caption or self.property.title


class PropertyView(models.Model):
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="view_log")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                             related_name="viewed_properties")
    ip_hash = models.CharField(max_length=64)
    viewed_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-viewed_at"]


class PropertyReport(TimeStampedModel):
    class Reason(models.TextChoices):
        FAKE = "fake", "Fake or fraudulent listing"
        SOLD = "sold", "Already sold / rented"
        WRONG_PRICE = "wrong_price", "Wrong price or details"
        DUPLICATE = "duplicate", "Duplicate listing"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        RESOLVED = "resolved", "Resolved"

    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="reports")
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    reporter_contact = models.CharField(max_length=120, blank=True)
    reason = models.CharField(max_length=12, choices=Reason.choices)
    details = models.TextField(blank=True)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.OPEN)

    def __str__(self):
        return f"{self.get_reason_display()} — {self.property}"
