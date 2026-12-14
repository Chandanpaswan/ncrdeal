from django.contrib import admin

from .models import Favorite, SavedSearch

admin.site.register(Favorite)
admin.site.register(SavedSearch)
