from django.contrib import admin

from .models import Favorite, SavedSearch


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ["user", "property", "created_at"]
    raw_id_fields = ["user", "property"]


@admin.register(SavedSearch)
class SavedSearchAdmin(admin.ModelAdmin):
    list_display = ["name", "user", "alert_frequency", "last_sent_at"]
    list_filter = ["alert_frequency"]
