# NCRDeal.in — Delhi NCR property platform

A production-oriented Django application for a Delhi NCR property portal. It replaces the earlier static HTML prototype with a database-backed catalogue, real search, saved leads, visit requests, listing approval and a staff dashboard.

All interface copy is in English. The design uses the existing premium navy/gold visual language, Playfair Display + Jost typography and the original hero imagery.

## What is included

- **Public website**: home, property search, property detail, location and category landing pages, guides, contact, about, privacy, property submission and custom 404/403/500 pages.
- **Database-backed search**: buy/rent, commercial filter, new projects, property type, city/locality, min/max budget, bedrooms, bathrooms, min/max area, furnishing, possession, verified-only, sorting and pagination. Filters are preserved in the URL.
- **Property detail pages**: gallery with an accessible lightbox, specifications, amenities, project details, Google Maps embed, share/copy, report link, enquiry form, visit request form, WhatsApp/call tracking and similar properties.
- **Lead capture**: property enquiries, contact messages and listing submissions are saved as `Enquiry` records with source URL and timestamp. There is no automatic email delivery.
- **Visit requests**: saved as `PropertyVisit` records with status `Requested` until a team member confirms. Confirmed visits are checked for agent/time conflicts.
- **Owner submissions**: validated multipart form with image limits, pending approval by default and no public visibility until approved.
- **Staff dashboard** at `/dashboard/`: overview counters, lead search/filter/assignment/notes, visit management, listing approval/feature/archive and CSV lead export. Permission checks separate staff administrators from agents.
- **Django admin** at `/admin/` for full model management, inline images, bulk approval actions and content editing.
- **SEO**: unique titles/descriptions, canonical URLs, Open Graph/Twitter cards, breadcrumbs, JSON-LD (`RealEstateAgent`, `RealEstateListing`, `Article`, `FAQPage`, `BreadcrumbList`), dynamic `sitemap.xml`, `robots.txt`, noindex rules for filtered/private/error pages.
- **Safety and accessibility**: CSRF protection, server-side validation, honeypot fields, per-IP form rate limiting, safe image verification, keyboard-accessible dialogs and forms, skip link, focus styles, reduced-motion support and ARIA state on theme/menu controls.

## Requirements

- Python 3.12+ (tested on Python 3.14)
- pip
- SQLite (bundled with Python) for local use

## Local setup

```bash
cd C:\Code\ncrdeal          # or your checkout path
python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate # macOS / Linux

pip install -r requirements.txt

copy .env.example .env      # Windows
# cp .env.example .env      # macOS / Linux
```

