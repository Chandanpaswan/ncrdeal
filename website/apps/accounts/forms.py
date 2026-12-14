from django import forms
from django.contrib.auth import authenticate, password_validation
from django.core.cache import cache

from apps.core.utils import client_ip, normalise_phone

from .models import Profile, User

LISTER_ROLES = [("buyer", "Buyer / Tenant"), ("owner", "Owner"), ("agent", "Agent / Broker"), ("builder", "Builder / Developer")]


class PhoneField(forms.CharField):
    def clean(self, value):
        value = super().clean(value)
        if not value:
            return value
        phone = normalise_phone(value)
        if not phone:
            raise forms.ValidationError("Enter a valid 10-digit Indian mobile number.")
        return phone


class LoginForm(forms.Form):
    """Email-or-mobile + password login with per-identifier/IP throttling and clear inactive-account handling."""

    MAX_FAILURES = 5
    LOCK_SECONDS = 15 * 60

    username = forms.CharField(label="Email or mobile number", max_length=150,
                               widget=forms.TextInput(attrs={"autocomplete": "username", "autofocus": True,
                                                             "autocapitalize": "none", "spellcheck": "false"}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}), strip=False)
    remember = forms.BooleanField(required=False, initial=True, label="Keep me logged in on this device")

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user = None
        super().__init__(*args, **kwargs)

    def _throttle_key(self, username):
        ip = client_ip(self.request) if self.request else ""
        return f"login-fail:{(username or '').strip().lower()}:{ip}"

    def clean(self):
        data = super().clean()
        username, password = data.get("username"), data.get("password")
        if not (username and password):
            return data
        key = self._throttle_key(username)
        if cache.get(key, 0) >= self.MAX_FAILURES:
            raise forms.ValidationError("Too many failed attempts. Please wait 15 minutes or reset your password.",
                                        code="throttled")
        self.user = authenticate(self.request, username=username, password=password)
        if self.user is None:
            # Correct password but deactivated account: say so (Django's AuthenticationForm does the same).
            phone = normalise_phone(username)
            candidate = (User.objects.filter(phone=phone) if phone else User.objects.filter(email__iexact=username.strip())).first()
            if candidate and not candidate.is_active and candidate.check_password(password):
                raise forms.ValidationError("This account has been deactivated. Contact support@ncrdeal.com for help.",
                                            code="inactive")
            try:
                cache.incr(key)
            except ValueError:
                cache.set(key, 1, self.LOCK_SECONDS)
            raise forms.ValidationError("Email/mobile or password is incorrect.", code="invalid_login")
        cache.delete(key)
        return data


class RegisterForm(forms.ModelForm):
    full_name = forms.CharField(max_length=150)
    phone = PhoneField(label="Mobile number")
    role = forms.ChoiceField(choices=LISTER_ROLES, widget=forms.RadioSelect, initial="buyer", label="I am a")
    password = forms.CharField(widget=forms.PasswordInput, help_text="At least 8 characters, not only numbers.")
    consent = forms.BooleanField(label="I agree to the Terms and Privacy Policy and consent to being contacted about properties.")
    website = forms.CharField(required=False, widget=forms.HiddenInput)  # honeypot

    class Meta:
        model = User
        fields = ["email"]

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists. Try logging in.")
        return email

    def clean_phone(self):
        phone = self.cleaned_data["phone"]
        if User.objects.filter(phone=phone).exists():
            raise forms.ValidationError("This mobile number is already registered. Log in with OTP instead.")
        return phone

    def clean(self):
        data = super().clean()
        if data.get("website"):
            raise forms.ValidationError("Spam check failed.")
        pw = data.get("password")
        if pw:
            tmp = User(email=data.get("email", ""), first_name=data.get("full_name", ""))
            try:
                password_validation.validate_password(pw, tmp)
            except forms.ValidationError as e:
                self.add_error("password", e)
        return data

    def save(self, commit=True):
        user = super().save(commit=False)
        first, _, last = self.cleaned_data["full_name"].strip().partition(" ")
        user.first_name, user.last_name = first, last
        user.phone = self.cleaned_data["phone"]
        user.role = self.cleaned_data["role"]
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class OTPPhoneForm(forms.Form):
    phone = PhoneField(label="Mobile number")


class OTPVerifyForm(forms.Form):
    code = forms.CharField(max_length=6, min_length=6, label="6-digit code",
                           widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "one-time-code"}))


class CompleteProfileForm(forms.Form):
    full_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    role = forms.ChoiceField(choices=LISTER_ROLES, widget=forms.RadioSelect, initial="buyer", label="I am a")
    consent = forms.BooleanField(label="I agree to the Terms and Privacy Policy.")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("This email is already registered. Log in with your password and add your mobile number in settings.")
        return email


class AccountForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("This email is used by another account.")
        return email


class PreferencesForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["whatsapp", "email_on_lead", "email_newsletter"]
        labels = {"email_on_lead": "Email me when someone enquires on my listing",
                  "email_newsletter": "Send me market updates and new launches"}


class PublicProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["company_name", "logo", "rera_number", "bio", "address", "city", "localities_served", "whatsapp", "website"]
        widgets = {"bio": forms.Textarea(attrs={"rows": 4}), "localities_served": forms.SelectMultiple(attrs={"size": 8})}
