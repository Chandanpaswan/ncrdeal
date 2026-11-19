"""SMS delivery. Swap SMS_BACKEND for a DLT-registered gateway (MSG91 / Twilio / Fast2SMS)."""
import logging

from django.conf import settings
from django.utils.module_loading import import_string

logger = logging.getLogger(__name__)


class ConsoleSMSBackend:
    """Development backend: prints the message to the server console."""

    def send(self, phone, message):
        logger.warning("SMS to +91%s: %s", phone, message)
        print(f"\n[SMS to +91{phone}] {message}\n")
        return True


class MemorySMSBackend:
    """Test backend: keeps messages in memory."""

    outbox = []

    def send(self, phone, message):
        self.outbox.append((phone, message))
        return True


def send_sms(phone, message):
    backend = import_string(settings.SMS_BACKEND)()
    return backend.send(phone, message)
