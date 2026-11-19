"""Load master data (tab 04 · Seed data at launch) plus clearly-labelled sample content.

Idempotent: safe to run more than once. Every demo listing, builder and project is flagged
``is_sample=True``, shows a visible "Sample" label and is excluded from the sitemap / noindexed.
Locality prices are deliberately left blank — they should come from real data.
"""
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.blog.models import BlogCategory, BlogPost, Tag
from apps.cms.models import FAQ, Page, SiteSetting
from apps.locations.models import City, Landmark, Locality, State
from apps.projects.models import Builder, Project, ProjectConfiguration, ProjectImage
from apps.properties.models import Amenity, Property, PropertyImage, PropertyType
from apps.tools.models import StampDutyRate

SEED_DIR = settings.BASE_DIR / "static" / "seed"

STATES = [("Delhi", "delhi", "DL"), ("Uttar Pradesh", "uttar-pradesh", "UP"), ("Haryana", "haryana", "HR")]

CITIES = [
    # name, slug, state code, lat, lng
    ("Delhi", "delhi", "DL", "28.613900", "77.209000"),
    ("Noida", "noida", "UP", "28.535500", "77.391000"),
    ("Greater Noida", "greater-noida", "UP", "28.474400", "77.504000"),
    ("Gurugram", "gurgaon", "HR", "28.459500", "77.026600"),
    ("Ghaziabad", "ghaziabad", "UP", "28.669200", "77.453800"),
    ("Faridabad", "faridabad", "HR", "28.408900", "77.317800"),
]

LOCALITIES = {
    # city slug: [(name, slug, type, lat, lng, pincode, featured)]
    "delhi": [("Dwarka", "dwarka", "colony", "28.592100", "77.046000", "", True),
              ("Rohini", "rohini", "colony", "28.738300", "77.082200", "", False),
              ("Vasant Kunj", "vasant-kunj", "colony", "28.520000", "77.158000", "", False),
              ("Saket", "saket", "colony", "28.524500", "77.206600", "", True),
              ("Laxmi Nagar", "laxmi-nagar", "colony", "28.630400", "77.277300", "", False)],
    "noida": [("Sector 150", "sector-150", "sector", "28.423000", "77.487000", "201310", True),
              ("Sector 62", "sector-62", "sector", "28.627000", "77.365000", "201309", True),
              ("Sector 128", "sector-128", "sector", "28.531000", "77.360000", "", False),
              ("Sector 137", "sector-137", "sector", "28.510000", "77.405000", "", False),
              ("Sector 75", "sector-75", "sector", "28.577000", "77.386000", "", False)],
    "greater-noida": [("Greater Noida West", "greater-noida-west", "township", "28.604000", "77.430000", "", True),
                      ("Alpha I", "alpha-1", "sector", "28.473000", "77.512000", "", False),
                      ("Knowledge Park", "knowledge-park", "sector", "28.467000", "77.490000", "", False)],
    "gurgaon": [("DLF Phase 3", "dlf-phase-3", "colony", "28.493000", "77.093000", "122002", True),
                ("Golf Course Road", "golf-course-road", "highway", "28.450000", "77.096000", "", True),
                ("Sector 65", "sector-65", "sector", "28.404000", "77.069000", "", False),
                ("Sohna Road", "sohna-road", "highway", "28.408000", "77.043000", "", False),
                ("Dwarka Expressway", "dwarka-expressway", "highway", "28.460000", "76.990000", "", True)],
    "ghaziabad": [("Indirapuram", "indirapuram", "township", "28.646000", "77.369000", "201014", True),
                  ("Raj Nagar Extension", "raj-nagar-extension", "township", "28.695000", "77.437000", "", False),
                  ("Vaishali", "vaishali", "colony", "28.645000", "77.339000", "", False),
                  ("Sahibabad", "sahibabad", "colony", "28.674000", "77.354000", "", False)],
    "faridabad": [("Sector 15", "sector-15", "sector", "28.395000", "77.322000", "", False),
                  ("Greater Faridabad", "greater-faridabad", "township", "28.370000", "77.340000", "", True),
                  ("NIT", "nit", "colony", "28.390000", "77.298000", "", False)],
}

