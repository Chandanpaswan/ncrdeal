"""Enquiry → Lead pipeline (tab 05 · Leads and enquiries)."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.core.utils import client_ip, ip_hash
from apps.notifications.services import notify, send_email, team_emails

from .models import ContactClick, Enquiry, Lead, LeadActivity


def _next_staff_member():
    """Round-robin among active staff members."""
    User = get_user_model()
    staff = list(User.objects.filter(is_active=True, role=User.Role.STAFF).order_by("pk").values_list("pk", flat=True))
    if not staff:
        return None
    idx = (cache.get("lead_rr_index", -1) + 1) % len(staff)
    cache.set("lead_rr_index", idx, None)
    return User.objects.get(pk=staff[idx])


def _assignee_for(enquiry):
    item = enquiry.property
    User = get_user_model()
    if item is not None and item.lister.role == User.Role.AGENT:
        return item.lister
    return _next_staff_member()


def create_enquiry(request, *, name, phone, email="", message="", enquiry_type=Enquiry.EnquiryType.CONTACT_LISTER,
                   source=Enquiry.Source.PROPERTY_PAGE, property=None, project=None, consent=False,
                   preferred_date=None):
    """Save an enquiry, create (or skip for duplicates) its lead and send notifications."""
    since = timezone.now() - timedelta(hours=24)
    duplicate = Enquiry.objects.filter(phone=phone, property=property, project=project,
                                       created_at__gte=since).exists()
    with transaction.atomic():
        enquiry = Enquiry.objects.create(
            property=property, project=project,
            user=request.user if request.user.is_authenticated else None,
            name=name.strip(), phone=phone, email=email.strip(), message=message.strip(),
            enquiry_type=enquiry_type, source=source, preferred_date=preferred_date,
            source_url=request.META.get("HTTP_REFERER", "")[:500],
            utm_source=request.GET.get("utm_source", "") or request.session.get("utm_source", ""),
            utm_medium=request.GET.get("utm_medium", "") or request.session.get("utm_medium", ""),
            utm_campaign=request.GET.get("utm_campaign", "") or request.session.get("utm_campaign", ""),
            ip_address=client_ip(request), user_agent=request.META.get("HTTP_USER_AGENT", "")[:300],
            consent=consent, is_duplicate=duplicate,
        )
        if duplicate:
            return enquiry
        if property is not None:
            type(property).objects.filter(pk=property.pk).update(enquiries_count=F("enquiries_count") + 1)
        lead = Lead.objects.create(enquiry=enquiry, assigned_to=_assignee_for(enquiry),
                                   priority=Lead.Priority.HOT if enquiry_type == Enquiry.EnquiryType.SITE_VISIT
                                   else Lead.Priority.WARM)
        if lead.assigned_to:
            LeadActivity.objects.create(lead=lead, activity_type=LeadActivity.ActivityType.ASSIGNMENT,
                                        note=f"Auto-assigned to {lead.assigned_to}")
    transaction.on_commit(lambda: _send_notifications(enquiry, lead))
    return enquiry


def _send_notifications(enquiry, lead):
    subject_item = enquiry.subject
    ctx = {"enquiry": enquiry, "item": subject_item, "lead": lead}
    title = f"New enquiry: {subject_item or enquiry.get_enquiry_type_display()}"
    if enquiry.property is not None:
        lister = enquiry.property.lister
        profile = getattr(lister, "profile", None)
        notify(lister, title, f"{enquiry.name} ({enquiry.phone}) — {enquiry.get_enquiry_type_display()}",
               "/dashboard/leads/", notif_type="lead",
               email_template="emails/new_enquiry.txt" if not profile or profile.lead_email_alerts else None,
               context=ctx)
    if lead.assigned_to and (enquiry.property is None or lead.assigned_to != enquiry.property.lister):
        notify(lead.assigned_to, "Lead assigned to you", str(enquiry), f"/dashboard/leads/{lead.pk}/",
               notif_type="lead_assigned")
    send_email(team_emails(), f"[NCR Deal] {title}", "emails/new_enquiry.txt", ctx)
    if enquiry.email:
        send_email(enquiry.email, "We received your enquiry — NCR Deal", "emails/enquiry_confirmation.txt", ctx)


def record_click(request, channel, property=None, project=None):
    return ContactClick.objects.create(channel=channel, property=property, project=project,
                                       page_url=request.META.get("HTTP_REFERER", "")[:500], ip_hash=ip_hash(request))


def leads_visible_to(user):
    """Object-level lead permissions (tab 06): admin all, staff assigned, listers own listings."""
    qs = Lead.objects.filter(is_active=True).select_related(
        "enquiry", "enquiry__property", "enquiry__project", "assigned_to")
    if user.is_site_admin:
        return qs
    if user.is_team:
        return qs.filter(assigned_to=user)
    return qs.filter(enquiry__property__lister=user)
