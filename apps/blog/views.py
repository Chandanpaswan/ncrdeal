from django.core.paginator import Paginator
from django.db.models import F
from django.http import Http404
from django.shortcuts import render

from apps.properties.models import Property

from .models import BlogCategory, BlogPost, Tag


def post_list(request, category=None):
    qs = BlogPost.objects.published().select_related("category", "author")
    tag = None
    if category:
        qs = qs.filter(category=category)
    if request.GET.get("tag"):
        tag = Tag.objects.filter(slug=request.GET["tag"]).first()
        if tag:
            qs = qs.filter(tags=tag)
    page_obj = Paginator(qs, 9).get_page(request.GET.get("page"))
    return render(request, "blog/list.html", {
        "page_obj": page_obj, "category": category, "tag": tag,
        "categories": BlogCategory.objects.all(),
    })


def resolve(request, slug):
    """/blog/{category}/ and /blog/{post-slug}/ share one URL level (tab 07)."""
    category = BlogCategory.objects.filter(slug=slug).first()
    if category:
        return post_list(request, category)
    post = BlogPost.objects.published().select_related("category", "author").filter(slug=slug).first()
    if post is None:
        if request.user.is_authenticated and request.user.is_team:
            post = BlogPost.objects.filter(slug=slug).first()
        if post is None:
            raise Http404
    BlogPost.objects.filter(pk=post.pk).update(views=F("views") + 1)
    localities = post.related_localities.all()
    related_listings = Property.objects.live().with_related().filter(locality__in=localities)[:4] if localities else []
    base = f"{request.scheme}://{request.get_host()}"
    article_schema = {
        "@context": "https://schema.org", "@type": "BlogPosting", "headline": post.title[:110],
        "description": post.excerpt, "url": base + post.get_absolute_url(),
        "datePublished": post.published_at.isoformat() if post.published_at else None,
        "dateModified": post.updated_at.isoformat(),
        "author": {"@type": "Person", "name": post.author.display_name} if post.author else None,
        "publisher": {"@type": "Organization", "name": "NCR Deal"},
        "image": base + post.featured_image.url if post.featured_image else None,
    }
    return render(request, "blog/detail.html", {
        "article_schema": {k: v for k, v in article_schema.items() if v},
        "post": post,
        "related_posts": BlogPost.objects.published().filter(category=post.category).exclude(pk=post.pk)[:3],
        "related_listings": related_listings,
        "categories": BlogCategory.objects.all(),
    })
