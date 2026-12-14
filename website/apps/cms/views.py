from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from apps.blog.models import BlogPost
from apps.leads.services import create_enquiry
from apps.locations.models import City
from apps.projects.models import Builder, Project
from apps.properties.forms import EnquiryForm
from apps.properties.views import _enquiry_initial

from .models import FAQ, Page


def page(request, slug):
    p = get_object_or_404(Page, slug=slug, is_active=True)
    return render(request, "cms/page.html", {
        "page": p, "meta_title": p.meta_title or f"{p.title} | NCR Deal", "meta_description": p.meta_description or p.intro,
        "breadcrumbs": [("Home", "/"), (p.title, None)],
    })


def contact(request):
    form = EnquiryForm(request.POST or None, initial=_enquiry_initial(request))
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        create_enquiry(request, name=d["name"], phone=d["phone"], email=d.get("email", ""), message=d.get("message", ""),
                       enquiry_type="general", source="contact_page", consent=d["consent"])
        messages.success(request, "Thank you. Our team will call you back shortly.")
        return redirect("cms:contact")
    return render(request, "cms/contact.html", {
        "form": form, "meta_title": "Contact NCR Deal – Delhi NCR Property Experts",
        "meta_description": "Call, WhatsApp or write to NCR Deal for help buying, selling or renting property in Delhi NCR.",
        "breadcrumbs": [("Home", "/"), ("Contact", None)],
    })


def faqs(request):
    items = FAQ.objects.filter(is_active=True, locality__isnull=True, city__isnull=True, project__isnull=True)
    groups = {}
    for f in items:
        groups.setdefault(f.category or "General", []).append(f)
    schema = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": f.question, "acceptedAnswer": {"@type": "Answer", "text": f.answer}} for f in items]}
    return render(request, "cms/faqs.html", {
        "groups": groups, "faq_schema": schema, "meta_title": "FAQs – Buying, Renting & Listing Property | NCR Deal",
        "meta_description": "Answers to common questions about searching, posting and verifying property on NCR Deal.",
        "breadcrumbs": [("Home", "/"), ("FAQs", None)],
    })


def html_sitemap(request):
    return render(request, "cms/sitemap.html", {
        "cities": City.objects.filter(is_active=True).prefetch_related("localities"),
        "projects": Project.objects.public().select_related("city")[:200],
        "builders": Builder.objects.all(),
        "posts": BlogPost.objects.published()[:100],
        "pages": Page.objects.filter(is_active=True),
        "meta_title": "Sitemap | NCR Deal",
        "breadcrumbs": [("Home", "/"), ("Sitemap", None)],
    })
