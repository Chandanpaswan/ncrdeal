import csv
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm, SetPasswordForm
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.accounts.forms import AccountForm, PreferencesForm, PublicProfileForm
from apps.accounts.models import User
from apps.favorites.models import SavedSearch
from apps.leads.models import Enquiry, Lead, LeadActivity
from apps.locations.models import City
from apps.notifications.models import Notification
from apps.notifications.services import notify, send_email
from apps.projects.forms import ProjectForm
from apps.projects.models import Project
from apps.properties.models import Property, PropertyReport, PropertyType, PropertyView

from .decorators import admin_required, lister_required, role_required, team_required


def _page(request, qs, n=20):
    return Paginator(qs, n).get_page(request.GET.get("page"))


def _safe_next(request, default):
    nxt = request.POST.get("next")
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return nxt
    return default


def _team_users():
    return User.objects.filter(Q(role__in=["staff", "admin"]) | Q(is_staff=True), is_active=True)


# ======================= entry =======================

@login_required
def home(request):
    u = request.user
    if u.is_team:
        return admin_overview(request)
    if u.can_post_property:
        return lister_overview(request)
    return buyer_overview(request)


# ======================= buyer =======================

def _my_enquiries(u):
    q = Q(user=u)
    if u.phone:
        q |= Q(phone=u.phone)
    return Enquiry.objects.filter(q)


def buyer_overview(request):
    u = request.user
    viewed_ids = request.session.get("viewed", [])[:8]
    props = {p.pk: p for p in Property.objects.with_related().filter(pk__in=viewed_ids)}
    return render(request, "dashboard/buyer/overview.html", {
        "kpis": {
            "favorites": u.favorites.count(), "searches": u.saved_searches.count(),
            "enquiries": _my_enquiries(u).count(), "viewed": len(request.session.get("viewed", [])),
        },
        "recent": [props[i] for i in viewed_ids if i in props],
        "favorites": u.favorites.select_related("property__city", "property__locality", "property__property_type").prefetch_related("property__images")[:4],
        "section": "overview",
    })


@login_required
def favorites(request):
    favs = request.user.favorites.select_related("property__city", "property__locality", "property__property_type").prefetch_related("property__images")
    return render(request, "dashboard/buyer/favorites.html", {"favorites": favs, "section": "favorites"})


@login_required
def saved_searches(request):
    if request.method == "POST":
        s = get_object_or_404(SavedSearch, pk=request.POST.get("id"), user=request.user)
        if request.POST.get("action") == "delete":
            s.delete()
            messages.success(request, "Saved search deleted.")
        elif request.POST.get("alert_frequency") in dict(SavedSearch.Frequency.choices):
            s.alert_frequency = request.POST["alert_frequency"]
            s.save(update_fields=["alert_frequency"])
            messages.success(request, "Alert frequency updated.")
        return redirect("dashboard:saved_searches")
    return render(request, "dashboard/buyer/saved_searches.html", {
        "searches": request.user.saved_searches.all(), "frequencies": SavedSearch.Frequency.choices, "section": "searches"})


@login_required
def my_enquiries(request):
    qs = _my_enquiries(request.user).select_related("property", "project", "lead")
    return render(request, "dashboard/buyer/enquiries.html", {"page_obj": _page(request, qs), "section": "enquiries"})


@login_required
def recently_viewed(request):
    ids = request.session.get("viewed", [])[:20]
    props = {p.pk: p for p in Property.objects.with_related().filter(pk__in=ids)}
    return render(request, "dashboard/buyer/recent.html", {"properties": [props[i] for i in ids if i in props], "section": "recent"})


@login_required
def notifications(request):
    qs = request.user.notifications.all()
    if request.method == "POST":
        qs.filter(is_read=False).update(is_read=True)
        return redirect("dashboard:notifications")
    page = _page(request, qs)
    resp = render(request, "dashboard/notifications.html", {"page_obj": page, "section": "notifications"})
    Notification.objects.filter(pk__in=[n.pk for n in page.object_list], is_read=False).update(is_read=True)
    return resp


