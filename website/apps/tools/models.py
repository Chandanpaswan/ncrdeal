from django.db import models

from apps.core.models import TimeStampedModel


class StampDutyRate(TimeStampedModel):
    class Buyer(models.TextChoices):
        MALE = "male", "Male"
        FEMALE = "female", "Female"
        JOINT = "joint", "Joint (male + female)"

    state = models.ForeignKey("locations.State", on_delete=models.CASCADE, related_name="stamp_duty_rates")
    buyer = models.CharField(max_length=6, choices=Buyer.choices)
    stamp_duty_pct = models.DecimalField(max_digits=5, decimal_places=2)
    registration_pct = models.DecimalField(max_digits=5, decimal_places=2, default=1)
    registration_cap = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True,
                                           help_text="Maximum registration fee in ₹, if any")
    registration_flat = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True,
                                            help_text="Flat fee in ₹ instead of a percentage, if any")
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["state", "buyer"], name="uniq_stamp_rate")]
        ordering = ["state", "buyer"]

    def __str__(self):
        return f"{self.state} – {self.get_buyer_display()}"
