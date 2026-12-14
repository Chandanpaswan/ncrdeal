"""Demo accounts that own the seeded demo content.

No password is stored in code. Demo accounts are created DISABLED (inactive, unusable password)
so nobody can log in with them. To enable them on a private dev machine, set the DEMO_PASSWORD
environment variable and run `manage.py ensure_demo_users`.

`ensure_demo_users()` is idempotent and only ever touches the e-mail addresses listed here.
"""
import os

from django.db import transaction

from .models import User

DEMO_PASSWORD = os.environ.get("DEMO_PASSWORD", "")  # empty = demo logins disabled

# email, first, last, role, phone, is_staff, is_superuser
DEMO_USERS = [
    ("admin@ncrdeal.com", "Site", "Admin", User.Role.ADMIN, None, True, True),
    ("staff@ncrdeal.com", "Priya", "Staff", User.Role.STAFF, "9000000002", True, False),
    ("owner@example.com", "Rahul", "Owner", User.Role.OWNER, "9000000003", False, False),
    ("agent@example.com", "Aman", "Agent", User.Role.AGENT, "9000000004", False, False),
    ("builder@example.com", "Neha", "Builder", User.Role.BUILDER, "9000000005", False, False),
    ("buyer@example.com", "Kavya", "Buyer", User.Role.BUYER, "9000000006", False, False),
]

DEMO_EMAILS = [row[0] for row in DEMO_USERS]


@transaction.atomic
def ensure_demo_users(reset_password=True):
    """Return a list of (email, action) where action is 'created', 'repaired' or 'ok'."""
    report = []
    for email, first, last, role, phone, is_staff, is_superuser in DEMO_USERS:
        user = User.objects.filter(email__iexact=email).first()
        # never steal a phone number that another (real) account already uses
        if phone and User.objects.filter(phone=phone).exclude(email__iexact=email).exists():
            phone = None
        if user is None:
            user = User(email=email, first_name=first, last_name=last, phone=phone,
                        is_phone_verified=bool(phone), is_email_verified=True)
            action = "created"
        else:
            action = "ok"
        changed = action == "created"
        enabled = bool(DEMO_PASSWORD)
        for field, value in (("role", role), ("is_staff", is_staff), ("is_superuser", is_superuser), ("is_active", enabled)):
            if getattr(user, field) != value:
                setattr(user, field, value)
                changed = True
        if phone and not user.phone:
            user.phone, user.is_phone_verified = phone, True
            changed = True
        if not enabled:
            if user.has_usable_password():
                user.set_unusable_password()
                changed = True
        elif reset_password and (action == "created" or not user.check_password(DEMO_PASSWORD)):
            user.set_password(DEMO_PASSWORD)  # hashed by Django's PASSWORD_HASHERS, never stored in plain text
            changed = True
        if changed:
            user.save()
            if action == "ok":
                action = "repaired"
        report.append((email, action))
    return report