@login_required
def settings_view(request):
    u = request.user
    pw_class = PasswordChangeForm if u.has_usable_password() else SetPasswordForm
    account_form = AccountForm(instance=u, prefix="acc")
    pref_form = PreferencesForm(instance=u.profile, prefix="pref")
    pw_form = pw_class(u, prefix="pw")
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "account":
            account_form = AccountForm(request.POST, instance=u, prefix="acc")
            if account_form.is_valid():
                account_form.save()
                messages.success(request, "Profile updated.")
                return redirect("dashboard:settings")
        elif action == "prefs":
            pref_form = PreferencesForm(request.POST, instance=u.profile, prefix="pref")
            if pref_form.is_valid():
                pref_form.save()
                messages.success(request, "Preferences saved.")
                return redirect("dashboard:settings")
        elif action == "password":
            pw_form = pw_class(u, request.POST, prefix="pw")
            if pw_form.is_valid():
                pw_form.save()
                update_session_auth_hash(request, pw_form.user)
                messages.success(request, "Password updated.")
                return redirect("dashboard:settings")
        elif action == "delete":
            if request.POST.get("confirm") != "DELETE":
                messages.error(request, "Type DELETE to confirm account deletion.")
                return redirect("dashboard:settings")
            # DPDP Act right to erasure: anonymise personal data, take listings offline
            u.properties.exclude(status__in=["sold", "rented"]).update(status="expired")
            u.favorites.all().delete()
            u.saved_searches.all().delete()
            u.notifications.all().delete()
            u.is_active = False
            u.email = f"deleted-{u.pk}@deleted.invalid"
            u.phone = None
            u.first_name, u.last_name = "Deleted", "user"
            u.set_unusable_password()
            u.save()
            logout(request)
            messages.info(request, "Your account and personal data have been deleted.")
            return redirect("core:home")
    return render(request, "dashboard/settings.html", {
        "account_form": account_form, "pref_form": pref_form, "pw_form": pw_form, "section": "settings"})


# ======================= lister =======================

def lister_overview(request):
    u = request.user
    now = timezone.now()
    since = now - timedelta(days=30)
    mine = Property.objects.filter(lister=u)
    return render(request, "dashboard/lister/overview.html", {
        "kpis": {
            "active": mine.filter(status="approved").filter(Q(expires_at__isnull=True) | Q(expires_at__gt=now)).count(),
            "pending": mine.filter(status="pending").count(),
            "views": PropertyView.objects.filter(property__lister=u, viewed_at__gte=since).count(),
            "leads": Enquiry.objects.filter(property__lister=u, created_at__gte=since).count(),
        },
        "expiring": mine.filter(status="approved", expires_at__lte=now + timedelta(days=7), expires_at__gt=now),
        "recent_leads": Lead.objects.filter(enquiry__property__lister=u).select_related("enquiry", "enquiry__property")[:5],
        "rejected": mine.filter(status="rejected")[:3],
        "section": "overview",
    })


@lister_required
def listings(request):
    base = Property.objects.filter(lister=request.user)
    qs = base.select_related("city", "locality", "property_type").prefetch_related("images").order_by("-updated_at")
    status = request.GET.get("status")
    if status:
        qs = qs.filter(status=status)
    counts = dict(base.values_list("status").annotate(n=Count("id")))
    return render(request, "dashboard/lister/listings.html", {
        "page_obj": _page(request, qs), "status": status, "counts": counts, "total": base.count(),
        "statuses": Property.Status.choices, "section": "listings"})


