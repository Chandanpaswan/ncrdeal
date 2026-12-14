"""Mobile OTP: 6 digits, stored hashed, 5-minute expiry, rate limited, locked after 5 wrong tries."""
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.core.cache import cache
from django.utils import timezone

from apps.notifications.services import send_sms

from .models import OTPCode


class OTPError(Exception):
    pass


def _rate_ok(key):
    limit, window = settings.OTP_RATE_LIMIT
    hits = cache.get(key, 0)
    if hits >= limit:
        return False
    cache.set(key, hits + 1, window)
    return True


def send_otp(phone, ip=None, purpose="login"):
    if not _rate_ok(f"otp:phone:{phone}") or (ip and not _rate_ok(f"otp:ip:{ip}")):
        raise OTPError("Too many OTP requests. Please try again in 15 minutes.")
    code = f"{secrets.randbelow(1_000_000):06d}"
    OTPCode.objects.filter(phone=phone, purpose=purpose, is_used=False).update(is_used=True)
    OTPCode.objects.create(
        phone=phone, code_hash=make_password(code), purpose=purpose, ip_address=ip,
        expires_at=timezone.now() + timedelta(minutes=settings.OTP_EXPIRY_MINUTES),
    )
    send_sms(phone, f"{code} is your NCR Deal verification code. It is valid for {settings.OTP_EXPIRY_MINUTES} minutes. Do not share it.")
    return code


def verify_otp(phone, code, purpose="login"):
    otp = OTPCode.objects.filter(phone=phone, purpose=purpose, is_used=False).first()
    if not otp or otp.expires_at < timezone.now():
        raise OTPError("The code has expired. Please request a new one.")
    if otp.attempts >= settings.OTP_MAX_ATTEMPTS:
        raise OTPError("Too many wrong attempts. Please request a new code.")
    if not check_password(str(code).strip(), otp.code_hash):
        otp.attempts += 1
        otp.save(update_fields=["attempts"])
        left = settings.OTP_MAX_ATTEMPTS - otp.attempts
        raise OTPError(f"Incorrect code. {left} attempt{'s' if left != 1 else ''} left." if left else "Too many wrong attempts. Please request a new code.")
    otp.is_used = True
    otp.save(update_fields=["is_used"])
    return True