PROPERTY_TYPES = [
    # name, slug, url_slug, plural, category, icon, has_bedrooms
    ("Apartment", "apartment", "flats", "Flats", "residential", "bi-building", True),
    ("Builder floor", "builder-floor", "builder-floors", "Builder Floors", "residential", "bi-layers", True),
    ("Villa", "villa", "villas", "Villas", "residential", "bi-house-heart", True),
    ("Independent house", "independent-house", "independent-houses", "Independent Houses", "residential", "bi-house", True),
    ("Penthouse", "penthouse", "penthouses", "Penthouses", "residential", "bi-buildings", True),
    ("Studio apartment", "studio-apartment", "studio-apartments", "Studio Apartments", "residential", "bi-door-open", True),
    ("Residential plot", "residential-plot", "plots", "Plots", "residential", "bi-bounding-box", False),
    ("Farm house", "farm-house", "farm-houses", "Farm Houses", "agricultural", "bi-tree", True),
    ("Office space", "office-space", "office-space", "Office Space", "commercial", "bi-briefcase", False),
    ("Shop", "shop", "shops", "Shops", "commercial", "bi-shop", False),
    ("Showroom", "showroom", "showrooms", "Showrooms", "commercial", "bi-shop-window", False),
    ("Warehouse", "warehouse", "warehouses", "Warehouses", "commercial", "bi-box-seam", False),
    ("Commercial plot", "commercial-plot", "commercial-plots", "Commercial Plots", "commercial", "bi-bounding-box-circles", False),
    ("Industrial land", "industrial-land", "industrial-land", "Industrial Land", "commercial", "bi-gear-wide-connected", False),
    ("PG / co-living room", "pg-room", "pg", "PG / Co-living", "residential", "bi-people", False),
]

AMENITIES = [
    # name, icon, category, filterable
    ("Lift", "bi-arrow-down-up", "basic", True), ("Parking", "bi-p-square", "basic", True),
    ("Power backup", "bi-lightning-charge", "basic", True), ("Water supply 24x7", "bi-droplet", "basic", False),
    ("Gas pipeline", "bi-fire", "basic", False), ("Air conditioning", "bi-snow", "basic", False),
    ("Modular kitchen", "bi-cup-hot", "basic", False), ("Wardrobes", "bi-door-closed", "basic", False),
    ("Visitor parking", "bi-car-front", "society", False), ("Clubhouse", "bi-house-gear", "society", False),
    ("Community hall", "bi-people", "society", False), ("Maintenance staff", "bi-tools", "society", False),
    ("Rainwater harvesting", "bi-cloud-rain", "society", False), ("Park", "bi-tree", "society", False),
    ("Shopping centre", "bi-bag", "society", False), ("Intercom", "bi-telephone-inbound", "society", False),
    ("24x7 security", "bi-shield-check", "safety", True), ("CCTV", "bi-camera-video", "safety", False),
    ("Gated community", "bi-shield-lock", "safety", False), ("Fire safety", "bi-fire", "safety", False),
    ("Gym", "bi-heart-pulse", "leisure", True), ("Swimming pool", "bi-water", "leisure", True),
    ("Kids play area", "bi-balloon", "leisure", False), ("Jogging track", "bi-person-walking", "leisure", False),
    ("Sports facility", "bi-trophy", "leisure", False), ("Indoor games", "bi-controller", "leisure", False),
]

