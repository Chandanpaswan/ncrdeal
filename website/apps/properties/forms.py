from django import forms
from django.conf import settings

from apps.accounts.forms import PhoneField
from apps.leads.models import Enquiry
from apps.locations.models import City, Locality
from apps.projects.models import Project

from .images import validate_photo
from .models import Amenity, Property, PropertyReport, PropertyType


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultiplePhotoField(forms.FileField):
    widget = MultipleFileInput

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("required", False)
        super().__init__(*args, **kwargs)
        self.widget.attrs.update({"multiple": True, "accept": "image/jpeg,image/png,image/webp"})

    def clean(self, data, initial=None):
        files = data if isinstance(data, (list, tuple)) else ([data] if data else [])
        errors = []
        for f in files:
            try:
                validate_photo(f)
            except forms.ValidationError as e:
                errors.extend(e.messages)
        if errors:
            raise forms.ValidationError(errors)
        return files


class PropertyForm(forms.ModelForm):
    photos = MultiplePhotoField(label="Photos")
    consent = forms.BooleanField(required=False, label="I confirm these details are correct and I am authorised to list this property.")

    class Meta:
        model = Property
        fields = [
            "listing_type", "property_type", "posted_by_type",
            "city", "locality", "project", "society_name", "address", "landmark", "pincode", "latitude", "longitude",
            "bedrooms", "bathrooms", "balconies", "super_area", "carpet_area", "plot_area", "area_unit",
            "floor_number", "total_floors", "facing", "furnishing", "age_of_property", "possession_status", "possession_date",
            "ownership", "parking", "amenities", "price", "price_negotiable", "maintenance_charges", "security_deposit",
            "title", "description", "video_url", "virtual_tour_url", "rera_id",
        ]
        widgets = {
            "listing_type": forms.RadioSelect,
            "posted_by_type": forms.RadioSelect,
            "amenities": forms.CheckboxSelectMultiple,
            "description": forms.Textarea(attrs={"rows": 5, "placeholder": "Describe layout, view, society, nearby schools and metro, why it is a good buy…"}),
            "possession_date": forms.DateInput(attrs={"type": "month"}, format="%Y-%m"),
            "latitude": forms.HiddenInput, "longitude": forms.HiddenInput,
            "title": forms.TextInput(attrs={"placeholder": "Leave blank and we will write it, e.g. 3 BHK Apartment for Sale in Sector 150, Noida"}),
        }
        labels = {"posted_by_type": "You are", "listing_type": "I want to", "price": "Expected price (₹)",
                  "bedrooms": "Bedrooms (BHK)", "society_name": "Society / project name (if not listed)",
                  "rera_id": "RERA ID (if any)", "title": "Listing title"}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields["listing_type"].choices = [("sale", "Sell"), ("rent", "Rent out"), ("pg", "PG / Co-living")]
        self.fields["property_type"].queryset = PropertyType.objects.filter(is_active=True)
        self.fields["city"].queryset = City.objects.filter(is_active=True)
        self.fields["amenities"].queryset = Amenity.objects.all()
        self.fields["title"].required = False
        self.fields["possession_date"].input_formats = ["%Y-%m", "%Y-%m-%d"]
        city_id = self.data.get("city") or (self.instance.city_id if self.instance.pk else None) or self.initial.get("city")
        if city_id:
            self.fields["locality"].queryset = Locality.objects.filter(city_id=city_id, is_active=True)
            self.fields["project"].queryset = Project.objects.public().filter(city_id=city_id)
        else:
            self.fields["locality"].queryset = Locality.objects.none()
            self.fields["project"].queryset = Project.objects.none()
        self.fields["project"].required = False
        if user and not user.is_team and user.role in ("owner", "agent", "builder"):
            self.fields["posted_by_type"].initial = user.role
        for name, f in self.fields.items():
            w = f.widget
            if isinstance(w, (forms.RadioSelect, forms.CheckboxSelectMultiple, forms.HiddenInput)):
                continue
            if isinstance(w, forms.CheckboxInput):
                w.attrs.setdefault("class", "form-check-input")
            elif isinstance(w, forms.Select):
                w.attrs.setdefault("class", "form-select")
            elif not isinstance(w, MultipleFileInput):
                w.attrs.setdefault("class", "form-control")

    def clean(self):
        d = super().clean()
        if self.data.get("action") != "draft" and not d.get("consent"):
            self.add_error("consent", "Please confirm the details before submitting.")
        loc, city = d.get("locality"), d.get("city")
        if loc and city and loc.city_id != city.id:
            self.add_error("locality", "Choose a locality in the selected city.")
        pt = d.get("property_type")
        if pt and pt.has_bedrooms and not d.get("bedrooms") and d.get("listing_type") != "pg" and pt.category == "residential":
            self.add_error("bedrooms", "Enter the number of bedrooms.")
        if not (d.get("super_area") or d.get("carpet_area") or d.get("plot_area")):
            self.add_error("super_area", "Enter at least one area (super, carpet or plot).")
        price = d.get("price")
        if price is not None and price <= 0:
            self.add_error("price", "Enter a valid price.")
        if d.get("possession_status") == "under_construction" and not d.get("possession_date"):
            self.add_error("possession_date", "Add the expected possession month.")
        photos = d.get("photos") or []
        existing = self.instance.images.count() if self.instance.pk else 0
        if len(photos) + existing > settings.MAX_PROPERTY_PHOTOS:
            self.add_error("photos", f"You can add up to {settings.MAX_PROPERTY_PHOTOS} photos.")
        return d


class EnquiryForm(forms.Form):
    name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={"autocomplete": "name"}))
    phone = PhoneField(label="Mobile number", widget=forms.TextInput(attrs={"inputmode": "tel", "autocomplete": "tel"}))
    email = forms.EmailField(required=False)
    message = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}))
    enquiry_type = forms.ChoiceField(choices=Enquiry.Type.choices, required=False)
    consent = forms.BooleanField(label="I agree to be contacted by NCR Deal and the lister about this property.")
    company = forms.CharField(required=False)  # honeypot: must stay empty

    def clean(self):
        d = super().clean()
        if d.get("company"):
            raise forms.ValidationError("Spam check failed.")
        return d


class ReportForm(forms.ModelForm):
    class Meta:
        model = PropertyReport
        fields = ["reason", "details"]
        widgets = {"reason": forms.Select(attrs={"class": "form-select"}),
                   "details": forms.Textarea(attrs={"rows": 3, "class": "form-control"})}
