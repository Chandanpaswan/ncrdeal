import csv
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import get_user_model, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm, SetPasswordForm
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.forms import AccountForm, PublicProfileForm
from apps.favorites.models import SavedSearch
from apps.leads.forms import LeadUpdateForm
from apps.leads.models import ContactClick, Enquiry, Lead, LeadActivity
from apps.leads.services import leads_visible_to
from apps.locations.models import City
from apps.notifications.services import notify
from apps.properties.models import Property, PropertyReport, PropertyView

from .permissions import admin_required, lister_required, owns_listing_or_team, team_required

User = get_user_model()


def _page(request, qs, size=20):
    return Paginator(qs, size).get_page(request.GET.get("page"))


# --- Overview (role-aware) -------------------------------------------------
@login_required
def home(request):
    user = request.user
    since = timezone.now() - timedelta(days=30)
    if user.is_team:
        today = timezone.localdate()
        context = {
            "kpis": [
                ("Live listings", Property.objects.live().count(), "bi-house-check", "dashboard:properties"),
                ("Pending approval", Property.objects.filter(status="pending", is_deleted=False).count(),
                 "bi-hourglass-split", "dashboard:approvals"),
                ("New leads today", Lead.objects.filter(created_at__date=today).count(), "bi-person-lines-fill",
                 "dashboard:leads"),
                ("New users this week", User.objects.filter(date_joined__gte=timezone.now() - timedelta(days=7)).count(),
                 "bi-people", "dashboard:users" if user.is_site_admin else "dashboard:home"),
            ],
            "leads_by_source": list(Enquiry.objects.filter(created_at__gte=since).values("source")
                                    .annotate(n=Count("id")).order_by("-n")),
            "listings_by_city": list(Property.objects.live().values("city__name").annotate(n=Count("id")).order_by("-n")),
            "recent_leads": leads_visible_to(user)[:8],
            "overdue": leads_visible_to(user).filter(next_follow_up__lt=timezone.now())
                                             .exclude(status__in=["won", "lost", "junk"]).count(),
            "open_reports": PropertyReport.objects.filter(status="open").count(),
        }
        return render(request, "dashboard/admin_home.html", context)
    if user.is_lister:
        mine = user.listings.filter(is_deleted=False)
        views_30 = PropertyView.objects.filter(property__lister=user, viewed_at__gte=since).count()
        context = {
            "kpis": [
                ("Active listings", mine.filter(status="approved").count(), "bi-house-check", "dashboard:listings"),
                ("Pending approval", mine.filter(status="pending").count(), "bi-hourglass-split", "dashboard:listings"),
                ("Views (30 days)", views_30, "bi-eye", "dashboard:listings"),
                ("Leads (30 days)", Lead.objects.filter(enquiry__property__lister=user, created_at__gte=since).count(),
                 "bi-person-lines-fill", "dashboard:leads"),
            ],
            "expiring": mine.filter(status="approved", expires_at__lte=timezone.now() + timedelta(days=7)),
            "rejected": mine.filter(status="rejected"),
            "recent_leads": leads_visible_to(user)[:6],
        }
        return render(request, "dashboard/lister_home.html", context)
    context = {
        "kpis": [
            ("Saved properties", user.favorites.count(), "bi-heart", "dashboard:favorites"),
            ("Saved searches", user.saved_searches.count(), "bi-bookmark", "dashboard:saved_searches"),
            ("Enquiries sent", user.enquiries.count(), "bi-send", "dashboard:enquiries"),
            ("Recently viewed", user.viewed_properties.values("property").distinct().count(), "bi-clock-history",
             "dashboard:recent"),
        ],
        "favorites": user.favorites.select_related("property__city", "property__locality")
                                   .prefetch_related("property__images")[:4],
    }
    return render(request, "dashboard/buyer_home.html", context)


# --- Buyer ---------------------------------------------------------------
@login_required
def favorites(request):
    favs = request.user.favorites.select_related("property__city", "property__locality", "property__property_type",
                                                 "property__lister__profile").prefetch_related("property__images")
    return render(request, "dashboard/favorites.html", {"favorites": favs})


