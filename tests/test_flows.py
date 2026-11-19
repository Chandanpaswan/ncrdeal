import io
from decimal import Decimal

from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from apps.accounts.models import OTPCode
from apps.accounts.sms import MemorySMSBackend
from apps.cms.models import Redirect
from apps.favorites.models import Favorite
from apps.leads.models import ContactClick, Enquiry, Lead
from apps.properties.models import Property

from . import factories as f


def jpeg(name="photo.jpg"):
    buf = io.BytesIO()
    Image.new("RGB", (20, 20), "navy").save(buf, "JPEG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/jpeg")


class EnquiryFlowTests(TestCase):
    def setUp(self):
        cache.clear()
        self.admin = f.user("admin", is_staff=True)
        self.staff = f.user("staff", is_staff=True)
        self.prop = f.prop()

    def post_enquiry(self, **extra):
        data = {"enq-name": "Asha", "enq-phone": "9876543210", "enq-email": "asha@example.com",
                "enq-enquiry_type": "site_visit", "enq-message": "Weekend visit?", "enq-consent": "on"}
        data.update(extra)
        return self.client.post(f"/property/{self.prop.pk}/enquire/", data, HTTP_X_REQUESTED_WITH="fetch")

    def test_enquiry_creates_lead_and_notifies(self):
        with self.captureOnCommitCallbacks(execute=True):
            r = self.post_enquiry()
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()["ok"])
        enquiry = Enquiry.objects.get()
        self.assertEqual(enquiry.lead.status, Lead.Status.NEW)
        self.assertEqual(enquiry.lead.priority, Lead.Priority.HOT)
        self.assertEqual(enquiry.lead.assigned_to, self.staff)  # round-robin among staff
        self.prop.refresh_from_db()
        self.assertEqual(self.prop.enquiries_count, 1)
        recipients = {addr for m in mail.outbox for addr in m.to}
        self.assertIn(self.prop.lister.email, recipients)
        self.assertIn("asha@example.com", recipients)

    def test_duplicate_within_24h_has_no_second_lead(self):
        self.post_enquiry()
        self.post_enquiry()
        self.assertEqual(Enquiry.objects.count(), 2)
        self.assertEqual(Lead.objects.count(), 1)
        self.assertTrue(Enquiry.objects.filter(is_duplicate=True).exists())

    def test_validation_and_honeypot(self):
        r = self.post_enquiry(**{"enq-phone": "123"})
        self.assertEqual(r.status_code, 400)
        r = self.post_enquiry(**{"enq-website": "spam"})
        self.assertEqual(r.status_code, 400)
        r = self.post_enquiry(**{"enq-consent": ""})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(Enquiry.objects.count(), 0)

    @override_settings(FORM_RATE_LIMIT=2)
    def test_rate_limit(self):
        for _ in range(2):
            self.post_enquiry()
        self.assertEqual(self.post_enquiry().status_code, 429)

    def test_number_reveal_requires_name_and_mobile(self):
        self.prop.lister.phone = "9811122233"
        self.prop.lister.save()
        r = self.client.post(f"/property/{self.prop.pk}/reveal/", {"rev-name": "", "rev-phone": "9876543210"})
        self.assertEqual(r.status_code, 400)
        r = self.client.post(f"/property/{self.prop.pk}/reveal/",
                             {"rev-name": "Ravi", "rev-phone": "9876543210", "rev-consent": "on"})
        self.assertEqual(r.json()["tel"], "+919811122233")
        self.assertEqual(Enquiry.objects.get().enquiry_type, "number_reveal")

    def test_agent_listing_lead_goes_to_agent(self):
        agent = f.user("agent")
        prop = f.prop(lister=agent, posted_by_type="agent")
        self.client.post(f"/property/{prop.pk}/enquire/", {"enq-name": "A", "enq-phone": "9876500000",
                                                           "enq-enquiry_type": "callback", "enq-consent": "on"})
        self.assertEqual(Lead.objects.get().assigned_to, agent)

    def test_click_tracking(self):
        self.client.post(f"/track/whatsapp/{self.prop.pk}/")
        self.assertEqual(ContactClick.objects.get().channel, "whatsapp")

    def test_contact_page_lead(self):
        r = self.client.post("/contact/", {"name": "Neha", "phone": "9000000001", "enquiry_type": "general",
                                           "message": "Hello", "consent": "on"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Enquiry.objects.get().source, "contact_page")


class ListingWorkflowTests(TestCase):
    def setUp(self):
        cache.clear()
        self.owner = f.user("owner", phone="9876543211")
        self.admin = f.user("admin", is_staff=True)
        self.city, self.loc = f.location()
        self.type = f.ptype()

    def form_data(self, **kw):
        data = {"listing_type": "sale", "property_type": self.type.pk, "posted_by_type": "owner",
                "city": self.city.pk, "locality": self.loc.pk, "bedrooms": 2, "bathrooms": 2, "super_area": "1200",
                "area_unit": "sqft", "possession_status": "ready", "price": "7500000", "description": "Nice flat",
                "consent": "on", "action": "submit"}
        data.update(kw)
        return data

    def test_post_requires_login(self):
        r = self.client.get("/post-property/new/")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/account/login/", r["Location"])

    def test_buyer_cannot_post(self):
        self.client.force_login(f.user("buyer"))
        self.assertRedirects(self.client.get("/post-property/new/"), "/dashboard/settings/")

    def test_submit_goes_pending_then_admin_approves(self):
        self.client.force_login(self.owner)
        r = self.client.post("/post-property/new/", {**self.form_data(), "photos": [jpeg("a.jpg"), jpeg("b.jpg")]})
        self.assertEqual(r.status_code, 302)
        prop = Property.objects.get()
        self.assertEqual(prop.status, "pending")
        self.assertEqual(prop.images.count(), 2)
        self.assertTrue(prop.images.filter(is_cover=True).exists())
        self.assertEqual(self.client.get(prop.get_absolute_url()).status_code, 200)  # owner preview
        self.client.logout()
        self.assertEqual(self.client.get(prop.get_absolute_url()).status_code, 404)  # not public yet

        self.client.force_login(self.admin)
        self.client.post("/dashboard/approvals/", {"id": prop.pk, "action": "approve"})
        prop.refresh_from_db()
        self.assertEqual(prop.status, "approved")
        self.assertEqual(prop.approved_by, self.admin)
        self.client.logout()
        self.assertEqual(self.client.get(prop.get_absolute_url()).status_code, 200)

    def test_reject_with_reason_and_edit_returns_to_pending(self):
        prop = f.prop(lister=self.owner, status="pending")
        self.client.force_login(self.admin)
        self.client.post("/dashboard/approvals/", {"id": prop.pk, "action": "reject", "reason": "Blurry photos"})
        prop.refresh_from_db()
        self.assertEqual((prop.status, prop.rejection_reason), ("rejected", "Blurry photos"))
        self.client.force_login(self.owner)
        r = self.client.post(f"/post-property/{prop.pk}/edit/", self.form_data())
        self.assertEqual(r.status_code, 302)
        prop.refresh_from_db()
        self.assertEqual(prop.status, "pending")

    def test_invalid_upload_rejected(self):
        self.client.force_login(self.owner)
        bad = SimpleUploadedFile("x.jpg", b"not an image", content_type="image/jpeg")
        r = self.client.post("/post-property/new/", {**self.form_data(), "photos": [bad]})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Property.objects.exists())

    def test_locality_must_match_city(self):
        other_city, other_loc = f.location("gurgaon", "dlf-phase-3")
        self.client.force_login(self.owner)
        r = self.client.post("/post-property/new/", self.form_data(locality=other_loc.pk))
        self.assertIn("locality", r.context["form"].errors)

    def test_owner_listing_limit(self):
        for _ in range(5):
            f.prop(lister=self.owner)
        self.client.force_login(self.owner)
        self.assertRedirects(self.client.get("/post-property/new/"), "/dashboard/settings/")

    def test_lister_cannot_touch_others_listing(self):
        other = f.prop(lister=f.user("owner"))
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(f"/post-property/{other.pk}/edit/").status_code, 403)
        self.assertEqual(self.client.post(f"/dashboard/listings/{other.pk}/delete/").status_code, 403)

    def test_mark_sold_and_renew(self):
        prop = f.prop(lister=self.owner)
        self.client.force_login(self.owner)
        self.client.post(f"/dashboard/listings/{prop.pk}/close/")
        prop.refresh_from_db()
        self.assertEqual(prop.status, "sold")


