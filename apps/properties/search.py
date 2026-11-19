"""Property search: query-string filters, sorting and SEO landing-URL parsing (tabs 05 and 07)."""
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from django.db.models import Count, Q

from apps.locations.models import City, Locality

from .models import Amenity, Property, PropertyType

SORTS = {
    "relevance": ("-is_featured", "-is_verified", "-published_at"),
    "newest": ("-published_at",),
    "price_asc": ("price",),
    "price_desc": ("-price",),
    "psf_asc": ("price_per_sqft",),
}
SORT_LABELS = {"relevance": "Relevance", "newest": "Newest", "price_asc": "Price: low to high",
               "price_desc": "Price: high to low", "psf_asc": "Price per sq ft"}

SALE_BUDGETS = [500000, 1000000, 2000000, 3000000, 5000000, 7500000, 10000000, 15000000, 20000000,
                30000000, 50000000, 100000000, 200000000]
RENT_BUDGETS = [5000, 10000, 15000, 20000, 30000, 50000, 75000, 100000, 200000, 500000]

MULTI_KEYS = ("type", "bhk", "furnishing", "posted_by", "amenities", "possession", "age")


def _dec(value):
    try:
        return Decimal(str(value).replace(",", "")) if value not in (None, "") else None
    except InvalidOperation:
        return None


@dataclass
class SearchParams:
    q: str = ""
    listing: str = ""        # sale | rent | pg
    category: str = ""       # residential | commercial
    city: str = ""
    locality: str = ""
    project: str = ""
    types: list = field(default_factory=list)
    bhk: list = field(default_factory=list)
    budget_min: Decimal | None = None
    budget_max: Decimal | None = None
    area_min: Decimal | None = None
    area_max: Decimal | None = None
    furnishing: list = field(default_factory=list)
    possession: list = field(default_factory=list)
    age: list = field(default_factory=list)
    posted_by: list = field(default_factory=list)
    amenities: list = field(default_factory=list)
    verified: bool = False
    photos: bool = False
    sort: str = "relevance"

    @classmethod
    def from_querydict(cls, data):
        def many(key):
            values = []
            for v in data.getlist(key):
                values.extend(x for x in v.split(",") if x)
            return values

        listing = data.get("listing", "")
        return cls(
            q=data.get("q", "").strip()[:100],
            listing=listing if listing in Property.ListingType.values else "",
            category=data.get("category", "") if data.get("category") in PropertyType.Category.values else "",
            city=data.get("city", ""), locality=data.get("locality", ""), project=data.get("project", ""),
            types=many("type"), bhk=many("bhk"),
            budget_min=_dec(data.get("budget_min")), budget_max=_dec(data.get("budget_max")),
            area_min=_dec(data.get("area_min")), area_max=_dec(data.get("area_max")),
            furnishing=many("furnishing"), possession=many("possession"), age=many("age"),
            posted_by=many("posted_by"), amenities=many("amenities"),
            verified=data.get("verified") in ("1", "true", "on"), photos=data.get("photos") in ("1", "true", "on"),
            sort=data.get("sort") if data.get("sort") in SORTS else "relevance",
        )

    @property
    def active_filter_count(self):
        count = sum(bool(v) for v in (self.q, self.city, self.locality, self.project, self.budget_min,
                                      self.budget_max, self.area_min, self.area_max, self.verified, self.photos))
        return count + sum(len(v) for v in (self.types, self.bhk, self.furnishing, self.possession, self.age,
                                            self.posted_by, self.amenities))


def apply_filters(qs, p: SearchParams):
    if p.listing:
        qs = qs.filter(listing_type=p.listing)
    if p.category:
        qs = qs.filter(category=p.category)
    if p.city:
        qs = qs.filter(city__slug=p.city)
    if p.locality:
        qs = qs.filter(locality__slug=p.locality)
    if p.project:
        qs = qs.filter(project__slug=p.project)
    if p.types:
        qs = qs.filter(property_type__slug__in=p.types)
    if p.bhk:
        bhk_q = Q()
        for b in p.bhk:
            if b.rstrip("+") == "5":
                bhk_q |= Q(bedrooms__gte=5)
            elif b.isdigit():
                bhk_q |= Q(bedrooms=int(b))
        qs = qs.filter(bhk_q)
    if p.budget_min is not None:
        qs = qs.filter(price__gte=p.budget_min)
    if p.budget_max is not None:
        qs = qs.filter(price__lte=p.budget_max)
    if p.area_min is not None:
        qs = qs.filter(area_sqft__gte=p.area_min)
    if p.area_max is not None:
        qs = qs.filter(area_sqft__lte=p.area_max)
    if p.furnishing:
        qs = qs.filter(furnishing__in=p.furnishing)
    if p.possession:
        qs = qs.filter(possession_status__in=p.possession)
    if p.age:
        qs = qs.filter(age_of_property__in=p.age)
    if p.posted_by:
        qs = qs.filter(posted_by_type__in=p.posted_by)
    if p.amenities:
        slugs = list(dict.fromkeys(p.amenities))
        qs = qs.filter(amenities__slug__in=slugs).annotate(
            matched=Count("amenities", filter=Q(amenities__slug__in=slugs), distinct=True)
        ).filter(matched=len(slugs))
    if p.verified:
        qs = qs.filter(is_verified=True)
    if p.photos:
        qs = qs.filter(images__isnull=False)
    if p.q:
        # Database-neutral keyword search. On PostgreSQL this is the place to switch to
        # SearchVector + pg_trgm (tab 03) behind a connection.vendor check.
        for word in p.q.split()[:6]:
            qs = qs.filter(Q(title__icontains=word) | Q(locality__name__icontains=word) |
                           Q(city__name__icontains=word) | Q(project__name__icontains=word) |
                           Q(society_name__icontains=word) | Q(description__icontains=word))
    return qs.distinct().order_by(*SORTS[p.sort])


