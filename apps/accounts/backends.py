from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend

from apps.core.utils import normalise_phone


class EmailOrPhoneBackend(ModelBackend):
    """Password login with either the email address or the 10-digit mobile number."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        User = get_user_model()
        username = (username or kwargs.get("email") or "").strip()
        if not username or password is None:
            return None
        phone = normalise_phone(username)
        lookup = {"phone": phone} if phone and "@" not in username else {"email__iexact": username}
        try:
            user = User.objects.get(**lookup)
        except User.DoesNotExist:
            User().set_password(password)  # equalise timing
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
