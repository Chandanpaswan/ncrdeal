from datetime import timedelta

from django.conf import settings
from django.contrib.auth import login
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.otp import OTPError, send_otp, verify_otp
from apps.core.utils import client_ip, emi, normalise_phone
from apps.favorites.models import Favorite, SavedSearch
from apps.leads.models import Enquiry, Lead, LeadActivity
from apps.leads.services import create_enquiry
from apps.locations.models import City, Locality
from apps.projects.models import Project
from apps.properties.images import to_webp, validate_photo
from apps.properties.models import Property, PropertyImage
from apps.properties.search import build_heading, filter_properties, params_from_querydict

from .serializers import (EnquirySerializer, LeadSerializer, PropertyDetailSerializer, PropertyListSerializer,
                          PropertyWriteSerializer)


class Paging(PageNumberPagination):
    page_size = 20
    max_page_size = 50
    page_size_query_param = "page_size"


class IsLister(permissions.BasePermission):
    message = "Only owners, agents and builders can post listings."

    def has_permission(self, request, view):
        return request.method in permissions.SAFE_METHODS or (request.user.is_authenticated and request.user.can_post_property)


class PropertyListCreate(generics.ListCreateAPIView):
    permission_classes = [IsLister]
    pagination_class = Paging

    def get_queryset(self):
        return filter_properties(params_from_querydict(self.request.GET))

    def get_serializer_class(self):
        return PropertyWriteSerializer if self.request.method == "POST" else PropertyListSerializer

    def perform_create(self, serializer):
        user = self.request.user
        serializer.save(lister=user, status="approved" if user.is_team else "pending")


class PropertyDetail(generics.RetrieveUpdateAPIView):
    queryset = Property.objects.with_related()
    http_method_names = ["get", "patch", "head", "options"]

    def get_serializer_class(self):
        return PropertyWriteSerializer if self.request.method == "PATCH" else PropertyDetailSerializer

    def get_object(self):
        obj = super().get_object()
        u = self.request.user
        owner = u.is_authenticated and (obj.lister_id == u.id or u.is_team)
        if self.request.method == "PATCH":
            if not owner:
                self.permission_denied(self.request, message="You can only edit your own listings.")
        elif not obj.is_live and not obj.is_closed and not owner:
            from django.http import Http404
            raise Http404
        return obj

    def perform_update(self, serializer):
        prop = serializer.save()
        if not self.request.user.is_team and prop.status == "approved":
            prop.status = "pending"
            prop.save(update_fields=["status"])


class PropertyImages(APIView):
    def post(self, request, pk):
        prop = get_object_or_404(Property, pk=pk)
        if not request.user.is_authenticated or (prop.lister_id != request.user.id and not request.user.is_team):
            return Response({"error": {"code": "forbidden", "message": "Not your listing.", "fields": {}}}, status=403)
        files = request.FILES.getlist("images")
        if prop.images.count() + len(files) > settings.MAX_PROPERTY_PHOTOS:
            return Response({"error": {"code": "limit", "message": f"Up to {settings.MAX_PROPERTY_PHOTOS} photos.", "fields": {}}}, status=400)
        saved = []
        for f in files:
            try:
                validate_photo(f)
            except Exception as e:
                return Response({"error": {"code": "invalid", "message": str(e.messages[0] if hasattr(e, 'messages') else e), "fields": {}}}, status=400)
            img = PropertyImage.objects.create(property=prop, image=to_webp(f), order=prop.images.count())
            saved.append({"id": img.id, "url": img.image.url})
        return Response({"images": saved}, status=201)


