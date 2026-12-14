from django import forms

from apps.locations.models import City, Locality

from .models import Project


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ["builder", "name", "city", "locality", "address", "project_type", "status", "rera_id", "launch_date",
                  "possession_date", "total_units", "total_towers", "land_area", "min_price", "max_price", "description",
                  "location_advantages", "amenities", "brochure", "video_url"]
        widgets = {"launch_date": forms.DateInput(attrs={"type": "date"}), "possession_date": forms.DateInput(attrs={"type": "date"}),
                   "description": forms.Textarea(attrs={"rows": 5}), "location_advantages": forms.Textarea(attrs={"rows": 4}),
                   "amenities": forms.CheckboxSelectMultiple}

    def __init__(self, *args, builders=None, **kwargs):
        super().__init__(*args, **kwargs)
        if builders is not None:
            self.fields["builder"].queryset = builders
        self.fields["city"].queryset = City.objects.filter(is_active=True)
        city_id = self.data.get("city") or (self.instance.city_id if self.instance.pk else None)
        self.fields["locality"].queryset = Locality.objects.filter(city_id=city_id) if city_id else Locality.objects.none()
        for f in self.fields.values():
            if isinstance(f.widget, forms.CheckboxSelectMultiple):
                continue
            f.widget.attrs.setdefault("class", "form-select" if isinstance(f.widget, forms.Select) else "form-control")