@login_required
def saved_searches(request):
    if request.method == "POST":
        search = get_object_or_404(SavedSearch, pk=request.POST.get("id"), user=request.user)
        if request.POST.get("action") == "delete":
            search.delete()
            messages.success(request, "Saved search deleted.")
        elif request.POST.get("alert_frequency") in SavedSearch.Frequency.values:
            search.alert_frequency = request.POST["alert_frequency"]
            search.save(update_fields=["alert_frequency"])
            messages.success(request, "Alert frequency updated.")
        return redirect("dashboard:saved_searches")
    return render(request, "dashboard/saved_searches.html", {
        "searches": request.user.saved_searches.all(), "frequencies": SavedSearch.Frequency.choices})


@login_required
def my_enquiries(request):
    qs = request.user.enquiries.select_related("property", "project", "lead")
    return render(request, "dashboard/my_enquiries.html", {"page_obj": _page(request, qs)})


@login_required
def recently_viewed(request):
    seen, items = set(), []
    for v in request.user.viewed_properties.select_related("property__city", "property__locality")[:100]:
        if v.property_id not in seen and v.property.status in Property.PUBLIC_STATUSES:
            seen.add(v.property_id)
            items.append(v)
        if len(items) >= 20:
            break
    return render(request, "dashboard/recent.html", {"views": items})


@login_required
def notifications(request):
    qs = request.user.notifications.all()
    if request.method == "POST":
        qs.filter(is_read=False).update(is_read=True)
        return redirect("dashboard:notifications")
    return render(request, "dashboard/notifications.html", {"page_obj": _page(request, qs)})


@login_required
def account_settings(request):
    user = request.user
    account_form = AccountForm(request.POST if request.POST.get("form") == "account" else None, instance=user,
                               prefix="acc")
    profile_form = PublicProfileForm(request.POST if request.POST.get("form") == "profile" else None,
                                     request.FILES or None, instance=user.profile, prefix="pro")
    PwdForm = PasswordChangeForm if user.has_usable_password() else SetPasswordForm
    password_form = PwdForm(user, request.POST if request.POST.get("form") == "password" else None)
    for f in password_form.fields.values():
        f.widget.attrs["class"] = "form-control"
    if request.method == "POST":
        which = request.POST.get("form")
        if which == "account" and account_form.is_valid():
            old_email = user.email
            account_form.save()
            if user.email != old_email:
                User.objects.filter(pk=user.pk).update(is_email_verified=False)
            messages.success(request, "Account details updated.")
            return redirect("dashboard:settings")
        if which == "profile" and user.is_lister and profile_form.is_valid():
            profile_form.save()
            messages.success(request, "Public profile updated.")
            return redirect("dashboard:settings")
        if which == "password" and password_form.is_valid():
            password_form.save()
            update_session_auth_hash(request, password_form.user)
            messages.success(request, "Password updated.")
            return redirect("dashboard:settings")
        if which == "role" and not user.is_team:
            role = request.POST.get("role")
            if role in (User.Role.BUYER, User.Role.OWNER, User.Role.AGENT, User.Role.BUILDER):
                user.role = role
                user.save(update_fields=["role"])
                messages.success(request, f"Account type changed to {user.get_role_display()}.")
            return redirect("dashboard:settings")
        if which == "delete":
            if request.POST.get("confirm") == "DELETE":
                _erase_account(user)
                logout(request)
                messages.info(request, "Your account and personal data have been deleted.")
                return redirect("core:home")
            messages.error(request, "Type DELETE to confirm account deletion.")
    return render(request, "dashboard/settings.html", {
        "account_form": account_form, "profile_form": profile_form, "password_form": password_form,
        "roles": [(User.Role.BUYER, "Buyer / tenant"), (User.Role.OWNER, "Owner"), (User.Role.AGENT, "Agent"),
                  (User.Role.BUILDER, "Builder")],
    })