SAMPLE_LISTINGS = [
    # title, city, locality, type, listing, price, bhk, bath, area, furnishing, possession, posted_by, featured, image
    ("3 BHK Apartment in Sector 150, Noida", "noida", "sector-150", "apartment", "sale", 14500000, 3, 3, 1650, "semi", "ready", "agent", True, "p1.jpg"),
    ("2 BHK Apartment in Dwarka, Delhi", "delhi", "dwarka", "apartment", "sale", 11000000, 2, 2, 1100, "semi", "ready", "owner", True, "p2.jpg"),
    ("3 BHK Builder Floor in DLF Phase 3, Gurugram", "gurgaon", "dlf-phase-3", "builder-floor", "sale", 21000000, 3, 3, 1800, "fully", "ready", "agent", True, "p3.jpg"),
    ("4 BHK Villa on Golf Course Road, Gurugram", "gurgaon", "golf-course-road", "villa", "sale", 65000000, 4, 5, 4200, "fully", "ready", "agent", True, "p4.jpg"),
    ("2 BHK Flat for Rent in Sector 128, Noida", "noida", "sector-128", "apartment", "rent", 32000, 2, 2, 1150, "fully", "ready", "owner", False, "p5.jpg"),
    ("3 BHK Apartment in Greater Noida West", "greater-noida", "greater-noida-west", "apartment", "sale", 7800000, 3, 2, 1350, "unfurnished", "under_construction", "builder", True, "p6.jpg"),
    ("Residential Plot in Alpha I, Greater Noida", "greater-noida", "alpha-1", "residential-plot", "sale", 9500000, None, None, 200, "", "ready", "owner", False, "p1.jpg"),
    ("Office Space in Sector 62, Noida", "noida", "sector-62", "office-space", "rent", 95000, None, 2, 1500, "fully", "ready", "agent", False, "p2.jpg"),
    ("2 BHK Apartment in Indirapuram, Ghaziabad", "ghaziabad", "indirapuram", "apartment", "sale", 6800000, 2, 2, 1050, "semi", "ready", "owner", False, "p3.jpg"),
    ("Shop in Vaishali, Ghaziabad", "ghaziabad", "vaishali", "shop", "sale", 4500000, None, 1, 300, "", "ready", "agent", False, "p4.jpg"),
    ("3 BHK Independent House in Sector 15, Faridabad", "faridabad", "sector-15", "independent-house", "sale", 18500000, 3, 3, 2200, "semi", "ready", "owner", False, "p5.jpg"),
    ("1 BHK Flat for Rent in Laxmi Nagar, Delhi", "delhi", "laxmi-nagar", "apartment", "rent", 16000, 1, 1, 550, "semi", "ready", "owner", False, "p6.jpg"),
]

FAQS = [
    ("Home", "Is it free to post a property on NCR Deal?", "Yes. Owners, agents and builders can post listings for free. Every new or edited listing is reviewed by our team before it goes live."),
    ("Home", "How do I contact a property owner or agent?", "Open the listing and tap Call, WhatsApp or Send enquiry. To see the phone number we only ask for your name and mobile — no account needed."),
    ("Home", "What does the Verified badge mean?", "It means the NCR Deal team has checked the listing details with the lister. Always inspect the property and verify documents yourself before paying any money."),
    ("Home", "Which cities does NCR Deal cover?", "Delhi, Noida, Greater Noida, Gurugram, Ghaziabad and Faridabad."),
    ("Buying", "What documents should I check before buying a resale flat?", "At minimum: the title chain, the sale deed, an encumbrance certificate, approved building plans, the occupancy/completion certificate, society NOC and paid property-tax and utility bills. Have a property lawyer review them."),
    ("Renting", "Is a rent agreement mandatory?", "A written, registered agreement protects both tenant and owner. It should state rent, deposit, notice period, maintenance responsibilities and lock-in terms."),
]

POSTS = [
    ("Buying Guide", "Documents to check before buying a resale home in Delhi NCR", "g1.jpg",
     "A practical checklist of the papers to ask for — and what each one proves — before you pay a token amount.",
     "<p>Buying a resale flat moves faster than buying from a builder, which makes it easy to skip checks. Ask the seller for these documents early and have a property lawyer review them before any payment.</p>"
     "<h2>Ownership</h2><ul><li><strong>Title deeds and the full chain of sale deeds</strong> — show how ownership passed to the current seller.</li><li><strong>Encumbrance certificate</strong> — confirms there is no registered loan or charge on the property.</li><li><strong>Mutation records</strong> — show the property is recorded in the seller's name with the local authority.</li></ul>"
     "<h2>Approvals</h2><ul><li>Sanctioned building plan</li><li>Occupancy or completion certificate</li><li>RERA registration details for newer projects</li></ul>"
     "<h2>Dues</h2><ul><li>Society NOC and no-dues letter</li><li>Latest property-tax, electricity and water bills</li><li>If the seller has a home loan: a loan closure plan and the bank's list of original documents</li></ul>"
     "<p>Never pay a token amount before you have visited the property and seen these documents.</p>"),
    ("Home Loans", "How to compare home loan offers before you sign", "g2.jpg",
     "Interest rate is only one part of the cost. Here's what else to compare across lenders.",
     "<p>When banks quote a home loan rate, compare the full cost, not just the headline number.</p>"
     "<h2>What to compare</h2><ul><li><strong>Rate type</strong> — floating rates move with the lender's benchmark; ask how often they reset.</li><li><strong>Processing and legal fees</strong></li><li><strong>Prepayment terms</strong> — check charges and minimum amounts.</li><li><strong>Insurance bundling</strong> — loan-linked insurance is optional; compare prices.</li></ul>"
     "<p>Use our <a href=\"/tools/emi-calculator/\">EMI calculator</a> and <a href=\"/tools/loan-eligibility/\">eligibility calculator</a> to see how tenure and rate change your monthly payment.</p>"),
    ("Locality Guide", "Renting in Noida: what to agree with the owner before you move in", "g3.jpg",
     "Deposit, maintenance, lock-in and repairs — the points to settle in writing before signing a lease.",
     "<p>Most rental disputes come from things that were agreed verbally. Put these in the agreement:</p>"
     "<ul><li>Monthly rent, due date and annual escalation</li><li>Security deposit amount and refund timeline</li><li>Who pays society maintenance and utility bills</li><li>Lock-in period and notice period for both sides</li><li>Responsibility for repairs and appliance servicing</li><li>A signed inventory of furniture and fittings with photos</li></ul>"
     "<p>Browse <a href=\"/flats-for-rent-in-noida/\">flats for rent in Noida</a>.</p>"),
]

