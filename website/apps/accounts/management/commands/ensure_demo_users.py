from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.demo import DEMO_PASSWORD, ensure_demo_users


class Command(BaseCommand):
    help = "Create or repair the six demo accounts. They stay disabled unless the DEMO_PASSWORD env var is set."

    def add_arguments(self, parser):
        parser.add_argument("--keep-passwords", action="store_true", help="Do not reset existing demo passwords.")
        parser.add_argument("--allow-production", action="store_true",
                            help="Required when DEBUG is False. Demo accounts with a known password must not exist on a live site.")

    def handle(self, *args, **opts):
        if not settings.DEBUG and not opts["allow_production"]:
            raise CommandError("DEBUG is False. Refusing to create demo accounts with a public password on a live site "
                               "(pass --allow-production only for a private staging server).")
        for email, action in ensure_demo_users(reset_password=not opts["keep_passwords"]):
            style = self.style.SUCCESS if action == "ok" else self.style.WARNING
            self.stdout.write(style(f"  {action:9} {email}"))
        if not DEMO_PASSWORD:
            self.stdout.write("DEMO_PASSWORD is not set: demo accounts are disabled (no login possible).")