@api_view(["GET"])
def autocomplete(request):
    q = (request.GET.get("q") or "").strip()
    if len(q) < 2:
        return Response({"results": []})
    out = []
    for c in City.objects.filter(name__icontains=q, is_active=True)[:3]:
        out.append({"type": "city", "label": c.name, "sub": c.state.name, "slug": c.slug, "city": c.slug, "url": c.get_absolute_url()})
    for l in Locality.objects.filter(name__icontains=q, is_active=True).select_related("city")[:6]:
        out.append({"type": "locality", "label": l.name, "sub": l.city.name, "slug": l.slug, "city": l.city.slug, "url": l.get_absolute_url()})
    for p in Project.objects.public().filter(name__icontains=q).select_related("city", "locality")[:4]:
        out.append({"type": "project", "label": p.name, "sub": f"{p.locality.name}, {p.city.name}", "slug": p.slug, "city": p.city.slug, "url": p.get_absolute_url()})
    from apps.projects.models import Builder
    for b in Builder.objects.filter(name__icontains=q)[:2]:
        out.append({"type": "builder", "label": b.name, "sub": "Builder", "slug": b.slug, "url": b.get_absolute_url()})
    return Response({"results": out})


@api_view(["GET"])
def localities(request):
    qs = Locality.objects.filter(is_active=True)
    city = request.GET.get("city")
    if city:
        qs = qs.filter(Q(city__slug=city) | Q(city_id=city if city.isdigit() else None))
    return Response({"results": [{"id": l.id, "name": l.name, "slug": l.slug, "lat": l.latitude, "lng": l.longitude,
                                  "pincode": l.pincode} for l in qs.order_by("name")]})


@api_view(["GET"])
def projects(request):
    qs = Project.objects.public().select_related("city", "locality", "builder")
    city = request.GET.get("city")
    if city:
        qs = qs.filter(Q(city__slug=city) | Q(city_id=city if city.isdigit() else None))
    if request.GET.get("locality"):
        qs = qs.filter(locality_id=request.GET["locality"])
    return Response({"results": [{"id": p.id, "name": p.name, "slug": p.slug, "builder": p.builder.name,
                                  "locality": p.locality.name, "locality_id": p.locality_id, "city": p.city.name,
                                  "url": p.get_absolute_url(), "price": p.price_range_display, "status": p.status} for p in qs[:200]]})


@api_view(["GET"])
def project_detail(request, slug):
    p = get_object_or_404(Project.objects.public().select_related("builder", "city", "locality"), slug=slug)
    return Response({
        "id": p.id, "name": p.name, "builder": p.builder.name, "city": p.city.name, "locality": p.locality.name,
        "status": p.status, "rera_id": p.rera_id, "possession_date": p.possession_date, "price": p.price_range_display,
        "min_price": int(p.min_price) if p.min_price else None, "max_price": int(p.max_price) if p.max_price else None,
        "description": p.description, "url": p.get_absolute_url(),
        "configurations": [{"unit_type": c.unit_type, "super_area": c.super_area, "carpet_area": c.carpet_area,
                            "price": int(c.price) if c.price else None, "availability": c.availability} for c in p.configurations.all()],
    })


class EnquiryThrottle(ScopedRateThrottle):
    scope_attr = "throttle_scope"


@api_view(["POST"])
@throttle_classes([EnquiryThrottle])
def enquiries(request):
    s = EnquirySerializer(data=request.data)
    s.is_valid(raise_exception=True)
    d = s.validated_data
    if d.get("company"):
        return Response({"ok": True, "message": "Thank you."})  # honeypot: pretend success
    prop = get_object_or_404(Property, pk=d["property"]) if d.get("property") else None
    proj = get_object_or_404(Project, pk=d["project"]) if d.get("project") else None
    enquiry, created = create_enquiry(request, name=d["name"], phone=d["phone"], email=d.get("email", ""),
                                      message=d.get("message", ""), enquiry_type=d["enquiry_type"], source=d["source"],
                                      property=prop, project=proj, consent=d["consent"])
    data = {"ok": True, "id": enquiry.id, "message": "Thank you! We have shared your details. Expect a call shortly."}
    if d["enquiry_type"] == "number_reveal" and prop:
        lister = prop.lister
        prof = getattr(lister, "profile", None)
        data.update(phone=lister.phone or "", name=(prof.public_name if prof else lister.display_name),
                    whatsapp=(prof.whatsapp if prof and prof.whatsapp else lister.phone or ""),
                    message="Here are the contact details. Mention NCR Deal when you call.")
    if d["enquiry_type"] == "brochure" and proj:
        unlocked = set(request.session.get("brochures", []))
        unlocked.add(proj.id)
        request.session["brochures"] = list(unlocked)
        data.update(brochure=proj.brochure.url if proj.brochure else "", message="Thanks! Your brochure is ready." if proj.brochure else
                    "Thanks! Our team will send the brochure on WhatsApp shortly.")
    return Response(data, status=201 if created else 200)