@lister_required
@require_POST
def listing_action(request, pk):
    u = request.user
    prop = get_object_or_404(Property, pk=pk) if u.is_team else get_object_or_404(Property, pk=pk, lister=u)
    action = request.POST.get("action")
    if action == "renew":
        prop.renew()
        messages.success(request, f"Renewed for another {settings.LISTING_EXPIRY_DAYS} days: {prop.title}")
    elif action in ("sold", "rented"):
        prop.status = action
        prop.closed_at = timezone.now()
        prop.save()
        messages.success(request, f"Marked as {action}. The page stays live with a label.")
    elif action == "duplicate":
        amenities = list(prop.amenities.all())
        prop.pk = None
        prop.status = "draft"
        prop.title = ""
        prop.views_count = prop.enquiries_count = 0
        prop.published_at = prop.expires_at = prop.closed_at = None
        prop.is_featured = prop.is_verified = False
        prop.save()
        prop.amenities.set(amenities)
        messages.success(request, "Copied as a new draft. Edit the details and submit.")
        return redirect("dashboard:listing_edit", pk=prop.pk)
    elif action == "delete":
        prop.delete()
        messages.success(request, "Listing deleted.")
    elif action == "submit" and prop.status in ("draft", "rejected"):
        prop.status = "pending"
        prop.save()
        messages.success(request, "Sent for approval.")
    return redirect(_safe_next(request, "dashboard:listings"))


def _lister_leads(user):
    return Lead.objects.filter(enquiry__property__lister=user).select_related("enquiry", "enquiry__property")


@lister_required
def lister_leads(request):
    qs = _lister_leads(request.user)
    if request.GET.get("status"):
        qs = qs.filter(status=request.GET["status"])
    if request.GET.get("export") == "csv":
        return _export_leads(qs, "my-leads.csv")
    return render(request, "dashboard/lister/leads.html", {"page_obj": _page(request, qs), "statuses": Lead.Status.choices, "section": "leads"})


@lister_required
@require_POST
def lister_lead_update(request, pk):
    lead = get_object_or_404(_lister_leads(request.user), pk=pk)
    _apply_lead_update(request, lead)
    return redirect(_safe_next(request, "dashboard:leads"))


@role_required("agent", "builder")
def public_profile(request):
    profile = request.user.profile
    form = PublicProfileForm(request.POST or None, request.FILES or None, instance=profile)
    form.fields["localities_served"].queryset = form.fields["localities_served"].queryset.select_related("city")
    for name, f in form.fields.items():
        f.widget.attrs.setdefault("class", "form-select" if name in ("city", "localities_served") else "form-control")
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Public profile saved.")
        return redirect("dashboard:profile")
    return render(request, "dashboard/lister/profile.html", {"form": form, "profile": profile, "section": "profile"})


@role_required("builder")
def builder_projects(request):
    builders = request.user.builders.all()
    projects = Project.objects.filter(builder__in=builders).select_related("city", "locality").prefetch_related("configurations")
    return render(request, "dashboard/lister/projects.html", {"projects": projects, "builders": builders, "section": "projects"})


@role_required("builder")
def builder_project_form(request, pk=None):
    builders = request.user.builders.all()
    if not builders.exists():
        messages.info(request, "Your account is not linked to a builder profile yet. Contact the NCR Deal team to link it.")
        return redirect("dashboard:projects")
    instance = get_object_or_404(Project, pk=pk, builder__in=builders) if pk else None
    form = ProjectForm(request.POST or None, request.FILES or None, instance=instance, builders=builders)
    if request.method == "POST" and form.is_valid():
        p = form.save(commit=False)
        p.is_approved = request.user.is_team
        p.save()
        form.save_m2m()
        send_email(settings.ADMIN_NOTIFY_EMAIL, f"Project submitted for approval: {p.name}", "project_pending", {"project": p})
        messages.success(request, "Project saved and sent for approval.")
        return redirect("dashboard:projects")
    return render(request, "dashboard/lister/project_form.html", {"form": form, "instance": instance, "section": "projects"})


# ======================= admin / team =======================

@team_required
def admin_overview(request):
    today = timezone.localdate()
    week = timezone.now() - timedelta(days=7)
    return render(request, "dashboard/admin/overview.html", {
        "kpis": {
            "live": Property.objects.available().count(),
            "pending": Property.objects.filter(status="pending").count(),
            "leads_today": Enquiry.objects.filter(created_at__date=today).count(),
            "users_week": User.objects.filter(date_joined__gte=week).count(),
        },
        "overdue": Lead.objects.filter(next_follow_up__lt=timezone.now()).exclude(status__in=["won", "lost", "junk"]).select_related("enquiry")[:5],
        "pending_list": Property.objects.filter(status="pending").select_related("city", "locality", "lister")[:5],
        "reports_open": PropertyReport.objects.filter(status="open").count(),
        "recent": LeadActivity.objects.select_related("lead__enquiry", "user")[:8],
        "section": "overview",
    })


