"""Automated tests for the NCRDeal.in property platform.

Run with: python manage.py test
"""

import io
import shutil
import tempfile
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db.models import ProtectedError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from .models import (
    AgentProfile,
    Amenity,
    ClickEvent,
    Enquiry,
    FAQ,
    Guide,
    Location,
    Property,
    PropertyCategory,
    PropertyImage,
    PropertyVisit,
)

User = get_user_model()


def make_png(name="photo.png", size=(8, 8)):
    buffer = io.BytesIO()
    Image.new("RGB", size, "white").save(buffer, format="PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


class BaseSiteData(TestCase):
    """Shared catalogue used by the public, form and dashboard tests."""

    @classmethod
    def setUpTestData(cls):
        cls.apartment = PropertyCategory.objects.create(
            name="Apartment", is_commercial=False, intro="Apartments across Delhi NCR."
        )
        cls.office = PropertyCategory.objects.create(
            name="Office space", is_commercial=True, intro="Commercial offices."
        )
        cls.gurugram = Location.objects.create(city="Gurugram", locality="Sector 65")
        cls.noida = Location.objects.create(city="Noida", locality="Sector 150")
        cls.parking = Amenity.objects.create(name="Covered parking", icon="local_parking")
        cls.pool = Amenity.objects.create(name="Swimming pool", icon="pool")

        common = {
            "description": (
                "A clear, English-language description used by the automated tests. "
                "It is long enough to satisfy the submission validation rules."
            ),
            "area_unit": Property.AreaUnit.SQFT,
            "approval_status": Property.ApprovalStatus.APPROVED,
            "listing_status": Property.ListingStatus.ACTIVE,
        }
        cls.sale = Property.objects.create(
            title="3BHK apartment in Gurugram Sector 65",
            category=cls.apartment,
            location=cls.gurugram,
            listing_type=Property.ListingType.SALE,
            price=Decimal("20000000"),
            area=Decimal("1800"),
            bedrooms=3,
            bathrooms=2,
            furnishing=Property.Furnishing.SEMI,
            possession_status=Property.Possession.READY,
            is_featured=True,
            is_verified=True,
            project_name="Test Residency",
            **common,
        )
        cls.rent = Property.objects.create(
            title="2BHK home for rent in Noida Sector 150",
            category=cls.apartment,
            location=cls.noida,
            listing_type=Property.ListingType.RENT,
            price=Decimal("45000"),
            area=Decimal("1100"),
            bedrooms=2,
            bathrooms=2,
            furnishing=Property.Furnishing.UNFURNISHED,
            possession_status=Property.Possession.UNDER_CONSTRUCTION,
            **common,
        )
        cls.commercial = Property.objects.create(
            title="Office floor on Golf Course Road",
            category=cls.office,
            location=cls.gurugram,
            listing_type=Property.ListingType.RENT,
            price=Decimal("150000"),
            area=Decimal("800"),
            bedrooms=None,
            bathrooms=2,
            furnishing=Property.Furnishing.FURNISHED,
            possession_status=Property.Possession.READY,
            **common,
        )
        cls.sample = Property.objects.create(
            title="Sample 4BHK penthouse in Gurugram",
            category=cls.apartment,
            location=cls.gurugram,
            listing_type=Property.ListingType.SALE,
            price=Decimal("50000000"),
            area=Decimal("3600"),
            bedrooms=4,
            bathrooms=4,
            furnishing=Property.Furnishing.FURNISHED,
            possession_status=Property.Possession.NEW_LAUNCH,
            is_featured=True,
            is_sample=True,
            **common,
        )
        cls.pending = Property.objects.create(
            title="Pending owner submission in Noida",
            category=cls.apartment,
            location=cls.noida,
            listing_type=Property.ListingType.SALE,
            price=Decimal("12000000"),
            area=Decimal("1250"),
            bedrooms=3,
            approval_status=Property.ApprovalStatus.PENDING,
            listing_status=Property.ListingStatus.DRAFT,
            description="Submitted through the public form and waiting for approval.",
            area_unit=Property.AreaUnit.SQFT,
        )
        cls.archived = Property.objects.create(
            title="Archived listing",
            category=cls.apartment,
            location=cls.gurugram,
            listing_type=Property.ListingType.SALE,
            price=Decimal("9000000"),
            area=Decimal("900"),
            listing_status=Property.ListingStatus.ARCHIVED,
            description="An archived listing that should never appear publicly.",
            area_unit=Property.AreaUnit.SQFT,
        )
        cls.sale.amenities.set([cls.parking, cls.pool])

        cls.guide = Guide.objects.create(
            title="Buying a home in Noida: documents to check",
            category="Buying",
            excerpt="A practical checklist for buyers in Noida.",
            body="First paragraph of the guide.\n\nSecond paragraph with more detail.",
            is_published=True,
        )
        cls.guide_two = Guide.objects.create(
            title="Renting in Gurugram: what to negotiate",
            category="Renting",
            excerpt="Rent, deposit and maintenance points to discuss.",
            body="Guide body for renters.",
            is_published=True,
        )
        cls.draft_guide = Guide.objects.create(
            title="Unpublished draft guide",
            category="Buying",
            body="Not visible yet.",
            is_published=False,
        )
        cls.faq = FAQ.objects.create(
            question="How do I schedule a visit?",
            answer="Submit the visit form on a property page; the team confirms the slot.",
        )

        cls.staff = User.objects.create_user(
            username="staffuser",
            password="staff-pass-123",
            email="staff@example.com",
            is_staff=True,
        )
        cls.agent_user = User.objects.create_user(
            username="agentuser", password="agent-pass-123", email="agent@example.com"
        )
        cls.agent = AgentProfile.objects.create(
            user=cls.agent_user, display_name="Agent One", role=AgentProfile.Role.AGENT
        )
        cls.normal_user = User.objects.create_user(
            username="normaluser", password="normal-pass-123"
        )

    def setUp(self):
        cache.clear()


class PublicPageTests(BaseSiteData):
    def test_main_pages_render(self):
        pages = [
            reverse("properties:home"),
            reverse("properties:list"),
            reverse("properties:contact"),
            reverse("properties:about"),
            reverse("properties:privacy"),
            reverse("properties:guide_list"),
            reverse("properties:submit_property"),
            reverse("properties:detail", args=[self.sale.slug]),
            reverse("properties:location", args=[self.gurugram.slug]),
            reverse("properties:category", args=[self.apartment.slug]),
            reverse("properties:guide_detail", args=[self.guide.slug]),
        ]
        for url in pages:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)

    def test_home_lists_only_public_properties(self):
        response = self.client.get(reverse("properties:home"))
        self.assertContains(response, self.sale.title)
        self.assertContains(response, self.sample.title)
        self.assertNotContains(response, self.pending.title)
        self.assertNotContains(response, self.archived.title)
        self.assertContains(response, "Sample listing")

    def test_pending_and_archived_are_not_public(self):
        for prop in (self.pending, self.archived):
            with self.subTest(slug=prop.slug):
                response = self.client.get(
                    reverse("properties:detail", args=[prop.slug])
                )
                self.assertEqual(response.status_code, 404)

    def test_detail_page_content(self):
        response = self.client.get(
            reverse("properties:detail", args=[self.sale.slug])
        )
        self.assertContains(response, self.sale.title)
        self.assertContains(response, "₹2 Cr")
        self.assertContains(response, "3BHK")
        self.assertContains(response, self.gurugram.full_name)
        self.assertContains(response, "Covered parking")
        self.assertContains(response, "RealEstateListing")
        self.assertContains(response, "Share property")

    def test_sample_detail_is_labelled(self):
        response = self.client.get(
            reverse("properties:detail", args=[self.sample.slug])
        )
        self.assertContains(response, "Sample listing")
        self.assertContains(response, "demonstration content")
        self.assertContains(response, 'content="noindex, follow"')

    def test_location_page_filters_and_copy(self):
        response = self.client.get(
            reverse("properties:location", args=[self.gurugram.slug])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.sale.title)
        self.assertContains(response, self.commercial.title)
        self.assertContains(response, self.sample.title)
        self.assertNotContains(response, self.rent.title)
        self.assertContains(response, "Sector 65, Gurugram")
        self.assertContains(response, "<h1")

    def test_category_page_only_shows_matching_public_listings(self):
        response = self.client.get(
            reverse("properties:category", args=[self.office.slug])
        )
        self.assertContains(response, self.commercial.title)
        self.assertNotContains(response, self.sale.title)
        self.assertNotContains(response, self.pending.title)

    def test_guides_only_show_published(self):
        response = self.client.get(reverse("properties:guide_list"))
        self.assertContains(response, self.guide.title)
        self.assertNotContains(response, self.draft_guide.title)
        response = self.client.get(
            reverse("properties:guide_detail", args=[self.draft_guide.slug])
        )
        self.assertEqual(response.status_code, 404)

    def test_unknown_slugs_return_404(self):
        for url in (
            "/properties/no-such-property/",
            "/locations/no-such-location/",
            "/categories/no-such-category/",
            "/guides/no-such-guide/",
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)

    def test_404_page_is_noindex_and_has_recovery_links(self):
        response = self.client.get("/no-such-page/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "noindex", status_code=404)
        self.assertContains(response, reverse("properties:list"), status_code=404)

    def test_legacy_redirects(self):
        response = self.client.get("/index.html")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], reverse("properties:home"))

        response = self.client.get("/properties.html?listing_type=rent")
        self.assertEqual(response.status_code, 301)
        self.assertIn("/properties/", response["Location"])

        response = self.client.get(f"/property-detail.html?id={self.sale.pk}")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], self.sale.get_absolute_url())

        response = self.client.get("/property-detail.html?id=999999")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], reverse("properties:list"))


