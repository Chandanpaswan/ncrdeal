from django.db.models import Avg, Count, Max, Min, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, render

from apps.cms.models import FAQ
from apps.projects.models import Project
from apps.properties.models import Property, PropertyType
from apps.properties.search import seo_url

from .models import City, Locality


def _price_by_bhk(qs):
    rows = (qs.filter(listing_type="sale", bedrooms__isnull=False)
            .values("bedrooms").annotate(n=Count("id"), lo=Min("price"), hi=Max("price"), psf=Avg("price_per_sqft"))
            .order_by("bedrooms"))
    return [r for r in rows if r["bedrooms"] <= 5]


def _faq_schema(faqs):
    return {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": f.question,
                            "acceptedAnswer": {"@type": "Answer", "text": f.answer}} for f in faqs]}


def localities_index(request):
    cities = City.objects.filter(is_active=True).prefetch_related("localities")
    return render(request, "locations/index.html", {
        "cities": cities,
        "meta_title": "Localities & Sectors in Delhi NCR – Area Guides | NCR Deal",
        "meta_description": "Explore locality guides for Noida, Greater Noida, Gurugram, Delhi, Ghaziabad and Faridabad with prices, connectivity and listings.",
    })


def city_page(request, city_slug):
    city = City.objects.filter(slug=city_slug, is_active=True).select_related("state").first()
    if not city:
        raise Http404
    live = Property.objects.available().filter(city=city)
    stats = live.aggregate(total=Count("id"), sale=Count("id", filter=Q(listing_type="sale")),
                           rent=Count("id", filter=Q(listing_type="rent")), psf=Avg("price_per_sqft"))
    localities = (Locality.objects.filter(city=city, is_active=True)
                  .annotate(n=Count("properties", filter=Q(properties__status="approved")))
                  .order_by("-is_featured", "-n", "name"))
    faqs = FAQ.objects.filter(city=city, is_active=True)
    types = PropertyType.objects.filter(is_active=True)
    ctx = {
        "city": city,
        "stats": stats,
        "localities": localities,
        "featured_localities": [l for l in localities if l.is_featured][:8] or list(localities[:8]),
        "sale": live.with_related().filter(listing_type="sale")[:8],
        "rent": live.with_related().filter(listing_type="rent")[:4],
        "projects": Project.objects.public().filter(city=city).select_related("builder", "locality").prefetch_related("configurations", "images")[:6],
        "faqs": faqs,
        "faq_schema": _faq_schema(faqs) if faqs else None,
        "price_rows": _price_by_bhk(live),
        "quick_links": [(f"{t.plural_name} for Sale in {city.name}", seo_url("sale", t, city)) for t in types[:6]]
                       + [(f"{t.plural_name} for Rent in {city.name}", seo_url("rent", t, city)) for t in types[:3]],
        "sale_url": seo_url("sale", None, city), "rent_url": seo_url("rent", None, city),
        "meta_title": city.meta_title or f"{city.name} Real Estate – Property for Sale & Rent in {city.name} | NCR Deal",
        "meta_description": city.meta_description or f"{stats['total']} verified properties in {city.name}. Explore localities, prices, new projects and city guide on NCR Deal.",
        "breadcrumbs": [("Home", "/"), ("Localities", "/localities/"), (city.name, None)],
    }
    return render(request, "locations/city.html", ctx)


def locality_page(request, city_slug, locality_slug):
    city = get_object_or_404(City, slug=city_slug, is_active=True)
    locality = get_object_or_404(Locality.objects.select_related("city"), city=city, slug=locality_slug, is_active=True)
    live = Property.objects.available().filter(locality=locality)
    stats = live.aggregate(total=Count("id"), sale=Count("id", filter=Q(listing_type="sale")),
                           rent=Count("id", filter=Q(listing_type="rent")), psf=Avg("price_per_sqft"))
    faqs = list(FAQ.objects.filter(locality=locality, is_active=True))
    flats = PropertyType.objects.filter(plural_slug="flats").first()
    ctx = {
        "city": city,
        "locality": locality,
        "stats": stats,
        "avg_psf": stats["psf"] or locality.avg_price_sqft,
        "sale": live.with_related().filter(listing_type="sale")[:8],
        "rent": live.with_related().filter(listing_type__in=["rent", "pg"])[:4],
        "projects": Project.objects.public().filter(locality=locality).select_related("builder").prefetch_related("configurations", "images")[:6],
        "landmarks": locality.landmarks.all(),
        "price_rows": _price_by_bhk(live),
        "nearby": Locality.objects.filter(city=city, is_active=True).exclude(pk=locality.pk).order_by("-is_featured", "name")[:12],
        "faqs": faqs,
        "faq_schema": _faq_schema(faqs) if faqs else None,
        "quick_links": [(f"{b} BHK Flats for Sale in {locality.name}", seo_url("sale", flats, city, locality, bhk=b)) for b in (1, 2, 3, 4)]
                       + [(f"Flats for Rent in {locality.name}", seo_url("rent", flats, city, locality))],
        "sale_url": seo_url("sale", None, city, locality), "rent_url": seo_url("rent", None, city, locality),
        "posts": locality.posts.published()[:3],
        "meta_title": locality.meta_title or f"{locality.name}, {city.name} – Property Prices, Guide & Listings | NCR Deal",
        "meta_description": locality.meta_description or f"{locality.name} {city.name} locality guide: property rates, connectivity, schools, pros and cons, and {stats['total']} verified listings.",
        "breadcrumbs": [("Home", "/"), (city.name, city.get_absolute_url()), (locality.name, None)],
    }
    return render(request, "locations/locality.html", ctx)
