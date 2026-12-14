from django.test import TestCase


class SmokeTests(TestCase):
    """The main public pages and the API answer on an empty database (run by CI before every deploy)."""

    def test_public_pages(self):
        for url in ["/", "/health/", "/accounts/login/", "/accounts/register/", "/robots.txt", "/sitemap.xml",
                    "/api/v1/properties/"]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_login_page_shows_no_demo_credentials(self):
        body = self.client.get("/accounts/login/").content.decode()
        self.assertNotIn("Demo@", body)
        self.assertNotIn("demo-acct", body)

    def test_unknown_page_is_404(self):
        self.assertEqual(self.client.get("/this-page-does-not-exist-xyz/").status_code, 404)
