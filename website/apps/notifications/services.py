"""Email, SMS and in-app notifications.

Calls are synchronous for now. In production run them through Celery (doc 03) by wrapping
these functions in tasks; every caller already goes through this module.
"""
import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags

from .models import EmailLog, Notification

log = logging.getLogger("ncrdeal")


def notify(user, title, message="", link="", notif_type="system"):
    if user is None:
        return None
    return Notification.objects.create(user=user, title=title, message=message, link=link, notif_type=notif_type)


def send_email(to, subject, template, context=None):
    to_list = [to] if isinstance(to, str) else [t for t in to if t]
    if not to_list:
        return
    ctx = {"site_url": settings.SITE_URL, **(context or {})}
    html = render_to_string(f"emails/{template}.html", ctx)
    try:
        msg = EmailMultiAlternatives(subject, strip_tags(html), settings.DEFAULT_FROM_EMAIL, to_list)
        msg.attach_alternative(html, "text/html")
        msg.send()
        EmailLog.objects.create(to=", ".join(to_list), subject=subject, template=template)
    except Exception as exc:  # never break a page because mail failed
        log.exception("Email failed")
        EmailLog.objects.create(to=", ".join(to_list), subject=subject, template=template, status="failed", error=str(exc))


def send_sms(phone, text):
    """SMS gateway hook. 'console' backend logs the message (development)."""
    if settings.SMS_BACKEND == "console":
        log.info("SMS to %s: %s", phone, text)
        print(f"[SMS to {phone}] {text}")
        return True
    # Plug MSG91 / Twilio / Fast2SMS here using settings.SMS_API_KEY and the DLT template id.
    log.warning("SMS backend %s not configured", settings.SMS_BACKEND)
    return False
