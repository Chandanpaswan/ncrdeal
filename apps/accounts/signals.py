from django.conf import settings
from django.contrib.auth.signals import user_logged_in
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.core.utils import client_ip

from .models import Profile


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.get_or_create(user=instance)


@receiver(user_logged_in)
def record_login_ip(sender, request, user, **kwargs):
    if request is not None:
        type(user).objects.filter(pk=user.pk).update(last_login_ip=client_ip(request))
