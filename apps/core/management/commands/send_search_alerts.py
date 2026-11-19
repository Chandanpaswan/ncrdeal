"""Saved-search email alerts (tab 05). Run daily from cron / Celery Beat: `manage.py send_search_alerts`."""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.http import QueryDict
from django.utils import timezone

from apps.favorites.models import SavedSearch
from apps.notifications.services import notify
from apps.properties.search import SearchParams, search


class Command(BaseCommand):
    help = "Email users new listings that match their saved searches."

    def add_arguments(self, parser):
        parser.add_argument("--frequency", choices=["instant", "daily", "weekly"], default="daily")

    def handle(self, *args, **opts):
        now = timezone.now()
        window = {"instant": timedelta(hours=1), "daily": timedelta(days=1), "weekly": timedelta(days=7)}[opts["frequency"]]
        sent = 0
        for s in SavedSearch.objects.filter(alert_frequency=opts["frequency"], user__is_active=True,
                                            user__email_alerts=True).select_related("user"):
            since = s.last_sent_at or (now - window)
            params = SearchParams.from_querydict(QueryDict(s.querystring))
            params.sort = "newest"
            matches = list(search(params).filter(published_at__gt=since)[:10])
            if matches:
                notify(s.user, f"{len(matches)} new match{'es' if len(matches) > 1 else ''} for “{s.name}”",
                       ", ".join(m.title for m in matches[:3]), f"/search/?{s.querystring}", notif_type="search_alert",
                       email_template="emails/search_alert.txt", context={"search": s, "matches": matches})
                sent += 1
            s.last_sent_at = now
            s.save(update_fields=["last_sent_at"])
        self.stdout.write(f"Sent {sent} alert(s).")
