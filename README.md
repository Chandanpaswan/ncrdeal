# NCR Deal v2 — Delhi NCR property portal

Django implementation of the **NCR_Deal_Project_Documents** spec (tabs 00–09): a server-rendered, database-driven real-estate portal for Delhi, Noida, Greater Noida, Gurugram, Ghaziabad and Faridabad.

The previous static site and the first Django prototype are archived in `legacy/` (not served).

## Quick start (Windows)

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed_demo          # master data + clearly-labelled sample content
python manage.py createsuperuser    # email + password
python manage.py runserver
```

* Site: http://127.0.0.1:8000/
* Team dashboard: http://127.0.0.1:8000/dashboard/ (log in as the superuser)
* Django admin (back office): http://127.0.0.1:8000/admin/ (`ADMIN_URL`, private path in production)
* OTP codes and emails are printed in the `runserver` console in development.

Run tests: `python manage.py test tests` (uses `config.settings.test` automatically).

## Project layout (tab 03)

```
config/settings/{base,dev,test,prod}.py   environment-specific settings (django-environ, .env)
apps/core           home, static pages, contact, robots, health, sitemaps, utils, template tags, seed + cron commands
apps/accounts       custom User (email login, phone, role), Profile, OTPCode, OTP + password auth, agent profiles
apps/locations      State → City → Locality → Landmark, city and locality guide pages
apps/properties     PropertyType, Amenity, Property, images, views log, reports; search engine + SEO landing URLs; post property
apps/projects       Builder, Project, configurations, floor plans, images; brochure lead capture
apps/leads          Enquiry → Lead → LeadActivity pipeline, round-robin assignment, click tracking
apps/favorites      favourites, saved searches, compare (max 4)
apps/blog, apps/cms blog; pages, banners, FAQs, testimonials, SEO overrides, 301 redirects, site settings
apps/tools          EMI, loan eligibility, stamp duty (rates in admin), area converter
apps/notifications  in-app notifications, email log, newsletter
apps/dashboard      buyer, lister and admin dashboards with role checks
apps/api            DRF endpoints under /api/v1/
templates/, static/css/ncr.css, static/js/app.js
```

## What's built (mapped to the spec)

| Spec | Status |
| --- | --- |
| 01 FR-01 search without login, FR-02 email/password + mobile OTP, FR-03 post with up to 20 photos, FR-04 approval queue, FR-05 enquiry → lead + emails, FR-07/08 admin-managed masters and SEO, FR-09 compare 4, FR-10 blog, FR-11 CSV export, FR-12 map view | Done |
| 02 Design tokens (navy/amber, Poppins/Inter, 8 px scale), search-first hero with tabs, property card, sticky mobile contact bar, Indian price format, sq ft/m/yd toggle, empty-state suggestions, WCAG basics (labels, focus, skip link, 44 px targets) | Done |
| 03 Settings split, custom user before first migration, database-neutral ORM, soft deletes, indexes on filter fields | Done |
| 04 All core tables (37-table design, minus `PropertyView` aggregation job) | Done |
| 05 Listing lifecycle (draft → pending → approved/rejected → expired/sold), 4-step form, AJAX filters with History API URLs, favourites, saved-search alerts, price-drop alerts, tools | Done |
| 06 Three dashboards, approval queue + bulk approve, leads table + pipeline board, users/verification, reported listings, reports, Chart.js stats | Done |
| 07 Clean URLs (`/flats-for-sale-in-gurgaon/`, `/3-bhk-flats-for-sale-in-sector-150-noida/`, `/flats-under-50-lakh-in-greater-noida-west/`, `/property/{slug}-{id}/`, `/noida/sector-150/`…), canonicals, noindex rules, JSON-LD (RealEstateAgent, WebSite SearchAction, BreadcrumbList, RealEstateListing, ApartmentComplex, FAQPage, BlogPosting, LocalBusiness), split sitemaps, robots, 301 redirect table, REST API with standard error format | Done |
| 08 Unit + integration tests (62) | Done |
| 09 Production settings (HSTS, secure cookies, private admin path), `check --deploy` clean, health endpoint | Done |

## Scheduled jobs

Until Celery is added, run these from cron (or Windows Task Scheduler):

```
python manage.py expire_listings                      # nightly: expire after 90 days, 7-day / 1-day reminders
python manage.py send_search_alerts --frequency daily # nightly
python manage.py send_search_alerts --frequency weekly
```

## Before launch (open items from tab 00)

* Real phone, WhatsApp, email, address and RERA number → **Admin → Site settings**.
* Replace sample content: every seeded listing, builder and project has `is_sample=True`, shows a "Sample" label, is `noindex` and is excluded from the sitemap. Delete them once real inventory is loaded.
* Locality guides: seed text is a placeholder; tab 07 calls for 400–800 words of original content per city/locality. Average prices per sq ft are intentionally blank.
* Stamp duty rates are indicative — confirm and edit in admin.
* Privacy policy, terms and disclaimer are drafts that need legal review (DPDP Act 2023).
* Import the old-site URL map into **Admin → Redirects**.

## Not yet implemented (next phases)

* SMS gateway integration (MSG91/Twilio/Fast2SMS with DLT template) — swap `SMS_BACKEND`.
* Celery + Redis for email/image jobs, WebP thumbnails (django-imagekit), EXIF stripping.
* PostgreSQL full-text + trigram search (hook is in `apps/properties/search.py`).
* reCAPTCHA v3, django-axes, django-csp, staff 2FA (django-otp), audit log.
* Google login (django-allauth), JWT for the mobile app, drf-spectacular docs.
* Rich-text editor for blog/pages; builder self-service project editing in the lister dashboard.
* Self-hosted fonts and a Bootstrap SCSS build (currently Bootstrap 5.3 + Google Fonts from CDN).
* Deployment assets: Nginx/Gunicorn/systemd configs, GitHub Actions CI, backups.
