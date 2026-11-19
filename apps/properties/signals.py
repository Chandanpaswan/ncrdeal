"""Price-drop alerts for favourited listings (tab 05)."""
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import Property


@receiver(pre_save, sender=Property)
def remember_old_price(sender, instance, **kwargs):
    instance._old_price = None
    if instance.pk:
        instance._old_price = sender.objects.filter(pk=instance.pk).values_list("price", flat=True).first()


@receiver(post_save, sender=Property)
def notify_price_drop(sender, instance, created, **kwargs):
    old = getattr(instance, "_old_price", None)
    if created or old is None or instance.price >= old or instance.status != Property.Status.APPROVED:
        return
    from apps.notifications.services import notify

    for fav in instance.favorited_by.select_related("user"):
        notify(fav.user, "Price drop on a saved property",
               f"{instance.title} is now {instance.price_label}.", instance.get_absolute_url(),
               notif_type="price_drop", email_template="emails/price_drop.txt",
               context={"property": instance})
