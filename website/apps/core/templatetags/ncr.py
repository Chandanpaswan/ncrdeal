import json
from decimal import Decimal

from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.utils.timesince import timesince

from apps.core.utils import format_inr, indian_grouping

register = template.Library()


@register.filter
def inr(value, short=True):
    return format_inr(value, short=short not in (False, "full"))


@register.filter
def inr_full(value):
    return format_inr(value, short=False)


@register.filter
def indian(value):
    try:
        return indian_grouping(Decimal(value))
    except Exception:
        return value


@register.filter
def ago(value):
    if not value:
        return ""
    t = timesince(value).split(",")[0]
    return "today" if t.startswith("0") else f"{t} ago"


@register.filter
def lines(value):
    return [l.strip() for l in (value or "").splitlines() if l.strip()]


@register.filter
def get_item(d, key):
    try:
        return d.get(key)
    except AttributeError:
        return None


@register.filter
def in_list(value, lst):
    return str(value) in [str(x) for x in (lst or [])]


@register.simple_tag(takes_context=True)
def url_replace(context, **kwargs):
    """Rebuild the current query string with some keys replaced (pagination, sort)."""
    q = context["request"].GET.copy()
    q.pop("partial", None)
    for k, v in kwargs.items():
        if v in (None, ""):
            q.pop(k, None)
        else:
            q[k] = v
    s = q.urlencode()
    return "?" + s if s else "?"


@register.simple_tag
def json_ld(data):
    return format_html('<script type="application/ld+json">{}</script>',
                       mark_safe(json.dumps(data, default=str, ensure_ascii=False).replace("</", "<\\/")))


@register.filter
def to_json(value):
    return mark_safe(json.dumps(value, default=str).replace("</", "<\\/"))


@register.simple_tag(takes_context=True)
def abs_url(context, path=""):
    return context.get("SITE_URL", "") + (path or context["request"].path)


@register.filter
def status_badge(status):
    return {
        "draft": "secondary", "pending": "warning", "approved": "success", "rejected": "danger",
        "expired": "secondary", "sold": "navy", "rented": "navy",
    }.get(status, "secondary")


@register.filter
def status_label(status):
    return {"approved": "Live", "pending": "Pending", "draft": "Draft", "rejected": "Rejected",
            "expired": "Expired", "sold": "Sold", "rented": "Rented"}.get(status, status.title())


@register.filter
def stars(n):
    n = int(n or 0)
    return "★" * n + "☆" * (5 - n)


@register.filter
def bs(field):
    """Render a bound field's widget with Bootstrap classes (keeps any classes already set)."""
    from django import forms as djforms
    w = field.field.widget
    existing = w.attrs.get("class", "")
    if isinstance(w, (djforms.CheckboxInput, djforms.RadioSelect, djforms.CheckboxSelectMultiple)):
        base = ""
    elif isinstance(w, (djforms.Select, djforms.SelectMultiple)):
        base = "form-select"
    else:
        base = "form-control"
    classes = existing if ("form-" in existing or not base) else f"{existing} {base}".strip()
    attrs = {}
    if field.errors:
        classes = f"{classes} is-invalid".strip()
        attrs["aria-invalid"] = "true"
        attrs["aria-describedby"] = f"{field.id_for_label}-err"
    if classes:
        attrs["class"] = classes
    return field.as_widget(attrs=attrs)
