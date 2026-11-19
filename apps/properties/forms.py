"""Post Property form (4 steps, tab 05) and listing report form."""
from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

from apps.core.forms import BootstrapMixin, HoneypotMixin
from apps.locations.models import City, Locality
from apps.projects.models import Project

from .models import Amenity, Property, PropertyReport, PropertyType

ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}

STEPS = [
    ("Basic details", ["listing_type", "property_type", "posted_by_type"]),
    ("Location", ["city", "locality", "project", "society_name", "address", "landmark", "pincode",
                  "latitude", "longitude"]),
    ("Features and price", ["bedrooms", "bathrooms", "balconies", "super_area", "carpet_area", "plot_area",
                            "area_unit", "floor_number", "total_floors", "facing", "furnishing",
                            "possession_status", "possession_date", "age_of_property", "ownership", "parking",
                            "amenities", "price", "price_negotiable", "maintenance_charges", "security_deposit",
                            "rera_id", "title", "description"]),
    ("Photos and submit", ["video_url", "virtual_tour_url"]),
]


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput(attrs={"accept": "image/jpeg,image/png,image/webp",
                                                             "multiple": True}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single = super().clean
        if isinstance(data, (list, tuple)):
            return [single(d, initial) for d in data if d]
        return [single(data, initial)] if data else []


def validate_image(upload):
    max_bytes = settings.MAX_IMAGE_SIZE_MB * 1024 * 1024
    if upload.size > max_bytes:
        raise ValidationError(f"{upload.name}: each photo must be under {settings.MAX_IMAGE_SIZE_MB} MB.")
    try:
        img = Image.open(upload)
        img.verify()
        fmt = img.format
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise ValidationError(f"{upload.name} is not a valid image.")
    finally:
        upload.seek(0)
    if fmt not in ALLOWED_IMAGE_FORMATS:
        raise ValidationError(f"{upload.name}: only JPG, PNG and WebP photos are allowed.")


class PropertyForm(BootstrapMixin, HoneypotMixin, forms.ModelForm):
    photos = MultipleImageField(required=False, label="Photos",
                                help_text="Up to 20 photos · JPG, PNG or WebP · max 10 MB each. The first is the cover.")
    consent = forms.BooleanField(label="I confirm the details are accurate and I am authorised to list this "
                                       "property. I agree to the terms and privacy policy.")

    class Meta:
        model = Property
        fields = [f for _, fields in STEPS for f in fields]
        widgets = {
            "listing_type": forms.RadioSelect,
            "posted_by_type": forms.RadioSelect,
            "amenities": forms.CheckboxSelectMultiple,
            "description": forms.Textarea(attrs={"rows": 5, "placeholder": "Describe layout, condition, "
                                                 "nearby schools/metro, what makes it a good deal…"}),
            "possession_date": forms.DateInput(attrs={"type": "date"}),
            "latitude": forms.HiddenInput, "longitude": forms.HiddenInput,
        }
        labels = {"title": "Listing title (optional — we suggest one)", "posted_by_type": "You are",
                  "society_name": "Society / project (if not listed above)"}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields["property_type"].queryset = PropertyType.objects.filter(is_active=True)
        self.fields["city"].queryset = City.objects.filter(is_active=True)
        self.fields["locality"].queryset = Locality.objects.filter(is_active=True).select_related("city")
        self.fields["project"].queryset = Project.objects.public()
        self.fields["project"].required = False
        self.fields["amenities"].queryset = Amenity.objects.all()
        self.fields["title"].required = False
        if user is not None and user.role in ("owner", "agent", "builder"):
            self.fields["posted_by_type"].initial = user.role
        if self.instance.pk:
            del self.fields["consent"]
        for name in ("listing_type", "posted_by_type"):
            self.fields[name].choices = [c for c in self.fields[name].choices if c[0]]

    def steps(self):
        return [(i + 1, title, [self[f] for f in fields if f in self.fields]) for i, (title, fields) in enumerate(STEPS)]

    def clean_photos(self):
        photos = self.cleaned_data.get("photos") or []
        existing = self.instance.images.count() if self.instance.pk else 0
        if existing + len(photos) > settings.MAX_PROPERTY_IMAGES:
            raise ValidationError(f"You can upload up to {settings.MAX_PROPERTY_IMAGES} photos per listing.")
        for p in photos:
            validate_image(p)
        return photos

    def clean(self):
        data = super().clean()
        city, locality = data.get("city"), data.get("locality")
        if city and locality and locality.city_id != city.id:
            self.add_error("locality", "This locality is not in the selected city.")
        ptype = data.get("property_type")
        if ptype and ptype.has_bedrooms and data.get("listing_type") != "pg" and not data.get("bedrooms"):
            if ptype.category == PropertyType.Category.RESIDENTIAL:
                self.add_error("bedrooms", "Please enter the number of bedrooms.")
        if not (data.get("super_area") or data.get("carpet_area") or data.get("plot_area")):
            self.add_error("super_area", "Enter at least one area (super, carpet or plot).")
        price = data.get("price")
        if price is not None and price <= 0:
            self.add_error("price", "Enter a valid price.")
        if (data.get("total_floors") is not None and data.get("floor_number") is not None
                and data["floor_number"] > data["total_floors"]):
            self.add_error("floor_number", "Floor cannot be higher than total floors.")
        return data


class ReportForm(BootstrapMixin, HoneypotMixin, forms.ModelForm):
    class Meta:
        model = PropertyReport
        fields = ["reason", "details", "reporter_contact"]
        widgets = {"details": forms.Textarea(attrs={"rows": 3})}
        labels = {"reporter_contact": "Your email or phone (optional)"}
