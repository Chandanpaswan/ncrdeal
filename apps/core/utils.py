"""Small helpers: Indian price formatting, EMI maths, slugs and rate limiting."""
import hashlib
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.core.cache import cache
from django.utils.text import slugify

CRORE = Decimal("10000000")
LAKH = Decimal("100000")


def _to_decimal(value):
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None


def indian_group(value):
    """1234567 -> '12,34,567'."""
    digits = str(int(abs(value)))
    if len(digits) <= 3:
        return digits
    head, tail = digits[:-3], digits[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return ",".join(groups + [tail])


def _trim(number):
    text = f"{number:.2f}".rstrip("0").rstrip(".")
    return text


def format_inr(value):
    """Full rupee amount with Indian grouping: ₹ 12,34,567."""
    number = _to_decimal(value)
    if number is None:
        return ""
    return f"₹ {'-' if number < 0 else ''}{indian_group(number)}"


def short_price(value):
    """Compact price label per tab 02: ₹ 85 Lakh, ₹ 1.25 Cr, ₹ 25,000."""
    number = _to_decimal(value)
    if number is None:
        return ""
    if number >= CRORE:
        return f"₹ {_trim(number / CRORE)} Cr"
    if number >= LAKH:
        return f"₹ {_trim(number / LAKH)} Lakh"
    return format_inr(number)


def emi(principal, annual_rate, months):
    """EMI = P × r × (1 + r)^n / ((1 + r)^n − 1), r = monthly rate (tab 05)."""
    principal = float(principal)
    months = int(months)
    if principal <= 0 or months <= 0:
        return 0.0
    r = float(annual_rate) / 12 / 100
    if r == 0:
        return principal / months
    factor = (1 + r) ** months
    return principal * r * factor / (factor - 1)


def loan_eligibility(monthly_income, existing_emi, annual_rate, months, foir=0.5):
    """Maximum loan given a fixed obligation-to-income ratio (default 50%)."""
    available = float(monthly_income) * foir - float(existing_emi)
    if available <= 0:
        return 0.0
    per_lakh = emi(100000, annual_rate, months)
    return available / per_lakh * 100000 if per_lakh else 0.0


def unique_slug(instance, value, field="slug", max_length=200):
    base = slugify(value)[:max_length].strip("-") or "item"
    slug = base
    model = type(instance)
    n = 2
    while model.objects.filter(**{field: slug}).exclude(pk=instance.pk).exists():
        suffix = f"-{n}"
        slug = f"{base[: max_length - len(suffix)]}{suffix}"
        n += 1
    return slug


def client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "0.0.0.0")


def ip_hash(request):
    raw = f"{client_ip(request)}:{settings.SECRET_KEY}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def rate_limited(key, limit, window):
    """Return True when ``key`` has been hit more than ``limit`` times in ``window`` seconds."""
    cache_key = f"rl:{key}"
    added = cache.add(cache_key, 1, window)
    if added:
        return False
    try:
        count = cache.incr(cache_key)
    except ValueError:
        cache.set(cache_key, 1, window)
        return False
    return count > limit


def normalise_phone(value):
    """Return a 10-digit Indian mobile number or '' if invalid."""
    digits = "".join(ch for ch in str(value or "") if ch.isdigit())
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 10 and digits[0] in "6789":
        return digits
    return ""
