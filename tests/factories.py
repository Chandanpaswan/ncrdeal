"""Small test-data helpers (factory_boy-style, without the dependency)."""
import itertools
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.locations.models import City, Locality, State
from apps.properties.models import Amenity, Property, PropertyType

_seq = itertools.count(1)


def user(role="buyer", **kw):
    n = next(_seq)
    User = get_user_model()
    defaults = {"email": f"user{n}@example.com", "first_name": f"User{n}", "role": role}
    defaults.update(kw)
    password = defaults.pop("password", "S3cure-pass-123")
    u = User.objects.create_user(**defaults)
    u.set_password(password)
    u.save()
    return u


def location(city_slug="noida", locality_slug="sector-150"):
    state, _ = State.objects.get_or_create(code="UP", defaults={"name": "Uttar Pradesh", "slug": "uttar-pradesh"})
    city, _ = City.objects.get_or_create(slug=city_slug, defaults={"name": city_slug.replace("-", " ").title(),
                                                                   "state": state})
    loc, _ = Locality.objects.get_or_create(city=city, slug=locality_slug,
                                            defaults={"name": locality_slug.replace("-", " ").title()})
    return city, loc


def ptype(slug="apartment", url_slug="flats", category="residential", has_bedrooms=True):
    obj, _ = PropertyType.objects.get_or_create(slug=slug, defaults={
        "name": slug.replace("-", " ").title(), "url_slug": url_slug, "plural_name": url_slug.title(),
        "category": category, "has_bedrooms": has_bedrooms})
    return obj


def amenity(name="Gym", filterable=True):
    from django.utils.text import slugify
    obj, _ = Amenity.objects.get_or_create(slug=slugify(name), defaults={"name": name, "is_filterable": filterable})
    return obj


def prop(lister=None, status=Property.Status.APPROVED, city="noida", locality="sector-150", **kw):
    c, loc = location(city, locality)
    defaults = {
        "listing_type": "sale", "property_type": kw.pop("property_type", None) or ptype(), "lister": lister or user("owner"),
        "city": c, "locality": loc, "price": Decimal("8500000"), "bedrooms": 3, "bathrooms": 2,
        "super_area": Decimal("1500"), "status": status, "furnishing": "semi", "possession_status": "ready",
        "posted_by_type": "owner",
    }
    defaults.update(kw)
    if status == Property.Status.APPROVED:
        defaults.setdefault("published_at", timezone.now())
        defaults.setdefault("expires_at", timezone.now() + timedelta(days=90))
    return Property.objects.create(**defaults)
