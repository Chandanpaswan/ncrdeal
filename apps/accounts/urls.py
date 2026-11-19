from django.contrib.auth import forms as auth_forms
from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from apps.core.forms import BootstrapMixin

from . import views

app_name = "accounts"


class ResetForm(BootstrapMixin, auth_forms.PasswordResetForm):
    pass


class NewPasswordForm(BootstrapMixin, auth_forms.SetPasswordForm):
    pass


urlpatterns = [
    path("login/", views.LoginView.as_view(), name="login"),
    path("login/otp/", views.otp_login, name="otp_login"),
    path("login/otp/verify/", views.otp_verify, name="otp_verify"),
    path("register/", views.register, name="register"),
    path("complete-profile/", views.complete_profile, name="complete_profile"),
    path("logout/", views.logout_view, name="logout"),
    path("verify-email/<str:token>/", views.verify_email, name="verify_email"),
    path("verify-email-resend/", views.resend_verification, name="resend_verification"),
    path("password-reset/", auth_views.PasswordResetView.as_view(
        template_name="accounts/password_reset.html", form_class=ResetForm,
        email_template_name="emails/password_reset.txt", subject_template_name="emails/password_reset_subject.txt",
        success_url=reverse_lazy("accounts:password_reset_done")), name="password_reset"),
    path("password-reset/sent/", auth_views.PasswordResetDoneView.as_view(
        template_name="accounts/password_reset_done.html"), name="password_reset_done"),
    path("password-reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(
        template_name="accounts/password_reset_confirm.html", form_class=NewPasswordForm,
        success_url=reverse_lazy("accounts:login")), name="password_reset_confirm"),
]
