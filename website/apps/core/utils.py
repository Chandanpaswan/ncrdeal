"""Formatting and helper functions shared by all apps."""
from decimal import Decimal

from django.utils.text import slugify


def indian_grouping(n):
    """1234567 -> '12,34,567'."""
    n = int(round(n))
    neg, s = n < 0, str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("-" if neg else "") + s


def _trim(x):
    s = f"{x:.2f}".rstrip("0").rstrip(".")
    return s


def format_inr(value, short=True, symbol=True):
    """Indian price format: 8500000 -> ₹85 Lakh, 12500000 -> ₹1.25 Cr, 25000 -> ₹25,000."""
    if value in (None, ""):
        return "Price on request"
    v = Decimal(value)
    sym = "₹" if symbol else ""
    if short and v >= 10_000_000:
        return f"{sym}{_trim(v / 10_000_000)} Cr"
    if short and v >= 100_000:
        return f"{sym}{_trim(v / 100_000)} Lakh"
    return f"{sym}{indian_grouping(v)}"


# Stock photos (Pexels License: free for commercial use, no attribution required)
# in static/img/photos/, used when a listing, project or post has no photo of its own.
# See static/img/photos/CREDITS.md for the source of each file.
FALLBACK_PHOTOS = {
    "apartments-light", "apartments-dark", "tower-light", "tower-dark",
    "villa-light", "villa-dark", "plot-light", "plot-dark", "chart-light", "chart-dark",
    "skyline-light-1", "skyline-light-2", "skyline-light-3",
    "skyline-dark-1", "skyline-dark-2", "skyline-dark-3",
}


def fallback_photo_name(art, pk=0, tone=None):
    """Map an art name ('tower', 'skyline', 'chart-light', ...) to a stock photo name."""
    pk = pk or 0
    tone = tone or ("dark" if pk % 2 else "light")
    art = (art or "skyline").strip()
    if art in FALLBACK_PHOTOS:
        return art
    if art == "skyline":
        return f"skyline-{tone}-{pk % 3 + 1}"
    name = f"{art}-{tone}"
    return name if name in FALLBACK_PHOTOS else f"skyline-{tone}-{pk % 3 + 1}"


def fallback_photo_url(art, pk=0, tone=None):
    from django.templatetags.static import static
    return static(f"img/photos/{fallback_photo_name(art, pk, tone)}.jpg")


def unique_slug(instance, value, field="slug", qs=None, max_length=200):
    base = slugify(value)[: max_length - 8] or "item"
    model = instance.__class__
    qs = qs if qs is not None else model._default_manager.all()
    if instance.pk:
        qs = qs.exclude(pk=instance.pk)
    slug, i = base, 2
    while qs.filter(**{field: slug}).exists():
        slug = f"{base}-{i}"
        i += 1
    return slug


def emi(principal, annual_rate, months):
    """EMI = P*r*(1+r)^n / ((1+r)^n - 1)."""
    principal, months = float(principal), int(months)
    if months <= 0 or principal <= 0:
        return 0.0
    r = float(annual_rate) / 12 / 100
    if r == 0:
        return principal / months
    f = (1 + r) ** months
    return principal * r * f / (f - 1)


def client_ip(request):
    fwd = request.META.get("HTTP_X_FORWARDED_FOR")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def normalise_phone(raw):
    """Return a 10-digit Indian mobile number or None."""
    digits = "".join(c for c in str(raw or "") if c.isdigit())
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    if len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 10 and digits[0] in "6789":
        return digits
    return None