@team_required
def approvals(request):
    if request.method == "POST":
        ids = [i for i in (request.POST.getlist("ids") or [request.POST.get("id")]) if i]
        action = request.POST.get("action")
        reason = request.POST.get("reason", "").strip()
        if action in ("reject", "changes") and not reason:
            messages.error(request, "Add a reason so the lister knows what to fix.")
            return redirect("dashboard:approvals")
        n = 0
        for p in Property.objects.filter(pk__in=ids, status="pending").select_related("lister"):
            if action == "approve":
                p.approve(request.user)
                notify(p.lister, "Your listing is live", p.title, p.get_absolute_url(), "approval")
                send_email(p.lister.email, f"Your listing is live: {p.title}", "listing_status", {"property": p, "approved": True})
            elif action in ("reject", "changes"):
                p.status = "rejected"
                p.rejection_reason = reason
                p.save()
                notify(p.lister, "Changes needed on your listing", reason, f"/dashboard/listings/{p.pk}/edit/", "rejection")
                send_email(p.lister.email, f"Changes needed: {p.title}", "listing_status", {"property": p, "approved": False})
            else:
                continue
            n += 1
        verb = "approved" if action == "approve" else "sent back to the lister"
        messages.success(request, f"{n} listing{'s' if n != 1 else ''} {verb}.")
        return redirect("dashboard:approvals")
    qs = (Property.objects.filter(status="pending")
          .select_related("city", "locality", "property_type", "lister", "lister__profile")
          .prefetch_related("images", "amenities").order_by("updated_at"))
    return render(request, "dashboard/admin/approvals.html", {"page_obj": _page(request, qs), "section": "approvals"})


@team_required
def all_properties(request):
    qs = Property.objects.select_related("city", "locality", "property_type", "lister").prefetch_related("images").order_by("-created_at")
    f = request.GET
    if f.get("q"):
        q = Q(title__icontains=f["q"]) | Q(lister__email__icontains=f["q"])
        if f["q"].isdigit():
            q |= Q(pk=int(f["q"]))
        qs = qs.filter(q)
    for key, field in (("status", "status"), ("city", "city__slug"), ("type", "property_type__slug"), ("listing_type", "listing_type")):
        if f.get(key):
            qs = qs.filter(**{field: f[key]})
    if f.get("featured"):
        qs = qs.filter(is_featured=True)
    if request.method == "POST":
        p = get_object_or_404(Property, pk=request.POST.get("id"))
        field = request.POST.get("toggle")
        if field in ("is_featured", "is_verified"):
            setattr(p, field, not getattr(p, field))
            p.save(update_fields=[field])
            label = "Featured" if field == "is_featured" else "Verified"
            messages.success(request, f"{label} {'on' if getattr(p, field) else 'off'}: {p.title}")
        return redirect(request.get_full_path())
    if f.get("export") == "csv":
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = 'attachment; filename="properties.csv"'
        w = csv.writer(resp)
        w.writerow(["ID", "Title", "Type", "Listing", "City", "Locality", "Price", "Status", "Lister", "Views", "Enquiries", "Created"])
        for p in qs[:10000]:
            w.writerow([p.pk, p.title, p.property_type.name, p.listing_type, p.city.name, p.locality.name, int(p.price),
                        p.status, p.lister.email, p.views_count, p.enquiries_count, p.created_at.date()])
        return resp
    return render(request, "dashboard/admin/properties.html", {
        "page_obj": _page(request, qs), "cities": City.objects.all(), "types": PropertyType.objects.all(),
        "statuses": Property.Status.choices, "section": "properties"})


