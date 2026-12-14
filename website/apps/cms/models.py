from django.core.cache import cache
from django.db import models
from django.urls import reverse
from django.utils import timezone

from apps.core.models import SEOModel, TimeStampedModel


class Page(TimeStampedModel, SEOModel):
    class Template(models.TextChoices):
        DEFAULT = "default", "Default"
        LEGAL = "legal", "Legal (narrow, with date)"

    title = models.CharField(max_length=150)
    slug = models.SlugField(unique=True)
    intro = models.CharField(max_length=300, blank=True)
    content = models.TextField(help_text="HTML")
    template = models.CharField(max_length=10, choices=Template.choices, default=Template.DEFAULT)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.title

    NAMED = {"about": "cms:about", "careers": "cms:careers", "privacy-policy": "cms:privacy",
             "terms": "cms:terms", "disclaimer": "cms:disclaimer"}

    def get_absolute_url(self):
        if self.slug in self.NAMED:
            return reverse(self.NAMED[self.slug])
        return reverse("cms:page", args=[self.slug])


class Banner(TimeStampedModel):
    class Position(models.TextChoices):
        HOME_HERO = "home_hero", "Home hero"
        HOME_STRIP = "home_strip", "Home promo strip"
        SIDEBAR = "sidebar", "Sidebar"

    title = models.CharField(max_length=150)
    subtitle = models.CharField(max_length=250, blank=True)
    image = models.ImageField(upload_to="banners/", blank=True)
    mobile_image = models.ImageField(upload_to="banners/", blank=True)
    link = models.CharField(max_length=255, blank=True)
    link_text = models.CharField(max_length=40, blank=True)
    position = models.CharField(max_length=12, choices=Position.choices, default=Position.HOME_STRIP)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return self.title

    @classmethod
    def current(cls, position):
        today = timezone.localdate()
        return cls.objects.filter(is_active=True, position=position).filter(
            models.Q(start_date__isnull=True) | models.Q(start_date__lte=today),
            models.Q(end_date__isnull=True) | models.Q(end_date__gte=today),
        )


class FAQ(TimeStampedModel):
    question = models.CharField(max_length=255)
    answer = models.TextField()
    category = models.CharField(max_length=60, blank=True, help_text="Buying, Renting, Listing, Account…")
    locality = models.ForeignKey("locations.Locality", null=True, blank=True, on_delete=models.CASCADE, related_name="faqs")
    city = models.ForeignKey("locations.City", null=True, blank=True, on_delete=models.CASCADE, related_name="faqs")
    project = models.ForeignKey("projects.Project", null=True, blank=True, on_delete=models.CASCADE, related_name="faqs")
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "FAQ"

    def __str__(self):
        return self.question


class Testimonial(TimeStampedModel):
    name = models.CharField(max_length=80)
    photo = models.ImageField(upload_to="testimonials/", blank=True)
    city = models.CharField(max_length=80, blank=True)
    role = models.CharField(max_length=80, blank=True, help_text="Bought a 3 BHK, Owner…")
    rating = models.PositiveSmallIntegerField(default=5)
    text = models.TextField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class SEOMeta(TimeStampedModel):
    path = models.CharField(max_length=255, unique=True, help_text="URL path, e.g. /noida/sector-150/")
    meta_title = models.CharField(max_length=70, blank=True)
    meta_description = models.CharField(max_length=170, blank=True)
    canonical = models.CharField(max_length=255, blank=True)
    robots = models.CharField(max_length=40, blank=True, help_text="e.g. noindex, follow")
    og_image = models.ImageField(upload_to="seo/", blank=True)
    schema_json = models.TextField(blank=True, help_text="Extra JSON-LD")

    class Meta:
        verbose_name = "SEO override"

    def __str__(self):
        return self.path


class Redirect(TimeStampedModel):
    old_path = models.CharField(max_length=255, unique=True)
    new_path = models.CharField(max_length=255)
    status_code = models.PositiveSmallIntegerField(choices=[(301, "301 Permanent"), (302, "302 Temporary")], default=301)
    hits = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.old_path} → {self.new_path}"


class SiteSetting(TimeStampedModel):
    site_name = models.CharField(max_length=80, default="NCR Deal")
    tagline = models.CharField(max_length=120, default="Delhi NCR Real Estate")
    phone = models.CharField(max_length=20, default="+91 00000 00000")
    whatsapp = models.CharField(max_length=15, default="910000000000", help_text="Digits with country code, no +")
    email = models.EmailField(default="hello@ncrdeal.com")
    address = models.CharField(max_length=255, default="Office address, Sector 00, Noida, Uttar Pradesh 201301")
    opening_hours = models.CharField(max_length=80, default="Mo-Sa 10:00-19:00")
    rera_number = models.CharField(max_length=80, blank=True)
    facebook = models.URLField(blank=True)
    instagram = models.URLField(blank=True)
    linkedin = models.URLField(blank=True)
    youtube = models.URLField(blank=True)
    x_twitter = models.URLField(blank=True)
    ga4_id = models.CharField(max_length=30, blank=True)
    header_scripts = models.TextField(blank=True)
    footer_scripts = models.TextField(blank=True)
    robots_txt = models.TextField(blank=True, help_text="Leave blank for the default robots.txt")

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

    @property
    def phone_digits(self):
        return "".join(c for c in self.phone if c.isdigit() or c == "+")
