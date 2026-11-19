"""Enquiries and the sales pipeline (tab 04 · leads app)."""
import builtins
from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel


class Enquiry(TimeStampedModel):
    """Every contact attempt from the site."""

    class EnquiryType(models.TextChoices):
        CONTACT_LISTER = "contact_lister", "Contact lister"
        SITE_VISIT = "site_visit", "Schedule site visit"
        BROCHURE = "brochure", "Brochure download"
        CALLBACK = "callback", "Get callback"
        NUMBER_REVEAL = "number_reveal", "View phone number"
        GENERAL = "general", "General question"
        HOME_LOAN = "home_loan", "Home loan"
        LIST_PROPERTY = "list_property", "List my property"

    class Source(models.TextChoices):
        PROPERTY_PAGE = "property_page", "Property page"
        PROJECT_PAGE = "project_page", "Project page"
        CONTACT_PAGE = "contact_page", "Contact page"
        WHATSAPP_CLICK = "whatsapp_click", "WhatsApp click"
        CALL_CLICK = "call_click", "Call click"
        POPUP = "popup", "Popup"
        HOME_PAGE = "home_page", "Home page"
        TOOLS = "tools", "Tools"

    property = models.ForeignKey("properties.Property", null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="enquiries")
    project = models.ForeignKey("projects.Project", null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="enquiries")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                             related_name="enquiries")
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    email = models.EmailField(blank=True)
    message = models.TextField(blank=True)
    enquiry_type = models.CharField(max_length=15, choices=EnquiryType.choices, default=EnquiryType.CONTACT_LISTER)
    source = models.CharField(max_length=15, choices=Source.choices, default=Source.PROPERTY_PAGE)
    source_url = models.CharField(max_length=500, blank=True)
    preferred_date = models.DateField(null=True, blank=True)
    utm_source = models.CharField(max_length=100, blank=True)
    utm_medium = models.CharField(max_length=100, blank=True)
    utm_campaign = models.CharField(max_length=100, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=300, blank=True)
    consent = models.BooleanField(default=False, help_text="DPDP Act consent")
    is_duplicate = models.BooleanField(default=False, help_text="Same phone + item within 24 hours")

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "enquiries"

    def __str__(self):
        return f"{self.name} ({self.phone}) — {self.get_enquiry_type_display()}"

    @builtins.property
    def subject(self):
        return self.property or self.project


class Lead(TimeStampedModel):
    class Status(models.TextChoices):
        NEW = "new", "New"
        CONTACTED = "contacted", "Contacted"
        INTERESTED = "interested", "Interested"
        SITE_VISIT_SCHEDULED = "site_visit_scheduled", "Site visit scheduled"
        SITE_VISIT_DONE = "site_visit_done", "Site visit done"
        NEGOTIATION = "negotiation", "Negotiation"
        WON = "won", "Won"
        LOST = "lost", "Lost"
        JUNK = "junk", "Junk"

    class Priority(models.TextChoices):
        HOT = "hot", "Hot"
        WARM = "warm", "Warm"
        COLD = "cold", "Cold"

    PIPELINE = [Status.NEW, Status.CONTACTED, Status.SITE_VISIT_SCHEDULED, Status.NEGOTIATION, Status.WON, Status.LOST]

    enquiry = models.OneToOneField(Enquiry, on_delete=models.CASCADE, related_name="lead")
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="assigned_leads")
    status = models.CharField(max_length=22, choices=Status.choices, default=Status.NEW, db_index=True)
    priority = models.CharField(max_length=5, choices=Priority.choices, default=Priority.WARM)
    budget_min = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    budget_max = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    next_follow_up = models.DateTimeField(null=True, blank=True)
    lost_reason = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True, help_text="Soft delete")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Lead #{self.pk} — {self.enquiry.name}"

    @property
    def is_overdue(self):
        return bool(self.next_follow_up and self.next_follow_up < timezone.now()
                    and self.status not in (self.Status.WON, self.Status.LOST, self.Status.JUNK))


class LeadActivity(models.Model):
    class ActivityType(models.TextChoices):
        CALL = "call", "Call"
        NOTE = "note", "Note"
        EMAIL = "email", "Email"
        WHATSAPP = "whatsapp", "WhatsApp"
        VISIT = "visit", "Site visit"
        STATUS_CHANGE = "status_change", "Status change"
        ASSIGNMENT = "assignment", "Assignment"

    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="activities")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    activity_type = models.CharField(max_length=15, choices=ActivityType.choices, default=ActivityType.NOTE)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "lead activities"


class ContactClick(models.Model):
    """Anonymous call / WhatsApp button clicks, counted toward the lead-generation goal (tab 00)."""

    class Channel(models.TextChoices):
        CALL = "call", "Call"
        WHATSAPP = "whatsapp", "WhatsApp"

    channel = models.CharField(max_length=10, choices=Channel.choices)
    property = models.ForeignKey("properties.Property", null=True, blank=True, on_delete=models.SET_NULL)
    project = models.ForeignKey("projects.Project", null=True, blank=True, on_delete=models.SET_NULL)
    page_url = models.CharField(max_length=500, blank=True)
    ip_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