PAGES = {
    "about": ("About NCR Deal", "default",
              "<p>NCR Deal is a property portal focused on one region: Delhi, Noida, Greater Noida, Gurugram, Ghaziabad and Faridabad.</p>"
              "<p>Buyers and tenants can search listings by city, locality, budget and property type and contact owners, agents and builders directly. Every new listing is reviewed by our team before it is published.</p>"
              "<p><em>Replace this text with your company story, team and registration details from the admin panel.</em></p>"),
    "privacy-policy": ("Privacy policy", "legal",
                       "<p><strong>Draft — have this reviewed by a lawyer before launch (DPDP Act 2023).</strong></p>"
                       "<h2>What we collect</h2><p>Name, mobile number, email and messages you submit in enquiry, registration and listing forms; listing details and photos; technical data such as IP address and browser for security and spam prevention.</p>"
                       "<h2>Why we use it</h2><p>To connect you with listers, respond to enquiries, operate your account, send alerts you ask for and keep the site secure.</p>"
                       "<h2>Sharing</h2><p>When you send an enquiry, your name and number are shared with the lister of that property and with the NCR Deal team.</p>"
                       "<h2>Your rights</h2><p>You can access, correct or delete your data. Delete your account from Settings, or contact us.</p>"),
    "terms": ("Terms of use", "legal", "<p><strong>Draft — legal review required.</strong></p><p>By using NCR Deal you agree to provide accurate information, post only properties you are authorised to list and not misuse contact details of other users. NCR Deal is a listing platform and is not a party to transactions between users.</p>"),
    "disclaimer": ("Disclaimer", "legal", "<p>Information on NCR Deal is provided by listers. While we review listings, we do not guarantee accuracy. Verify all details, documents and approvals independently before any transaction.</p>"),
    "careers": ("Careers", "default", "<p>We're building the most useful property portal for Delhi NCR. Write to us with your CV if you'd like to work with us.</p>"),
}

STAMP_DUTY = {
    # Indicative urban rates — edit in admin. (stamp %, registration %, registration cap, note)
    "DL": {"male": (6, 1, None, "Indicative rates for Delhi; registration fee plus a small pasting fee."),
           "female": (4, 1, None, "Indicative concessional rate for women buyers in Delhi."),
           "joint": (5, 1, None, "Indicative rate for joint (male + female) ownership in Delhi.")},
    "UP": {"male": (7, 1, None, "Indicative rate for Noida, Greater Noida and Ghaziabad."),
           "female": (6, 1, None, "UP offers a concession for women buyers up to a property-value limit — confirm the current rule."),
           "joint": (7, 1, None, "Confirm whether the women's concession applies to joint ownership.")},
    "HR": {"male": (7, 1, 50000, "Indicative urban rate for Gurugram and Faridabad; registration fee is slab-based."),
           "female": (5, 1, 50000, "Indicative concessional urban rate for women buyers in Haryana."),
           "joint": (6, 1, 50000, "Indicative urban rate for joint ownership in Haryana.")},
}


