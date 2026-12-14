from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend

from apps.core.utils import normalise_phone


class EmailOrPhoneBackend(ModelBackend):
    """Log in with email or 10-digit mobile number plus password."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        User = get_user_model()
        username = (username or kwargs.get("email") or "").strip()
        if not username or not password:
            return None
        phone = normalise_phone(username)
        try:
            user = User.objects.get(phone=phone) if phone else User.objects.get(email__iexact=username)
        except User.DoesNotExist:
            User().set_password(password)  # equalise timing
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
