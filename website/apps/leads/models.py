import builtins

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel


class Enquiry(TimeStampedModel):
    class Type(models.TextChoices):
        CONTACT = "contact_lister", "Contact lister"
        SITE_VISIT = "site_visit", "Schedule site visit"
        BROCHURE = "brochure", "Download brochure"
        CALLBACK = "callback", "Request callback"
        GENERAL = "general", "General enquiry"
        HOME_LOAN = "home_loan", "Home loan"
        NUMBER = "number_reveal", "View phone number"

    class Source(models.TextChoices):
        PROPERTY = "property_page", "Property page"
        PROJECT = "project_page", "Project page"
        CONTACT = "contact_page", "Contact page"
        WHATSAPP = "whatsapp_click", "WhatsApp click"
        CALL = "call_click", "Call click"
        POPUP = "popup", "Popup"
        HOME = "home_page", "Home page"
        TOOLS = "tools", "Tools"

    property = models.ForeignKey("properties.Property", null=True, blank=True, on_delete=models.SET_NULL, related_name="enquiries")
    project = models.ForeignKey("projects.Project", null=True, blank=True, on_delete=models.SET_NULL, related_name="enquiries")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="enquiries")
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    email = models.EmailField(blank=True)
    message = models.TextField(blank=True)
    enquiry_type = models.CharField(max_length=15, choices=Type.choices, default=Type.CONTACT)
    source = models.CharField(max_length=15, choices=Source.choices, default=Source.PROPERTY)
    utm_source = models.CharField(max_length=100, blank=True)
    utm_medium = models.CharField(max_length=100, blank=True)
    utm_campaign = models.CharField(max_length=100, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    consent = models.BooleanField(default=False)
    is_spam = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "enquiries"

    def __str__(self):
        return f"{self.name} ({self.phone})"

    @builtins.property
    def subject(self):
        if self.property_id:
            return self.property.title
        if self.project_id:
            return self.project.name
        return self.get_enquiry_type_display()

    @builtins.property
    def subject_url(self):
        if self.property_id:
            return self.property.get_absolute_url()
        if self.project_id:
            return self.project.get_absolute_url()
        return ""


class Lead(TimeStampedModel):
    class Status(models.TextChoices):
        NEW = "new", "New"
        CONTACTED = "contacted", "Contacted"
        INTERESTED = "interested", "Interested"
        VISIT_SCHEDULED = "site_visit_scheduled", "Site visit scheduled"
        VISIT_DONE = "site_visit_done", "Site visit done"
        NEGOTIATION = "negotiation", "Negotiation"
        WON = "won", "Won"
        LOST = "lost", "Lost"
        JUNK = "junk", "Junk"

    class Priority(models.TextChoices):
        HOT = "hot", "Hot"
        WARM = "warm", "Warm"
        COLD = "cold", "Cold"

    PIPELINE = [
        ("new", "New"),
        ("contacted", "Contacted"),
        ("site_visit", "Site visit"),
        ("negotiation", "Negotiation"),
        ("closed", "Won / Lost"),
    ]
    PIPELINE_MAP = {
        "new": ["new"],
        "contacted": ["contacted", "interested"],
        "site_visit": ["site_visit_scheduled", "site_visit_done"],
        "negotiation": ["negotiation"],
        "closed": ["won", "lost", "junk"],
    }

    enquiry = models.OneToOneField(Enquiry, on_delete=models.CASCADE, related_name="lead")
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="assigned_leads")
    status = models.CharField(max_length=22, choices=Status.choices, default=Status.NEW, db_index=True)
    priority = models.CharField(max_length=5, choices=Priority.choices, default=Priority.WARM)
    budget_min = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    budget_max = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    next_follow_up = models.DateTimeField(null=True, blank=True)
    lost_reason = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Lead #{self.pk} – {self.enquiry.name}"

    @property
    def is_overdue(self):
        return bool(self.next_follow_up and self.next_follow_up < timezone.now() and self.status not in ("won", "lost", "junk"))


class LeadActivity(models.Model):
    class Type(models.TextChoices):
        CALL = "call", "Call"
        NOTE = "note", "Note"
        EMAIL = "email", "Email"
        WHATSAPP = "whatsapp", "WhatsApp"
        VISIT = "visit", "Site visit"
        STATUS = "status_change", "Status change"

    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="activities")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    activity_type = models.CharField(max_length=15, choices=Type.choices, default=Type.NOTE)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "lead activities"
