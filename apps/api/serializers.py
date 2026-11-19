from rest_framework import serializers

from apps.core.utils import normalise_phone
from apps.favorites.models import SavedSearch
from apps.leads.models import Enquiry, Lead
from apps.locations.models import Locality
from apps.projects.models import Project
from apps.properties.models import Property


class PropertyListSerializer(serializers.ModelSerializer):
    url = serializers.CharField(source="get_absolute_url", read_only=True)
    price = serializers.SerializerMethodField()
    price_label = serializers.CharField(read_only=True)
    city = serializers.CharField(source="city.name")
    locality = serializers.CharField(source="locality.name")
    property_type = serializers.CharField(source="property_type.name")
    image = serializers.SerializerMethodField()
    published_at = serializers.DateTimeField(format="iso-8601")

    class Meta:
        model = Property
        fields = ["id", "title", "url", "listing_type", "property_type", "price", "price_label", "price_per_sqft",
                  "bedrooms", "bathrooms", "area_sqft", "furnishing", "possession_status", "city", "locality",
                  "latitude", "longitude", "is_verified", "is_featured", "is_sample", "posted_by_type", "image",
                  "published_at"]

    def get_price(self, obj):
        return int(obj.price)  # prices as integers in rupees (tab 07)

    def get_image(self, obj):
        cover = obj.cover_image
        request = self.context.get("request")
        if cover and request:
            return request.build_absolute_uri(cover.image.url)
        return None


class PropertyDetailSerializer(PropertyListSerializer):
    amenities = serializers.SlugRelatedField(many=True, read_only=True, slug_field="name")
    images = serializers.SerializerMethodField()

    class Meta(PropertyListSerializer.Meta):
        fields = PropertyListSerializer.Meta.fields + [
            "description", "super_area", "carpet_area", "plot_area", "area_unit", "floor_number", "total_floors",
            "facing", "age_of_property", "ownership", "parking", "maintenance_charges", "security_deposit",
            "rera_id", "video_url", "amenities", "images", "views_count"]

    def get_images(self, obj):
        request = self.context.get("request")
        return [request.build_absolute_uri(i.image.url) if request else i.image.url for i in obj.images.all()]


class LocalitySerializer(serializers.ModelSerializer):
    city = serializers.CharField(source="city.slug")

    class Meta:
        model = Locality
        fields = ["id", "name", "slug", "city", "avg_price_sqft", "pincode"]


class ProjectSerializer(serializers.ModelSerializer):
    url = serializers.CharField(source="get_absolute_url", read_only=True)
    builder = serializers.CharField(source="builder.name")
    city = serializers.CharField(source="city.name")
    locality = serializers.CharField(source="locality.name")
    min_price = serializers.SerializerMethodField()
    max_price = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = ["id", "name", "slug", "url", "builder", "city", "locality", "status", "rera_id",
                  "possession_date", "min_price", "max_price", "price_range", "is_featured"]

    def get_min_price(self, obj):
        return int(obj.min_price) if obj.min_price else None

    def get_max_price(self, obj):
        return int(obj.max_price) if obj.max_price else None


class EnquiryCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    phone = serializers.CharField(max_length=16)
    email = serializers.EmailField(required=False, allow_blank=True)
    message = serializers.CharField(required=False, allow_blank=True, max_length=1500)
    enquiry_type = serializers.ChoiceField(choices=Enquiry.EnquiryType.choices, default="contact_lister")
    property = serializers.IntegerField(required=False)
    project = serializers.IntegerField(required=False)
    consent = serializers.BooleanField()
    website = serializers.CharField(required=False, allow_blank=True)  # honeypot

    def validate_phone(self, value):
        phone = normalise_phone(value)
        if not phone:
            raise serializers.ValidationError("Enter a valid 10-digit Indian mobile number.")
        return phone

    def validate_consent(self, value):
        if not value:
            raise serializers.ValidationError("Consent is required.")
        return value

    def validate_website(self, value):
        if value:
            raise serializers.ValidationError("Spam detected.")
        return value


class SavedSearchSerializer(serializers.ModelSerializer):
    class Meta:
        model = SavedSearch
        fields = ["id", "name", "query_params", "alert_frequency", "created_at"]


class LeadSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="enquiry.name", read_only=True)
    phone = serializers.CharField(source="enquiry.phone", read_only=True)
    email = serializers.CharField(source="enquiry.email", read_only=True)
    message = serializers.CharField(source="enquiry.message", read_only=True)
    source = serializers.CharField(source="enquiry.source", read_only=True)
    subject = serializers.SerializerMethodField()

    class Meta:
        model = Lead
        fields = ["id", "name", "phone", "email", "message", "source", "subject", "status", "priority",
                  "next_follow_up", "created_at"]
        read_only_fields = ["created_at"]

    def get_subject(self, obj):
        return str(obj.enquiry.subject or "")