class SearchAndFilterTests(BaseSiteData):
    def list_slugs(self, query=""):
        response = self.client.get(reverse("properties:list") + query)
        self.assertEqual(response.status_code, 200)
        return {prop.slug for prop in response.context["page_obj"].object_list}

    def test_public_baseline(self):
        self.assertEqual(
            self.list_slugs(), {self.sale.slug, self.rent.slug, self.commercial.slug, self.sample.slug}
        )

    def test_listing_type_and_commercial_filters(self):
        self.assertEqual(self.list_slugs("?listing_type=sale"), {self.sale.slug, self.sample.slug})
        self.assertEqual(self.list_slugs("?listing_type=rent"), {self.rent.slug, self.commercial.slug})
        self.assertEqual(self.list_slugs("?commercial=1"), {self.commercial.slug})

    def test_category_and_location_filters(self):
        self.assertEqual(self.list_slugs("?category=office-space"), {self.commercial.slug})
        self.assertEqual(
            self.list_slugs(f"?location={self.gurugram.slug}"),
            {self.sale.slug, self.commercial.slug, self.sample.slug},
        )

    def test_price_area_and_room_filters(self):
        self.assertEqual(self.list_slugs("?min_price=1000000&max_price=30000000"), {self.sale.slug})
        self.assertEqual(self.list_slugs("?bedrooms=4"), {self.sample.slug})
        self.assertEqual(self.list_slugs("?bathrooms=4"), {self.sample.slug})
        self.assertEqual(self.list_slugs("?min_area=1000&max_area=2000"), {self.sale.slug, self.rent.slug})

    def test_attribute_filters(self):
        self.assertEqual(self.list_slugs("?furnishing=furnished"), {self.commercial.slug, self.sample.slug})
        self.assertEqual(self.list_slugs("?possession=under-construction"), {self.rent.slug})
        self.assertEqual(self.list_slugs("?verified=1"), {self.sale.slug})
        self.assertEqual(
            self.list_slugs("?new_projects=1"), {self.rent.slug, self.sample.slug}
        )

    def test_sorting(self):
        response = self.client.get(reverse("properties:list") + "?sort=price-asc")
        slugs = [prop.slug for prop in response.context["page_obj"].object_list]
        self.assertEqual(slugs[0], self.rent.slug)
        self.assertEqual(slugs[-1], self.sample.slug)
        response = self.client.get(reverse("properties:list") + "?sort=price-desc")
        self.assertEqual(
            response.context["page_obj"].object_list[0].slug, self.sample.slug
        )

    def test_invalid_filter_values_fall_back_to_all_public(self):
        response = self.client.get(reverse("properties:list") + "?min_price=not-a-number")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_count"], 4)
        self.assertFalse(response.context["active_filters"])

    def test_empty_state_links_back_to_clear_filters(self):
        response = self.client.get(reverse("properties:list") + "?bedrooms=5&max_price=1")
        self.assertContains(response, "No properties match")
        self.assertContains(response, "Clear all filters")

    def test_pagination_preserves_filters(self):
        extra = []
        now = timezone.now()
        for index in range(12):
            extra.append(
                Property(
                    title=f"Extra test listing {index}",
                    slug=f"extra-test-listing-{index}",
                    description="Extra listing used to verify pagination behaviour.",
                    category=self.apartment,
                    location=self.noida,
                    listing_type=Property.ListingType.SALE,
                    price=Decimal("10000000") + index,
                    area=Decimal("1000"),
                    area_unit=Property.AreaUnit.SQFT,
                    approval_status=Property.ApprovalStatus.APPROVED,
                    listing_status=Property.ListingStatus.ACTIVE,
                    published_at=now,
                )
            )
        Property.objects.bulk_create(extra)
        response = self.client.get(reverse("properties:list") + "?listing_type=sale&page=2")
        self.assertEqual(len(response.context["page_obj"].object_list), 5)
        self.assertContains(response, "listing_type=sale")
        self.assertContains(response, 'aria-current="page"')