enquiries.cls.throttle_scope = "enquiry"


@api_view(["POST", "DELETE"])
@permission_classes([permissions.IsAuthenticated])
def favorite(request, property_id):
    prop = get_object_or_404(Property, pk=property_id)
    if request.method == "DELETE":
        Favorite.objects.filter(user=request.user, property=prop).delete()
        return Response({"saved": False})
    Favorite.objects.get_or_create(user=request.user, property=prop, defaults={"price_at_save": prop.price})
    return Response({"saved": True}, status=201)


@api_view(["GET", "POST"])
@permission_classes([permissions.IsAuthenticated])
def saved_searches(request):
    if request.method == "POST":
        params = request.data.get("query_params") or {}
        if not isinstance(params, dict):
            return Response({"error": {"code": "invalid", "message": "query_params must be an object", "fields": {}}}, status=400)
        params = {k: v for k, v in params.items() if k not in ("page", "partial", "view")}
        name = (request.data.get("name") or "").strip()
        if not name:
            from django.http import QueryDict
            qd = QueryDict(mutable=True)
            for k, v in params.items():
                qd.setlist(k, v if isinstance(v, list) else [v])
            name = build_heading(params_from_querydict(qd))[0]
        freq = request.data.get("alert_frequency", "daily")
        if freq not in dict(SavedSearch.Frequency.choices):
            freq = "daily"
        s = SavedSearch.objects.create(user=request.user, name=name[:150], query_params=params, alert_frequency=freq)
        return Response({"id": s.id, "name": s.name, "message": f"Search saved. We will email new matches {freq if freq != 'off' else 'never'}."}, status=201)
    return Response({"results": [{"id": s.id, "name": s.name, "query_params": s.query_params,
                                  "alert_frequency": s.alert_frequency} for s in request.user.saved_searches.all()]})


class OTPThrottle(ScopedRateThrottle):
    pass


@api_view(["POST"])
@throttle_classes([OTPThrottle])
def otp_send(request):
    phone = normalise_phone(request.data.get("phone"))
    if not phone:
        return Response({"error": {"code": "invalid", "message": "Enter a valid 10-digit mobile number.", "fields": {"phone": ["Invalid number"]}}}, status=400)
    try:
        code = send_otp(phone, client_ip(request))
    except OTPError as e:
        return Response({"error": {"code": "rate_limited", "message": str(e), "fields": {}}}, status=429)
    data = {"ok": True, "message": f"We sent a 6-digit code to +91 {phone[:5]} {phone[5:]}.", "exists": User.objects.filter(phone=phone).exists()}
    if getattr(settings, "SHOW_DEV_OTP", False):
        data["dev_otp"] = code
    return Response(data)


otp_send.cls.throttle_scope = "otp"


@api_view(["POST"])
@throttle_classes([OTPThrottle])
def otp_verify(request):
    phone = normalise_phone(request.data.get("phone"))
    code = str(request.data.get("code", "")).strip()
    if not phone or len(code) != 6:
        return Response({"error": {"code": "invalid", "message": "Enter the 6-digit code.", "fields": {}}}, status=400)
    try:
        verify_otp(phone, code)
    except OTPError as e:
        return Response({"error": {"code": "otp_failed", "message": str(e), "fields": {}}}, status=400)
    user = User.objects.filter(phone=phone).first()
    if user:
        user.is_phone_verified = True
        user.last_login_ip = client_ip(request)
        user.save(update_fields=["is_phone_verified", "last_login_ip"])
        login(request, user, backend="apps.accounts.backends.EmailOrPhoneBackend")
        return Response({"ok": True, "new_user": False, "name": user.display_name})
    request.session["otp_verified_phone"] = phone
    return Response({"ok": True, "new_user": True, "next": "/accounts/complete-profile/"})


