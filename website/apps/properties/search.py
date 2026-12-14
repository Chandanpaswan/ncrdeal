"""Search filters, sorting, SEO landing-page URLs and generated titles."""
import re
from decimal import Decimal, InvalidOperation

from django.db.models import Q
from django.urls import reverse

from apps.core.utils import format_inr
from apps.locations.models import City, Locality

from .models import Amenity, Property, PropertyType

SALE_BUDGETS = [500000, 1000000, 2000000, 3000000, 4000000, 5000000, 7500000, 10000000, 15000000,
                20000000, 30000000, 50000000, 100000000, 200000000]
RENT_BUDGETS = [5000, 10000, 15000, 20000, 25000, 30000, 40000, 50000, 75000, 100000, 200000, 500000]
BHK_CHOICES = ["1", "2", "3", "4", "5"]
SORTS = [
    ("relevance", "Relevance"),
    ("newest", "Newest first"),
    ("price_asc", "Price: low to high"),
    ("price_desc", "Price: high to low"),
    ("psf_asc", "Price per sq ft: low to high"),
]
MULTI_KEYS = {"type", "bhk", "furnishing", "posted_by", "amenities", "locality"}


def _dec(v):
    try:
        return Decimal(str(v).replace(",", "")) if v not in (None, "") else None
    except InvalidOperation:
        return None


def params_from_querydict(qd):
    """Normalise GET parameters into a plain dict of str / list values."""
    out = {}
    for key in qd.keys():
        if key in MULTI_KEYS:
            vals = []
            for v in qd.getlist(key):
                vals.extend(x for x in v.split(",") if x)
            if vals:
                out[key] = vals
        else:
            v = qd.get(key)
            if v not in (None, ""):
                out[key] = v
    return out


def filter_properties(params, qs=None):
    qs = (qs if qs is not None else Property.objects.live()).with_related()
    lt = params.get("listing_type")
    if lt in ("sale", "rent", "pg"):
        qs = qs.filter(listing_type=lt)
    if params.get("category") in ("residential", "commercial", "agricultural"):
        qs = qs.filter(category=params["category"])
    if params.get("city"):
        qs = qs.filter(city__slug=params["city"])
    if params.get("locality"):
        qs = qs.filter(locality__slug__in=params["locality"])
    if params.get("project"):
        qs = qs.filter(project__slug=params["project"])
    if params.get("type"):
        qs = qs.filter(Q(property_type__slug__in=params["type"]) | Q(property_type__plural_slug__in=params["type"]))
    if params.get("bhk"):
        q = Q()
        for b in params["bhk"]:
            if b.isdigit():
                q |= Q(bedrooms__gte=5) if int(b) >= 5 else Q(bedrooms=int(b))
        qs = qs.filter(q)
    if _dec(params.get("min_price")) is not None:
        qs = qs.filter(price__gte=_dec(params["min_price"]))
    if _dec(params.get("max_price")) is not None:
        qs = qs.filter(price__lte=_dec(params["max_price"]))
    if _dec(params.get("min_area")) is not None:
        qs = qs.filter(area_sqft__gte=_dec(params["min_area"]))
    if _dec(params.get("max_area")) is not None:
        qs = qs.filter(area_sqft__lte=_dec(params["max_area"]))
    if params.get("furnishing"):
        qs = qs.filter(furnishing__in=params["furnishing"])
    if params.get("possession") in ("ready", "under_construction"):
        qs = qs.filter(possession_status=params["possession"])
    if params.get("posted_by"):
        qs = qs.filter(posted_by_type__in=params["posted_by"])
    if params.get("amenities"):
        for slug in params["amenities"]:
            qs = qs.filter(amenities__slug=slug)
    if params.get("verified"):
        qs = qs.filter(is_verified=True)
    if params.get("photos"):
        qs = qs.filter(images__isnull=False)
    if params.get("metro"):
        qs = qs.filter(locality__landmarks__landmark_type="metro", locality__landmarks__distance_km__lte=2)
    if params.get("status") == "available":
        qs = qs.filter(status=Property.Status.APPROVED)
    q = (params.get("q") or "").strip()
    if q:
        words = [w for w in re.split(r"[\s,]+", q) if w and w.lower() not in ("in", "for", "sale", "rent", "flat", "flats", "near")]
        for w in words[:6]:
            bhk = re.match(r"^(\d)bhk$", w.lower())
            if bhk:
                qs = qs.filter(bedrooms=int(bhk.group(1)))
                continue
            qs = qs.filter(Q(title__icontains=w) | Q(locality__name__icontains=w) | Q(city__name__icontains=w)
                           | Q(project__name__icontains=w) | Q(society_name__icontains=w) | Q(description__icontains=w))
    qs = qs.distinct()
    sort = params.get("sort", "relevance")
    order = {
        "newest": ["-published_at", "-id"],
        "price_asc": ["price", "id"],
        "price_desc": ["-price", "id"],
        "psf_asc": ["price_per_sqft", "id"],
    }.get(sort, ["-is_featured", "-is_verified", "-published_at", "-id"])
    return qs.order_by(*order)