def search(params: SearchParams):
    return apply_filters(Property.objects.live().with_related(), params)


# --- SEO landing URLs (tab 07) -------------------------------------------------
LANDING_RE = re.compile(
    r"^(?:(?P<bhk>\d)-bhk-)?(?P<type>[a-z0-9-]+?)-(?:(?P<mode>for-sale|for-rent)|under-(?P<budget>[0-9.]+-(?:lakh|lac|crore|cr)))-in-(?P<place>[a-z0-9-]+)$"
)


def parse_budget(text):
    amount, unit = text.rsplit("-", 1)
    value = Decimal(amount)
    return value * (Decimal("10000000") if unit in ("crore", "cr") else Decimal("100000"))


def resolve_place(slug):
    """'noida' → (city, None); 'sector-150-noida' → (city, locality); 'greater-noida-west' → (city, locality)."""
    city = City.objects.filter(slug=slug, is_active=True).first()
    if city:
        return city, None
    for c in City.objects.filter(is_active=True):
        suffix = f"-{c.slug}"
        if slug.endswith(suffix):
            loc = Locality.objects.filter(city=c, slug=slug[: -len(suffix)], is_active=True).first()
            if loc:
                return c, loc
    loc = Locality.objects.select_related("city").filter(slug=slug, is_active=True).first()
    if loc:
        return loc.city, loc
    return None, None


def parse_landing(path_slug):
    """Return (SearchParams, context) for a landing slug, or None if it is not a valid combination."""
    m = LANDING_RE.match(path_slug)
    if not m:
        return None
    city, locality = resolve_place(m["place"])
    if city is None:
        return None
    type_slug = m["type"]
    ptype = None
    if type_slug not in ("property", "properties"):
        ptype = PropertyType.objects.filter(url_slug=type_slug, is_active=True).first()
        if ptype is None:
            return None
    params = SearchParams(city=city.slug, locality=locality.slug if locality else "")
    if ptype:
        params.types = [ptype.slug]
    if m["bhk"]:
        if ptype is None or not ptype.has_bedrooms:
            return None
        params.bhk = [m["bhk"]]
    if m["budget"]:
        params.listing = Property.ListingType.SALE
        params.budget_max = parse_budget(m["budget"])
    else:
        params.listing = Property.ListingType.SALE if m["mode"] == "for-sale" else Property.ListingType.RENT
    return params, {"city": city, "locality": locality, "ptype": ptype, "bhk": m["bhk"],
                    "budget_label": m["budget"].replace("-", " ").title() if m["budget"] else ""}


def landing_heading(ctx, listing):
    noun = ctx["ptype"].plural_name if ctx["ptype"] else "Property"
    bhk = f"{ctx['bhk']} BHK " if ctx["bhk"] else ""
    where = f"{ctx['locality'].name}, {ctx['city'].name}" if ctx["locality"] else ctx["city"].name
    if ctx["budget_label"]:
        return f"{bhk}{noun} under ₹ {ctx['budget_label']} in {where}"
    mode = "for Sale" if listing == Property.ListingType.SALE else "for Rent"
    return f"{bhk}{noun} {mode} in {where}"


def landing_url(listing, city, locality=None, ptype=None, bhk=None):
    type_part = ptype.url_slug if ptype else "property"
    bhk_part = f"{bhk}-bhk-" if bhk and ptype else ""
    mode = "for-sale" if listing == Property.ListingType.SALE else "for-rent"
    place = f"{locality.slug}-{city.slug}" if locality else city.slug
    return f"/{bhk_part}{type_part}-{mode}-in-{place}/"


def filter_options():
    return {
        "types": PropertyType.objects.filter(is_active=True),
        "amenities": Amenity.objects.filter(is_filterable=True),
        "cities": City.objects.filter(is_active=True),
        "furnishing": Property.Furnishing.choices,
        "possession": Property.Possession.choices,
        "age": Property.Age.choices,
        "posted_by": Property.PostedBy.choices,
        "bhk": ["1", "2", "3", "4", "5"],
        "sale_budgets": SALE_BUDGETS,
        "rent_budgets": RENT_BUDGETS,
        "sorts": SORT_LABELS,
    }
