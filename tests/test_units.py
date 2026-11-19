from decimal import Decimal

from django.test import SimpleTestCase, TestCase

from apps.core.utils import emi, format_inr, loan_eligibility, normalise_phone, short_price
from apps.properties.search import parse_budget

from . import factories as f


class FormattingTests(SimpleTestCase):
    def test_short_price_indian_units(self):
        self.assertEqual(short_price(8500000), "₹ 85 Lakh")
        self.assertEqual(short_price(12500000), "₹ 1.25 Cr")
        self.assertEqual(short_price(25000), "₹ 25,000")
        self.assertEqual(short_price(Decimal("10000000")), "₹ 1 Cr")

    def test_inr_grouping(self):
        self.assertEqual(format_inr(1234567), "₹ 12,34,567")
        self.assertEqual(format_inr(999), "₹ 999")

    def test_phone_normalisation(self):
        self.assertEqual(normalise_phone("+91 98765 43210"), "9876543210")
        self.assertEqual(normalise_phone("09876543210"), "9876543210")
        self.assertEqual(normalise_phone("12345"), "")
        self.assertEqual(normalise_phone("5876543210"), "")  # Indian mobiles start 6–9


class EMITests(SimpleTestCase):
    def test_emi_formula(self):
        # 50 lakh, 8.5%, 20 years ≈ ₹43,391
        self.assertAlmostEqual(emi(5000000, 8.5, 240), 43391, delta=2)

    def test_zero_rate_and_bad_input(self):
        self.assertEqual(emi(120000, 0, 12), 10000)
        self.assertEqual(emi(0, 8, 12), 0)

    def test_eligibility_positive(self):
        self.assertGreater(loan_eligibility(100000, 0, 8.5, 240), 5000000)
        self.assertEqual(loan_eligibility(10000, 9000, 8.5, 240), 0)

    def test_budget_parse(self):
        self.assertEqual(parse_budget("50-lakh"), Decimal("5000000"))
        self.assertEqual(parse_budget("1.5-crore"), Decimal("15000000"))


class PropertyModelTests(TestCase):
    def test_title_slug_and_price_per_sqft(self):
        p = f.prop(title="", price=Decimal("9000000"), super_area=Decimal("1500"))
        self.assertEqual(p.title, "3 BHK Apartment in Sector 150, Noida")
        self.assertEqual(p.slug, "3-bhk-apartment-in-sector-150-noida")
        self.assertEqual(p.price_per_sqft, Decimal("6000.00"))
        self.assertTrue(p.get_absolute_url().endswith(f"-{p.pk}/"))

    def test_area_normalised_to_sqft(self):
        p = f.prop(super_area=None, plot_area=Decimal("200"), area_unit="sqyd",
                   property_type=f.ptype("residential-plot", "plots", has_bedrooms=False), bedrooms=None)
        self.assertEqual(p.area_sqft, Decimal("1800.00"))

    def test_rent_has_no_price_per_sqft(self):
        p = f.prop(listing_type="rent", price=Decimal("30000"))
        self.assertIsNone(p.price_per_sqft)
        self.assertEqual(p.price_label, "₹ 30,000/month")

    def test_lifecycle(self):
        admin = f.user("admin", is_staff=True)
        p = f.prop(status="pending")
        p.approve(admin)
        self.assertEqual(p.status, "approved")
        self.assertIsNotNone(p.expires_at)
        p.mark_closed()
        self.assertEqual(p.status, "sold")
        self.assertIn(p, type(p).objects.public())
        self.assertNotIn(p, type(p).objects.live())
