"""XML sitemap definitions."""

from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Guide, Location, Property, PropertyCategory


class StaticViewSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return [
            "properties:home",
            "properties:list",
            "properties:submit_property",
            "properties:about",
            "properties:contact",
            "properties:guide_list",
            "properties:privacy",
        ]

    def location(self, item):
        return reverse(item)


class PropertySitemap(Sitemap):
    changefreq = "daily"
    priority = 0.9

    def items(self):
        # Sample listings are demonstration data and should not be indexed as real
        # inventory. They become crawlable automatically once a staff member
        # replaces them with approved, non-sample records.
        return Property.objects.public().filter(is_sample=False).order_by("-updated_at")

    def lastmod(self, obj):
        return obj.updated_at


class LocationSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.7

    def items(self):
        return Location.objects.filter(is_active=True).order_by("city", "locality")

    def lastmod(self, obj):
        return obj.updated_at


class CategorySitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.7

    def items(self):
        return PropertyCategory.objects.filter(is_active=True).order_by("order", "name")

    def lastmod(self, obj):
        return obj.updated_at


class GuideSitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.6

    def items(self):
        return Guide.objects.filter(is_published=True).order_by("-published_at")

    def lastmod(self, obj):
        return obj.updated_at
