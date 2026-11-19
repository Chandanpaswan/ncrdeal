"""Shared form helpers: Bootstrap classes, honeypot and Indian phone validation."""
from django import forms
from django.core.exceptions import ValidationError

from apps.core.utils import normalise_phone


class BootstrapMixin:
    """Apply Bootstrap 5 classes and ARIA hints to every widget."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, f in self.fields.items():
            w = f.widget
            if isinstance(w, (forms.CheckboxInput,)):
                w.attrs.setdefault("class", "form-check-input")
            elif isinstance(w, (forms.CheckboxSelectMultiple, forms.RadioSelect)):
                continue
            elif isinstance(w, (forms.Select, forms.SelectMultiple)):
                w.attrs.setdefault("class", "form-select")
            elif isinstance(w, forms.ClearableFileInput):
                w.attrs.setdefault("class", "form-control")
            else:
                w.attrs.setdefault("class", "form-control")
            if f.required:
                w.attrs.setdefault("required", True)
            if self.is_bound and name in self.errors:
                w.attrs["class"] += " is-invalid"
                w.attrs["aria-invalid"] = "true"
                w.attrs["aria-describedby"] = f"{self.prefix + '-' if self.prefix else ''}{name}-error"


class HoneypotMixin(forms.Form):
    website = forms.CharField(required=False, label="Leave this field empty",
                              widget=forms.TextInput(attrs={"autocomplete": "off", "tabindex": "-1",
                                                            "class": "hp-field"}))

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise ValidationError("Spam detected.")
        return ""


class PhoneField(forms.CharField):
    default_error_messages = {"invalid": "Enter a valid 10-digit Indian mobile number."}

    def __init__(self, **kwargs):
        kwargs.setdefault("max_length", 16)
        kwargs.setdefault("label", "Mobile number")
        super().__init__(**kwargs)
        self.widget.attrs.update({"inputmode": "tel", "autocomplete": "tel", "placeholder": "10-digit mobile",
                                  "pattern": r"(\+91[\s-]?)?0?[6-9]\d{9}"})

    def clean(self, value):
        value = super().clean(value)
        if not value:
            return value
        phone = normalise_phone(value)
        if not phone:
            raise ValidationError(self.error_messages["invalid"], code="invalid")
        return phone