class LeadFormTests(BaseSiteData):
    def test_property_enquiry_saves_to_database(self):
        url = reverse("properties:property_enquire", args=[self.sale.slug])
        response = self.client.post(
            url,
            {
                "name": "Asha Verma",
                "phone": "+91 98111 22222",
                "email": "asha@example.com",
                "message": "Please share the floor plan.",
                "property": self.sale.pk,
                "enquiry_type": Enquiry.Type.PROPERTY,
            },
        )
        self.assertEqual(response.status_code, 200)
        lead = Enquiry.objects.get(name="Asha Verma")
        self.assertEqual(lead.property, self.sale)
        self.assertEqual(lead.enquiry_type, Enquiry.Type.PROPERTY)
        self.assertEqual(lead.status, Enquiry.Status.NEW)
        self.assertIn(self.sale.get_absolute_url(), lead.source_url)

    def test_invalid_phone_is_rejected(self):
        url = reverse("properties:property_enquire", args=[self.sale.slug])
        response = self.client.post(
            url,
            {
                "name": "Bad Phone",
                "phone": "abc",
                "property": self.sale.pk,
                "enquiry_type": Enquiry.Type.PROPERTY,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Enquiry.objects.count(), 0)
        self.assertContains(response, "Enter a valid phone number")

    def test_honeypot_blocks_enquiries(self):
        url = reverse("properties:property_enquire", args=[self.sale.slug])
        response = self.client.post(
            url,
            {
                "name": "Spam Bot",
                "phone": "9811122222",
                "website": "http://spam.example",
                "property": self.sale.pk,
                "enquiry_type": Enquiry.Type.PROPERTY,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Enquiry.objects.count(), 0)

    def test_contact_form_saves_contact_type(self):
        response = self.client.post(
            reverse("properties:contact_submit"),
            {
                "name": "Ravi Kapoor",
                "phone": "9811122233",
                "email": "ravi@example.com",
                "message": "I need help shortlisting properties in Noida.",
            },
        )
        self.assertEqual(response.status_code, 302)
        lead = Enquiry.objects.get(name="Ravi Kapoor")
        self.assertEqual(lead.enquiry_type, Enquiry.Type.CONTACT)

    def test_contact_message_minimum_length(self):
        response = self.client.post(
            reverse("properties:contact_submit"),
            {"name": "Short", "phone": "9811122233", "message": "Too short"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Enquiry.objects.count(), 0)

    @override_settings(FORM_RATE_LIMIT=1, FORM_RATE_WINDOW=600)
    def test_rate_limit_blocks_repeat_submissions(self):
        cache.clear()
        url = reverse("properties:property_enquire", args=[self.sale.slug])
        payload = {
            "name": "First Lead",
            "phone": "9811122222",
            "property": self.sale.pk,
            "enquiry_type": Enquiry.Type.PROPERTY,
        }
        first = self.client.post(url, payload)
        self.assertEqual(first.status_code, 200)
        payload["name"] = "Second Lead"
        second = self.client.post(url, payload)
        self.assertEqual(second.status_code, 302)
        self.assertEqual(Enquiry.objects.count(), 1)
        self.assertTrue(second["Location"].endswith("#enquiry"))

    def test_visit_request_is_saved_as_requested(self):
        date = timezone.localdate() + timedelta(days=2)
        response = self.client.post(
            reverse("properties:property_visit", args=[self.sale.slug]),
            {
                "property": self.sale.pk,
                "name": "Neha Singh",
                "phone": "9811122244",
                "preferred_date": date.isoformat(),
                "time_window": PropertyVisit.TimeWindow.MORNING,
                "message": "Please confirm by phone.",
            },
        )
        self.assertEqual(response.status_code, 200)
        visit = PropertyVisit.objects.get(name="Neha Singh")
        self.assertEqual(visit.status, PropertyVisit.Status.REQUESTED)
        self.assertEqual(visit.preferred_date, date)
        self.assertContains(response, "not confirmed yet")

    def test_past_visit_date_is_rejected(self):
        past = timezone.localdate() - timedelta(days=1)
        response = self.client.post(
            reverse("properties:property_visit", args=[self.sale.slug]),
            {
                "property": self.sale.pk,
                "name": "Past Date",
                "phone": "9811122244",
                "preferred_date": past.isoformat(),
                "time_window": PropertyVisit.TimeWindow.MORNING,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(PropertyVisit.objects.count(), 0)

    def test_click_tracking_records_channels(self):
        response = self.client.get(
            reverse("properties:track_click"),
            {"channel": "whatsapp", "property": self.sale.slug, "page": "/properties/"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])
        click = ClickEvent.objects.get()
        self.assertEqual(click.channel, ClickEvent.Channel.WHATSAPP)
        self.assertEqual(click.property, self.sale)
        bad = self.client.get(reverse("properties:track_click"), {"channel": "email"})
        self.assertEqual(bad.status_code, 400)


class UploadTestCase(BaseSiteData):
    @classmethod
    def setUpClass(cls):
        cls._media_dir = tempfile.mkdtemp()
        cls._media_override = override_settings(MEDIA_ROOT=cls._media_dir)
        cls._media_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._media_override.disable()
        shutil.rmtree(cls._media_dir, ignore_errors=True)

    def submission_payload(self, **overrides):
        payload = {
            "owner_name": "Owner Name",
            "phone": "9811122299",
            "email": "owner@example.com",
            "title": "Owner submitted 3BHK in Noida",
            "listing_type": Property.ListingType.SALE,
            "category": self.apartment.pk,
            "city": "Noida",
            "locality": "Sector 76",
            "address": "Sector 76, Noida, Uttar Pradesh",
            "price": "9500000",
            "area": "1450",
            "area_unit": Property.AreaUnit.SQFT,
            "bedrooms": "3",
            "bathrooms": "2",
            "furnishing": Property.Furnishing.SEMI,
            "possession_status": Property.Possession.READY,
            "description": (
                "A well maintained three bedroom home submitted by its owner for "
                "review before publication on the website."
            ),
            "amenities": [self.parking.pk],
            "declaration": "on",
        }
        payload.update(overrides)
        return payload

    def test_valid_submission_creates_pending_listing_with_image(self):
        payload = self.submission_payload()
        payload["images"] = [make_png("front.png"), make_png("living.png")]
        response = self.client.post(
            reverse("properties:submit_property_submit"), payload
        )
        self.assertEqual(response.status_code, 302)
        prop = Property.objects.get(title="Owner submitted 3BHK in Noida")
        self.assertEqual(prop.approval_status, Property.ApprovalStatus.PENDING)
        self.assertEqual(prop.listing_status, Property.ListingStatus.DRAFT)
        self.assertIsNone(prop.published_at)
        self.assertEqual(prop.images.count(), 2)
        self.assertEqual(prop.location.city, "Noida")
        self.assertEqual(prop.amenities.count(), 1)
        self.assertEqual(
            self.client.get(prop.get_absolute_url()).status_code, 404
        )

    def test_submission_requires_at_least_one_image(self):
        response = self.client.post(
            reverse("properties:submit_property_submit"), self.submission_payload()
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Property.objects.filter(title="Owner submitted 3BHK in Noida").exists())
        self.assertContains(response, "Add at least one property photograph")

    def test_submission_rejects_non_image_upload(self):
        payload = self.submission_payload()
        payload["images"] = [
            SimpleUploadedFile("fake.jpg", b"this is not an image", content_type="image/jpeg")
        ]
        response = self.client.post(reverse("properties:submit_property_submit"), payload)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Property.objects.filter(title="Owner submitted 3BHK in Noida").exists())
        self.assertContains(response, "not a valid image")

    def test_submission_rejects_too_many_images(self):
        payload = self.submission_payload()
        payload["images"] = [make_png(f"photo-{i}.png") for i in range(9)]
        response = self.client.post(reverse("properties:submit_property_submit"), payload)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Property.objects.filter(title="Owner submitted 3BHK in Noida").exists())

    def test_submission_honeypot(self):
        payload = self.submission_payload(website="http://spam.example")
        payload["images"] = [make_png()]
        response = self.client.post(reverse("properties:submit_property_submit"), payload)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Property.objects.filter(title="Owner submitted 3BHK in Noida").exists())

    def test_success_page_shows_reference(self):
        payload = self.submission_payload()
        payload["images"] = [make_png()]
        self.client.post(reverse("properties:submit_property_submit"), payload)
        response = self.client.get(reverse("properties:submit_property"))
        self.assertContains(response, "submitted for review")
        self.assertContains(response, "Reference")


class DashboardAccessTests(BaseSiteData):
    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("properties:dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("properties:dashboard_login"), response["Location"])
        self.assertEqual(
            self.client.get(reverse("properties:dashboard_login")).status_code, 200
        )

    def test_normal_user_is_forbidden(self):
        self.client.force_login(self.normal_user)
        for name in ("dashboard", "dashboard_leads", "dashboard_visits"):
            with self.subTest(name=name):
                self.assertEqual(
                    self.client.get(reverse(f"properties:{name}")).status_code, 403
                )

    def test_agent_sees_only_assigned_leads_and_visits(self):
        own = Enquiry.objects.create(
            name="Assigned Lead",
            phone="9811122000",
            assigned_to=self.agent_user,
            property=self.sale,
        )
        other = Enquiry.objects.create(
            name="Other Lead", phone="9811122001", assigned_to=self.staff
        )
        own_visit = PropertyVisit.objects.create(
            property=self.sale,
            name="Assigned Visitor",
            phone="9811122002",
            preferred_date=timezone.localdate() + timedelta(days=1),
            time_window=PropertyVisit.TimeWindow.MORNING,
            assigned_agent=self.agent_user,
        )
        other_visit = PropertyVisit.objects.create(
            property=self.rent,
            name="Other Visitor",
            phone="9811122003",
            preferred_date=timezone.localdate() + timedelta(days=1),
            time_window=PropertyVisit.TimeWindow.AFTERNOON,
            assigned_agent=self.staff,
        )
        self.client.force_login(self.agent_user)
        response = self.client.get(reverse("properties:dashboard_leads"))
        self.assertContains(response, own.name)
        self.assertNotContains(response, other.name)
        response = self.client.get(reverse("properties:dashboard_visits"))
        self.assertContains(response, own_visit.name)
        self.assertNotContains(response, other_visit.name)
        self.assertEqual(
            self.client.get(reverse("properties:dashboard_properties")).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(reverse("properties:export_leads")).status_code, 403
        )

    def test_login_and_logout(self):
        response = self.client.post(
            reverse("properties:dashboard_login"),
            {"username": "agentuser", "password": "agent-pass-123"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("properties:dashboard"), response["Location"])
        response = self.client.post(reverse("properties:dashboard_logout"))
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("_auth_user_id", self.client.session)


class DashboardWorkflowTests(BaseSiteData):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.staff)

    def test_overview_counts(self):
        Enquiry.objects.create(name="New Lead", phone="9811122000", property=self.sale)
        response = self.client.get(reverse("properties:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "New leads")
        self.assertContains(response, "Pending approval")

    def test_approving_pending_listing_publishes_it(self):
        response = self.client.post(
            reverse("properties:dashboard_property_update", args=[self.pending.pk]),
            {"action": "approve"},
        )
        self.assertEqual(response.status_code, 302)
        self.pending.refresh_from_db()
        self.assertEqual(self.pending.approval_status, Property.ApprovalStatus.APPROVED)
        self.assertEqual(self.pending.listing_status, Property.ListingStatus.ACTIVE)
        self.assertIsNotNone(self.pending.published_at)
        self.assertEqual(
            self.client.get(self.pending.get_absolute_url()).status_code, 200
        )

    def test_rejecting_and_archiving_listings(self):
        self.client.post(
            reverse("properties:dashboard_property_update", args=[self.pending.pk]),
            {"action": "reject"},
        )
        self.pending.refresh_from_db()
        self.assertEqual(self.pending.approval_status, Property.ApprovalStatus.REJECTED)
        self.client.post(
            reverse("properties:dashboard_property_update", args=[self.sale.pk]),
            {"action": "archive"},
        )
        self.sale.refresh_from_db()
        self.assertEqual(self.sale.listing_status, Property.ListingStatus.ARCHIVED)
        self.assertEqual(self.client.get(self.sale.get_absolute_url()).status_code, 404)

    def test_lead_status_assignment_and_notes(self):
        lead = Enquiry.objects.create(name="Lead", phone="9811122000", property=self.sale)
        response = self.client.post(
            reverse("properties:dashboard_lead_update", args=[lead.pk]),
            {
                "status": Enquiry.Status.CONTACTED,
                "assigned_to": self.agent_user.pk,
                "internal_notes": "Spoke to the customer.",
            },
        )
        self.assertEqual(response.status_code, 302)
        lead.refresh_from_db()
        self.assertEqual(lead.status, Enquiry.Status.CONTACTED)
        self.assertEqual(lead.assigned_to, self.agent_user)
        self.assertEqual(lead.internal_notes, "Spoke to the customer.")

    def test_agent_cannot_update_unassigned_lead(self):
        lead = Enquiry.objects.create(
            name="Other Lead", phone="9811122000", assigned_to=self.staff
        )
        self.client.force_login(self.agent_user)
        response = self.client.post(
            reverse("properties:dashboard_lead_update", args=[lead.pk]),
            {"status": Enquiry.Status.CLOSED},
        )
        self.assertEqual(response.status_code, 403)

    def test_csv_export_is_staff_only_and_escapes_formulas(self):
        Enquiry.objects.create(name="=HYPERLINK(\"x\")", phone="9811122000")
        response = self.client.get(reverse("properties:export_leads"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")
        self.assertIn("attachment;", response["Content-Disposition"])
        body = response.content.decode("utf-8-sig")
        self.assertIn("'=HYPERLINK", body)

    def test_lead_filters_and_search(self):
        Enquiry.objects.create(name="Alpha Lead", phone="9811122000")
        Enquiry.objects.create(
            name="Beta Lead", phone="9811122001", status=Enquiry.Status.CLOSED
        )
        response = self.client.get(reverse("properties:dashboard_leads") + "?q=Alpha")
        self.assertContains(response, "Alpha Lead")
        self.assertNotContains(response, "Beta Lead")
        response = self.client.get(
            reverse("properties:dashboard_leads") + f"?status={Enquiry.Status.CLOSED}"
        )
        self.assertContains(response, "Beta Lead")
        self.assertNotContains(response, "Alpha Lead")

    def test_confirming_visit_blocks_agent_conflicts(self):
        date = timezone.localdate() + timedelta(days=3)
        first = PropertyVisit.objects.create(
            property=self.sale,
            name="First Visitor",
            phone="9811122000",
            preferred_date=date,
            time_window=PropertyVisit.TimeWindow.MORNING,
            assigned_agent=self.agent_user,
            status=PropertyVisit.Status.CONFIRMED,
        )
        second = PropertyVisit.objects.create(
            property=self.rent,
            name="Second Visitor",
            phone="9811122001",
            preferred_date=date,
            time_window=PropertyVisit.TimeWindow.MORNING,
        )
        response = self.client.post(
            reverse("properties:dashboard_visit_update", args=[second.pk]),
            {"action": "confirm", "assigned_agent": self.agent_user.pk},
        )
        self.assertEqual(response.status_code, 302)
        second.refresh_from_db()
        self.assertEqual(second.status, PropertyVisit.Status.REQUESTED)
        self.assertEqual(first.status, PropertyVisit.Status.CONFIRMED)

    def test_confirming_visit_without_conflict(self):
        visit = PropertyVisit.objects.create(
            property=self.sale,
            name="Visitor",
            phone="9811122000",
            preferred_date=timezone.localdate() + timedelta(days=4),
            time_window=PropertyVisit.TimeWindow.EVENING,
        )
        self.client.post(
            reverse("properties:dashboard_visit_update", args=[visit.pk]),
            {"action": "confirm", "assigned_agent": self.agent_user.pk, "notes": "Confirmed."},
        )
        visit.refresh_from_db()
        self.assertEqual(visit.status, PropertyVisit.Status.CONFIRMED)
        self.assertEqual(visit.assigned_agent, self.agent_user)
        self.assertEqual(visit.notes, "Confirmed.")

    def test_admin_change_page_loads(self):
        admin_user = User.objects.create_user(
            username="adminuser",
            password="admin-pass-123",
            is_staff=True,
            is_superuser=True,
        )
        self.client.force_login(admin_user)
        self.assertEqual(self.client.get("/admin/").status_code, 200)
        self.assertEqual(
            self.client.get(
                reverse("admin:properties_property_change", args=[self.sale.pk])
            ).status_code,
            200,
        )


class SeoAndMetadataTests(BaseSiteData):
    def test_home_metadata(self):
        response = self.client.get(reverse("properties:home"))
        self.assertContains(response, "<title>")
        self.assertContains(response, 'rel="canonical"')
        self.assertContains(response, 'property="og:title"')
        self.assertContains(response, 'name="twitter:card"')
        self.assertContains(response, "RealEstateAgent")

    def test_filtered_list_is_noindex(self):
        response = self.client.get(reverse("properties:list") + "?listing_type=sale")
        self.assertContains(response, 'content="noindex, follow"')
        response = self.client.get(reverse("properties:list"))
        self.assertContains(response, 'content="index, follow"')

    def test_detail_schema_and_metadata(self):
        response = self.client.get(
            reverse("properties:detail", args=[self.sale.slug])
        )
        self.assertContains(response, '"@type": "RealEstateListing"')
        self.assertContains(response, '"priceCurrency": "INR"')
        self.assertContains(response, '"@type": "BreadcrumbList"')
        self.assertContains(response, self.sale.title)
        self.assertContains(response, 'property="og:type" content="article"')

    def test_guide_article_schema(self):
        response = self.client.get(
            reverse("properties:guide_detail", args=[self.guide.slug])
        )
        self.assertContains(response, '"@type": "Article"')

    def test_sitemap_includes_public_only(self):
        response = self.client.get("/sitemap.xml")
        self.assertEqual(response.status_code, 200)
        body = response.content.decode("utf-8")
        self.assertIn(self.sale.get_absolute_url(), body)
        self.assertNotIn(self.pending.get_absolute_url(), body)
        self.assertNotIn(self.sample.get_absolute_url(), body)
        self.assertIn(reverse("properties:home"), body)

    def test_robots_txt(self):
        response = self.client.get("/robots.txt")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/plain")
        body = response.content.decode("utf-8")
        self.assertIn("Disallow: /dashboard/", body)
        self.assertIn("Sitemap: http://testserver/sitemap.xml", body)

    def test_dashboard_is_noindex(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse("properties:dashboard"))
        self.assertContains(response, 'content="noindex, nofollow"')


class ModelTests(BaseSiteData):
    def test_price_per_sqft(self):
        self.assertEqual(self.sale.price_per_sqft, 11111)

    def test_slug_is_unique_for_duplicate_titles(self):
        first = Property.objects.create(
            title="Duplicate title",
            description="First description.",
            category=self.apartment,
            location=self.noida,
            price=Decimal("1000000"),
            area=Decimal("500"),
        )
        second = Property.objects.create(
            title="Duplicate title",
            description="Second description.",
            category=self.apartment,
            location=self.noida,
            price=Decimal("1000000"),
            area=Decimal("500"),
        )
        self.assertNotEqual(first.slug, second.slug)

    def test_category_deletion_is_protected(self):
        with self.assertRaises(ProtectedError):
            self.apartment.delete()

    def test_deleting_property_keeps_lead_but_removes_visit(self):
        lead = Enquiry.objects.create(
            name="Lead", phone="9811122000", property=self.rent
        )
        visit = PropertyVisit.objects.create(
            property=self.rent,
            name="Visitor",
            phone="9811122001",
            preferred_date=timezone.localdate() + timedelta(days=1),
            time_window=PropertyVisit.TimeWindow.MORNING,
        )
        self.rent.delete()
        lead.refresh_from_db()
        visit_id = visit.pk
        self.assertIsNone(lead.property)
        self.assertFalse(PropertyVisit.objects.filter(pk=visit_id).exists())

    def test_visit_confirmation_conflict_validation(self):
        date = timezone.localdate() + timedelta(days=1)
        PropertyVisit.objects.create(
            property=self.sale,
            name="First",
            phone="9811122000",
            preferred_date=date,
            time_window=PropertyVisit.TimeWindow.MORNING,
            assigned_agent=self.agent_user,
            status=PropertyVisit.Status.CONFIRMED,
        )
        conflicting = PropertyVisit(
            property=self.rent,
            name="Second",
            phone="9811122001",
            preferred_date=date,
            time_window=PropertyVisit.TimeWindow.MORNING,
            assigned_agent=self.agent_user,
            status=PropertyVisit.Status.CONFIRMED,
        )
        with self.assertRaisesMessage(Exception, "same time window"):
            conflicting.full_clean()

    def test_sale_listing_rejects_zero_bedrooms(self):
        prop = Property(
            title="Invalid bedrooms",
            description="Invalid configuration.",
            category=self.apartment,
            location=self.noida,
            listing_type=Property.ListingType.SALE,
            price=Decimal("1000000"),
            area=Decimal("500"),
            bedrooms=0,
        )
        with self.assertRaises(Exception):
            prop.full_clean()

    def test_public_manager_excludes_unapproved(self):
        public_slugs = set(Property.objects.public().values_list("slug", flat=True))
        self.assertIn(self.sale.slug, public_slugs)
        self.assertNotIn(self.pending.slug, public_slugs)
        self.assertNotIn(self.archived.slug, public_slugs)
