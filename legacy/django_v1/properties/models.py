"""Database models for the NCRDeal.in property platform."""

from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

phone_validator = RegexValidator(
    regex=r"^[+0-9()\-\s]{7,20}$",
    message="Enter a valid phone number (7-20 digits, may include +, spaces, dashes).",
)


def make_unique_slug(model, value, field="slug", max_length=220):
    base = slugify(value)[:max_length] or "item"
    candidate = base
    counter = 2
    while model.objects.filter(**{field: candidate}).exists():
        suffix = f"-{counter}"
        candidate = f"{base[: max_length - len(suffix)]}{suffix}"
        counter += 1
    return candidate


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class PropertyCategory(TimeStampedModel):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True, blank=True)
    is_commercial = models.BooleanField(default=False)
    intro = models.TextField(
        blank=True,
        help_text="Short introductory copy used on the category landing page.",
    )
    seo_title = models.CharField(max_length=160, blank=True)
    seo_description = models.CharField(max_length=320, blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name_plural = "Property categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = make_unique_slug(PropertyCategory, self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("properties:category", kwargs={"slug": self.slug})


class Location(TimeStampedModel):
    city = models.CharField(max_length=80)
    locality = models.CharField(max_length=120, blank=True)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="children",
    )
    intro = models.TextField(blank=True)
    seo_title = models.CharField(max_length=160, blank=True)
    seo_description = models.CharField(max_length=320, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["city", "locality"]
        constraints = [
            models.UniqueConstraint(
                fields=["city", "locality"], name="unique_city_locality"
            )
        ]
        indexes = [models.Index(fields=["city"]), models.Index(fields=["slug"])]

    def __str__(self):
        return self.full_name

    @property
    def full_name(self):
        if self.locality:
            return f"{self.locality}, {self.city}"
        return self.city

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = make_unique_slug(Location, self.full_name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("properties:location", kwargs={"slug": self.slug})


class Amenity(models.Model):
    name = models.CharField(max_length=80, unique=True)
    icon = models.CharField(
        max_length=60,
        default="check_circle",
        help_text="Material Symbols icon name, for example pool or local_parking.",
    )
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name_plural = "Amenities"

    def __str__(self):
        return self.name


class PropertyQuerySet(models.QuerySet):
    def public(self):
        return self.filter(
            approval_status=Property.ApprovalStatus.APPROVED,
            listing_status=Property.ListingStatus.ACTIVE,
            published_at__isnull=False,
        )

    def featured(self):
        return self.public().filter(is_featured=True)


class Property(TimeStampedModel):
    class ListingType(models.TextChoices):
        SALE = "sale", "For sale"
        RENT = "rent", "For rent"

    class AreaUnit(models.TextChoices):
        SQFT = "sqft", "sq ft"
        SQYD = "sqyd", "sq yd"
        SQM = "sqm", "sq m"

    class Furnishing(models.TextChoices):
        UNFURNISHED = "unfurnished", "Unfurnished"
        SEMI = "semi-furnished", "Semi-furnished"
        FURNISHED = "furnished", "Furnished"

    class Possession(models.TextChoices):
        READY = "ready", "Ready to move"
        UNDER_CONSTRUCTION = "under-construction", "Under construction"
        NEW_LAUNCH = "new-launch", "New launch"

    class ListingStatus(models.TextChoices):
        DRAFT = "draft", "Draft"
        ACTIVE = "active", "Active"
        SOLD = "sold", "Sold"
        RENTED = "rented", "Rented"
        ARCHIVED = "archived", "Archived"

    class ApprovalStatus(models.TextChoices):
        PENDING = "pending", "Pending approval"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField()
    listing_type = models.CharField(
        max_length=10, choices=ListingType.choices, default=ListingType.SALE
    )
    category = models.ForeignKey(
        PropertyCategory, on_delete=models.PROTECT, related_name="properties"
    )
    location = models.ForeignKey(
        Location, on_delete=models.PROTECT, related_name="properties"
    )
    address = models.CharField(max_length=255, blank=True)
    price = models.DecimalField(
        max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0"))]
    )
    area = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("1"))],
    )
    area_unit = models.CharField(
        max_length=6, choices=AreaUnit.choices, default=AreaUnit.SQFT
    )
    bedrooms = models.PositiveSmallIntegerField(null=True, blank=True)
    bathrooms = models.PositiveSmallIntegerField(null=True, blank=True)
    balconies = models.PositiveSmallIntegerField(null=True, blank=True)
    parking = models.PositiveSmallIntegerField(null=True, blank=True)
    furnishing = models.CharField(
        max_length=20, choices=Furnishing.choices, blank=True
    )
    floor = models.CharField(
        max_length=40, blank=True, help_text="For example: 5 of 12, Ground, Top floor."
    )
    possession_status = models.CharField(
        max_length=24,
        choices=Possession.choices,
        default=Possession.READY,
    )
    listing_status = models.CharField(
        max_length=12,
        choices=ListingStatus.choices,
        default=ListingStatus.DRAFT,
    )
    approval_status = models.CharField(
        max_length=10,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING,
    )
    is_featured = models.BooleanField(default=False)
    is_verified = models.BooleanField(
        default=False,
        help_text="Only enable after documents and ownership have been checked.",
    )
    is_sample = models.BooleanField(
        default=False,
        help_text="Marks demo content that must be replaced before launch.",
    )
    project_name = models.CharField(max_length=160, blank=True)
    builder_name = models.CharField(max_length=160, blank=True)
    nearby_places = models.TextField(
        blank=True, help_text="Only add facilities you have verified."
    )
    amenities = models.ManyToManyField(Amenity, blank=True, related_name="properties")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="properties",
    )
    contact_name = models.CharField(max_length=120, blank=True)
    contact_phone = models.CharField(max_length=20, blank=True)
    contact_email = models.EmailField(blank=True)
    seo_title = models.CharField(max_length=160, blank=True)
    seo_description = models.CharField(max_length=320, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)

    objects = PropertyQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["listing_type", "category"]),
            models.Index(fields=["price"]),
            models.Index(fields=["bedrooms"]),
            models.Index(fields=["approval_status", "listing_status"]),
            models.Index(fields=["location", "listing_type"]),
            models.Index(fields=["-created_at"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(price__gte=0), name="property_price_non_negative"
            ),
            models.CheckConstraint(
                condition=Q(area__gt=0), name="property_area_positive"
            ),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = make_unique_slug(Property, self.title)
        is_public = (
            self.approval_status == self.ApprovalStatus.APPROVED
            and self.listing_status == self.ListingStatus.ACTIVE
        )
        if is_public and self.published_at is None:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("properties:detail", kwargs={"slug": self.slug})

    @property
    def is_public(self):
        return (
            self.approval_status == self.ApprovalStatus.APPROVED
            and self.listing_status == self.ListingStatus.ACTIVE
            and self.published_at is not None
        )

    @property
    def price_display(self):
        value = f"₹{self.price:,.0f}"
        if self.listing_type == self.ListingType.RENT:
            return f"{value}/month"
        return value

    @property
    def area_display(self):
        return f"{self.area:,.0f} {self.area_unit.replace('sqft', 'sq ft').replace('sqyd', 'sq yd').replace('sqm', 'sq m')}"

    @property
    def price_per_sqft(self):
        if self.area_unit != self.AreaUnit.SQFT or not self.area:
            return None
        return round(self.price / self.area, 0)

    @property
    def display_address(self):
        """Return a street address only when it adds detail beyond the locality."""
        address = " ".join(self.address.split())
        if not address:
            return ""
        location_name = " ".join(self.location.full_name.split()).lower()
        if address.lower().startswith(location_name):
            return ""
        return address

    @property
    def primary_image(self):
        images = list(self.images.all())
        return images[0] if images else None

    def clean(self):
        super().clean()
        if self.listing_type == self.ListingType.SALE and self.bedrooms == 0:
            raise ValidationError({"bedrooms": "Use a blank value for non-residential properties."})

    @property
    def seo_title_value(self):
        return self.seo_title or f"{self.title} | {settings.SITE_NAME}"

    @property
    def seo_description_value(self):
        return self.seo_description or self.description[:300]

    def get_meta_description(self):
        return self.seo_description_value


class PropertyImage(models.Model):
    property = models.ForeignKey(
        Property, on_delete=models.CASCADE, related_name="images"
    )
    image = models.ImageField(upload_to="properties/%Y/%m/")
    caption = models.CharField(max_length=160, blank=True)
    alt_text = models.CharField(max_length=200, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.caption or f"Image for {self.property.title}"


class Enquiry(TimeStampedModel):
    class Type(models.TextChoices):
        PROPERTY = "property", "Property enquiry"
        CONTACT = "contact", "Contact form"
        GENERAL = "general", "General enquiry"
        SUBMISSION = "submission", "Listing submission"

    class Status(models.TextChoices):
        NEW = "new", "New"
        CONTACTED = "contacted", "Contacted"
        QUALIFIED = "qualified", "Qualified"
        VISIT_SCHEDULED = "visit-scheduled", "Visit scheduled"
        CONVERTED = "converted", "Converted"
        CLOSED = "closed", "Closed"

    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20, validators=[phone_validator])
    email = models.EmailField(blank=True)
    property = models.ForeignKey(
        Property,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="enquiries",
    )
    enquiry_type = models.CharField(
        max_length=12, choices=Type.choices, default=Type.PROPERTY
    )
    message = models.TextField(blank=True)
    source_url = models.URLField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="assigned_enquiries",
    )
    internal_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["assigned_to", "status"]),
        ]
        verbose_name_plural = "Enquiries"

    def __str__(self):
        return f"{self.name} — {self.get_enquiry_type_display()}"


