"""XML sitemaps split by type with an index at /sitemap.xml (tab 07)."""
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from apps.blog.models import BlogPost
from apps.locations.models import City, Locality
from apps.projects.models import Builder, Project
from apps.properties.models import Property


class StaticSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.5

    def items(self):
        return ["core:home", "core:about", "core:contact", "core:faqs", "properties:post_landing", "projects:list",
                "blog:list", "tools:index", "tools:emi", "tools:eligibility", "tools:stamp_duty", "tools:area",
                "locations:index", "projects:builder_list"]

    def location(self, item):
        return reverse(item)


class PropertySitemap(Sitemap):
    changefreq = "daily"
    priority = 0.8
    limit = 5000

    def items(self):
        # Sample (demo) listings are never indexed.
        return Property.objects.live().filter(is_sample=False).order_by("-id")

    def lastmod(self, obj):
        return obj.updated_at


class ProjectSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.7

    def items(self):
        return Project.objects.public().filter(is_sample=False).select_related("city").order_by("pk")

    def lastmod(self, obj):
        return obj.updated_at


class CitySitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.9

    def items(self):
        return City.objects.filter(is_active=True)


class LocalitySitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return Locality.objects.filter(is_active=True).select_related("city")


class BlogSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.6

    def items(self):
        return BlogPost.objects.published()

    def lastmod(self, obj):
        return obj.updated_at


class BuilderSitemap(Sitemap):
    priority = 0.5

    def items(self):
        return Builder.objects.filter(is_sample=False)


SITEMAPS = {
    "pages": StaticSitemap, "properties": PropertySitemap, "projects": ProjectSitemap, "cities": CitySitemap,
    "localities": LocalitySitemap, "blog": BlogSitemap, "builders": BuilderSitemap,
}