Edit `.env` and set at least `DJANGO_SECRET_KEY` and the public contact details. For local development keep `DJANGO_DEBUG=True`.

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo
python manage.py runserver
```

Open <http://127.0.0.1:8000/> for the public site, <http://127.0.0.1:8000/dashboard/> for the team dashboard and <http://127.0.0.1:8000/admin/> for Django admin.

`seed_demo` is idempotent. It creates the demo categories, locations, amenities, FAQs, guides and 12 sample listings, and copies placeholder images. **Every seeded listing is marked `is_sample=True` and displays a visible "Sample listing" label.** Sample detail pages are `noindex, follow` and excluded from `sitemap.xml` so demonstration content is not indexed as real inventory. Replace the sample inventory with verified properties before launch, then remove or unmark the sample records. Seeded text deliberately avoids fabricated builders, awards, reviews or credentials.

### Environment variables

| Variable | Purpose |
| --- | --- |
| `DJANGO_SECRET_KEY` | Django secret; use a long random value in production |
| `DJANGO_DEBUG` | `True` locally, `False` in production |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated HTTPS origins for POST requests behind a proxy |
| `SITE_NAME`, `SITE_TAGLINE` | Brand copy |
| `SITE_PHONE`, `SITE_PHONE_LINK`, `SITE_WHATSAPP` | Display number, `tel:` value and WhatsApp number (digits, no `+`) |
| `SITE_EMAIL`, `SITE_ADDRESS` | Contact details shown on the site |
| `MAX_PROPERTY_IMAGES` | Upload count limit (default 8) |
| `MAX_IMAGE_SIZE_MB` | Per-image size limit (default 5 MB) |
| `FORM_RATE_LIMIT`, `FORM_RATE_WINDOW` | Form submissions allowed per IP per window (default 6 per 600 s) |
| `DJANGO_SECURE_*` | HTTPS cookie/HSTS/redirect flags used when `DEBUG=False` |

Contact details default to clearly identified placeholders and can be edited in Django admin under **Site configuration** without a redeploy.

## Roles and dashboard access

- **Administrator**: a Django user with `is_staff=True`. Sees all leads, all visits, every listing and the approval queue. Can export leads as CSV.
- **Agent**: a user with an active `AgentProfile`. Sees only leads and visits assigned to them and cannot access listing approval or CSV export.
- Any other authenticated user receives a 403 page.

Create an agent in Django admin: **Agent profiles → Add**, choose the user, set display name and keep `is_active` checked. Assign leads/visits from the dashboard.

## Data model

| Model | Purpose |
| --- | --- |
| `PropertyCategory` | Residential/commercial type with landing-page copy and SEO fields |
| `Location` | City/locality with unique pairing, intro and SEO fields |
| `Property` | Listing, pricing, specifications, statuses, sample/verified flags, SEO fields |
| `PropertyImage` | Ordered gallery images for a property |
| `Amenity` | Reusable amenity label/icon |
| `Enquiry` | Property/contact/general/submission lead with status, assignment and notes |
| `PropertyVisit` | Visit request with requested/confirmed/rescheduled/cancelled/completed status and conflict validation |
| `AgentProfile` | Team member role and contact details |
| `Guide` | Published/unpublished article with SEO fields |
| `FAQ` | Homepage FAQ entries |
| `SiteConfig` | Singleton brand, phone, email, address, hours and disclaimer |
| `ClickEvent` | Call/WhatsApp link clicks. It never claims a call or message was completed |

Properties are public only when `approval_status=approved`, `listing_status=active` and `published_at` is set. Deleting a category or location is protected while properties reference it. Deleting a property keeps its leads (`SET NULL`) and removes its visits/images.

## Property submission workflow

1. Owner completes `/submit-property/` with at least one JPG/PNG/WebP image.
2. The form checks phone/email, description length, image type/size/count and the ownership declaration.
3. A `Property` is created as `draft` + `pending approval`, with a linked `Enquiry(type=submission)`.
4. Staff review it under **Dashboard → Listings** or Django admin.
5. Approving sets it active and records `published_at`; rejecting keeps it out of public search; archiving removes it from the site.

The demo/submission forms use a hidden honeypot and a simple cache-based per-IP rate limit. For high-traffic production, put the app behind a WAF or a rate-limiting proxy and consider a persistent cache such as Redis.

## SEO and metadata

- Canonical URLs use the request host. Set the production hostname in `DJANGO_ALLOWED_HOSTS` and terminate HTTPS at the proxy; `SECURE_PROXY_SSL_HEADER` is configured.
- Filtered search results are `noindex, follow` to avoid thin page combinations. Location/category/guide pages carry their own unique titles, descriptions and H1s.
- `robots.txt` disallows `/admin/`, `/dashboard/` and `/track/`.
- `/sitemap.xml` includes static pages, approved non-sample properties, active locations/categories and published guides. Demonstration listings are deliberately excluded.
- Structured data is generated only from real database fields. Demo listings are not presented as verified.
- Update the site name, tagline, contact details and legal copy in admin before launch, and have the privacy policy reviewed for your jurisdiction.

## Media and backups

Uploads go to `media/properties/YYYY/MM/` and guide images to `media/guides/YYYY/MM/`. `media/` is git-ignored and must be backed up separately from the database.

SQLite backup (stop writes or use the backup API for a live site):

```bash
python manage.py dumpdata --natural-foreign --natural-primary -e contenttypes -e auth.Permission > backup.json
python manage.py loaddata backup.json
```

Copy `db.sqlite3` and `media/` together for a complete restore. For multi-user production traffic, move to PostgreSQL and object storage (for example S3-compatible storage) and set up scheduled off-site backups.

## Deployment

The project is ready for a WSGI host such as Render, Railway or a VPS. The checklist:

1. Set `DJANGO_DEBUG=False`, a strong `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` and the `SITE_*` values.
2. Run `python manage.py migrate` and `python manage.py collectstatic --noinput`.
3. Serve with `gunicorn ncrdeal.wsgi:application --bind 0.0.0.0:$PORT`.
4. WhiteNoise serves compressed static files. Ensure the proxy forwards `X-Forwarded-Proto`.
5. Keep `media/` on persistent storage or move to object storage; ephemeral filesystems lose uploads on redeploy.
6. Create a superuser, configure `SiteConfig`, add agents, then replace the demo listings.
7. Run `python manage.py check --deploy` with the production environment variables loaded and confirm zero warnings.
8. Verify forms, dashboard access, sitemap, robots, 404 and the privacy page after the first deploy.

SQLite is suitable for a single small instance. It is not recommended for concurrent write-heavy production traffic.

## Tests

```bash
python manage.py test
```

The suite covers public pages, public/private visibility, every search filter, sorting, pagination, location/category pages, enquiry and visitor flows, honeypot/rate limiting, click tracking, upload validation, approval workflow, dashboard role permissions, lead updates, visit conflicts, CSV export, SEO metadata, structured data, sitemap/robots, legacy redirects, 404/403 behaviour and model relationships. It uses an isolated test database and temporary media directory.

## Known limitations and next steps

- There is **no outbound email or SMS**. Leads appear in the dashboard only. Add a transactional provider and notification templates before relying on alerts.
- Sample listings, sample guide images and placeholder office details must be replaced/confirmed before launch.
- The visit model validates agent/time conflicts for confirmed visits; a full calendar with travel time and double-booking across properties is a future enhancement.
- The privacy policy is a technical starting point and needs legal review.
- Possible next work: saved searches and alerts, richer map search, photo compression/CDN, PostgreSQL, object storage, audit log for lead access, agent performance reporting, multilingual content and a public blog detail template.
- Admin access relies on Django's standard authentication. Add two-factor authentication and SSO if the team grows.

## Project layout

```
ncrdeal/                 Django project settings and root URLs
properties/              Models, views, forms, admin, sitemaps, tests,
                         management command and template tags
templates/               Public, dashboard, registration, error and sitemap templates
static/css/style.css     Original visual design
static/css/site.css      Application layer built on the original design
static/js/site.js        Progressive enhancement (theme, nav, lightbox, tracking)
static/seed/             Placeholder images used by seed_demo
legacy/                  Archived static prototype (not served by Django)
media/                   Runtime uploads (git-ignored)
manage.py
requirements.txt
.env.example
```
