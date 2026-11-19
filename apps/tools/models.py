from django.db import models

from apps.core.models import TimeStampedModel


class StampDutyRate(TimeStampedModel):
    """State-wise stamp duty and registration rates, managed in admin (tab 05 · Tools)."""

    class Buyer(models.TextChoices):
        MALE = "male", "Male"
        FEMALE = "female", "Female"
        JOINT = "joint", "Joint (male + female)"

    state = models.ForeignKey("locations.State", on_delete=models.CASCADE, related_name="stamp_duty_rates")
    buyer = models.CharField(max_length=6, choices=Buyer.choices)
    stamp_duty_percent = models.DecimalField(max_digits=5, decimal_places=2)
    registration_percent = models.DecimalField(max_digits=5, decimal_places=2, default=1)
    registration_cap = models.PositiveIntegerField(null=True, blank=True, help_text="Maximum registration fee (₹)")
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["state__name", "buyer"]
        constraints = [models.UniqueConstraint(fields=["state", "buyer"], name="unique_rate_per_state_buyer")]

    def __str__(self):
        return f"{self.state} — {self.get_buyer_display()}"