def _erase_account(user):
    """DPDP right to erasure: anonymise the user and withdraw their listings."""
    user.listings.update(is_deleted=True)
    user.enquiries.update(user=None)
    user.favorites.all().delete()
    user.saved_searches.all().delete()
    user.notifications.all().delete()
    user.first_name, user.last_name = "Deleted", "user"
    user.email = f"deleted-{user.pk}@deleted.ncrdeal.invalid"
    user.phone = None
    user.is_active = False
    user.set_unusable_password()
    user.save()


# --- Lister ---------------------------------------------------------------
@lister_required
def listings(request):
    qs = request.user.listings.filter(is_deleted=False).select_related("city", "locality").prefetch_related("images")
    status = request.GET.get("status")
    if status in Property.Status.values:
        qs = qs.filter(status=status)
    return render(request, "dashboard/listings.html", {
        "page_obj": _page(request, qs.order_by("-updated_at")), "statuses": Property.Status.choices, "status": status})


@lister_required
@require_POST
def listing_action(request, pk, action):
    prop = get_object_or_404(Property, pk=pk, is_deleted=False)
    if not owns_listing_or_team(request.user, prop):
        raise PermissionDenied
    if action == "renew" and prop.status in (Property.Status.APPROVED, Property.Status.EXPIRED):
        prop.renew()
        messages.success(request, "Listing renewed for 90 days.")
    elif action == "close" and prop.status == Property.Status.APPROVED:
        prop.mark_closed()
        messages.success(request, f"Marked as {prop.get_status_display().lower()}.")
    elif action == "submit" and prop.status in (Property.Status.DRAFT, Property.Status.REJECTED):
        prop.status = Property.Status.PENDING
        prop.save()
        messages.success(request, "Submitted for review.")
    elif action == "delete":
        prop.is_deleted = True
        prop.save(update_fields=["is_deleted"])
        messages.success(request, "Listing deleted.")
    elif action == "duplicate":
        images = list(prop.images.all())
        amenities = list(prop.amenities.all())
        prop.pk = None
        prop.status = Property.Status.DRAFT
        prop.title = f"{prop.title} (copy)"
        prop.views_count = prop.enquiries_count = 0
        prop.published_at = prop.expires_at = prop.approved_by = None
        prop.is_featured = prop.is_verified = False
        prop.save()
        prop.amenities.set(amenities)
        messages.success(request, "Listing duplicated as a draft (photos are not copied).")
    else:
        messages.error(request, "That action is not available for this listing.")
    return redirect(request.POST.get("next") or "dashboard:listings")


@login_required
def leads(request):
    user = request.user
    if not (user.is_lister or user.is_team):
        raise PermissionDenied
    qs = leads_visible_to(user)
    f = request.GET
    if f.get("status") in Lead.Status.values:
        qs = qs.filter(status=f["status"])
    if f.get("source") in Enquiry.Source.values:
        qs = qs.filter(enquiry__source=f["source"])
    if f.get("q"):
        qs = qs.filter(Q(enquiry__name__icontains=f["q"]) | Q(enquiry__phone__icontains=f["q"]) |
                       Q(enquiry__property__title__icontains=f["q"]))
    if f.get("from"):
        qs = qs.filter(created_at__date__gte=f["from"])
    if f.get("to"):
        qs = qs.filter(created_at__date__lte=f["to"])
    if f.get("overdue"):
        qs = qs.filter(next_follow_up__lt=timezone.now()).exclude(status__in=["won", "lost", "junk"])
    if f.get("export") == "csv":
        return _export_leads(qs)
    if f.get("view") == "board":
        columns = [(s, Lead.Status(s).label, qs.filter(status=s)[:30]) for s in Lead.PIPELINE]
        return render(request, "dashboard/leads_board.html", {"columns": columns})
    return render(request, "dashboard/leads.html", {
        "page_obj": _page(request, qs), "statuses": Lead.Status.choices, "sources": Enquiry.Source.choices})