class PermissionTests(TestCase):
    def test_role_dashboards(self):
        buyer, owner, staff = f.user("buyer"), f.user("owner"), f.user("staff", is_staff=True)
        for user, url, code in [(buyer, "/dashboard/approvals/", 403), (owner, "/dashboard/approvals/", 403),
                                (staff, "/dashboard/approvals/", 200), (staff, "/dashboard/users/", 403),
                                (buyer, "/dashboard/listings/", 403), (owner, "/dashboard/listings/", 200)]:
            self.client.force_login(user)
            self.assertEqual(self.client.get(url).status_code, code, (user.role, url))

    def test_lead_visibility(self):
        owner, other = f.user("owner"), f.user("owner")
        prop = f.prop(lister=owner)
        e = Enquiry.objects.create(property=prop, name="X", phone="9876543210")
        lead = Lead.objects.create(enquiry=e)
        self.client.force_login(other)
        self.assertEqual(self.client.get(f"/dashboard/leads/{lead.pk}/").status_code, 404)
        self.client.force_login(owner)
        self.assertEqual(self.client.get(f"/dashboard/leads/{lead.pk}/").status_code, 200)
        r = self.client.get("/dashboard/leads/?export=csv")
        self.assertEqual(r["Content-Type"], "text/csv")
        self.assertIn("9876543210", r.content.decode("utf-8-sig"))