class Command(BaseCommand):
    help = "Load Delhi NCR master data and clearly-labelled sample listings, projects and articles."

    def add_arguments(self, parser):
        parser.add_argument("--no-samples", action="store_true", help="Only load master data (no sample listings)")

    @transaction.atomic
    def handle(self, *args, **opts):
        User = get_user_model()
        states = {code: State.objects.update_or_create(code=code, defaults={"name": n, "slug": s})[0]
                  for n, s, code in STATES}
        cities = {}
        for name, slug, code, lat, lng in CITIES:
            cities[slug], _ = City.objects.update_or_create(slug=slug, defaults={
                "name": name, "state": states[code], "latitude": lat, "longitude": lng, "is_featured": True})
            if not cities[slug].description:
                cities[slug].description = (
                    f"<p>{name} is part of the Delhi National Capital Region. This guide will cover "
                    f"localities, connectivity, price ranges and new projects in {name}.</p>"
                    "<p><em>Starter text — replace with 400–800 words of original guide content in admin.</em></p>")
                cities[slug].save()
        localities = {}
        for city_slug, items in LOCALITIES.items():
            for name, slug, ltype, lat, lng, pin, featured in items:
                loc, _ = Locality.objects.update_or_create(city=cities[city_slug], slug=slug, defaults={
                    "name": name, "locality_type": ltype, "latitude": lat, "longitude": lng,
                    "pincode": pin, "is_featured": featured})
                if not loc.description:
                    loc.description = (f"<p>{name} is a locality in {cities[city_slug].name}. Add an overview, "
                                       "connectivity, schools, hospitals and pros and cons in admin.</p>")
                    loc.save()
                localities[(city_slug, slug)] = loc
        Landmark.objects.get_or_create(locality=localities[("delhi", "dwarka")], name="Dwarka Sector 21 metro station",
                                       defaults={"landmark_type": "metro"})
        Landmark.objects.get_or_create(locality=localities[("delhi", "saket")], name="Saket metro station",
                                       defaults={"landmark_type": "metro"})
        Landmark.objects.get_or_create(locality=localities[("noida", "sector-62")], name="Noida Electronic City metro station",
                                       defaults={"landmark_type": "metro"})

        types = {}
        for i, (name, slug, url_slug, plural, cat, icon, beds) in enumerate(PROPERTY_TYPES):
            types[slug], _ = PropertyType.objects.update_or_create(slug=slug, defaults={
                "name": name, "url_slug": url_slug, "plural_name": plural, "category": cat, "icon": icon,
                "has_bedrooms": beds, "order": i})
        amenities = {}
        for name, icon, cat, filterable in AMENITIES:
            from django.utils.text import slugify
            amenities[name], _ = Amenity.objects.update_or_create(slug=slugify(name), defaults={
                "name": name, "icon": icon, "category": cat, "is_filterable": filterable})

        for code, rates in STAMP_DUTY.items():
            for buyer, (stamp, reg, cap, note) in rates.items():
                StampDutyRate.objects.update_or_create(state=states[code], buyer=buyer, defaults={
                    "stamp_duty_percent": stamp, "registration_percent": reg, "registration_cap": cap, "notes": note})

        for slug, (title, template, content) in PAGES.items():
            Page.objects.get_or_create(slug=slug, defaults={"title": title, "template": template, "content": content})
        for i, (cat, q, a) in enumerate(FAQS):
            FAQ.objects.get_or_create(question=q, content_type=None, defaults={"answer": a, "category": cat, "order": i})
        noida_ct = ContentType.objects.get_for_model(City)
        FAQ.objects.get_or_create(question="Which are the popular residential sectors in Noida?", content_type=noida_ct,
                                  object_id=cities["noida"].pk, defaults={
                                      "answer": "Buyers often look at sectors along the Noida–Greater Noida Expressway "
                                                "and sectors close to the Blue and Aqua metro lines. See the locality "
                                                "guides on this page for listings in each sector."})
        SiteSetting.load()

        cats = {}
        for i, name in enumerate(["Buying Guide", "Locality Guide", "Market News", "Legal", "Home Loans", "Vastu"]):
            from django.utils.text import slugify
            cats[name], _ = BlogCategory.objects.get_or_create(slug=slugify(name), defaults={"name": name, "order": i})
        tag, _ = Tag.objects.get_or_create(slug="delhi-ncr", defaults={"name": "Delhi NCR"})
        for cat, title, img, excerpt, content in POSTS:
            post, created = BlogPost.objects.get_or_create(title=title, defaults={
                "category": cats[cat], "excerpt": excerpt, "content": content, "status": "published",
                "published_at": timezone.now()})
            if created:
                post.tags.add(tag)
                self._attach(post.featured_image, SEED_DIR / "guides" / img, f"{post.slug}.jpg")
                post.save()
        BlogPost.objects.filter(title=POSTS[2][1]).first().related_localities.add(localities[("noida", "sector-128")])

        if opts["no_samples"]:
            self.stdout.write(self.style.SUCCESS("Master data loaded (no samples)."))
            return

        owner, _ = User.objects.get_or_create(email="sample.owner@ncrdeal.invalid", defaults={
            "first_name": "Sample", "last_name": "Owner", "role": User.Role.OWNER})
        agent, created = User.objects.get_or_create(email="sample.agent@ncrdeal.invalid", defaults={
            "first_name": "Sample", "last_name": "Agent", "role": User.Role.AGENT})
        for u in (owner, agent):
            if u.has_usable_password():
                u.set_unusable_password()
                u.save()
        agent.profile.company_name = "Sample Realty (demo)"
        agent.profile.bio = "Demonstration agent profile used for sample listings."
        agent.profile.city = cities["noida"]
        agent.profile.save()

        builder, _ = Builder.objects.get_or_create(slug="sample-builder", defaults={
            "name": "Sample Builder (demo)", "description": "Demonstration builder profile. Replace with real builders.",
            "is_sample": True})
        project, created = Project.objects.get_or_create(slug="sample-residency", city=cities["greater-noida"], defaults={
            "builder": builder, "name": "Sample Residency", "locality": localities[("greater-noida", "greater-noida-west")],
            "status": "under_construction", "min_price": 6500000, "max_price": 11500000, "total_towers": 4,
            "possession_date": date.today() + timedelta(days=700), "is_featured": True, "is_sample": True,
            "description": "Demonstration project used to preview the project page layout.",
            "location_advantages": "Close to the Noida–Greater Noida link roads\nSchools and markets nearby"})
        if created:
            project.amenities.set([amenities[n] for n in ("Gym", "Swimming pool", "Clubhouse", "24x7 security", "Park")])
            for unit, area, price in (("2 BHK", 1050, 6500000), ("3 BHK", 1350, 8500000), ("4 BHK", 1850, 11500000)):
                ProjectConfiguration.objects.create(project=project, unit_type=unit, super_area=area, price=price)
            for i, img in enumerate(("p6.jpg", "p3.jpg")):
                pi = ProjectImage(project=project, order=i)
                self._attach(pi.image, SEED_DIR / "properties" / img, f"sample-residency-{i}.jpg")
                pi.save()

        common = [amenities[n] for n in ("Lift", "Parking", "Power backup", "24x7 security")]
        now = timezone.now()
        for i, row in enumerate(SAMPLE_LISTINGS):
            (title, city, loc, ptype, listing, price, bhk, bath, area, furn, poss, posted_by, featured, img) = row
            if Property.objects.filter(title=title, is_sample=True).exists():
                continue
            locality = localities[(city, loc)]
            prop = Property.objects.create(
                title=title, listing_type=listing, property_type=types[ptype], lister=agent if posted_by == "agent" else owner,
                posted_by_type=posted_by, city=cities[city], locality=locality, price=Decimal(price), bedrooms=bhk,
                bathrooms=bath, super_area=area if ptype != "residential-plot" else None,
                plot_area=area if ptype == "residential-plot" else None,
                area_unit="sqyd" if ptype == "residential-plot" else "sqft", furnishing=furn, possession_status=poss,
                latitude=locality.latitude, longitude=locality.longitude,
                project=project if loc == "greater-noida-west" else None,
                description=("Sample listing for demonstration only. It shows how a real listing's description, "
                             "facts, amenities and photos appear on NCR Deal."),
                status=Property.Status.APPROVED, is_featured=featured, is_sample=True,
                published_at=now - timedelta(days=i), expires_at=now + timedelta(days=90 - i),
                security_deposit=Decimal(price * 2) if listing == "rent" else None,
            )
            prop.amenities.set(common)
            image = PropertyImage(property=prop, is_cover=True)
            self._attach(image.image, SEED_DIR / "properties" / img, f"sample-{prop.pk}.jpg")
            image.save()
        self.stdout.write(self.style.SUCCESS(
            f"Seed complete: {City.objects.count()} cities, {Locality.objects.count()} localities, "
            f"{PropertyType.objects.count()} property types, {Amenity.objects.count()} amenities, "
            f"{Property.objects.filter(is_sample=True).count()} sample listings."))

    def _attach(self, field, path, name):
        if path.exists():
            with path.open("rb") as fh:
                field.save(name, File(fh), save=False)
