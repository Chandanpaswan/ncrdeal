from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth import views as auth_views
from django.core import signing
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.core.utils import client_ip, rate_limited
from apps.notifications.services import send_email
from apps.properties.models import Property

from .forms import CompleteProfileForm, LoginForm, OTPRequestForm, OTPVerifyForm, RegisterForm
from .models import Profile
from .otp import OTPError, issue_otp, verify_otp

User = get_user_model()
BACKEND = "apps.accounts.backends.EmailOrPhoneBackend"
VERIFY_SALT = "ncrdeal.email-verify"


def _safe_next(request, default="dashboard:home"):
    nxt = request.POST.get("next") or request.GET.get("next") or request.session.get("login_next")
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()},
                                               require_https=request.is_secure()):
        return nxt
    return reverse(default)


class LoginView(auth_views.LoginView):
    """Email/mobile + password, locked for 30 minutes after 5 failures (django-axes equivalent)."""

    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def _key(self):
        ident = self.request.POST.get("username", "").lower().strip()
        return f"login-fail:{ident}:{client_ip(self.request)}"

    def post(self, request, *args, **kwargs):
        from django.core.cache import cache

        if (cache.get(self._key()) or 0) >= settings.LOGIN_FAILURE_LIMIT:
            form = self.get_form()
            form.errors.clear()
            messages.error(request, "Too many failed attempts. Try again in 30 minutes or log in with OTP.")
            return self.render_to_response(self.get_context_data(form=form))
        return super().post(request, *args, **kwargs)

    def form_invalid(self, form):
        from django.core.cache import cache

        key = self._key()
        cache.set(key, (cache.get(key) or 0) + 1, settings.LOGIN_LOCKOUT_SECONDS)
        return super().form_invalid(form)


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")
    form = RegisterForm(request.POST or None, initial={"role": request.GET.get("role", "buyer")})
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user, backend=BACKEND)
        send_verification_email(request, user)
        messages.success(request, f"Welcome to NCR Deal, {user.first_name}! Please verify your email address — "
                                  "we've sent you a link.")
        return redirect(_safe_next(request))
    return render(request, "accounts/register.html", {"form": form})


def otp_login(request):
    """Step 1: mobile number → OTP SMS."""
    if request.GET.get("next"):
        request.session["login_next"] = request.GET["next"]
    form = OTPRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        phone = form.cleaned_data["phone"]
        try:
            issue_otp(phone, client_ip(request))
        except OTPError as exc:
            form.add_error("phone", str(exc))
        else:
            request.session["otp_phone"] = phone
            messages.info(request, f"We sent a 6-digit code to +91 {phone[:5]} {phone[5:]}.")
            return redirect("accounts:otp_verify")
    return render(request, "accounts/otp_request.html", {"form": form})


def otp_verify(request):
    """Step 2: verify code → log in existing user or create a new one."""
    phone = request.session.get("otp_phone")
    if not phone:
        return redirect("accounts:otp_login")
    form = OTPVerifyForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if rate_limited(f"otp-verify:{client_ip(request)}", 20, 900):
            form.add_error("code", "Too many attempts. Please wait and try again.")
        else:
            try:
                verify_otp(phone, form.cleaned_data["code"])
            except OTPError as exc:
                form.add_error("code", str(exc))
            else:
                user = User.objects.filter(phone=phone).first()
                is_new = user is None
                if is_new:
                    user = User(phone=phone, email=f"{phone}@phone.ncrdeal.invalid")
                    user.set_unusable_password()
                    user.save()
                user.is_phone_verified = True
                user.save(update_fields=["is_phone_verified"])
                login(request, user, backend=BACKEND)
                request.session.pop("otp_phone", None)
                if is_new or not user.first_name:
                    return redirect("accounts:complete_profile")
                nxt = _safe_next(request)
                request.session.pop("login_next", None)
                return redirect(nxt)
    return render(request, "accounts/otp_verify.html", {"form": form, "phone": phone})


def complete_profile(request):
    if not request.user.is_authenticated:
        return redirect("accounts:otp_login")
    user = request.user
    initial = {"email": "" if user.email.endswith(".invalid") else user.email}
    form = CompleteProfileForm(request.POST or None, instance=user, initial=initial)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        send_verification_email(request, user)
        messages.success(request, "Your account is ready.")
        nxt = _safe_next(request)
        request.session.pop("login_next", None)
        return redirect(nxt)
    return render(request, "accounts/complete_profile.html", {"form": form})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("core:home")


def send_verification_email(request, user):
    if user.is_email_verified or user.email.endswith(".invalid"):
        return
    token = signing.dumps({"u": user.pk, "e": user.email}, salt=VERIFY_SALT)
    link = request.build_absolute_uri(reverse("accounts:verify_email", args=[token]))
    send_email(user.email, "Verify your email — NCR Deal", "emails/verify_email.txt", {"user": user, "link": link})


def verify_email(request, token):
    try:
        data = signing.loads(token, salt=VERIFY_SALT, max_age=60 * 60 * 72)
    except signing.BadSignature:
        messages.error(request, "This verification link is invalid or has expired.")
        return redirect("core:home")
    updated = User.objects.filter(pk=data["u"], email=data["e"]).update(is_email_verified=True)
    if updated:
        messages.success(request, "Email verified. Thank you!")
    return redirect("dashboard:home" if request.user.is_authenticated else "accounts:login")


@require_POST
def resend_verification(request):
    if request.user.is_authenticated and not rate_limited(f"verify:{request.user.pk}", 3, 3600):
        send_verification_email(request, request.user)
        messages.info(request, "Verification email sent.")
    return redirect("dashboard:home")


def agent_list(request):
    profiles = (Profile.objects.filter(user__role=User.Role.AGENT, user__is_active=True)
                .select_related("user", "city").order_by("-is_verified", "company_name"))
    return render(request, "accounts/agent_list.html", {"profiles": profiles})


def agent_detail(request, slug):
    profile = get_object_or_404(Profile.objects.select_related("user", "city"), slug=slug,
                                user__role__in=[User.Role.AGENT, User.Role.BUILDER], user__is_active=True)
    listings = Property.objects.live().with_related().filter(lister=profile.user)
    return render(request, "accounts/agent_detail.html", {
        "profile": profile, "listings": listings[:12], "count": listings.count(),
        "localities": profile.localities_served.select_related("city"),
    })