class AuthTests(TestCase):
    def setUp(self):
        cache.clear()
        MemorySMSBackend.outbox.clear()

    def test_otp_login_creates_user_and_completes_profile(self):
        self.client.post("/account/login/otp/", {"phone": "9876543210"})
        code = MemorySMSBackend.outbox[-1][1][:6]
        r = self.client.post("/account/login/otp/verify/", {"code": code})
        self.assertRedirects(r, "/account/complete-profile/")
        r = self.client.post("/account/complete-profile/", {"first_name": "Ria", "last_name": "", "email": "ria@example.com",
                                                            "role": "owner"})
        self.assertEqual(r.status_code, 302)
        from django.contrib.auth import get_user_model
        u = get_user_model().objects.get(phone="9876543210")
        self.assertTrue(u.is_phone_verified)
        self.assertEqual(u.role, "owner")

    def test_otp_lockout_after_wrong_attempts(self):
        self.client.post("/account/login/otp/", {"phone": "9876543210"})
        for _ in range(5):
            self.client.post("/account/login/otp/verify/", {"code": "000000"})
        self.assertTrue(OTPCode.objects.get().is_used)

    def test_otp_rate_limit(self):
        for _ in range(3):
            self.client.post("/account/login/otp/", {"phone": "9876543210"})
        r = self.client.post("/account/login/otp/", {"phone": "9876543210"})
        self.assertContains(r, "Too many OTP requests")

    def test_otp_is_hashed(self):
        self.client.post("/account/login/otp/", {"phone": "9876543210"})
        code = MemorySMSBackend.outbox[-1][1][:6]
        self.assertNotIn(code, OTPCode.objects.get().code_hash)

    def test_register_and_login_with_phone(self):
        r = self.client.post("/account/register/", {"role": "buyer", "first_name": "Om", "last_name": "P",
                                                    "email": "om@example.com", "phone": "9123456780",
                                                    "password1": "Ncr-Strong-99", "password2": "Ncr-Strong-99",
                                                    "consent": "on"})
        self.assertEqual(r.status_code, 302)
        self.client.logout()
        r = self.client.post("/account/login/", {"username": "9123456780", "password": "Ncr-Strong-99"})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(any("Verify your email" in m.subject for m in mail.outbox))

    def test_password_lockout(self):
        f.user("buyer", email="lock@example.com")
        for _ in range(5):
            self.client.post("/account/login/", {"username": "lock@example.com", "password": "wrong"})
        r = self.client.post("/account/login/", {"username": "lock@example.com", "password": "S3cure-pass-123"})
        self.assertContains(r, "Too many failed attempts")


