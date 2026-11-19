"""Formatting and query-string helpers used by the templates."""

from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


def _indian_group(value):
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


@register.filter
def inr(value):
    """Format a number with Indian digit grouping and a rupee sign."""
    try:
        number = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        return value
    sign = "-" if number < 0 else ""
    return f"{sign}₹{_indian_group(number)}"


@register.filter
def short_inr(value):
    """Compact Indian price label: crore, lakh or plain rupees."""
    try:
        number = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        return value
    if number >= Decimal("10000000"):
        amount = number / Decimal("10000000")
        return f"₹{amount.normalize():,.2f} Cr".replace(".00", "")
    if number >= Decimal("100000"):
        amount = number / Decimal("100000")
        return f"₹{amount.normalize():,.2f} Lac".replace(".00", "")
    return inr(number)


@register.simple_tag(takes_context=True)
def query_replace(context, **kwargs):
    """Return the current query string with selected keys replaced or removed."""
    request = context.get("request")
    if request is None:
        return ""
    params = request.GET.copy()
    for key, value in kwargs.items():
        if value is None or value == "":
            params.pop(key, None)
        else:
            params[key] = value
    return params.urlencode()


@register.filter
def get_item(mapping, key):
    if hasattr(mapping, "get"):
        return mapping.get(key, "")
    return ""


@register.filter
def yes_no(value):
    return "Yes" if value else "No"
