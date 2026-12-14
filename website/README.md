# NCR Deal — website

The Delhi NCR real estate portal described in `../Documents/` (00 Overview to 09 Deployment and Security). It uses Django 5 with server-rendered templates, Bootstrap 5 and vanilla JavaScript. The site is styled with the brand colours and fonts from `../NCRDeal_Brand_Library/`.

## Run it locally

Requires Python 3.11 or later.

```bash
cd website
python -m pip install -r requirements/dev.txt
cp .env.example .env               # optional in dev; the defaults work
python manage.py migrate
python manage.py seed_ncrdeal      # demo data: cities, localities, projects, 90 listings, leads
python manage.py runserver
```

Then open http://127.0.0.1:8000.

- `seed_ncrdeal --fresh` wipes the demo content and seeds it again.
- `--listings N` changes how many listings are created.
- `--no-demo` loads only the master data (cities, localities, property types, amenities and pages), with no demo users, listings or leads.

### Logging in

No passwords or personal e-mail addresses are kept in this code.

- **Admin:** create or update a superuser with `python manage.py createsuperuser` (or `changepassword <email>`). Use it for `/dashboard/` and the content admin at `/ncr-backoffice/`.
- **Demo accounts** (the six users that own the seeded demo listings) are **disabled**: inactive, with no usable password. To enable them on a private dev machine only, set a `DEMO_PASSWORD` environment variable and run `python manage.py ensure_demo_users`. Unset it and run the command again to disable them.

**Mobile OTP in development:** no SMS is sent. The code is printed in the `runserver` console and also shown on screen, because `SHOW_DEV_OTP=True` in `config/settings/dev.py`.

## What's built

**Public site**
- Home page.
- Search with AJAX filters and three views: list, grid and Leaflet/OpenStreetMap.
- SEO landing URLs such as `/flats-for-sale-in-gurgaon/`, `/3-bhk-flats-for-sale-in-sector-150-noida/` and `/flats-under-50-lakh-in-noida/`.
- Property detail pages with:
  - gallery and key facts with a unit switch;
  - map and EMI calculator;
  - enquiry form, number reveal and WhatsApp button;
  - JSON-LD structured data.
- Compare (up to 4 listings), new projects, builder pages, city pages, locality guides with FAQ schema, agents, blog.
- Tools: EMI calculator, home loan eligibility, stamp duty calculator, area converter.
- Contact page, FAQs, HTML sitemap, CMS pages.

**Accounts**
- Log in with email or mobile number plus password, or with mobile OTP.
- Registration by role, password reset.
- Account deletion as required by India's DPDP Act (personal data is anonymised).

**Posting a listing**
- A 4-step form with photo upload. Photos are converted to WebP and limited to 20 per listing.
- Listings move through draft → pending → approved / rejected → sold / rented / expired.
- Approved listings expire after 90 days and can be renewed.

**Dashboards**
- Buyer: overview, favourites (with price-drop badge), saved searches with alert frequency, enquiries, recently viewed.
- Owner / agent / builder: listings with renew, sold, duplicate and delete actions; leads with CSV export; public profile; projects.
- Staff / admin:
  - approval queue (bulk approve, or reject with a reason that is sent to the lister);
  - all properties (featured and verified toggles, CSV export);
  - lead pipeline as a board or table, and a lead detail page with timeline, follow-ups and assignment;
  - users, listing reports, analytics with charts.

**Leads**
- Every enquiry becomes a lead.
- A repeat enquiry from the same phone about the same listing within 24 hours is merged.
- Leads are assigned to the agent who listed the property; otherwise they go round-robin to staff.
- Listers and staff are notified in-app and by email.

**API** (`/api/v1/`)
- Properties, images, autocomplete, localities, projects, enquiries, favourites, saved searches, OTP, dashboard stats, leads, EMI.
- Rate limits are set separately for anonymous users, logged-in users, enquiries and OTP requests.

**SEO**
- `sitemap.xml` (split by section) and `robots.txt`.
- Canonical URLs; noindex on filter combinations that add little value.
- Open Graph tags; Organization, WebSite, Breadcrumb, Product/Offer and FAQ schema.
- Per-path SEO overrides and 301 redirects, both managed in the admin.

## Demo data you must replace before launch

