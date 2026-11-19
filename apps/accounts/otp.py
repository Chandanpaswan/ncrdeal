"""Mobile OTP flow (tab 05): 6 digits, hashed, 5-minute expiry, rate-limited, locked after 5 wrong tries."""
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.utils import timezone

from apps.core.utils import rate_limited

from .models import OTPCode
from .sms import send_sms


class OTPError(Exception):
    pass


def issue_otp(phone, ip, purpose=OTPCode.Purpose.LOGIN):
    limit, window = settings.OTP_RATE_LIMIT, settings.OTP_RATE_WINDOW
    if rate_limited(f"otp:phone:{phone}", limit, window) or rate_limited(f"otp:ip:{ip}", limit, window):
        raise OTPError("Too many OTP requests. Please try again in 15 minutes.")
    code = f"{secrets.randbelow(1_000_000):06d}"
    OTPCode.objects.filter(phone=phone, purpose=purpose, is_used=False).update(is_used=True)
    OTPCode.objects.create(
        phone=phone,
        purpose=purpose,
        code_hash=make_password(code),
        expires_at=timezone.now() + timedelta(minutes=settings.OTP_EXPIRY_MINUTES),
    )
    send_sms(phone, f"{code} is your NCR Deal verification code. It expires in "
                    f"{settings.OTP_EXPIRY_MINUTES} minutes. Do not share it with anyone.")
    return code


def verify_otp(phone, code, purpose=OTPCode.Purpose.LOGIN):
    otp = OTPCode.objects.filter(phone=phone, purpose=purpose, is_used=False).first()
    if otp is None or otp.expires_at < timezone.now():
        raise OTPError("This code has expired. Please request a new one.")
    if otp.attempts >= settings.OTP_MAX_ATTEMPTS:
        raise OTPError("Too many wrong attempts. Please request a new code.")
    if not check_password(str(code).strip(), otp.code_hash):
        otp.attempts += 1
        if otp.attempts >= settings.OTP_MAX_ATTEMPTS:
            otp.is_used = True
        otp.save(update_fields=["attempts", "is_used"])
        remaining = max(settings.OTP_MAX_ATTEMPTS - otp.attempts, 0)
        raise OTPError(f"Incorrect code. {remaining} attempt(s) left." if remaining else
                       "Too many wrong attempts. Please request a new code.")
    otp.is_used = True
    otp.save(update_fields=["is_used"])
    return True
