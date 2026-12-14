from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters

from apps.core.utils import client_ip

from .forms import CompleteProfileForm, LoginForm, OTPPhoneForm, OTPVerifyForm, RegisterForm
from .models import User
from .otp import OTPError, send_otp, verify_otp


# Pages that are never a useful place to land after logging in.
_NO_RETURN = ("/accounts/", "/api/")


def role_home(user):
    """Every role has one dashboard entry point; /dashboard/ renders the right one for the user's role."""
    return "dashboard:home"


def _next_url(request, user=None, default=None):
    """Where to go after login: a safe, useful `next` the user may open, else the role's dashboard."""
    default = default or (role_home(user) if user else "dashboard:home")
    nxt = request.POST.get("next") or request.GET.get("next") or request.session.get("login_next")
    if not nxt or not url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return default
    path = nxt.split("?", 1)[0]
    if path == "/" or path.startswith(_NO_RETURN):
        return default  # logging in from the home page / header should open the dashboard
    if user is not None:
        if path.startswith("/dashboard/admin/") and not user.is_team:
            return default
        if path.startswith("/" + settings.ADMIN_URL.strip("/") + "/") and not user.is_staff:
            return default
    return nxt


def _login(request, user, remember=True):
    user.last_login_ip = client_ip(request)
    user.save(update_fields=["last_login_ip"])
    login(request, user, backend="apps.accounts.backends.EmailOrPhoneBackend")  # rotates the session key
    if not remember:
        request.session.set_expiry(0)  # session cookie ends when the browser closes
    request.session.pop("login_next", None)


@sensitive_post_parameters("password")
@csrf_protect
@never_cache
def login_view(request):
    if request.user.is_authenticated:
        return redirect(_next_url(request, request.user))
    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        nxt = _next_url(request, form.user)
        _login(request, form.user, remember=form.cleaned_data.get("remember", False))
        messages.success(request, f"Welcome back, {form.user.display_name}.")
        return redirect(nxt)
    ctx = {"form": form, "otp_form": OTPPhoneForm(), "next": request.POST.get("next") or request.GET.get("next", "")}
    return render(request, "accounts/login.html", ctx)


@sensitive_post_parameters("password")
def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")
    form = RegisterForm(request.POST or None, initial={"role": request.GET.get("role", "buyer")})
    if request.method == "POST" and form.is_valid():
        user = form.save()
        _login(request, user)
        messages.success(request, "Your account is ready.")
        if user.can_post_property and request.GET.get("next") is None:
            return redirect("dashboard:home")
        return redirect(_next_url(request, user))
    return render(request, "accounts/register.html", {"form": form})


@never_cache
def logout_view(request):
    """POST logs out (CSRF-protected). GET shows a confirmation so a stray link can't log anyone out."""
    if request.method == "POST":
        logout(request)  # flushes the session server-side
        messages.info(request, "You have been logged out.")
        return redirect("core:home")
    if not request.user.is_authenticated:
        return redirect("core:home")
    return render(request, "accounts/logout_confirm.html")


def otp_start(request):
    """Server-rendered OTP flow (the header modal uses the API version of the same steps)."""
    form = OTPPhoneForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        phone = form.cleaned_data["phone"]
        try:
            code = send_otp(phone, client_ip(request))
        except OTPError as e:
            form.add_error("phone", str(e))
        else:
            request.session["otp_phone"] = phone
            if getattr(settings, "SHOW_DEV_OTP", False):
                messages.info(request, f"Development mode: your OTP is {code}")
            if request.POST.get("next"):
                request.session["login_next"] = request.POST["next"]
            return redirect("accounts:otp_verify")
    return render(request, "accounts/otp_start.html", {"form": form})


def otp_verify(request):
    phone = request.session.get("otp_phone")
    if not phone:
        return redirect("accounts:otp_start")
    form = OTPVerifyForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            verify_otp(phone, form.cleaned_data["code"])
        except OTPError as e:
            form.add_error("code", str(e))
        else:
            return finish_otp_login(request, phone)
    return render(request, "accounts/otp_verify.html", {"form": form, "phone": phone})


def finish_otp_login(request, phone):
    request.session.pop("otp_phone", None)
    user = User.objects.filter(phone=phone).first()
    if user:
        if not user.is_phone_verified:
            user.is_phone_verified = True
            user.save(update_fields=["is_phone_verified"])
        nxt = _next_url(request, user)
        _login(request, user)
        messages.success(request, f"Welcome, {user.display_name}.")
        return redirect(nxt)
    request.session["otp_verified_phone"] = phone
    return redirect("accounts:complete_profile")


def complete_profile(request):
    phone = request.session.get("otp_verified_phone")
    if not phone:
        return redirect("accounts:otp_start")
    form = CompleteProfileForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        first, _, last = d["full_name"].strip().partition(" ")
        user = User.objects.create_user(email=d["email"], password=None, first_name=first, last_name=last,
                                        phone=phone, role=d["role"], is_phone_verified=True)
        user.set_unusable_password()
        user.save()
        request.session.pop("otp_verified_phone", None)
        nxt = _next_url(request, user)
        _login(request, user)
        messages.success(request, "Your account is ready.")
        return redirect(nxt)
    return render(request, "accounts/complete_profile.html", {"form": form, "phone": phone})
