from django.contrib import admin

from .models import FAQ, Banner, Page, Redirect, SEOMeta, SiteSetting, Testimonial


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    list_display = ["title", "slug", "is_active", "updated_at"]
    prepopulated_fields = {"slug": ["title"]}


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ["title", "position", "start_date", "end_date", "order", "is_active"]
    list_editable = ["order", "is_active"]


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ["question", "category", "city", "locality", "project", "order", "is_active"]
    list_filter = ["category", "city"]
    raw_id_fields = ["locality", "project"]


admin.site.register(Testimonial)


@admin.register(SEOMeta)
class SEOMetaAdmin(admin.ModelAdmin):
    list_display = ["path", "meta_title", "robots"]
    search_fields = ["path"]


@admin.register(Redirect)
class RedirectAdmin(admin.ModelAdmin):
    list_display = ["old_path", "new_path", "status_code", "hits"]
    search_fields = ["old_path", "new_path"]


@admin.register(SiteSetting)
class SiteSettingAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not SiteSetting.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
