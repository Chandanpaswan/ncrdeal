"""Email + in-app notifications. Synchronous for now; move send_email to a Celery task in production."""
import html
import logging

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string

from .models import EmailLog, Notification

logger = logging.getLogger(__name__)


def send_email(to, subject, template, context=None):
    recipients = [r for r in ([to] if isinstance(to, str) else to) if r]
    if not recipients:
        return False
    from apps.cms.models import SiteSetting

    ctx = {"site": SiteSetting.load(), "site_url": settings.SITE_URL, **(context or {})}
    body = html.unescape(render_to_string(template, ctx))  # plain-text emails: undo HTML autoescaping
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, recipients)
        EmailLog.objects.create(to=", ".join(recipients), subject=subject, template=template)
        return True
    except Exception as exc:  # noqa: BLE001 - log and continue, never break the request
        logger.exception("Email failed: %s", subject)
        EmailLog.objects.create(to=", ".join(recipients), subject=subject, template=template,
                                status="failed", error=str(exc))
        return False


def notify(user, title, message="", link="", notif_type="general", email_template=None, context=None):
    Notification.objects.create(user=user, title=title, message=message, link=link, notif_type=notif_type)
    if email_template and user.email and getattr(user, "email_alerts", True):
        send_email(user.email, title, email_template, {"user": user, "link": link, "message": message,
                                                       **(context or {})})


def team_emails():
    from django.contrib.auth import get_user_model

    User = get_user_model()
    emails = list(settings.ADMIN_NOTIFY_EMAILS)
    if not emails:
        emails = list(User.objects.filter(is_active=True, role=User.Role.ADMIN).values_list("email", flat=True))
    return emails
