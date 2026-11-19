from decimal import Decimal

from django.test import TestCase

from apps.properties.models import Property

from . import factories as f


class SearchTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.gym = f.amenity("Gym")
        cls.a = f.prop(title="3 BHK Sector 150", bedrooms=3, price=Decimal("9000000"), is_verified=True)
        cls.a.amenities.add(cls.gym)
        cls.b = f.prop(title="2 BHK Sector 150", bedrooms=2, price=Decimal("5500000"))
        cls.c = f.prop(title="Rental in Sector 62", locality="sector-62", listing_type="rent", price=Decimal("30000"),
                       bedrooms=2)
        cls.g = f.prop(title="Gurgaon floor", city="gurgaon", locality="dlf-phase-3",
                       property_type=f.ptype("builder-floor", "builder-floors"), bedrooms=4)
        cls.pending = f.prop(title="Pending one", status=Property.Status.PENDING)

    def titles(self, url):
        r = self.client.get(url)
        self.assertEqual(r.status_code, 200)
        return {p.title for p in r.context["results"]}

    def test_only_live_listings(self):
        self.assertNotIn("Pending one", self.titles("/search/"))

    def test_filters(self):
        self.assertEqual(self.titles("/search/?bhk=3"), {"3 BHK Sector 150"})
        self.assertEqual(self.titles("/search/?listing=rent"), {"Rental in Sector 62"})
        self.assertEqual(self.titles("/search/?listing=sale&budget_max=6000000"), {"2 BHK Sector 150"})
        self.assertEqual(self.titles("/search/?bhk=5"), set())
        self.assertEqual(self.titles("/search/?bhk=4"), {"Gurgaon floor"})
        self.assertEqual(self.titles("/search/?city=gurgaon"), {"Gurgaon floor"})
        self.assertEqual(self.titles("/search/?verified=1"), {"3 BHK Sector 150"})
        self.assertEqual(self.titles("/search/?amenities=gym"), {"3 BHK Sector 150"})
        self.assertEqual(self.titles("/search/?type=builder-floor"), {"Gurgaon floor"})
        self.assertIn("Rental in Sector 62", self.titles("/search/?q=sector+62"))

    def test_sorting(self):
        r = self.client.get("/search/?listing=sale&sort=price_asc")
        prices = [p.price for p in r.context["results"]]
        self.assertEqual(prices, sorted(prices))

    def test_ajax_partial(self):
        r = self.client.get("/search/?bhk=2", HTTP_X_REQUESTED_WITH="fetch")
        self.assertEqual(r.status_code, 200)
        self.assertIn("html", r.json())
        self.assertEqual(r.json()["total"], 2)

    def test_many_filters_are_noindex(self):
        r = self.client.get("/search/?bhk=2&listing=sale&furnishing=semi")
        self.assertContains(r, 'content="noindex, follow"')

    def test_empty_state_suggestions(self):
        r = self.client.get("/search/?bhk=4&budget_max=100")
        self.assertContains(r, "No properties match")
        self.assertContains(r, "Raise budget")


class LandingPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.p = f.prop(title="Three bed", bedrooms=3, price=Decimal("4500000"))
        f.prop(title="Two bed", bedrooms=2, price=Decimal("9500000"))
        f.location("greater-noida", "greater-noida-west")

    def test_city_landing(self):
        r = self.client.get("/property-for-sale-in-noida/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "<h1 class=\"h2 mb-0\">Property for Sale in Noida</h1>", html=False)

    def test_bhk_type_locality_landing(self):
        r = self.client.get("/3-bhk-flats-for-sale-in-sector-150-noida/")
        self.assertEqual({p.title for p in r.context["results"]}, {"Three bed"})
        self.assertContains(r, "3 BHK Flats for Sale in Sector 150, Noida")

    def test_budget_landing(self):
        r = self.client.get("/flats-under-50-lakh-in-noida/")
        self.assertEqual({p.title for p in r.context["results"]}, {"Three bed"})

    def test_locality_without_city_suffix(self):
        self.assertEqual(self.client.get("/flats-for-sale-in-greater-noida-west/").status_code, 200)

    def test_unknown_place_or_type_404(self):
        self.assertEqual(self.client.get("/flats-for-sale-in-atlantis/").status_code, 404)
        self.assertEqual(self.client.get("/castles-for-sale-in-noida/").status_code, 404)
