from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from apps.properties.models import Property

from .models import Favorite, SavedSearch

SEARCH_KEYS = ("q", "listing", "category", "city", "locality", "type", "bhk", "budget_min", "budget_max",
               "area_min", "area_max", "furnishing", "possession", "age", "posted_by", "amenities", "verified", "photos")


@require_POST
def toggle_favorite(request, pk):
    if not request.user.is_authenticated:
        login = f"{reverse('accounts:otp_login')}?next={request.META.get('HTTP_REFERER', '/')}"
        return JsonResponse({"ok": False, "login_url": login, "message": "Log in to save properties."}, status=401)
    prop = get_object_or_404(Property.objects.public(), pk=pk)
    fav, created = Favorite.objects.get_or_create(user=request.user, property=prop)
    if not created:
        fav.delete()
    return JsonResponse({"ok": True, "saved": created,
                         "message": "Saved to favourites" if created else "Removed from favourites"})


def _compare_ids(request):
    return [int(i) for i in request.session.get("compare", [])]


@require_POST
def toggle_compare(request, pk):
    get_object_or_404(Property.objects.public(), pk=pk)
    ids = _compare_ids(request)
    if pk in ids:
        ids.remove(pk)
        added, message = False, "Removed from compare"
    elif len(ids) >= settings.COMPARE_MAX:
        return JsonResponse({"ok": False, "message": f"You can compare up to {settings.COMPARE_MAX} properties.",
                             "count": len(ids)}, status=400)
    else:
        ids.append(pk)
        added, message = True, "Added to compare"
    request.session["compare"] = ids
    return JsonResponse({"ok": True, "added": added, "count": len(ids), "message": message})


def compare(request):
    ids = _compare_ids(request)
    if request.method == "POST" and request.POST.get("clear"):
        request.session["compare"] = []
        return redirect("favorites:compare")
    props = {p.pk: p for p in Property.objects.public().with_related().prefetch_related("amenities").filter(pk__in=ids)}
    items = [props[i] for i in ids if i in props]
    for p in items:
        p.amenity_names = {a.name for a in p.amenities.all()}
    all_amenities = sorted({name for p in items for name in p.amenity_names})
    return render(request, "favorites/compare.html", {"items": items, "all_amenities": all_amenities,
                                                      "noindex": True})


@login_required
@require_POST
def save_search(request):
    params = {}
    for key in SEARCH_KEYS:
        values = [v for v in request.POST.getlist(key) if v]
        if values:
            params[key] = values if len(values) > 1 else values[0]
    name = request.POST.get("name", "").strip()[:120] or "My search"
    frequency = request.POST.get("alert_frequency", SavedSearch.Frequency.DAILY)
    if frequency not in SavedSearch.Frequency.values:
        frequency = SavedSearch.Frequency.DAILY
    if request.user.saved_searches.count() >= 20:
        messages.error(request, "You can keep up to 20 saved searches. Delete one to add another.")
    else:
        SavedSearch.objects.create(user=request.user, name=name, query_params=params, alert_frequency=frequency)
        messages.success(request, "Search saved. We'll email you new matching listings.")
    return redirect(request.META.get("HTTP_REFERER") or "dashboard:saved_searches")
