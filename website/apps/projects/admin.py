from django.contrib import admin

from .models import Builder, FloorPlan, Project, ProjectConfiguration, ProjectImage


@admin.register(Builder)
class BuilderAdmin(admin.ModelAdmin):
    list_display = ["name", "established_year", "total_projects", "is_verified"]
    prepopulated_fields = {"slug": ["name"]}
    raw_id_fields = ["user"]


class ConfigInline(admin.TabularInline):
    model = ProjectConfiguration
    extra = 1


class FloorPlanInline(admin.TabularInline):
    model = FloorPlan
    extra = 0


class ImageInline(admin.TabularInline):
    model = ProjectImage
    extra = 0


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ["name", "builder", "city", "locality", "status", "is_featured", "is_approved", "is_active"]
    list_filter = ["city", "status", "is_featured", "is_approved"]
    list_editable = ["is_featured", "is_approved", "is_active"]
    search_fields = ["name", "rera_id"]
    prepopulated_fields = {"slug": ["name"]}
    filter_horizontal = ["amenities"]
    raw_id_fields = ["locality"]
    inlines = [ConfigInline, FloorPlanInline, ImageInline]
