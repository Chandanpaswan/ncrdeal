"""REST API (tab 07). Session + CSRF auth for the website; add simplejwt for the mobile app."""
from datetime import timedelta

from django.contrib.auth import get_user_model, login
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, mixins, permissions, status, viewsets
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from apps.accounts.otp import OTPError, issue_otp, verify_otp
from apps.core.utils import client_ip, emi, normalise_phone
from apps.favorites.models import Favorite, SavedSearch
from apps.leads.models import Lead
from apps.leads.services import create_enquiry, leads_visible_to
from apps.locations.models import City, Locality
from apps.projects.models import Builder, Project
from apps.properties.models import Property, PropertyView
from apps.properties.search import SearchParams, search

from .serializers import (EnquiryCreateSerializer, LeadSerializer, LocalitySerializer, ProjectSerializer,
                          PropertyDetailSerializer, PropertyListSerializer, SavedSearchSerializer)

User = get_user_model()


class StrictAnonThrottle(AnonRateThrottle):
    rate = "10/hour"
    scope = "strict"


class PropertyViewSet(viewsets.ReadOnlyModelViewSet):
    def get_queryset(self):
        if self.action == "list":
            return search(SearchParams.from_querydict(self.request.query_params))
        return Property.objects.public().with_related().prefetch_related("amenities")

    def get_serializer_class(self):
        return PropertyListSerializer if self.action == "list" else PropertyDetailSerializer


@api_view(["GET"])
def autocomplete(request):
    q = request.query_params.get("q", "").strip()
    if len(q) < 2:
        return Response({"results": []})
    results = []
    for c in City.objects.filter(is_active=True, name__icontains=q)[:3]:
        results.append({"type": "city", "label": c.name, "sub": c.state.name, "city": c.slug, "url": c.get_absolute_url()})
    for loc in Locality.objects.filter(is_active=True, name__icontains=q).select_related("city")[:6]:
        results.append({"type": "locality", "label": loc.name, "sub": loc.city.name, "city": loc.city.slug,
                        "locality": loc.slug, "url": loc.get_absolute_url()})
    for p in Project.objects.public().filter(name__icontains=q).select_related("city", "locality")[:4]:
        results.append({"type": "project", "label": p.name, "sub": f"{p.locality.name}, {p.city.name}",
                        "url": p.get_absolute_url()})
    for b in Builder.objects.filter(name__icontains=q)[:2]:
        results.append({"type": "builder", "label": b.name, "sub": "Builder", "url": b.get_absolute_url()})
    return Response({"results": results})


class LocalityList(generics.ListAPIView):
    serializer_class = LocalitySerializer
    pagination_class = None

    def get_queryset(self):
        qs = Locality.objects.filter(is_active=True).select_related("city")
        city = self.request.query_params.get("city")
        if city:
            qs = qs.filter(Q(city__slug=city) | Q(city__pk=city if city.isdigit() else None))
        return qs


class ProjectViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ProjectSerializer
    lookup_field = "slug"
    queryset = Project.objects.public().select_related("builder", "city", "locality")


@api_view(["POST"])
@throttle_classes([StrictAnonThrottle])
def enquiries(request):
    s = EnquiryCreateSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    d = s.validated_data
    prop = get_object_or_404(Property.objects.public(), pk=d["property"]) if d.get("property") else None
    project = get_object_or_404(Project.objects.public(), pk=d["project"]) if d.get("project") else None
    source = "project_page" if project else ("property_page" if prop else "contact_page")
    enquiry = create_enquiry(request, name=d["name"], phone=d["phone"], email=d.get("email", ""),
                             message=d.get("message", ""), enquiry_type=d["enquiry_type"], source=source,
                             property=prop, project=project, consent=True)
    data = {"id": enquiry.pk, "message": "Enquiry received."}
    if prop and d["enquiry_type"] == "number_reveal" and prop.lister.phone:
        data["phone"] = f"+91{prop.lister.phone}"
    return Response(data, status=status.HTTP_201_CREATED)