- **Listings, projects, builders, leads and users are fictional.**
  - Projects use RERA IDs like `DEMO-RERA-001`.
  - Every property description says it is a demo listing.
  - Delete the demo data with `seed_ncrdeal --fresh --no-demo`.
- **Locality data** (average ₹/sq ft, coordinates, connectivity) is approximate seed data. Check it before publishing.
- **Stamp duty rates** (`tools.StampDutyRate`) are indicative only. Confirm the current state notifications and update them in the admin.
- **Site settings** (admin → CMS → Site settings): the phone number is the placeholder +91 00000 00000, and WhatsApp, address and social links are also placeholders.
- **Testimonials** are marked "Customer name" placeholders. Replace them with real, consented testimonials or turn them off.
- **CMS pages** (About, Privacy, Terms, Disclaimer, Careers) are drafts. Privacy and Terms need legal review, including the DPDP Act and RERA disclaimers.
- **Images:** the listing and project art are brand illustrations, labelled "Illustration" on the page. Real listings show uploaded photos.

## Not yet built (next steps)

- **Background jobs:** emails, notifications and saved-search alerts run synchronously in the request. For production, add Celery or RQ with Redis. This covers alert digests (instant, daily, weekly), the nightly job that expires listings after 90 days, and price-drop notifications.
- **SMS gateway:** `SMS_BACKEND=console` only logs messages. Plug in an Indian DLT-registered provider (MSG91, Twilio India, Gupshup) in `apps/notifications/services.py → send_sms`.
- **reCAPTCHA:** the keys are in `.env.example`. Forms currently rely on honeypots and rate limits.
- **Payments, paid listing plans and featured-listing billing** are out of scope here.
- **Photo storage:** photos are saved locally under `media/`. For production, use S3 or Cloudflare R2 through `django-storages`.

## Production

**VPS deployment kit:** see [`deploy/`](deploy/).
- `server_setup.sh` prepares the server once (Postgres, Nginx site, systemd, the `ncrdeal` user, backups, firewall rules).
- `deploy.sh` publishes a release. Each release gets its own folder and is checked with a health check; if the check fails, the previous release goes back automatically.
- `rollback.sh` switches back to an earlier release by hand. `backup.sh` and `restore-db.sh` back up and restore the database and photos.
- `.github/workflows/deploy.yml` tests and deploys every push to `main`. It needs the repository secrets `VPS_HOST`, `VPS_SSH_KEY` and `VPS_KNOWN_HOSTS`.

See `../Documents/09_Deployment_and_Security.pdf`. In short:

1. Copy `.env.example` to `.env` and set:
   - `DJANGO_SETTINGS_MODULE=config.settings.prod`;
   - a long random `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS` and `SITE_URL=https://ncrdeal.com`;
   - `DATABASE_URL` (PostgreSQL), `REDIS_URL`, the SMTP settings, and a non-obvious `ADMIN_URL`.
2. Install and prepare:
   ```bash
   pip install -r requirements/prod.txt
   python manage.py migrate
   python manage.py collectstatic --noinput
   python manage.py seed_ncrdeal --no-demo
   python manage.py createsuperuser
   ```
3. Run `gunicorn config.wsgi:application --workers 3 --bind 127.0.0.1:8000` behind Nginx with HTTPS. HSTS, secure cookies, `X-Frame-Options: DENY` and hashed static file names are already enabled in `prod.py`.
4. Confirm the configuration with `python manage.py check --deploy`.
5. Back up the database every night, and keep `.env` out of version control.

## Project layout

```
config/            settings (base, dev, prod), urls, wsgi
apps/
  core/            home, robots, health, sitemaps, seed command, template tags
  accounts/        custom User (email login, phone, role), Profile, OTP
  locations/       State, City, Locality, Landmark; city, locality and localities pages
  properties/      Property, types, amenities, images; search, SEO URLs, detail, post, compare, agents
  projects/        Builder, Project, configurations, floor plans
  leads/           Enquiry, Lead, LeadActivity; create_enquiry service
  favorites/       Favorite, SavedSearch
  blog/  cms/  tools/  notifications/  dashboard/  api/
templates/         page templates, partials, dashboard, emails
static/            css/ncrdeal.css, js/ (main, search, post, tools, dashboard), fonts, logos, art
```
