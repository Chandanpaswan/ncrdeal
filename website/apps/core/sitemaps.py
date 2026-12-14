from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from apps.blog.models import BlogPost
from apps.cms.models import Page
from apps.locations.models import City, Locality
from apps.projects.models import Builder, Project
from apps.properties.models import Property


class PropertySitemap(Sitemap):
    changefreq, priority, limit = "daily", 0.8, 5000

    def items(self):
        return Property.objects.live().select_related("city").order_by("-id")

    def lastmod(self, obj):
        return obj.updated_at


class ProjectSitemap(Sitemap):
    changefreq, priority = "weekly", 0.8

    def items(self):
        return Project.objects.public().select_related("city")

    def lastmod(self, obj):
        return obj.updated_at


class CitySitemap(Sitemap):
    changefreq, priority = "daily", 0.9

    def items(self):
        return City.objects.filter(is_active=True)


class LocalitySitemap(Sitemap):
    changefreq, priority = "weekly", 0.7

    def items(self):
        return Locality.objects.filter(is_active=True).select_related("city")


class BuilderSitemap(Sitemap):
    changefreq, priority = "monthly", 0.5

    def items(self):
        return Builder.objects.all()


class BlogSitemap(Sitemap):
    changefreq, priority = "monthly", 0.6

    def items(self):
        return BlogPost.objects.published()

    def lastmod(self, obj):
        return obj.updated_at


class PageSitemap(Sitemap):
    changefreq, priority = "monthly", 0.4

    def items(self):
        static = ["core:home", "projects:list", "projects:builders", "locations:index", "tools:index", "blog:list",
                  "cms:contact", "cms:faqs", "properties:agents", "properties:post"]
        return static + list(Page.objects.filter(is_active=True))

    def location(self, item):
        return reverse(item) if isinstance(item, str) else item.get_absolute_url()


sitemaps = {
    "properties": PropertySitemap, "projects": ProjectSitemap, "cities": CitySitemap, "localities": LocalitySitemap,
    "builders": BuilderSitemap, "blog": BlogSitemap, "pages": PageSitemap,
}
