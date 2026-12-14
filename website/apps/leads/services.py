from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import Count, F, Q
from django.utils import timezone

from apps.core.utils import client_ip
from apps.notifications.services import notify, send_email

from .models import Enquiry, Lead, LeadActivity

User = get_user_model()


def _next_staff():
    """Round-robin: the active staff member with the fewest open leads."""
    return (
        User.objects.filter(is_active=True)
        .filter(Q(role__in=["staff", "admin"]) | Q(is_staff=True))
        .annotate(open_leads=Count("assigned_leads", filter=~Q(assigned_leads__status__in=["won", "lost", "junk"])))
        .order_by("open_leads", "id")
        .first()
    )


def create_enquiry(request, *, name, phone, email="", message="", enquiry_type="contact_lister",
                   source="property_page", property=None, project=None, consent=True):
    """Save an enquiry, create its lead and notify people. Returns (enquiry, created)."""
    since = timezone.now() - timedelta(hours=24)
    dup = Enquiry.objects.filter(phone=phone, property=property, project=project, created_at__gte=since).first()
    if dup:
        return dup, False

    utm = request.session.get("utm", {}) if hasattr(request, "session") else {}
    enquiry = Enquiry.objects.create(
        property=property, project=project,
        user=request.user if request.user.is_authenticated else None,
        name=name.strip()[:100], phone=phone, email=email or "", message=message or "",
        enquiry_type=enquiry_type, source=source,
        utm_source=utm.get("utm_source", ""), utm_medium=utm.get("utm_medium", ""), utm_campaign=utm.get("utm_campaign", ""),
        ip_address=client_ip(request), user_agent=request.META.get("HTTP_USER_AGENT", "")[:255], consent=consent,
    )

    assignee = None
    if property and property.lister.role == "agent":
        assignee = property.lister
    if assignee is None:
        assignee = _next_staff()
    lead = Lead.objects.create(enquiry=enquiry, assigned_to=assignee,
                               priority="hot" if enquiry_type in ("site_visit", "number_reveal") else "warm")
    LeadActivity.objects.create(lead=lead, activity_type="note", note=f"Lead created from {enquiry.get_source_display()}.")

    if property:
        type(property).objects.filter(pk=property.pk).update(enquiries_count=F("enquiries_count") + 1)
        lister = property.lister
        notify(lister, "New enquiry on your listing", f"{enquiry.name} asked about {property.title}",
               "/dashboard/leads/", "enquiry")
        if getattr(getattr(lister, "profile", None), "email_on_lead", True):
            send_email(lister.email, f"New enquiry: {property.title}", "new_enquiry", {"enquiry": enquiry, "for_lister": True})
    if assignee and (not property or assignee != property.lister):
        notify(assignee, "New lead assigned", f"{enquiry.name} – {enquiry.subject}", f"/dashboard/admin/leads/{lead.pk}/", "lead")

    send_email(settings.ADMIN_NOTIFY_EMAIL, f"New lead: {enquiry.subject}", "new_enquiry", {"enquiry": enquiry})
    if enquiry.email:
        send_email(enquiry.email, "We received your enquiry – NCR Deal", "enquiry_confirmation", {"enquiry": enquiry})
    return enquiry, True