@api_view(["POST", "DELETE"])
@permission_classes([permissions.IsAuthenticated])
def favorite(request, property_id):
    prop = get_object_or_404(Property.objects.public(), pk=property_id)
    if request.method == "POST":
        Favorite.objects.get_or_create(user=request.user, property=prop)
        return Response({"saved": True}, status=status.HTTP_201_CREATED)
    Favorite.objects.filter(user=request.user, property=prop).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


class SavedSearchViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, mixins.DestroyModelMixin,
                         viewsets.GenericViewSet):
    serializer_class = SavedSearchSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return SavedSearch.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


@api_view(["POST"])
@throttle_classes([StrictAnonThrottle])
def otp_send(request):
    phone = normalise_phone(request.data.get("phone"))
    if not phone:
        return Response({"error": {"code": "invalid", "message": "Enter a valid 10-digit Indian mobile number.",
                                   "fields": {"phone": ["Invalid number."]}}}, status=400)
    try:
        issue_otp(phone, client_ip(request))
    except OTPError as exc:
        return Response({"error": {"code": "throttled", "message": str(exc), "fields": {}}}, status=429)
    return Response({"sent": True, "expires_in": 300})


@api_view(["POST"])
def otp_verify(request):
    phone = normalise_phone(request.data.get("phone"))
    try:
        verify_otp(phone, request.data.get("code", ""))
    except OTPError as exc:
        return Response({"error": {"code": "invalid_code", "message": str(exc), "fields": {}}}, status=400)
    user = User.objects.filter(phone=phone).first()
    is_new = user is None
    if is_new:
        user = User(phone=phone, email=f"{phone}@phone.ncrdeal.invalid", is_phone_verified=True)
        user.set_unusable_password()
        user.save()
    login(request, user, backend="apps.accounts.backends.EmailOrPhoneBackend")
    return Response({"logged_in": True, "new_user": is_new or not user.first_name})


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def dashboard_stats(request):
    user = request.user
    if not (user.is_lister or user.is_team):
        return Response({"error": {"code": "permission_denied", "message": "Not allowed.", "fields": {}}}, status=403)
    since = timezone.now() - timedelta(days=30)
    views = PropertyView.objects.filter(viewed_at__gte=since)
    leads = Lead.objects.filter(created_at__gte=since)
    if not user.is_team:
        views = views.filter(property__lister=user)
        leads = leads.filter(enquiry__property__lister=user)
    def series(qs, field):
        rows = qs.annotate(d=TruncDate(field)).values("d").annotate(n=Count("id")).order_by("d")
        return {r["d"].isoformat(): r["n"] for r in rows if r["d"]}
    days = [(timezone.localdate() - timedelta(days=i)).isoformat() for i in range(29, -1, -1)]
    v, l_ = series(views, "viewed_at"), series(leads, "created_at")
    data = {"days": days, "views": [v.get(d, 0) for d in days], "leads": [l_.get(d, 0) for d in days]}
    if user.is_team:
        data["leads_by_source"] = list(leads.values("enquiry__source").annotate(n=Count("id")).order_by("-n"))
        data["listings_by_city"] = list(Property.objects.live().values("city__name").annotate(n=Count("id")))
    return Response(data)


class LeadViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin,
                  viewsets.GenericViewSet):
    serializer_class = LeadSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "patch"]

    def get_queryset(self):
        return leads_visible_to(self.request.user)


@api_view(["POST"])
def tools_emi(request):
    try:
        amount = float(request.data.get("amount", 0))
        rate = float(request.data.get("rate", 0))
        months = int(request.data.get("months", 0))
    except (TypeError, ValueError):
        return Response({"error": {"code": "invalid", "message": "Invalid numbers.", "fields": {}}}, status=400)
    monthly = emi(amount, rate, months)
    return Response({"emi": round(monthly), "total_interest": round(monthly * months - amount),
                     "total_payment": round(monthly * months)})
