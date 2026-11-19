from django import forms
from django.contrib.auth import get_user_model

from apps.core.forms import BootstrapMixin, HoneypotMixin, PhoneField

from .models import Enquiry, Lead, LeadActivity

CONSENT_LABEL = ("I agree to be contacted by NCR Deal and the lister about this enquiry, "
                 "as described in the privacy policy.")


class EnquiryForm(BootstrapMixin, HoneypotMixin, forms.Form):
    """Name + mobile are the only required fields; no forced login (tab 02)."""

    TYPE_CHOICES = [
        (Enquiry.EnquiryType.CONTACT_LISTER, "Ask a question"),
        (Enquiry.EnquiryType.CALLBACK, "Get a callback"),
        (Enquiry.EnquiryType.SITE_VISIT, "Schedule a site visit"),
    ]

    name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={"autocomplete": "name"}))
    phone = PhoneField()
    email = forms.EmailField(required=False, widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    enquiry_type = forms.ChoiceField(choices=TYPE_CHOICES, initial=Enquiry.EnquiryType.CONTACT_LISTER,
                                     label="I want to")
    preferred_date = forms.DateField(required=False, label="Preferred visit date",
                                     widget=forms.DateInput(attrs={"type": "date"}))
    message = forms.CharField(required=False, max_length=1500, widget=forms.Textarea(attrs={"rows": 3}))
    consent = forms.BooleanField(label=CONSENT_LABEL,
                                 error_messages={"required": "Please accept to continue."})


class QuickLeadForm(BootstrapMixin, HoneypotMixin, forms.Form):
    """Number reveal and brochure download: name + mobile."""

    name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={"autocomplete": "name"}))
    phone = PhoneField()
    consent = forms.BooleanField(label=CONSENT_LABEL, error_messages={"required": "Please accept to continue."})


class ContactForm(BootstrapMixin, HoneypotMixin, forms.Form):
    REASONS = [
        (Enquiry.EnquiryType.GENERAL, "General question"),
        (Enquiry.EnquiryType.LIST_PROPERTY, "I want to list a property"),
        (Enquiry.EnquiryType.HOME_LOAN, "Home loan help"),
        (Enquiry.EnquiryType.CALLBACK, "Request a callback"),
    ]
    name = forms.CharField(max_length=100)
    phone = PhoneField()
    email = forms.EmailField(required=False)
    enquiry_type = forms.ChoiceField(choices=REASONS, label="Reason")
    message = forms.CharField(max_length=2000, widget=forms.Textarea(attrs={"rows": 4}))
    consent = forms.BooleanField(label=CONSENT_LABEL, error_messages={"required": "Please accept to continue."})


class LeadUpdateForm(BootstrapMixin, forms.ModelForm):
    note = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 2}), label="Add a note")
    activity_type = forms.ChoiceField(choices=LeadActivity.ActivityType.choices[:5], initial="note",
                                      label="Activity")

    class Meta:
        model = Lead
        fields = ["status", "priority", "assigned_to", "next_follow_up", "budget_min", "budget_max", "lost_reason"]
        widgets = {"next_follow_up": forms.DateTimeInput(attrs={"type": "datetime-local"},
                                                         format="%Y-%m-%dT%H:%M")}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        User = get_user_model()
        self.fields["next_follow_up"].input_formats = ["%Y-%m-%dT%H:%M"]
        if user is not None and user.is_site_admin:
            self.fields["assigned_to"].queryset = User.objects.filter(
                is_active=True, role__in=[User.Role.STAFF, User.Role.ADMIN, User.Role.AGENT])
        else:
            del self.fields["assigned_to"]