def _apply_lead_update(request, lead):
    old = lead.status
    status = request.POST.get("status")
    if status in dict(Lead.Status.choices) and status != old:
        lead.status = status
        LeadActivity.objects.create(lead=lead, user=request.user, activity_type="status_change",
                                    note=f"Status: {dict(Lead.Status.choices)[old]} → {lead.get_status_display()}")
    if request.POST.get("priority") in dict(Lead.Priority.choices):
        lead.priority = request.POST["priority"]
    if "next_follow_up" in request.POST:
        raw = request.POST["next_follow_up"]
        dt = parse_datetime(raw) if raw else None
        if dt and timezone.is_naive(dt):
            dt = timezone.make_aware(dt)
        lead.next_follow_up = dt
    if lead.status == "lost" and "lost_reason" in request.POST:
        lead.lost_reason = request.POST.get("lost_reason", "")[:200]
    if request.user.is_team and request.POST.get("assigned_to"):
        new = _team_users().filter(pk=request.POST["assigned_to"]).first()
        if new and new != lead.assigned_to:
            lead.assigned_to = new
            notify(new, "Lead assigned to you", f"{lead.enquiry.name} – {lead.enquiry.subject}", f"/dashboard/admin/leads/{lead.pk}/", "lead")
    lead.save()
    note = request.POST.get("note", "").strip()
    if note:
        atype = request.POST.get("activity_type")
        LeadActivity.objects.create(lead=lead, user=request.user, note=note,
                                    activity_type=atype if atype in dict(LeadActivity.Type.choices) else "note")
    messages.success(request, "Lead updated.")


def _export_leads(qs, filename):
    resp = HttpResponse(content_type="text/csv")
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    w = csv.writer(resp)
    w.writerow(["Lead ID", "Date", "Name", "Phone", "Email", "Enquiry about", "Type", "Source", "Status", "Priority",
                "Assigned to", "Next follow-up", "Message", "UTM source", "UTM campaign"])
    for lead in qs[:20000]:
        e = lead.enquiry
        w.writerow([lead.pk, timezone.localtime(e.created_at).strftime("%Y-%m-%d %H:%M"), e.name, e.phone, e.email, e.subject,
                    e.get_enquiry_type_display(), e.get_source_display(), lead.get_status_display(), lead.get_priority_display(),
                    str(lead.assigned_to or ""), lead.next_follow_up or "", e.message, e.utm_source, e.utm_campaign])
    return resp


def _filtered_leads(request):
    qs = Lead.objects.select_related("enquiry", "enquiry__property", "enquiry__project", "assigned_to")
    f = request.GET
    if f.get("q"):
        qs = qs.filter(Q(enquiry__name__icontains=f["q"]) | Q(enquiry__phone__icontains=f["q"]) | Q(enquiry__email__icontains=f["q"]))
    for key, field in (("status", "status"), ("source", "enquiry__source"), ("assigned", "assigned_to_id"), ("priority", "priority")):
        if f.get(key):
            qs = qs.filter(**{field: f[key]})
    if f.get("from"):
        qs = qs.filter(created_at__date__gte=f["from"])
    if f.get("to"):
        qs = qs.filter(created_at__date__lte=f["to"])
    if f.get("overdue"):
        qs = qs.filter(next_follow_up__lt=timezone.now()).exclude(status__in=["won", "lost", "junk"])
    return qs


@team_required
def admin_leads(request):
    qs = _filtered_leads(request)
    if request.GET.get("export") == "csv":
        return _export_leads(qs, "ncrdeal-leads.csv")
    view = request.GET.get("view", "board")
    ctx = {"view": view, "statuses": Lead.Status.choices, "sources": Enquiry.Source.choices,
           "priorities": Lead.Priority.choices, "staff": _team_users(), "section": "leads"}
    if view == "board":
        ctx["columns"] = [
            {"key": key, "label": label, "items": list(qs.filter(status__in=Lead.PIPELINE_MAP[key])[:30]),
             "count": qs.filter(status__in=Lead.PIPELINE_MAP[key]).count()}
            for key, label in Lead.PIPELINE
        ]
    else:
        ctx["page_obj"] = _page(request, qs, 25)
    return render(request, "dashboard/admin/leads.html", ctx)


