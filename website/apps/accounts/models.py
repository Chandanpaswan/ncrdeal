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
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra)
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
        BUYER = "buyer", "Buyer / Tenant"
        OWNER = "owner", "Owner"
        AGENT = "agent", "Agent / Broker"
        BUILDER = "builder", "Builder / Developer"
        STAFF = "staff", "NCR Deal Staff"
        ADMIN = "admin", "Admin"

    username = None
    email = models.EmailField("email address", unique=True)
    phone = models.CharField(max_length=15, unique=True, null=True, blank=True)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.BUYER, db_index=True)
    is_phone_verified = models.BooleanField(default=False)
    is_email_verified = models.BooleanField(default=False)
    avatar = models.ImageField(upload_to="avatars/", blank=True)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)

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
        return self.role in (self.Role.OWNER, self.Role.AGENT, self.Role.BUILDER)

    @property
    def is_team(self):
        return self.is_staff or self.role in (self.Role.STAFF, self.Role.ADMIN)

    @property
    def is_site_admin(self):
        return self.is_superuser or self.role == self.Role.ADMIN

    @property
    def dashboard_label(self):
        if self.is_site_admin:
            return "Admin dashboard"
        if self.is_team:
            return "Staff dashboard"
        return f"{self.get_role_display().split(' /')[0]} dashboard"

    @property
    def can_post_property(self):
        return self.is_lister or self.is_team

    @property
    def initials(self):
        n = self.display_name
        parts = n.split()
        return (parts[0][0] + (parts[1][0] if len(parts) > 1 else "")).upper()


class Profile(TimeStampedModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    company_name = models.CharField(max_length=150, blank=True)
    logo = models.ImageField(upload_to="profiles/", blank=True)
    rera_number = models.CharField(max_length=60, blank=True)
    bio = models.TextField(blank=True)
    address = models.CharField(max_length=255, blank=True)
    city = models.ForeignKey("locations.City", null=True, blank=True, on_delete=models.SET_NULL)
    localities_served = models.ManyToManyField("locations.Locality", blank=True)
    whatsapp = models.CharField(max_length=15, blank=True)
    website = models.URLField(blank=True)
    is_verified = models.BooleanField(default=False, help_text="Set by admin after RERA/KYC check")
    slug = models.SlugField(max_length=160, unique=True, null=True, blank=True)
    email_on_lead = models.BooleanField(default=True)
    email_newsletter = models.BooleanField(default=False)

    def __str__(self):
        return self.company_name or str(self.user)

    @property
    def public_name(self):
        return self.company_name or self.user.display_name

    def save(self, *args, **kwargs):
        if not self.slug and self.user.role in ("agent", "builder") and self.user_id:
            self.slug = unique_slug(self, self.company_name or self.user.display_name, max_length=160)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        if self.slug and self.user.role == "agent":
            return reverse("properties:agent_profile", args=[self.slug])
        return ""


class OTPCode(models.Model):
    class Purpose(models.TextChoices):
        LOGIN = "login", "Login / register"
        RESET = "reset", "Reset"
        CHANGE = "change", "Change phone"

    phone = models.CharField(max_length=15, db_index=True)
    code_hash = models.CharField(max_length=128)
    purpose = models.CharField(max_length=10, choices=Purpose.choices, default=Purpose.LOGIN)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    is_used = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