def _export_leads(qs):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="ncrdeal-leads-{timezone.localdate()}.csv"'
    response.write("﻿")  # Excel-friendly UTF-8 BOM
    writer = csv.writer(response)
    writer.writerow(["Lead ID", "Created", "Name", "Phone", "Email", "Type", "Source", "Property / project",
                     "Status", "Priority", "Assigned to", "Next follow-up", "Message"])
    for lead in qs[:10000]:
        e = lead.enquiry
        row = [lead.pk, timezone.localtime(lead.created_at).strftime("%Y-%m-%d %H:%M"), e.name, e.phone, e.email,
               e.get_enquiry_type_display(), e.get_source_display(), str(e.subject or ""), lead.get_status_display(),
               lead.get_priority_display(), str(lead.assigned_to or ""),
               timezone.localtime(lead.next_follow_up).strftime("%Y-%m-%d %H:%M") if lead.next_follow_up else "",
               e.message]
        writer.writerow([("'" + str(v)) if str(v)[:1] in ("=", "+", "-", "@") else v for v in row])
    return response


@login_required
def lead_detail(request, pk):
    lead = get_object_or_404(leads_visible_to(request.user), pk=pk)
    form = LeadUpdateForm(request.POST or None, instance=lead, user=request.user)
    if request.method == "POST" and form.is_valid():
        changed = form.changed_data
        old_status = Lead.objects.get(pk=lead.pk).get_status_display()
        lead = form.save()
        if "status" in changed:
            LeadActivity.objects.create(lead=lead, user=request.user, activity_type="status_change",
                                        note=f"{old_status} → {lead.get_status_display()}")
        if "assigned_to" in changed and lead.assigned_to:
            LeadActivity.objects.create(lead=lead, user=request.user, activity_type="assignment",
                                        note=f"Assigned to {lead.assigned_to}")
            notify(lead.assigned_to, "Lead assigned to you", str(lead.enquiry), f"/dashboard/leads/{lead.pk}/",
                   notif_type="lead_assigned")
        if form.cleaned_data.get("note"):
            LeadActivity.objects.create(lead=lead, user=request.user, activity_type=form.cleaned_data["activity_type"],
                                        note=form.cleaned_data["note"])
        messages.success(request, "Lead updated.")
        return redirect("dashboard:lead_detail", pk=lead.pk)
    return render(request, "dashboard/lead_detail.html", {
        "lead": lead, "form": form, "activities": lead.activities.select_related("user"),
        "other_enquiries": Enquiry.objects.filter(phone=lead.enquiry.phone).exclude(pk=lead.enquiry_id)[:10]})


# --- Admin / staff ----------------------------------------------------------
@team_required
def approvals(request):
    if request.method == "POST":
        ids = request.POST.getlist("ids") or [request.POST.get("id")]
        action = request.POST.get("action")
        props = Property.objects.filter(pk__in=[i for i in ids if i], status=Property.Status.PENDING)
        count = 0
        for prop in props:
            if action == "approve":
                prop.approve(request.user)
                notify(prop.lister, "Your listing is live", prop.title, prop.get_absolute_url(),
                       notif_type="listing_approved", email_template="emails/listing_approved.txt",
                       context={"property": prop})
            elif action == "reject":
                reason = request.POST.get("reason", "").strip() or "Please review the listing details and photos."
                prop.reject(request.user, reason)
                notify(prop.lister, "Your listing needs changes", f"{prop.title}: {reason}", "/dashboard/listings/",
                       notif_type="listing_rejected", email_template="emails/listing_rejected.txt",
                       context={"property": prop, "reason": reason})
            count += 1
        messages.success(request, f"{count} listing(s) {'approved' if action == 'approve' else 'rejected'}.")
        return redirect("dashboard:approvals")
    qs = (Property.objects.filter(status=Property.Status.PENDING, is_deleted=False)
          .select_related("city", "locality", "lister", "property_type").prefetch_related("images")
          .order_by("updated_at"))
    return render(request, "dashboard/approvals.html", {"page_obj": _page(request, qs)})


