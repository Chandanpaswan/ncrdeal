"""Template helpers available in every template (registered as a builtin)."""
import json

from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from apps.core.utils import format_inr, indian_group, short_price

register = template.Library()


@register.filter
def inr(value):
    return format_inr(value)


@register.filter
def price(value):
    return short_price(value)


@register.filter
def num(value):
    try:
        return indian_group(value)
    except (TypeError, ValueError):
        return value


@register.filter
def get_item(mapping, key):
    return mapping.get(key, "") if hasattr(mapping, "get") else ""


@register.filter
def in_list(value, items):
    return str(value) in [str(i) for i in (items or [])]


@register.simple_tag(takes_context=True)
def query_replace(context, **kwargs):
    """Current query string with some keys replaced or (if empty) removed."""
    request = context.get("request")
    if request is None:
        return ""
    params = request.GET.copy()
    params.pop("partial", None)
    for key, value in kwargs.items():
        if value in (None, ""):
            params.pop(key, None)
        else:
            params[key] = value
    return params.urlencode()


@register.simple_tag
def jsonld(data):
    """Render a JSON-LD block safely (``</`` is escaped)."""
    payload = json.dumps(data, ensure_ascii=False, default=str).replace("</", "<\\/")
    return mark_safe(f'<script type="application/ld+json">{payload}</script>')


@register.simple_tag(takes_context=True)
def breadcrumbs(context, *args):
    """{% breadcrumbs "Noida" city_url "Sector 150" "" %} → visible trail + BreadcrumbList JSON-LD."""
    from django.template.loader import render_to_string

    request = context.get("request")
    base = f"{request.scheme}://{request.get_host()}" if request else ""
    crumbs = [("Home", "/")] + [(str(args[i]), args[i + 1] if i + 1 < len(args) else "") for i in range(0, len(args), 2)]
    schema = {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": n, "name": label, **({"item": base + url} if url else {})}
            for n, (label, url) in enumerate(crumbs, start=1)
        ],
    }
    return render_to_string("partials/breadcrumbs.html", {"crumbs": crumbs, "schema": schema})


@register.simple_tag
def faq_schema(faqs):
    data = {
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": f.question,
                        "acceptedAnswer": {"@type": "Answer", "text": f.answer}} for f in faqs],
    }
    return jsonld(data)


@register.filter
def schema_json(data):
    payload = json.dumps(data, ensure_ascii=False, default=str).replace("</", "<\\/")
    return mark_safe(payload)


@register.simple_tag
def status_badge(status, label=None):
    """Consistent dashboard status colours (tab 06)."""
    colours = {
        "pending": "warning text-dark", "approved": "success", "live": "success", "rejected": "danger",
        "expired": "secondary", "sold": "primary", "rented": "primary", "draft": "light text-dark",
        "new": "info text-dark", "contacted": "primary", "interested": "success", "won": "success",
        "lost": "secondary", "junk": "dark", "negotiation": "warning text-dark",
        "site_visit_scheduled": "info text-dark", "site_visit_done": "info text-dark",
        "resolved": "success", "open": "warning text-dark",
    }
    return format_html('<span class="badge rounded-pill bg-{}">{}</span>',
                       colours.get(status, "secondary"), label or str(status).replace("_", " ").title())