@team_required
def admin_lead_detail(request, pk):
    lead = get_object_or_404(Lead.objects.select_related("enquiry", "enquiry__property", "enquiry__project", "assigned_to"), pk=pk)
    if request.method == "POST":
        _apply_lead_update(request, lead)
        return redirect("dashboard:admin_lead", pk=lead.pk)
    return render(request, "dashboard/admin/lead_detail.html", {
        "lead": lead, "activities": lead.activities.select_related("user"), "statuses": Lead.Status.choices,
        "priorities": Lead.Priority.choices, "activity_types": LeadActivity.Type.choices, "staff": _team_users(),
        "other": Enquiry.objects.filter(phone=lead.enquiry.phone).exclude(pk=lead.enquiry_id).select_related("property", "project")[:10],
        "section": "leads"})


@admin_required
def admin_users(request):
    qs = User.objects.select_related("profile").order_by("-date_joined")
    f = request.GET
    if f.get("role"):
        qs = qs.filter(role=f["role"])
    if f.get("q"):
        qs = qs.filter(Q(email__icontains=f["q"]) | Q(phone__icontains=f["q"]) | Q(first_name__icontains=f["q"])
                       | Q(profile__company_name__icontains=f["q"]))
    if request.method == "POST":
        u = get_object_or_404(User, pk=request.POST.get("id"))
        action = request.POST.get("action")
        if action == "verify":
            u.profile.is_verified = not u.profile.is_verified
            u.profile.save(update_fields=["is_verified"])
            if u.profile.is_verified:
                notify(u, "Your profile is verified", "Your profile now shows the Verified badge.", "/dashboard/", "system")
        elif action == "toggle_active" and u != request.user and not u.is_superuser:
            u.is_active = not u.is_active
            u.save(update_fields=["is_active"])
        messages.success(request, f"Updated {u}.")
        return redirect(request.get_full_path())
    return render(request, "dashboard/admin/users.html", {
        "page_obj": _page(request, qs, 25), "roles": User.Role.choices,
        "counts": dict(User.objects.values_list("role").annotate(n=Count("id"))), "section": "users"})


@team_required
def admin_reports(request):
    if request.method == "POST":
        r = get_object_or_404(PropertyReport.objects.select_related("property"), pk=request.POST.get("id"))
        action = request.POST.get("action")
        if action == "resolve":
            r.status = "resolved"
            if request.POST.get("take_down"):
                r.property.status = "rejected"
                r.property.rejection_reason = f"Taken down after a user report: {r.get_reason_display()}"
                r.property.save()
        elif action == "dismiss":
            r.status = "dismissed"
        r.save()
        messages.success(request, "Report updated.")
        return redirect("dashboard:admin_reports")
    qs = PropertyReport.objects.select_related("property", "reporter").order_by("status", "-created_at")
    return render(request, "dashboard/admin/reports.html", {"page_obj": _page(request, qs), "section": "reports"})


@team_required
def admin_analytics(request):
    try:
        days = max(1, min(int(request.GET.get("days", 30)), 365))
    except ValueError:
        days = 30
    since = timezone.now() - timedelta(days=days)
    leads = Lead.objects.filter(created_at__gte=since)
    total = leads.count()
    funnel = [(label, leads.filter(status__in=keys).count()) for label, keys in (
        ("New", ["new"]), ("Contacted", ["contacted", "interested"]), ("Site visit", ["site_visit_scheduled", "site_visit_done"]),
        ("Negotiation", ["negotiation"]), ("Won", ["won"]), ("Lost / junk", ["lost", "junk"]))]
    return render(request, "dashboard/admin/analytics.html", {
        "total": total, "funnel": funnel, "days": days,
        "won_rate": round(100 * leads.filter(status="won").count() / total, 1) if total else 0,
        "by_locality": (Enquiry.objects.filter(created_at__gte=since, property__isnull=False)
                        .values("property__locality__name", "property__city__name").annotate(n=Count("id")).order_by("-n")[:10]),
        "by_staff": (leads.values("assigned_to__first_name", "assigned_to__last_name", "assigned_to__email")
                     .annotate(n=Count("id"), won=Count("id", filter=Q(status="won"))).order_by("-n")[:10]),
        "top_viewed": Property.objects.live().select_related("city", "locality").order_by("-views_count")[:10],
        "section": "analytics"})
