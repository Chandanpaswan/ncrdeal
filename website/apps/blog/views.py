from django.core.paginator import Paginator
from django.db.models import F
from django.shortcuts import get_object_or_404, render

from apps.properties.models import Property

from .models import BlogCategory, BlogPost


def post_list(request, category_slug=None):
    category = get_object_or_404(BlogCategory, slug=category_slug) if category_slug else None
    qs = BlogPost.objects.published().select_related("category", "author")
    if category:
        qs = qs.filter(category=category)
    if request.GET.get("tag"):
        qs = qs.filter(tags__slug=request.GET["tag"])
    page = Paginator(qs, 9).get_page(request.GET.get("page"))
    title = category.name if category else "Property Guides, News & Insights"
    return render(request, "blog/list.html", {
        "page_obj": page, "category": category, "categories": BlogCategory.objects.all(),
        "heading": title,
        "meta_title": category.meta_title if category and category.meta_title else f"{title} – Delhi NCR Real Estate Blog | NCR Deal",
        "meta_description": (category.description if category else "Buying guides, locality guides, market news, legal and home-loan advice for Delhi NCR property buyers and owners.")[:160],
        "breadcrumbs": [("Home", "/"), ("Blog", "/blog/" if category else None)] + ([(category.name, None)] if category else []),
    })


def post_detail(request, slug):
    post = get_object_or_404(BlogPost.objects.published().select_related("category", "author"), slug=slug)
    BlogPost.objects.filter(pk=post.pk).update(views=F("views") + 1)
    related = BlogPost.objects.published().filter(category=post.category).exclude(pk=post.pk)[:3]
    locs = post.related_localities.all()
    listings = Property.objects.available().with_related().filter(locality__in=locs)[:4] if locs else []
    abs_url = request.build_absolute_uri(post.get_absolute_url())
    schema = {
        "@context": "https://schema.org", "@type": "BlogPosting", "headline": post.title, "url": abs_url,
        "datePublished": post.published_at.isoformat(), "dateModified": post.updated_at.isoformat(),
        "image": request.build_absolute_uri(post.image_url), "description": post.excerpt,
        "author": {"@type": "Person", "name": post.author.display_name if post.author else "NCR Deal"},
        "publisher": {"@type": "Organization", "name": "NCR Deal"},
    }
    return render(request, "blog/detail.html", {
        "post": post, "related": related, "listings": listings, "schema": schema,
        "meta_title": post.meta_title or f"{post.title} | NCR Deal",
        "meta_description": post.meta_description or post.excerpt[:160],
        "og_image": request.build_absolute_uri(post.image_url), "og_type": "article",
        "breadcrumbs": [("Home", "/"), ("Blog", "/blog/"), (post.category.name, post.category.get_absolute_url()), (post.title, None)],
    })


def blog_slug(request, slug):
    """/blog/{category}/ and /blog/{post-slug}/ share one URL shape (doc 07)."""
    if BlogCategory.objects.filter(slug=slug).exists():
        return post_list(request, category_slug=slug)
    return post_detail(request, slug)
