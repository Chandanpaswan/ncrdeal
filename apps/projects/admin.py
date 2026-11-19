from django.contrib import admin

from apps.locations.admin import FAQInline

from .models import Builder, FloorPlan, Project, ProjectConfiguration, ProjectImage


class ConfigurationInline(admin.TabularInline):
    model = ProjectConfiguration
    extra = 1


class FloorPlanInline(admin.TabularInline):
    model = FloorPlan
    extra = 0


class ProjectImageInline(admin.TabularInline):
    model = ProjectImage
    extra = 1


@admin.register(Builder)
class BuilderAdmin(admin.ModelAdmin):
    list_display = ["name", "established_year", "total_projects", "is_verified", "is_sample"]
    list_filter = ["is_verified", "is_sample"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ["name", "builder", "city", "locality", "status", "min_price", "is_featured", "is_active", "is_sample"]
    list_filter = ["status", "city", "project_type", "is_featured", "is_active", "is_sample"]
    search_fields = ["name", "builder__name", "rera_id"]
    prepopulated_fields = {"slug": ["name"]}
    autocomplete_fields = ["builder", "city", "locality"]
    filter_horizontal = ["amenities"]
    inlines = [ConfigurationInline, FloorPlanInline, ProjectImageInline, FAQInline]