@team_required
def all_properties(request):
    qs = Property.objects.filter(is_deleted=False).select_related("city", "locality", "lister", "property_type")
    f = request.GET
    if f.get("status") in Property.Status.values:
        qs = qs.filter(status=f["status"])
    if f.get("city"):
        qs = qs.filter(city__slug=f["city"])
    if f.get("q"):
        qs = qs.filter(Q(title__icontains=f["q"]) | Q(lister__email__icontains=f["q"]) | Q(pk__iexact=f["q"]))
    if request.method == "POST":
        prop = get_object_or_404(Property, pk=request.POST.get("id"))
        field = request.POST.get("toggle")
        if field in ("is_featured", "is_verified"):
            setattr(prop, field, not getattr(prop, field))
            prop.save(update_fields=[field])
            messages.success(request, "Listing updated.")
        return redirect(request.get_full_path())
    return render(request, "dashboard/properties.html", {
        "page_obj": _page(request, qs.order_by("-updated_at")), "statuses": Property.Status.choices,
        "cities": City.objects.filter(is_active=True)})


@admin_required
def users(request):
    qs = User.objects.select_related("profile").order_by("-date_joined")
    if request.GET.get("role") in User.Role.values:
        qs = qs.filter(role=request.GET["role"])
    if request.GET.get("q"):
        q = request.GET["q"]
        qs = qs.filter(Q(email__icontains=q) | Q(phone__icontains=q) | Q(first_name__icontains=q) |
                       Q(profile__company_name__icontains=q))
    if request.method == "POST":
        target = get_object_or_404(User, pk=request.POST.get("id"))
        action = request.POST.get("action")
        if target == request.user:
            messages.error(request, "You cannot change your own account here.")
        elif action == "verify":
            target.profile.is_verified = not target.profile.is_verified
            target.profile.save(update_fields=["is_verified"])
            messages.success(request, "Verification updated.")
        elif action == "toggle_active":
            target.is_active = not target.is_active
            target.save(update_fields=["is_active"])
            messages.success(request, "Account " + ("activated." if target.is_active else "deactivated."))
        return redirect(request.get_full_path())
    return render(request, "dashboard/users.html", {"page_obj": _page(request, qs), "roles": User.Role.choices})


@team_required
def reported(request):
    if request.method == "POST":
        PropertyReport.objects.filter(pk=request.POST.get("id")).update(status=PropertyReport.Status.RESOLVED)
        messages.success(request, "Report resolved.")
        return redirect("dashboard:reported")
    qs = PropertyReport.objects.select_related("property", "reporter").order_by("status", "-created_at")
    return render(request, "dashboard/reported.html", {"page_obj": _page(request, qs)})


@team_required
def reports(request):
    since = timezone.now() - timedelta(days=int(request.GET.get("days", 30) or 30))
    leads_qs = Lead.objects.filter(created_at__gte=since)
    total = leads_qs.count()
    won = leads_qs.filter(status="won").count()
    return render(request, "dashboard/reports.html", {
        "days": request.GET.get("days", "30"),
        "total": total, "won": won, "conversion": round(won / total * 100, 1) if total else 0,
        "by_source": leads_qs.values("enquiry__source").annotate(n=Count("id")).order_by("-n"),
        "by_locality": leads_qs.values("enquiry__property__locality__name").annotate(n=Count("id")).order_by("-n")[:10],
        "by_staff": leads_qs.values("assigned_to__email").annotate(
            n=Count("id"), won=Count("id", filter=Q(status="won"))).order_by("-n"),
        "funnel": [(Lead.Status(s).label, leads_qs.filter(status=s).count()) for s in Lead.PIPELINE],
        "top_viewed": Property.objects.live().order_by("-views_count")[:10],
        "clicks": ContactClick.objects.filter(created_at__gte=since).values("channel").annotate(n=Count("id")),
        "signups": User.objects.filter(date_joined__gte=since).values("role").annotate(n=Count("id")),
        "listing_growth": Property.objects.filter(created_at__gte=since).count(),
    })
