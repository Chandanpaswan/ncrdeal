"""Forms for search, enquiries, visits and owner submissions."""

from datetime import date
from decimal import Decimal

from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from PIL import Image, UnidentifiedImageError

from .models import (
    Amenity,
    Enquiry,
    Location,
    Property,
    PropertyCategory,
    PropertyImage,
    PropertyVisit,
)

PHONE_RE = r"^[+0-9()\-\s]{7,20}$"
PHONE_ERROR = "Enter a valid phone number (7-20 digits, may include +, spaces, dashes)."


class HoneypotMixin(forms.Form):
    website = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "hp-field",
                "tabindex": "-1",
                "autocomplete": "off",
                "aria-hidden": "true",
            }
        ),
        label="Leave this field empty",
    )

    def clean_website(self):
        value = self.cleaned_data.get("website")
        if value:
            raise ValidationError("Submission rejected.")
        return value


class PropertySearchForm(forms.Form):
    SORT_CHOICES = [
        ("newest", "Newest first"),
        ("price-asc", "Price: low to high"),
        ("price-desc", "Price: high to low"),
    ]
    BEDROOM_CHOICES = [
        ("", "Any configuration"),
        ("1", "1+ bedroom"),
        ("2", "2+ bedrooms"),
        ("3", "3+ bedrooms"),
        ("4", "4+ bedrooms"),
        ("5", "5+ bedrooms"),
    ]

    listing_type = forms.ChoiceField(
        required=False,
        choices=[("", "Buy or rent")] + list(Property.ListingType.choices),
        label="Listing type",
    )
    category = forms.ModelChoiceField(
        required=False,
        queryset=PropertyCategory.objects.filter(is_active=True),
        empty_label="All property types",
        label="Property type",
        to_field_name="slug",
    )
    location = forms.ModelChoiceField(
        required=False,
        queryset=Location.objects.filter(is_active=True),
        empty_label="All Delhi NCR",
        label="City or locality",
        to_field_name="slug",
    )
    commercial = forms.BooleanField(required=False, label="Commercial only")
    new_projects = forms.BooleanField(required=False, label="New projects only")
    min_price = forms.DecimalField(
        required=False, min_value=0, max_digits=14, decimal_places=0, label="Min budget"
    )
    max_price = forms.DecimalField(
        required=False, min_value=0, max_digits=14, decimal_places=0, label="Max budget"
    )
    bedrooms = forms.ChoiceField(
        required=False, choices=BEDROOM_CHOICES, label="Bedrooms"
    )
    bathrooms = forms.ChoiceField(
        required=False,
        choices=[("", "Any")] + [(str(i), f"{i}+") for i in range(1, 6)],
        label="Bathrooms",
    )
    min_area = forms.DecimalField(
        required=False, min_value=0, max_digits=12, decimal_places=0, label="Min area"
    )
    max_area = forms.DecimalField(
        required=False, min_value=0, max_digits=12, decimal_places=0, label="Max area"
    )
    furnishing = forms.ChoiceField(
        required=False,
        choices=[("", "Any furnishing")] + list(Property.Furnishing.choices),
        label="Furnishing",
    )
    possession = forms.ChoiceField(
        required=False,
        choices=[("", "Any possession")] + list(Property.Possession.choices),
        label="Possession",
    )
    verified = forms.BooleanField(required=False, label="Verified listings only")
    sort = forms.ChoiceField(
        required=False, choices=SORT_CHOICES, initial="newest", label="Sort by"
    )
    view = forms.ChoiceField(
        required=False,
        choices=[("grid", "Grid"), ("list", "List")],
        initial="grid",
        label="Layout",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = PropertyCategory.objects.filter(
            is_active=True
        ).order_by("order", "name")
        self.fields["location"].queryset = Location.objects.filter(
            is_active=True
        ).order_by("city", "locality")
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                continue
            css = "filter-input"
            if name in {"listing_type", "category", "location"}:
                css = "search-select"
            field.widget.attrs.setdefault("class", css)
        self.fields["min_price"].widget.attrs.setdefault("placeholder", "Min ₹")
        self.fields["max_price"].widget.attrs.setdefault("placeholder", "Max ₹")
        self.fields["min_area"].widget.attrs.setdefault("placeholder", "Min area")
        self.fields["max_area"].widget.attrs.setdefault("placeholder", "Max area")

    def clean(self):
        cleaned = super().clean()
        min_price = cleaned.get("min_price")
        max_price = cleaned.get("max_price")
        if min_price is not None and max_price is not None and min_price > max_price:
            self.add_error("max_price", "Maximum budget must be at least the minimum.")
        min_area = cleaned.get("min_area")
        max_area = cleaned.get("max_area")
        if min_area is not None and max_area is not None and min_area > max_area:
            self.add_error("max_area", "Maximum area must be at least the minimum.")
        return cleaned

    def apply(self, queryset):
        data = self.cleaned_data
        if data.get("listing_type"):
            queryset = queryset.filter(listing_type=data["listing_type"])
        if data.get("category"):
            queryset = queryset.filter(category=data["category"])
        if data.get("location"):
            queryset = queryset.filter(location=data["location"])
        if data.get("commercial"):
            queryset = queryset.filter(category__is_commercial=True)
        if data.get("new_projects"):
            queryset = queryset.filter(
                possession_status__in=[
                    Property.Possession.NEW_LAUNCH,
                    Property.Possession.UNDER_CONSTRUCTION,
                ]
            )
        if data.get("min_price") is not None:
            queryset = queryset.filter(price__gte=data["min_price"])
        if data.get("max_price") is not None:
            queryset = queryset.filter(price__lte=data["max_price"])
        if data.get("bedrooms"):
            queryset = queryset.filter(bedrooms__gte=int(data["bedrooms"]))
        if data.get("bathrooms"):
            queryset = queryset.filter(bathrooms__gte=int(data["bathrooms"]))
        if data.get("min_area") is not None:
            queryset = queryset.filter(area__gte=data["min_area"])
        if data.get("max_area") is not None:
            queryset = queryset.filter(area__lte=data["max_area"])
        if data.get("furnishing"):
            queryset = queryset.filter(furnishing=data["furnishing"])
        if data.get("possession"):
            queryset = queryset.filter(possession_status=data["possession"])
        if data.get("verified"):
            queryset = queryset.filter(is_verified=True)

        sort = data.get("sort") or "newest"
        if sort == "price-asc":
            queryset = queryset.order_by("price", "-created_at")
        elif sort == "price-desc":
            queryset = queryset.order_by("-price", "-created_at")
        else:
            queryset = queryset.order_by("-created_at")
        return queryset

    def has_active_filters(self):
        if not self.is_bound or not self.is_valid():
            return False
        return any(
            bool(self.cleaned_data.get(name))
            for name in (
                "listing_type",
                "category",
                "location",
                "commercial",
                "new_projects",
                "min_price",
                "max_price",
                "bedrooms",
                "bathrooms",
                "min_area",
                "max_area",
                "furnishing",
                "possession",
                "verified",
            )
        )


class EnquiryForm(HoneypotMixin, forms.Form):
    name = forms.CharField(max_length=120, label="Full name")
    phone = forms.RegexField(
        regex=PHONE_RE,
        error_messages={"invalid": PHONE_ERROR},
        max_length=20,
        label="Phone number",
    )
    email = forms.EmailField(required=False, label="Email (optional)")
    message = forms.CharField(
        required=False, widget=forms.Textarea(attrs={"rows": 3}), label="Message"
    )
    property = forms.ModelChoiceField(
        queryset=Property.objects.none(), required=False, widget=forms.HiddenInput
    )
    enquiry_type = forms.ChoiceField(
        choices=Enquiry.Type.choices,
        initial=Enquiry.Type.PROPERTY,
        widget=forms.HiddenInput,
    )
    source_url = forms.CharField(required=False, widget=forms.HiddenInput)

    def __init__(self, *args, property=None, enquiry_type=None, **kwargs):
        super().__init__(*args, **kwargs)
        if property is not None:
            self.fields["property"].queryset = Property.objects.filter(pk=property.pk)
            self.fields["property"].initial = property.pk
        if enquiry_type:
            self.fields["enquiry_type"].initial = enquiry_type
        self.fields["name"].widget.attrs.setdefault("autocomplete", "name")
        self.fields["phone"].widget.attrs.setdefault("autocomplete", "tel")
        self.fields["email"].widget.attrs.setdefault("autocomplete", "email")
        for name in ("name", "phone", "email", "message"):
            self.fields[name].widget.attrs.setdefault("class", "form-input")

    def save(self, *, source_url=""):
        data = self.cleaned_data
        return Enquiry.objects.create(
            name=data["name"].strip(),
            phone=data["phone"].strip(),
            email=data.get("email", "").strip(),
            property=data.get("property"),
            enquiry_type=data.get("enquiry_type") or Enquiry.Type.PROPERTY,
            message=data.get("message", "").strip(),
            source_url=(source_url or data.get("source_url") or "")[:200],
        )


class ContactForm(EnquiryForm):
    message = forms.CharField(
        widget=forms.Textarea(
            attrs={"rows": 5, "placeholder": "How can we help with your property search?"}
        ),
        label="Message",
        min_length=10,
    )

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("enquiry_type", Enquiry.Type.CONTACT)
        super().__init__(*args, **kwargs)
        self.fields.pop("property", None)
        self.fields.pop("enquiry_type", None)

    def save(self, *, source_url=""):
        data = self.cleaned_data
        return Enquiry.objects.create(
            name=data["name"].strip(),
            phone=data["phone"].strip(),
            email=data.get("email", "").strip(),
            property=None,
            enquiry_type=Enquiry.Type.CONTACT,
            message=data.get("message", "").strip(),
            source_url=(source_url or data.get("source_url") or "")[:200],
        )


class VisitForm(HoneypotMixin, forms.Form):
    property = forms.ModelChoiceField(
        queryset=Property.objects.none(), widget=forms.HiddenInput
    )
    name = forms.CharField(max_length=120, label="Full name")
    phone = forms.RegexField(
        regex=PHONE_RE,
        error_messages={"invalid": PHONE_ERROR},
        max_length=20,
        label="Phone number",
    )
    email = forms.EmailField(required=False, label="Email (optional)")
    preferred_date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"}), label="Preferred date"
    )
    time_window = forms.ChoiceField(
        choices=PropertyVisit.TimeWindow.choices, label="Preferred time"
    )
    message = forms.CharField(
        required=False, widget=forms.Textarea(attrs={"rows": 3}), label="Notes"
    )

    def __init__(self, *args, property=None, **kwargs):
        super().__init__(*args, **kwargs)
        if property is not None:
            self.fields["property"].queryset = Property.objects.filter(pk=property.pk)
            self.fields["property"].initial = property.pk
        today = timezone.localdate()
        self.fields["preferred_date"].widget.attrs.update(
            {"min": today.isoformat(), "class": "form-input"}
        )
        for name in ("name", "phone", "email", "time_window", "message"):
            self.fields[name].widget.attrs.setdefault("class", "form-input")

    def clean_preferred_date(self):
        value = self.cleaned_data["preferred_date"]
        if value < timezone.localdate():
            raise ValidationError("Choose today or a future date.")
        return value

    def save(self):
        data = self.cleaned_data
        visit = PropertyVisit(
            property=data["property"],
            name=data["name"].strip(),
            phone=data["phone"].strip(),
            email=data.get("email", "").strip(),
            preferred_date=data["preferred_date"],
            time_window=data["time_window"],
            message=data.get("message", "").strip(),
        )
        visit.full_clean()
        visit.save()
        return visit


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput(attrs={"multiple": True}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_clean = super().clean
        if isinstance(data, (list, tuple)):
            return [single_clean(item, initial) for item in data]
        return [single_clean(data, initial)] if data else []


class PropertySubmissionForm(HoneypotMixin, forms.Form):
    owner_name = forms.CharField(max_length=120, label="Owner or authorised agent name")
    phone = forms.RegexField(
        regex=PHONE_RE,
        error_messages={"invalid": PHONE_ERROR},
        max_length=20,
        label="Contact phone",
    )
    email = forms.EmailField(label="Contact email")
    title = forms.CharField(max_length=180, label="Property title")
    listing_type = forms.ChoiceField(
        choices=Property.ListingType.choices, label="Sale or rent"
    )
    category = forms.ModelChoiceField(
        queryset=PropertyCategory.objects.filter(is_active=True),
        label="Property category",
    )
    city = forms.CharField(max_length=80, label="City")
    locality = forms.CharField(max_length=120, label="Locality / sector")
    address = forms.CharField(max_length=255, label="Property address")
    price = forms.DecimalField(
        max_digits=14, decimal_places=2, min_value=Decimal("1"), label="Asking price"
    )
    area = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("1"),
        label="Area",
    )
    area_unit = forms.ChoiceField(
        choices=Property.AreaUnit.choices, label="Area unit"
    )
    bedrooms = forms.IntegerField(
        required=False, min_value=0, max_value=30, label="Bedrooms"
    )
    bathrooms = forms.IntegerField(
        required=False, min_value=0, max_value=30, label="Bathrooms"
    )
    furnishing = forms.ChoiceField(
        required=False,
        choices=[("", "Select furnishing")] + list(Property.Furnishing.choices),
        label="Furnishing",
    )
    possession_status = forms.ChoiceField(
        choices=Property.Possession.choices, label="Possession status"
    )
    description = forms.CharField(
        min_length=40,
        widget=forms.Textarea(attrs={"rows": 6}),
        label="Property description",
    )
    amenities = forms.ModelMultipleChoiceField(
        required=False,
        queryset=Amenity.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        label="Amenities",
    )
    images = MultipleFileField(
        label="Property images",
        required=False,
        help_text=(
            f"Upload 1-{settings.MAX_PROPERTY_IMAGES} JPG, PNG or WebP images, "
            f"up to {settings.MAX_IMAGE_SIZE_MB} MB each."
        ),
    )
    declaration = forms.BooleanField(
        label="I confirm that I own this property or am authorised to list it, and the details are accurate."
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if isinstance(field.widget, (forms.CheckboxSelectMultiple, forms.CheckboxInput)):
                continue
            field.widget.attrs.setdefault("class", "form-input")

    def clean_images(self):
        images = self.cleaned_data.get("images") or []
        if not images:
            raise ValidationError("Add at least one property photograph.")
        if len(images) > settings.MAX_PROPERTY_IMAGES:
            raise ValidationError(
                f"Upload no more than {settings.MAX_PROPERTY_IMAGES} images."
            )
        allowed = {"image/jpeg", "image/png", "image/webp"}
        for item in images:
            if item.content_type not in allowed:
                raise ValidationError("Images must be JPG, PNG or WebP.")
            if item.size > settings.MAX_IMAGE_SIZE_MB * 1024 * 1024:
                raise ValidationError(
                    f"Each image must be smaller than {settings.MAX_IMAGE_SIZE_MB} MB."
                )
            try:
                image = Image.open(item)
                image.verify()
                item.seek(0)
            except (UnidentifiedImageError, OSError):
                raise ValidationError("One of the uploaded files is not a valid image.")
        return images

    def save(self):
        data = self.cleaned_data
        with transaction.atomic():
            location, _ = Location.objects.get_or_create(
                city=data["city"].strip(),
                locality=data["locality"].strip(),
                defaults={"is_active": True},
            )
            property_obj = Property.objects.create(
                title=data["title"].strip(),
                description=data["description"].strip(),
                listing_type=data["listing_type"],
                category=data["category"],
                location=location,
                address=data["address"].strip(),
                price=data["price"],
                area=data["area"],
                area_unit=data["area_unit"],
                bedrooms=data["bedrooms"],
                bathrooms=data["bathrooms"],
                furnishing=data["furnishing"],
                possession_status=data["possession_status"],
                listing_status=Property.ListingStatus.DRAFT,
                approval_status=Property.ApprovalStatus.PENDING,
                contact_name=data["owner_name"].strip(),
                contact_phone=data["phone"].strip(),
                contact_email=data["email"].strip(),
            )
            property_obj.amenities.set(data["amenities"])
            for index, image in enumerate(data["images"]):
                PropertyImage.objects.create(
                    property=property_obj,
                    image=image,
                    order=index,
                    alt_text=f"{property_obj.title} photograph {index + 1}",
                )
        return property_obj
