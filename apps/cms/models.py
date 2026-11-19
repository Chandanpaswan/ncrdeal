"""Static pages, banners, FAQs, testimonials, SEO overrides, redirects and site settings."""
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.core.cache import cache
from django.db import models
from django.utils import timezone

from apps.core.models import SEOModel, TimeStampedModel


class Page(TimeStampedModel, SEOModel):
    class Template(models.TextChoices):
        DEFAULT = "default", "Default"
        LEGAL = "legal", "Legal (narrow column)"

    title = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, unique=True)
    content = models.TextField(help_text="HTML")
    template = models.CharField(max_length=10, choices=Template.choices, default=Template.DEFAULT)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title


class BannerQuerySet(models.QuerySet):
    def current(self, position):
        today = timezone.localdate()
        return self.filter(position=position, is_active=True).filter(
            models.Q(start_date__isnull=True) | models.Q(start_date__lte=today),
            models.Q(end_date__isnull=True) | models.Q(end_date__gte=today))


class Banner(TimeStampedModel):
    class Position(models.TextChoices):
        HOME_HERO = "home_hero", "Home hero"
        HOME_STRIP = "home_strip", "Home promo strip"
        SIDEBAR = "sidebar", "Sidebar"

    title = models.CharField(max_length=150)
    subtitle = models.CharField(max_length=250, blank=True)
    image = models.ImageField(upload_to="banners/", blank=True)
    mobile_image = models.ImageField(upload_to="banners/", blank=True)
    link = models.CharField(max_length=300, blank=True)
    position = models.CharField(max_length=12, choices=Position.choices)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    objects = BannerQuerySet.as_manager()

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return self.title


class FAQ(TimeStampedModel):
    question = models.CharField(max_length=255)
    answer = models.TextField()
    category = models.CharField(max_length=60, default="General")
    content_type = models.ForeignKey(ContentType, null=True, blank=True, on_delete=models.CASCADE)
    object_id = models.PositiveBigIntegerField(null=True, blank=True)
    content_object = GenericForeignKey("content_type", "object_id")
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "FAQ"
        indexes = [models.Index(fields=["content_type", "object_id"])]

    def __str__(self):
        return self.question


class Testimonial(TimeStampedModel):
    name = models.CharField(max_length=100)
    photo = models.ImageField(upload_to="testimonials/", blank=True)
    city = models.CharField(max_length=80, blank=True)
    rating = models.PositiveSmallIntegerField(default=5)
    text = models.TextField()
    is_active = models.BooleanField(default=False, help_text="Publish only genuine, consented testimonials")

    def __str__(self):
        return self.name


class SEOMeta(TimeStampedModel):
    """Per-URL overrides for any page."""

    path = models.CharField(max_length=300, unique=True, help_text="e.g. /noida/sector-150/")
    meta_title = models.CharField(max_length=70, blank=True)
    meta_description = models.CharField(max_length=170, blank=True)
    canonical = models.URLField(blank=True)
    robots = models.CharField(max_length=40, blank=True, help_text="e.g. 'noindex, follow'")
    og_image = models.ImageField(upload_to="seo/", blank=True)
    schema_json = models.JSONField(null=True, blank=True)

    class Meta:
        verbose_name = "SEO override"

    def __str__(self):
        return self.path


class Redirect(TimeStampedModel):
    """Old-site URL map; served as 301/302 when a request would otherwise 404."""

    old_path = models.CharField(max_length=300, unique=True)
    new_path = models.CharField(max_length=300)
    status_code = models.PositiveSmallIntegerField(choices=[(301, "301 permanent"), (302, "302 temporary")],
                                                   default=301)
    hits = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.old_path} → {self.new_path}"


class SiteSetting(models.Model):
    """Singleton: contact details and scripts editable without deployment."""

    site_name = models.CharField(max_length=80, default="NCR Deal")
    tagline = models.CharField(max_length=160, default="Verified property search across Delhi NCR")
    logo = models.ImageField(upload_to="site/", blank=True)
    phone = models.CharField(max_length=20, default="+91 00000 00000", help_text="Display format")
    phone_link = models.CharField(max_length=20, default="+910000000000", help_text="tel: value")
    whatsapp = models.CharField(max_length=15, default="910000000000", help_text="Digits only, with 91")
    email = models.EmailField(default="hello@ncrdeal.com")
    address = models.CharField(max_length=255, default="Office address to be confirmed, Delhi NCR")
    opening_hours = models.CharField(max_length=100, default="Mo-Sa 10:00-19:00")
    rera_number = models.CharField(max_length=60, blank=True, help_text="Shown in the footer if NCR Deal is registered")
    facebook = models.URLField(blank=True)
    instagram = models.URLField(blank=True)
    youtube = models.URLField(blank=True)
    linkedin = models.URLField(blank=True)
    x_twitter = models.URLField("X / Twitter", blank=True)
    ga4_id = models.CharField(max_length=20, blank=True)
    header_scripts = models.TextField(blank=True, help_text="Trusted HTML injected into <head>")
    footer_scripts = models.TextField(blank=True)
    robots_txt = models.TextField(blank=True, help_text="Leave blank for the default rules")
    disclaimer = models.TextField(blank=True, default=(
        "NCR Deal is a listing platform. Information is provided by listers and should be verified "
        "independently before any transaction."))

    class Meta:
        verbose_name = "site settings"
        verbose_name_plural = "site settings"

    def __str__(self):
        return "Site settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)
        cache.delete("site_settings")

    @classmethod
    def load(cls):
        obj = cache.get("site_settings")
        if obj is None:
            obj, _ = cls.objects.get_or_create(pk=1)
            cache.set("site_settings", obj, 300)
        return obj