class FavouritesAndCompareTests(TestCase):
    def test_favourite_requires_login_then_toggles(self):
        p = f.prop()
        r = self.client.post(f"/favorite/{p.pk}/")
        self.assertEqual(r.status_code, 401)
        u = f.user()
        self.client.force_login(u)
        self.assertTrue(self.client.post(f"/favorite/{p.pk}/").json()["saved"])
        self.assertFalse(self.client.post(f"/favorite/{p.pk}/").json()["saved"])

    def test_compare_max_four(self):
        props = [f.prop() for _ in range(5)]
        for p in props[:4]:
            self.assertEqual(self.client.post(f"/compare/{p.pk}/").status_code, 200)
        self.assertEqual(self.client.post(f"/compare/{props[4].pk}/").status_code, 400)
        self.assertEqual(len(self.client.get("/compare/").context["items"]), 4)

    def test_price_drop_notifies_favouriters(self):
        u = f.user()
        p = f.prop(price=Decimal("9000000"))
        Favorite.objects.create(user=u, property=p)
        p.price = Decimal("8500000")
        p.save()
        self.assertTrue(u.notifications.filter(notif_type="price_drop").exists())

    def test_saved_search(self):
        u = f.user()
        self.client.force_login(u)
        self.client.post("/saved-searches/new/", {"name": "Noida 3BHK", "city": "noida", "bhk": "3",
                                                  "alert_frequency": "weekly"})
        s = u.saved_searches.get()
        self.assertEqual(s.query_params, {"city": "noida", "bhk": "3"})
        self.assertIn("bhk=3", s.querystring)


class SEOTests(TestCase):
    def test_sitemap_excludes_samples_and_pending(self):
        real = f.prop(title="Real listing")
        sample = f.prop(title="Sample listing", is_sample=True)
        pending = f.prop(title="Pending listing", status="pending")
        r = self.client.get("/sitemap-properties.xml")
        body = r.content.decode()
        self.assertIn(real.get_absolute_url(), body)
        self.assertNotIn(sample.get_absolute_url(), body)
        self.assertNotIn(pending.get_absolute_url(), body)
        self.assertEqual(self.client.get("/sitemap.xml").status_code, 200)

    def test_sample_detail_is_noindex_and_has_schema(self):
        p = f.prop(is_sample=True)
        r = self.client.get(p.get_absolute_url())
        self.assertContains(r, 'content="noindex, follow"')
        self.assertContains(r, '"RealEstateListing"')
        self.assertContains(r, '"priceCurrency": "INR"')

    def test_wrong_slug_redirects_to_canonical(self):
        p = f.prop()
        r = self.client.get(f"/property/wrong-slug-{p.pk}/")
        self.assertRedirects(r, p.get_absolute_url(), fetch_redirect_response=False)

    def test_robots(self):
        r = self.client.get("/robots.txt")
        self.assertContains(r, "Disallow: /dashboard/")
        self.assertContains(r, "Sitemap:")

    def test_old_site_redirect(self):
        Redirect.objects.create(old_path="/properties.html", new_path="/search/")
        r = self.client.get("/properties.html")
        self.assertEqual((r.status_code, r["Location"]), (301, "/search/"))
        self.assertEqual(Redirect.objects.get().hits, 1)

    def test_custom_404(self):
        self.assertContains(self.client.get("/no-such-city/"), "couldn't find that page", status_code=404)


class APITests(TestCase):
    def test_property_list_and_detail(self):
        p = f.prop(bedrooms=3)
        f.prop(bedrooms=2)
        r = self.client.get("/api/v1/properties/?bhk=3")
        self.assertEqual(r.json()["count"], 1)
        self.assertEqual(r.json()["results"][0]["price"], int(p.price))
        self.assertEqual(self.client.get(f"/api/v1/properties/{p.pk}/").status_code, 200)

    def test_autocomplete(self):
        f.location("noida", "sector-150")
        r = self.client.get("/api/v1/locations/autocomplete/?q=sector")
        self.assertEqual(r.json()["results"][0]["type"], "locality")

    def test_enquiry_endpoint_and_error_format(self):
        p = f.prop()
        r = self.client.post("/api/v1/enquiries/", {"name": "A", "phone": "12", "consent": True, "property": p.pk},
                             content_type="application/json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("phone", r.json()["error"]["fields"])
        r = self.client.post("/api/v1/enquiries/", {"name": "A", "phone": "9876543210", "consent": True,
                                                    "property": p.pk}, content_type="application/json")
        self.assertEqual(r.status_code, 201)

    def test_dashboard_stats_requires_lister(self):
        self.assertEqual(self.client.get("/api/v1/dashboard/stats/").status_code, 403)
        self.client.force_login(f.user("owner"))
        self.assertEqual(len(self.client.get("/api/v1/dashboard/stats/").json()["days"]), 30)

    def test_emi_endpoint(self):
        r = self.client.post("/api/v1/tools/emi/", {"amount": 5000000, "rate": 8.5, "months": 240},
                             content_type="application/json")
        self.assertAlmostEqual(r.json()["emi"], 43391, delta=2)