otp_verify.cls.throttle_scope = "otp"


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def dashboard_stats(request):
    user = request.user
    days = min(int(request.GET.get("days", 30) or 30), 365)
    since = timezone.now() - timedelta(days=days)
    labels = [(timezone.localdate() - timedelta(days=i)) for i in range(days - 1, -1, -1)]

    def series(qs, field):
        rows = dict(qs.filter(**{f"{field}__gte": since}).annotate(d=TruncDate(field)).values_list("d").annotate(n=Count("id")))
        return [rows.get(d, 0) for d in labels]

    from apps.properties.models import PropertyView
    if user.is_team:
        leads = Lead.objects.all()
        by_source = list(Enquiry.objects.filter(created_at__gte=since).values("source").annotate(n=Count("id")).order_by("-n"))
        by_city = list(Property.objects.live().values("city__name").annotate(n=Count("id")).order_by("-n"))
        by_status = list(Lead.objects.values("status").annotate(n=Count("id")).order_by("-n"))
        return Response({
            "labels": [d.isoformat() for d in labels],
            "leads": series(Enquiry.objects.all(), "created_at"),
            "listings": series(Property.objects.exclude(status="draft"), "created_at"),
            "users": series(User.objects.all(), "date_joined"),
            "by_source": [{"label": dict(Enquiry.Source.choices).get(r["source"], r["source"]), "n": r["n"]} for r in by_source],
            "by_city": [{"label": r["city__name"], "n": r["n"]} for r in by_city],
            "by_status": [{"label": dict(Lead.Status.choices).get(r["status"], r["status"]), "n": r["n"]} for r in by_status],
        })
    if not user.can_post_property:
        return Response({"error": {"code": "forbidden", "message": "Listers only.", "fields": {}}}, status=403)
    return Response({
        "labels": [d.isoformat() for d in labels],
        "views": series(PropertyView.objects.filter(property__lister=user), "viewed_at"),
        "leads": series(Enquiry.objects.filter(property__lister=user), "created_at"),
    })


class CanManageLeads(permissions.BasePermission):
    """Leads belong to listers (their own) and the NCR Deal team (all). Buyers are refused."""
    message = "Only listers and the NCR Deal team can view leads."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.can_post_property)


def _lead_qs(user):
    qs = Lead.objects.select_related("enquiry", "enquiry__property", "enquiry__project", "assigned_to")
    if user.is_team:
        return qs
    return qs.filter(enquiry__property__lister=user)


class LeadList(generics.ListAPIView):
    serializer_class = LeadSerializer
    permission_classes = [CanManageLeads]
    pagination_class = Paging

    def get_queryset(self):
        qs = _lead_qs(self.request.user)
        if self.request.GET.get("status"):
            qs = qs.filter(status=self.request.GET["status"])
        return qs


class LeadDetail(generics.RetrieveUpdateAPIView):
    serializer_class = LeadSerializer
    permission_classes = [CanManageLeads]
    http_method_names = ["get", "patch", "head", "options"]

    def get_queryset(self):
        return _lead_qs(self.request.user)

    def perform_update(self, serializer):
        old = serializer.instance.status
        lead = serializer.save()
        if lead.status != old:
            LeadActivity.objects.create(lead=lead, user=self.request.user, activity_type="status_change",
                                        note=f"Status: {dict(Lead.Status.choices)[old]} → {lead.get_status_display()}")


@api_view(["POST"])
def tools_emi(request):
    try:
        p = float(request.data.get("principal", 0))
        r = float(request.data.get("rate", 8.5))
        n = int(request.data.get("months", 240))
    except (TypeError, ValueError):
        return Response({"error": {"code": "invalid", "message": "Enter numbers only.", "fields": {}}}, status=400)
    if p <= 0 or n <= 0 or r < 0 or n > 600:
        return Response({"error": {"code": "invalid", "message": "Check the loan amount, rate and tenure.", "fields": {}}}, status=400)
    e = emi(p, r, n)
    return Response({"emi": round(e), "total_payment": round(e * n), "total_interest": round(e * n - p)})
