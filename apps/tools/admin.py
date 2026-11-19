from django.contrib import admin

from .models import StampDutyRate


@admin.register(StampDutyRate)
class StampDutyRateAdmin(admin.ModelAdmin):
    list_display = ["state", "buyer", "stamp_duty_percent", "registration_percent", "registration_cap"]
    list_filter = ["state"]
    list_editable = ["stamp_duty_percent", "registration_percent", "registration_cap"]