class PropertyVisit(TimeStampedModel):
    class TimeWindow(models.TextChoices):
        MORNING = "morning", "Morning (9am - 12pm)"
        AFTERNOON = "afternoon", "Afternoon (12pm - 4pm)"
        EVENING = "evening", "Evening (4pm - 7pm)"

    class Status(models.TextChoices):
        REQUESTED = "requested", "Requested"
        CONFIRMED = "confirmed", "Confirmed"
        RESCHEDULED = "rescheduled", "Rescheduled"
        CANCELLED = "cancelled", "Cancelled"
        COMPLETED = "completed", "Completed"

    property = models.ForeignKey(
        Property, on_delete=models.CASCADE, related_name="visits"
    )
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20, validators=[phone_validator])
    email = models.EmailField(blank=True)
    preferred_date = models.DateField()
    time_window = models.CharField(max_length=12, choices=TimeWindow.choices)
    message = models.TextField(blank=True)
    assigned_agent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="assigned_visits",
    )
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.REQUESTED
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "preferred_date"]),
            models.Index(fields=["assigned_agent", "preferred_date"]),
        ]

    def __str__(self):
        return f"Visit request for {self.property.title} by {self.name}"

    def clean(self):
        super().clean()
        if self.preferred_date and self.preferred_date < timezone.localdate():
            raise ValidationError({"preferred_date": "Choose today or a future date."})
        if self.status == self.Status.CONFIRMED and self.assigned_agent_id:
            conflict = (
                PropertyVisit.objects.filter(
                    assigned_agent_id=self.assigned_agent_id,
                    preferred_date=self.preferred_date,
                    time_window=self.time_window,
                    status=self.Status.CONFIRMED,
                )
                .exclude(pk=self.pk)
                .exists()
            )
            if conflict:
                raise ValidationError(
                    "This agent already has a confirmed visit in the same time window."
                )


