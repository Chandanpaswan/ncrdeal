"""Custom user, lister profile and OTP codes (tab 04 · accounts app)."""
from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.urls import reverse

from apps.core.models import TimeStampedModel
from apps.core.utils import unique_slug


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra):
        if not email:
            raise ValueError("Email is required")
        user = self.model(email=self.normalize_email(email).lower(), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.update(is_staff=True, is_superuser=True, role=User.Role.ADMIN)
        return self._create_user(email, password, **extra)


class User(AbstractUser):
    class Role(models.TextChoices):
        BUYER = "buyer", "Buyer / tenant"
        OWNER = "owner", "Owner"
        AGENT = "agent", "Agent / broker"
        BUILDER = "builder", "Builder / developer"
        STAFF = "staff", "NCR Deal staff"
        ADMIN = "admin", "Admin"

    LISTER_ROLES = (Role.OWNER, Role.AGENT, Role.BUILDER)
    TEAM_ROLES = (Role.STAFF, Role.ADMIN)

    username = None
    email = models.EmailField("email address", unique=True)
    phone = models.CharField(max_length=15, unique=True, null=True, blank=True, help_text="10-digit Indian mobile")
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.BUYER, db_index=True)
    is_phone_verified = models.BooleanField(default=False)
    is_email_verified = models.BooleanField(default=False)
    avatar = models.ImageField(upload_to="avatars/%Y/%m/", blank=True)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)
    email_alerts = models.BooleanField(default=True, help_text="Receive saved-search and price-drop emails")

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    def __str__(self):
        return self.get_full_name() or self.email

    @property
    def display_name(self):
        return self.get_full_name() or self.email.split("@")[0]

    @property
    def is_lister(self):
        return self.role in self.LISTER_ROLES or self.is_team

    @property
    def is_team(self):
        return self.is_staff or self.role in self.TEAM_ROLES

    @property
    def is_site_admin(self):
        return self.is_superuser or self.role == self.Role.ADMIN

    @property
    def masked_phone(self):
        return f"{self.phone[:2]}******{self.phone[-2:]}" if self.phone else ""


class Profile(TimeStampedModel):
    """Public lister details (agents, builders) and contact preferences."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    company_name = models.CharField(max_length=150, blank=True)
    rera_number = models.CharField("RERA number", max_length=60, blank=True)
    bio = models.TextField(blank=True)
    address = models.CharField(max_length=255, blank=True)
    city = models.ForeignKey("locations.City", null=True, blank=True, on_delete=models.SET_NULL)
    localities_served = models.ManyToManyField("locations.Locality", blank=True)
    whatsapp = models.CharField(max_length=15, blank=True)
    website = models.URLField(blank=True)
    logo = models.ImageField(upload_to="profiles/%Y/%m/", blank=True)
    is_verified = models.BooleanField(default=False, help_text="Set by admin after RERA / KYC check")
    slug = models.SlugField(max_length=170, unique=True, blank=True)
    lead_email_alerts = models.BooleanField(default=True)

    def __str__(self):
        return self.public_name

    @property
    def public_name(self):
        return self.company_name or self.user.display_name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.company_name or self.user.display_name, max_length=160)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("agent_detail", args=[self.slug])


class OTPCode(models.Model):
    class Purpose(models.TextChoices):
        LOGIN = "login", "Login / register"
        RESET = "reset", "Password reset"
        CHANGE = "change", "Change phone"

    phone = models.CharField(max_length=15, db_index=True)
    code_hash = models.CharField(max_length=128)
    purpose = models.CharField(max_length=10, choices=Purpose.choices, default=Purpose.LOGIN)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    is_used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"OTP for {self.phone} ({self.purpose})"
