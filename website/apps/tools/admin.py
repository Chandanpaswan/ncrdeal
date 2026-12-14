from django.contrib import admin

from .models import StampDutyRate


@admin.register(StampDutyRate)
class StampDutyRateAdmin(admin.ModelAdmin):
    list_display = ["state", "buyer", "stamp_duty_pct", "registration_pct", "registration_cap", "registration_flat"]
    list_editable = ["stamp_duty_pct", "registration_pct", "registration_cap", "registration_flat"]
