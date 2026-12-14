from django.contrib import admin

from .models import BlogCategory, BlogPost, Tag


@admin.register(BlogCategory)
class CategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ["name"]}


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ["name"]}


@admin.register(BlogPost)
class PostAdmin(admin.ModelAdmin):
    list_display = ["title", "category", "status", "published_at", "views"]
    list_filter = ["status", "category"]
    search_fields = ["title"]
    prepopulated_fields = {"slug": ["title"]}
    filter_horizontal = ["tags", "related_localities"]
