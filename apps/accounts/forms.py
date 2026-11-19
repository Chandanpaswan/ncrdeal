from django import forms
from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.forms import AuthenticationForm

from apps.core.forms import BootstrapMixin, PhoneField

User = get_user_model()

SIGNUP_ROLES = [(User.Role.BUYER, "Buy or rent a property"), (User.Role.OWNER, "I am a property owner"),
                (User.Role.AGENT, "I am an agent / broker"), (User.Role.BUILDER, "I am a builder / developer")]


class LoginForm(BootstrapMixin, AuthenticationForm):
    username = forms.CharField(label="Email or mobile number", max_length=254,
                               widget=forms.TextInput(attrs={"autofocus": True, "autocomplete": "username"}))


class RegisterForm(BootstrapMixin, forms.ModelForm):
    role = forms.ChoiceField(choices=SIGNUP_ROLES, widget=forms.RadioSelect, initial=User.Role.BUYER,
                             label="I want to")
    phone = PhoneField()
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    password2 = forms.CharField(label="Confirm password", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    consent = forms.BooleanField(label="I agree to the terms and privacy policy.")

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "phone", "role"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True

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
        p1, p2 = data.get("password1"), data.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Passwords do not match.")
        if p1:
            try:
                password_validation.validate_password(p1, User(email=data.get("email", ""),
                                                               first_name=data.get("first_name", "")))
            except forms.ValidationError as exc:
                self.add_error("password1", exc)
        return data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class OTPRequestForm(BootstrapMixin, forms.Form):
    phone = PhoneField()


class OTPVerifyForm(BootstrapMixin, forms.Form):
    code = forms.CharField(label="6-digit code", max_length=6, min_length=6,
                           widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "one-time-code",
                                                         "pattern": r"\d{6}", "autofocus": True}))


class CompleteProfileForm(BootstrapMixin, forms.ModelForm):
    role = forms.ChoiceField(choices=SIGNUP_ROLES, widget=forms.RadioSelect, initial=User.Role.BUYER,
                             label="I want to")

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "role"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["email"].required = True

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("This email is already used by another account.")
        return email


class AccountForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "email_alerts"]
        labels = {"email_alerts": "Email me saved-search matches and price drops"}

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("This email is already used by another account.")
        return email


class PublicProfileForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        from .models import Profile

        model = Profile
        fields = ["company_name", "rera_number", "bio", "address", "city", "localities_served", "whatsapp",
                  "website", "logo", "lead_email_alerts"]
        widgets = {"bio": forms.Textarea(attrs={"rows": 4}),
                   "localities_served": forms.SelectMultiple(attrs={"size": 6})}
        labels = {"lead_email_alerts": "Email me when I receive a new lead"}