# ---------------- SEO landing pages ----------------

SEO_RE = re.compile(
    r"^(?:(?P<bhk>\d)-bhk-)?(?P<type>[a-z-]+?)-(?:for-(?P<lt>sale|rent)|under-(?P<amt>\d+(?:\.\d+)?)-(?P<unit>lakh|crore|cr))-in-(?P<place>[a-z0-9-]+)$"
)


def resolve_place(place):
    city = City.objects.filter(slug=place, is_active=True).first()
    if city:
        return city, None
    for c in sorted(City.objects.filter(is_active=True), key=lambda c: -len(c.slug)):
        if place.endswith("-" + c.slug):
            loc = Locality.objects.filter(city=c, slug=place[: -len(c.slug) - 1], is_active=True).first()
            if loc:
                return c, loc
    loc = Locality.objects.filter(slug=place, is_active=True).select_related("city").first()
    if loc:
        return loc.city, loc
    return None, None


def parse_seo_slug(slug):
    """'3-bhk-flats-for-sale-in-sector-150-noida' -> params dict + objects, or None."""
    m = SEO_RE.match(slug)
    if not m:
        return None
    city, locality = resolve_place(m.group("place"))
    if not city:
        return None
    params = {"city": city.slug}
    ptype = None
    tslug = m.group("type")
    if tslug in ("property", "properties", "real-estate"):
        pass
    elif tslug == "commercial-property":
        params["category"] = "commercial"
    else:
        ptype = PropertyType.objects.filter(Q(plural_slug=tslug) | Q(slug=tslug)).first()
        if not ptype:
            return None
        params["type"] = [ptype.plural_slug]
    if locality:
        params["locality"] = [locality.slug]
    if m.group("bhk"):
        params["bhk"] = [m.group("bhk")]
    if m.group("lt"):
        params["listing_type"] = m.group("lt")
    else:
        params["listing_type"] = "sale"
        mult = 10_000_000 if m.group("unit") in ("crore", "cr") else 100_000
        params["max_price"] = str(int(Decimal(m.group("amt")) * mult))
    return {"params": params, "city": city, "locality": locality, "ptype": ptype}


def seo_url(listing_type="sale", ptype=None, city=None, locality=None, bhk=None, budget=None):
    """Build the clean URL for a filter combination (doc 07)."""
    tslug = ptype.plural_slug if ptype is not None and not isinstance(ptype, str) else (ptype or "property")
    place = f"{locality.slug}-{locality.city.slug}" if locality is not None else city.slug
    if budget:
        if budget >= 10_000_000:
            amt = f"{Decimal(budget) / 10_000_000:f}".rstrip("0").rstrip(".") + "-crore"
        else:
            amt = f"{int(budget // 100_000)}-lakh"
        slug = f"{tslug}-under-{amt}-in-{place}"
    else:
        slug = f"{tslug}-for-{'rent' if listing_type in ('rent', 'pg') else 'sale'}-in-{place}"
    if bhk:
        slug = f"{bhk}-bhk-{slug}"
    return reverse("properties:seo_listing", args=[slug])


def build_heading(params, city=None, locality=None, ptype=None):
    """'3 BHK Flats for Sale in Sector 150, Noida'."""
    lt = params.get("listing_type", "")
    bhk = params.get("bhk") or []
    types = params.get("type") or []
    if ptype is None and len(types) == 1:
        ptype = PropertyType.objects.filter(Q(plural_slug=types[0]) | Q(slug=types[0])).first()
    if city is None and params.get("city"):
        city = City.objects.filter(slug=params["city"]).first()
    if locality is None and city and len(params.get("locality") or []) == 1:
        locality = Locality.objects.filter(city=city, slug=params["locality"][0]).first()

    noun = ptype.plural_name if ptype else ("Commercial Properties" if params.get("category") == "commercial" else "Properties")
    if lt == "pg":
        noun = "PG & Co-living"
    parts = []
    if len(bhk) == 1 and (ptype is None or ptype.has_bedrooms):
        parts.append(f"{bhk[0]}{'+' if bhk[0] == '5' else ''} BHK")
    parts.append(noun)
    if lt == "rent":
        parts.append("for Rent")
    elif lt == "sale":
        parts.append("for Sale")
    if params.get("max_price") and not params.get("min_price"):
        parts.append("under " + format_inr(params["max_price"]).replace("₹", "₹"))
    if locality:
        parts.append(f"in {locality.name}, {locality.city.name}")
    elif city:
        parts.append(f"in {city.name}")
    else:
        parts.append("in Delhi NCR")
    return " ".join(parts), city, locality, ptype


def budget_choices(listing_type):
    vals = RENT_BUDGETS if listing_type in ("rent", "pg") else SALE_BUDGETS
    return [(v, format_inr(v)) for v in vals]


def filter_amenities():
    return Amenity.objects.filter(is_filter=True)