class AgentProfile(TimeStampedModel):
    class Role(models.TextChoices):
        ADMINISTRATOR = "administrator", "Administrator"
        AGENT = "agent", "Agent"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="agent_profile"
    )
    display_name = models.CharField(max_length=120)
    role = models.CharField(
        max_length=20, choices=Role.choices, default=Role.AGENT
    )
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["display_name"]

    def __str__(self):
        return self.display_name or self.user.get_username()


class Guide(TimeStampedModel):
    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    category = models.CharField(max_length=80, default="Guides")
    excerpt = models.TextField(blank=True)
    body = models.TextField(help_text="Plain text; paragraphs are split on blank lines.")
    image = models.ImageField(upload_to="guides/%Y/%m/", blank=True, null=True)
    seo_title = models.CharField(max_length=160, blank=True)
    seo_description = models.CharField(max_length=320, blank=True)
    is_published = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-published_at", "-created_at"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = make_unique_slug(Guide, self.title)
        if self.is_published and self.published_at is None:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("properties:guide_detail", kwargs={"slug": self.slug})


class FAQ(models.Model):
    question = models.CharField(max_length=240)
    answer = models.TextField()
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "FAQ"

    def __str__(self):
        return self.question


class SiteConfig(TimeStampedModel):
    brand_name = models.CharField(max_length=80, default="NCRDeal.in")
    tagline = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    phone_link = models.CharField(max_length=30, blank=True)
    whatsapp = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    address = models.CharField(max_length=255, blank=True)
    disclaimer = models.TextField(blank=True)
    office_hours = models.CharField(max_length=120, blank=True)

    class Meta:
        verbose_name = "Site configuration"

    def __str__(self):
        return self.brand_name

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        config, _ = cls.objects.get_or_create(
            pk=1,
            defaults={
                "brand_name": settings.SITE_NAME,
                "tagline": settings.SITE_TAGLINE,
                "phone": settings.SITE_PHONE,
                "phone_link": settings.SITE_PHONE_LINK,
                "whatsapp": settings.SITE_WHATSAPP,
                "email": settings.SITE_EMAIL,
                "address": settings.SITE_ADDRESS,
                "disclaimer": (
                    "Property information is supplied by owners and agents and may change. "
                    "Verify documents, approvals and prices independently before paying any amount."
                ),
                "office_hours": "Mon - Sat, 10am - 7pm",
            },
        )
        return config


class ClickEvent(models.Model):
    class Channel(models.TextChoices):
        WHATSAPP = "whatsapp", "WhatsApp"
        CALL = "call", "Phone call"

    channel = models.CharField(max_length=12, choices=Channel.choices)
    page_url = models.URLField(blank=True)
    property = models.ForeignKey(
        Property,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="click_events",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["channel", "-created_at"])]

    def __str__(self):
        return f"{self.get_channel_display()} click"
