from rest_framework import serializers

from apps.leads.models import Lead
from apps.properties.models import Property


class PropertyListSerializer(serializers.ModelSerializer):
    url = serializers.CharField(source="get_absolute_url", read_only=True)
    price = serializers.SerializerMethodField()
    price_display = serializers.CharField(read_only=True)
    city = serializers.CharField(source="city.name", read_only=True)
    locality = serializers.CharField(source="locality.name", read_only=True)
    property_type = serializers.CharField(source="property_type.name", read_only=True)
    image = serializers.CharField(source="cover_url", read_only=True)
    area = serializers.CharField(source="area_display", read_only=True)

    class Meta:
        model = Property
        fields = ["id", "title", "url", "listing_type", "property_type", "price", "price_display", "price_per_sqft",
                  "bedrooms", "bathrooms", "area", "furnishing", "possession_status", "city", "locality",
                  "posted_by_type", "is_verified", "is_featured", "image", "published_at"]

    def get_price(self, obj):
        return int(obj.price)


class PropertyDetailSerializer(PropertyListSerializer):
    amenities = serializers.SlugRelatedField(many=True, slug_field="name", read_only=True)
    images = serializers.SerializerMethodField()
    project = serializers.CharField(source="project_label", read_only=True)

    class Meta(PropertyListSerializer.Meta):
        fields = PropertyListSerializer.Meta.fields + [
            "description", "super_area", "carpet_area", "plot_area", "area_unit", "floor_number", "total_floors", "facing",
            "age_of_property", "ownership", "parking", "amenities", "images", "project", "latitude", "longitude",
            "maintenance_charges", "security_deposit", "rera_id", "views_count"]

    def get_images(self, obj):
        return [i.image.url for i in obj.images.all() if i.image]


class PropertyWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Property
        fields = ["listing_type", "property_type", "posted_by_type", "project", "society_name", "city", "locality", "address",
                  "pincode", "latitude", "longitude", "price", "price_negotiable", "maintenance_charges", "security_deposit",
                  "bedrooms", "bathrooms", "balconies", "super_area", "carpet_area", "plot_area", "area_unit", "floor_number",
                  "total_floors", "facing", "furnishing", "possession_status", "possession_date", "age_of_property",
                  "ownership", "parking", "description", "amenities", "video_url", "title", "rera_id"]
        extra_kwargs = {"title": {"required": False}}

    def validate(self, data):
        loc, city = data.get("locality"), data.get("city")
        if loc and city and loc.city_id != city.id:
            raise serializers.ValidationError({"locality": "Locality must belong to the selected city."})
        return data


class EnquirySerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    phone = serializers.CharField(max_length=20)
    email = serializers.EmailField(required=False, allow_blank=True)
    message = serializers.CharField(required=False, allow_blank=True)
    enquiry_type = serializers.ChoiceField(choices=["contact_lister", "site_visit", "brochure", "callback", "general",
                                                    "home_loan", "number_reveal"], default="contact_lister")
    source = serializers.ChoiceField(choices=["property_page", "project_page", "contact_page", "popup", "home_page", "tools",
                                              "whatsapp_click", "call_click"], default="property_page")
    property = serializers.IntegerField(required=False, allow_null=True)
    project = serializers.IntegerField(required=False, allow_null=True)
    consent = serializers.BooleanField()
    company = serializers.CharField(required=False, allow_blank=True)  # honeypot

    def validate_phone(self, v):
        from apps.core.utils import normalise_phone
        p = normalise_phone(v)
        if not p:
            raise serializers.ValidationError("Enter a valid 10-digit Indian mobile number.")
        return p

    def validate_consent(self, v):
        if not v:
            raise serializers.ValidationError("Please agree to be contacted.")
        return v


class LeadSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="enquiry.name", read_only=True)
    phone = serializers.CharField(source="enquiry.phone", read_only=True)
    subject = serializers.CharField(source="enquiry.subject", read_only=True)
    source = serializers.CharField(source="enquiry.source", read_only=True)

    class Meta:
        model = Lead
        fields = ["id", "name", "phone", "subject", "source", "status", "priority", "assigned_to", "next_follow_up",
                  "budget_min", "budget_max", "lost_reason", "created_at"]
        read_only_fields = ["id", "name", "phone", "subject", "source", "created_at"]
