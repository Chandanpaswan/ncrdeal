from django.db.models import Avg, Count, Max, Min, Q
from django.shortcuts import get_object_or_404, render

from apps.blog.models import BlogPost
from apps.projects.models import Project
from apps.properties.models import Property, PropertyType
from apps.properties.search import landing_url

from .models import City, Locality


def _bhk_price_table(qs):
    rows = (qs.filter(listing_type="sale", bedrooms__isnull=False)
            .values("bedrooms").annotate(n=Count("id"), lo=Min("price"), hi=Max("price"), avg_psf=Avg("price_per_sqft"))
            .order_by("bedrooms"))
    return list(rows)


def city_index(request):
    cities = City.objects.filter(is_active=True).annotate(
        n=Count("properties", filter=Q(properties__status="approved"))).prefetch_related("localities")
    return render(request, "locations/index.html", {"cities": cities})


def city_detail(request, city_slug):
    city = get_object_or_404(City, slug=city_slug, is_active=True)
    live = Property.objects.live().with_related().filter(city=city)
    localities = (city.localities.filter(is_active=True)
                  .annotate(n=Count("properties", filter=Q(properties__status="approved")))
                  .order_by("-is_featured", "-n", "name"))
    types = PropertyType.objects.filter(is_active=True)
    context = {
        "city": city,
        "sale": live.filter(listing_type="sale")[:8],
        "rent": live.filter(listing_type="rent")[:4],
        "localities": localities,
        "projects": Project.objects.public().filter(city=city).select_related("builder", "locality")
                                           .prefetch_related("images")[:6],
        "price_table": _bhk_price_table(live),
        "counts": {"sale": live.filter(listing_type="sale").count(), "rent": live.filter(listing_type="rent").count()},
        "faqs": city.faqs.filter(is_active=True),
        "posts": BlogPost.objects.published().filter(related_localities__city=city).distinct()[:3],
        "quick_links": [(f"{t.plural_name} for sale in {city.name}", landing_url("sale", city, None, t)) for t in types[:6]]
                       + [(f"{t.plural_name} for rent in {city.name}", landing_url("rent", city, None, t)) for t in types[:3]],
        "sale_url": landing_url("sale", city), "rent_url": landing_url("rent", city),
    }
    return render(request, "locations/city.html", context)


def locality_detail(request, city_slug, locality_slug):
    locality = get_object_or_404(Locality.objects.select_related("city"), city__slug=city_slug,
                                 slug=locality_slug, is_active=True)
    city = locality.city
    live = Property.objects.live().with_related().filter(locality=locality)
    types = PropertyType.objects.filter(is_active=True, category="residential")
    context = {
        "locality": locality, "city": city,
        "sale": live.filter(listing_type="sale")[:8],
        "rent": live.filter(listing_type="rent")[:4],
        "counts": {"sale": live.filter(listing_type="sale").count(), "rent": live.filter(listing_type="rent").count()},
        "projects": Project.objects.public().filter(locality=locality).select_related("builder")
                                           .prefetch_related("images")[:6],
        "price_table": _bhk_price_table(live),
        "landmarks": locality.landmarks.all(),
        "faqs": locality.faqs.filter(is_active=True),
        "nearby": city.localities.filter(is_active=True).exclude(pk=locality.pk).order_by("-is_featured", "name")[:10],
        "posts": BlogPost.objects.published().filter(related_localities=locality)[:3],
        "quick_links": [(f"{b} BHK {t.plural_name} for sale in {locality.name}", landing_url("sale", city, locality, t, b))
                        for t in types[:1] for b in (1, 2, 3, 4)]
                       + [(f"{t.plural_name} for rent in {locality.name}", landing_url("rent", city, locality, t)) for t in types[:3]],
        "sale_url": landing_url("sale", city, locality), "rent_url": landing_url("rent", city, locality),
    }
    if locality.latitude and locality.longitude:
        lat, lng = float(locality.latitude), float(locality.longitude)
        context["map"] = {"lat": lat, "lng": lng,
                          "bbox": f"{lng - 0.02:.6f}%2C{lat - 0.013:.6f}%2C{lng + 0.02:.6f}%2C{lat + 0.013:.6f}"}
    return render(request, "locations/locality.html", context)
