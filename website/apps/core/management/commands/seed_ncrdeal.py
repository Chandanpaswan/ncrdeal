"""python manage.py seed_ncrdeal [--fresh] [--listings 90]

Loads masters (states, cities, localities, property types, amenities, stamp-duty rates), CMS pages,
FAQs and blog posts, plus clearly fictional demo builders, projects, users, listings and leads.
"""
import random
from datetime import date, timedelta
from decimal import Decimal

from django.core.cache import cache
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from apps.accounts.models import User
from apps.blog.models import BlogCategory, BlogPost, Tag
from apps.cms.models import FAQ, Banner, Page, SiteSetting, Testimonial
from apps.core import seed_data as D
from apps.leads.models import Enquiry, Lead, LeadActivity
from apps.locations.models import City, Landmark, Locality, State
from apps.projects.models import Builder, FloorPlan, Project, ProjectConfiguration
from apps.properties.models import Amenity, Property, PropertyReport, PropertyType
from apps.tools.models import StampDutyRate



class Command(BaseCommand):
    help = "Seed NCR Deal with masters, content and demo data"

    def add_arguments(self, parser):
        parser.add_argument("--fresh", action="store_true", help="Delete demo listings, leads and projects first")
        parser.add_argument("--listings", type=int, default=90)
        parser.add_argument("--no-demo", action="store_true", help="Only masters and content, no demo users/listings")

    @transaction.atomic
    def handle(self, *args, **opts):
        self.rng = random.Random(42)
        if opts["fresh"]:
            Lead.objects.all().delete()
            Enquiry.objects.all().delete()
            Property.objects.all().delete()
            Project.objects.all().delete()
            Builder.objects.all().delete()
        self.masters()
        self.content()
        if not opts["no_demo"]:
            self.demo_users()
            self.demo_projects()
            self.demo_listings(opts["listings"])
            self.demo_leads()
        cache.clear()
        self.stdout.write(self.style.SUCCESS("NCR Deal seed complete."))

    # ------------------------------------------------------------------
    def masters(self):
        states = {}
        for name, slug, code in D.STATES:
            states[code], _ = State.objects.update_or_create(slug=slug, defaults={"name": name, "code": code})
        self.cities = {}
        for i, (name, slug, code, lat, lng, art, tagline) in enumerate(D.CITIES):
            c, _ = City.objects.update_or_create(slug=slug, defaults={
                "name": name, "state": states[code], "latitude": lat, "longitude": lng, "art": art, "tagline": tagline,
                "order": i, "description": self._city_desc(name, tagline)})
            self.cities[slug] = c
        self.localities = {}
        for city_slug, rows in D.LOCALITIES.items():
            city = self.cities[city_slug]
            for name, ltype, lat, lng, pin, psf, featured in rows:
                slug = slugify(name)
                guide = D.LOCALITY_GUIDES.get(slug)
                defaults = {"name": name, "locality_type": ltype, "latitude": lat, "longitude": lng, "pincode": pin,
                            "avg_price_sqft": psf, "is_featured": featured}
                if guide:
                    defaults.update(description=guide[0], connectivity=guide[1], pros=guide[2], cons=guide[3])
                else:
                    defaults.update(
                        description=f"<p>{name} is a {dict(Locality.Type.choices)[ltype].lower()} in {city.name} with a mix of "
                                    f"apartments and independent homes. It is popular with buyers looking for {('premium' if psf > 14000 else 'mid-segment' if psf > 7000 else 'affordable')} "
                                    f"housing with access to {city.name}'s main roads, markets and offices.</p>"
                                    f"<p>Use the listings below to compare current asking prices, or read nearby locality guides to shortlist areas.</p>",
                        connectivity=f"Road access to central {city.name}\nPublic transport and app cabs available",
                        pros="Established neighbourhood\nChoice of resale and new homes",
                        cons="Check traffic at peak hours before buying")
                loc, _ = Locality.objects.update_or_create(city=city, slug=slug, defaults=defaults)
                self.localities[(city_slug, name)] = loc
                for lname, ltype2, km in D.LANDMARKS.get(slug, []):
                    Landmark.objects.get_or_create(locality=loc, name=lname, defaults={"landmark_type": ltype2, "distance_km": km})
        self.types = {}
        for i, (name, plural, slug, pslug, cat, icon, art, bed) in enumerate(D.PROPERTY_TYPES):
            self.types[slug], _ = PropertyType.objects.update_or_create(slug=slug, defaults={
                "name": name, "plural_name": plural, "plural_slug": pslug, "category": cat, "icon": icon, "art": art,
                "has_bedrooms": bed, "order": i})
        self.amenities = []
        for name, icon, cat, flt in D.AMENITIES:
            a, _ = Amenity.objects.update_or_create(slug=slugify(name), defaults={"name": name, "icon": icon, "category": cat, "is_filter": flt})
            self.amenities.append(a)
        # Indicative rates – the team must verify these in admin (Tools → Stamp duty rates) before launch.
        rates = [
            ("DL", "male", 6, 1, None, "Plus ₹100 pasting fee"), ("DL", "female", 4, 1, None, "Plus ₹100 pasting fee"),
            ("DL", "joint", 5, 1, None, "Plus ₹100 pasting fee"),
            ("UP", "male", 7, 1, None, ""), ("UP", "female", 6, 1, None, "1% concession for women applies up to a value cap; verify current rule"),
            ("UP", "joint", 7, 1, None, ""),
            ("HR", "male", 7, 1, 50000, "Urban areas; registration fee is slab-based up to ₹50,000"),
            ("HR", "female", 5, 1, 50000, "Urban areas; registration fee is slab-based up to ₹50,000"),
            ("HR", "joint", 6, 1, 50000, "Urban areas; registration fee is slab-based up to ₹50,000"),
        ]
        for code, buyer, sd, reg, cap, note in rates:
            StampDutyRate.objects.update_or_create(state=states[code], buyer=buyer, defaults={
                "stamp_duty_pct": sd, "registration_pct": reg, "registration_cap": cap, "notes": note})
        SiteSetting.load()
        self.stdout.write("  masters loaded")

    def _city_desc(self, name, tagline):
        return (f"<p>{name} is one of the six cities NCR Deal covers in the National Capital Region. {tagline}.</p>"
                f"<p>Browse verified listings for sale and rent, explore locality guides with average prices and connectivity, "
                f"and compare new projects with RERA details, floor plans and possession dates.</p>")

    def content(self):
        for slug, (title, intro, html) in D.PAGES.items():
            Page.objects.update_or_create(slug=slug, defaults={"title": title, "intro": intro, "content": html,
                                                                "template": "legal" if slug in ("privacy-policy", "terms", "disclaimer") else "default"})
        for i, (cat, q, a) in enumerate(D.FAQS):
            FAQ.objects.update_or_create(question=q, defaults={"answer": a, "category": cat, "order": i})
        if not Testimonial.objects.exists():
            for name, city, role, text in D.TESTIMONIALS:
                Testimonial.objects.create(name=name, city=city, role=role, text=text, rating=5)
        Banner.objects.get_or_create(title="Post your property for free", position="home_strip", defaults={
            "subtitle": "Reach buyers and tenants across Delhi NCR. Listings are reviewed and live within hours.",
            "link": "/post-property/", "link_text": "Post property"})
        for name, slug, desc in D.BLOG_CATEGORIES:
            BlogCategory.objects.update_or_create(slug=slug, defaults={"name": name, "description": desc})
        author = User.objects.filter(is_superuser=True).first()
        for i, (title, cat, art, excerpt, html) in enumerate(D.BLOG_POSTS):
            post, _ = BlogPost.objects.update_or_create(title=title, defaults={
                "category": BlogCategory.objects.get(slug=cat), "art": art, "excerpt": excerpt, "content": html,
                "status": "published", "published_at": timezone.now() - timedelta(days=3 + i * 6), "author": author})
            tag, _ = Tag.objects.get_or_create(slug=cat, defaults={"name": cat.replace("-", " ").title()})
            post.tags.add(tag)
            if "Sector 150" in title:
                post.related_localities.add(*Locality.objects.filter(slug="sector-150"))
        self.stdout.write("  content loaded")

    # ------------------------------------------------------------------
    def demo_users(self):
        from apps.accounts.demo import ensure_demo_users
        ensure_demo_users(reset_password=False)
        get = lambda e: User.objects.get(email__iexact=e)  # noqa: E731
        self.admin = get("admin@ncrdeal.com")
        self.staff = get("staff@ncrdeal.com")
        self.owner = get("owner@example.com")
        self.agent = get("agent@example.com")
        self.builder_user = get("builder@example.com")
        self.buyer = get("buyer@example.com")
        p = self.agent.profile
        if not p.company_name:
            p.company_name = "Capital Homes Realty (Demo)"
            p.rera_number = "DEMO-AGENT-RERA-001"
            p.bio = "Demo agent profile. Resale and rental specialists for Noida and Greater Noida West."
            p.city = self.cities["noida"]
            p.whatsapp = "9000000004"
            p.is_verified = True
            p.slug = None
            p.save()
            p.localities_served.set(Locality.objects.filter(city__slug__in=["noida", "greater-noida"], is_featured=True))
        bp = self.builder_user.profile
        if not bp.company_name:
            bp.company_name = "Aravali Heights Developers"
            bp.is_verified = True
            bp.save()
        BlogPost.objects.filter(author__isnull=True).update(author=admin)
        self.stdout.write("  demo users ready")

    def demo_projects(self):
        builders = []
        for i, (name, year, desc) in enumerate(D.BUILDERS):
            b, _ = Builder.objects.get_or_create(name=name, defaults={"established_year": year, "description": desc, "is_verified": True})
            builders.append(b)
        builders[0].user = self.builder_user
        builders[0].save()
        society = [a for a in self.amenities if a.category in ("society", "leisure", "safety")]
        self.projects = []
        for j, (name, bi, city, loc, ptype, status, units, towers, land, art, pos, configs) in enumerate(D.PROJECTS):
            locality = self.localities[(city, loc)]
            prices = [c[3] for c in configs]
            proj, created = Project.objects.get_or_create(name=name, city=self.cities[city], defaults={
                "builder": builders[bi], "locality": locality, "project_type": ptype, "status": status, "total_units": units,
                "total_towers": towers, "land_area": land, "art": art, "min_price": min(prices), "max_price": max(prices),
                "rera_id": f"DEMO-RERA-{j + 1:03d}", "address": f"{loc}, {self.cities[city].name}",
                "latitude": Decimal(str(locality.latitude)) + Decimal(self.rng.uniform(-0.004, 0.004)).quantize(Decimal("0.000001")),
                "longitude": Decimal(str(locality.longitude)) + Decimal(self.rng.uniform(-0.004, 0.004)).quantize(Decimal("0.000001")),
                "possession_date": date(pos[0], pos[1], 1) if pos else None,
                "launch_date": date(2024 + j % 3, 1 + j % 12, 1),
                "is_featured": j < 8,
                "description": (f"<p>{name} is a demo {ptype} project by {builders[bi].name} in {loc}, {self.cities[city].name}. "
                                f"It is spread over {land} with {towers} tower{'s' if towers > 1 else ''} and about {units} units.</p>"
                                "<p>This is sample content for the NCR Deal demo. Replace it with the builder's approved project details.</p>"),
                "location_advantages": "\n".join([f"Located in {loc}", f"Quick access to central {self.cities[city].name}",
                                                   "Schools, hospitals and markets within a short drive"]),
            })
            if created:
                proj.amenities.set(self.rng.sample(society, 14))
                for unit, sup, carpet, price in configs:
                    cfg = ProjectConfiguration.objects.create(project=proj, unit_type=unit, super_area=sup, carpet_area=carpet, price=price,
                                                              availability=self.rng.choice(["available", "available", "few_left"]))
                    FloorPlan.objects.create(project=proj, configuration=cfg, title=f"{unit} – {sup:,} sq ft", area=f"{sup:,} sq ft")
                FAQ.objects.create(project=proj, question=f"What is the possession date of {name}?",
                                   answer=(f"Possession is expected in {pos[1]:02d}/{pos[0]} as per the developer (demo data)." if pos else
                                           f"{name} is ready to move."))
                FAQ.objects.create(project=proj, question=f"What configurations are available in {name}?",
                                   answer=", ".join(c[0] for c in configs) + f", from {min(prices) / 100000:.0f} lakh.")
            self.projects.append(proj)
        # Locality FAQs
        for loc in Locality.objects.filter(is_featured=True):
            if not loc.faqs.exists():
                FAQ.objects.create(locality=loc, question=f"What is the average property price in {loc.name}?",
                                   answer=f"Asking prices in {loc.name}, {loc.city.name} average around ₹{loc.avg_price_sqft:,} per sq ft (sample figure; see live listings for current prices).")
                metro = loc.landmarks.filter(landmark_type="metro").first()
                FAQ.objects.create(locality=loc, question=f"Which is the nearest metro station to {loc.name}?",
                                   answer=f"{metro.name}, about {metro.distance_km} km away." if metro else
                                   f"{loc.name} is served by road and app cabs; check the map for the nearest metro.")
                FAQ.objects.create(locality=loc, question=f"Is {loc.name} good for investment?",
                                   answer=f"{loc.name} suits buyers looking for {('premium' if (loc.avg_price_sqft or 0) > 14000 else 'mid-segment' if (loc.avg_price_sqft or 0) > 7000 else 'affordable')} homes. Compare recent listings, rental demand and upcoming infrastructure before investing.")
        self.stdout.write("  demo projects ready")

    def demo_listings(self, n):
        if Property.objects.count() >= n:
            self.stdout.write("  listings already present")
            return
        rng = self.rng
        basic = [a for a in self.amenities if a.category == "basic"]
        other = [a for a in self.amenities if a.category != "basic"]
        listers = [(self.owner, "owner"), (self.agent, "agent"), (self.agent, "agent"), (self.builder_user, "builder"), (self.owner, "owner")]
        locs = list(self.localities.values())
        res_types = [self.types["apartment"]] * 6 + [self.types["builder-floor"]] * 2 + [self.types["villa"], self.types["residential-plot"], self.types["penthouse"]]
        com_types = [self.types["office"], self.types["shop"], self.types["showroom"], self.types["warehouse"]]
        now = timezone.now()
        for i in range(n):
            loc = rng.choice(locs)
            city = loc.city
            psf = Decimal(loc.avg_price_sqft or 8000) * Decimal(rng.uniform(0.85, 1.2))
            r = rng.random()
            if r < 0.12:
                ptype = rng.choice(com_types)
            elif r < 0.18:
                ptype = self.types["pg"]
            else:
                ptype = rng.choice(res_types)
            if city.slug == "delhi" and ptype.slug == "apartment" and rng.random() < 0.5:
                ptype = self.types["builder-floor"]
            listing_type = "pg" if ptype.slug == "pg" else ("rent" if rng.random() < 0.3 else "sale")
            lister, posted_by = rng.choice(listers)
            beds = None
            if ptype.has_bedrooms:
                beds = rng.choice([1, 2, 2, 3, 3, 3, 4, 5]) if ptype.slug != "penthouse" else rng.choice([4, 5])
            if ptype.slug == "residential-plot":
                area = Decimal(rng.choice([100, 120, 150, 200, 250, 300, 500]))
                unit = "sqyd"
                sqft = area * 9
                fields = {"plot_area": area}
            elif ptype.category == "commercial":
                sqft = Decimal(rng.choice([250, 400, 600, 1000, 1500, 2500, 5000 if ptype.slug == "warehouse" else 1200]))
                area, unit = sqft, "sqft"
                fields = {"super_area": sqft, "carpet_area": (sqft * Decimal("0.7")).quantize(Decimal(1))}
            elif ptype.slug == "pg":
                sqft = Decimal(rng.choice([150, 180, 220]))
                area, unit = sqft, "sqft"
                fields = {"carpet_area": sqft}
            else:
                sqft = Decimal({1: 650, 2: 1100, 3: 1550, 4: 2300, 5: 3600}[beds] * rng.uniform(0.9, 1.2)).quantize(Decimal(10))
                area, unit = sqft, "sqft"
                fields = {"super_area": sqft, "carpet_area": (sqft * Decimal("0.68")).quantize(Decimal(1))}
            if listing_type == "sale":
                price = (psf * sqft * (Decimal("1.6") if ptype.slug == "residential-plot" else 1)).quantize(Decimal(100000))
            elif listing_type == "rent":
                price = (psf * sqft * Decimal("0.0028")).quantize(Decimal(500))
            else:
                price = Decimal(rng.choice([7500, 9000, 11000, 14000, 18000]))
            project = None
            matching = [p for p in self.projects if p.locality_id == loc.id and p.project_type == ("commercial" if ptype.category == "commercial" else "residential")]
            if matching and rng.random() < 0.6 and ptype.slug in ("apartment", "penthouse", "office", "shop"):
                project = matching[0]
            status = "approved"
            if i % 17 == 5:
                status = "pending"
            elif i % 29 == 7:
                status = "sold" if listing_type == "sale" else "rented"
            published = now - timedelta(days=rng.randint(0, 70), hours=rng.randint(0, 23))
            prop = Property(
                listing_type=listing_type, property_type=ptype, lister=lister, posted_by_type=posted_by, project=project,
                society_name="" if project or ptype.category != "residential" else rng.choice(["", "", "Green Valley Apartments", "Lake View Society", "Sunrise Residency"]),
                city=city, locality=loc, address=f"{loc.name}, {city.name}", pincode=loc.pincode,
                latitude=Decimal(str(loc.latitude)) + Decimal(rng.uniform(-0.006, 0.006)).quantize(Decimal("0.000001")),
                longitude=Decimal(str(loc.longitude)) + Decimal(rng.uniform(-0.006, 0.006)).quantize(Decimal("0.000001")),
                price=price, price_negotiable=rng.random() < 0.4, area_unit=unit, bedrooms=beds,
                bathrooms=(min(beds + rng.choice([0, 1]), 6) if beds else (1 if ptype.category == "commercial" else None)),
                balconies=rng.choice([1, 2, 3]) if beds else None,
                floor_number=rng.randint(0, 22) if ptype.slug in ("apartment", "office", "penthouse") else (rng.randint(0, 3) if ptype.slug == "builder-floor" else None),
                facing=rng.choice(["N", "E", "NE", "W", "S", "NW", "SE"]) if ptype.slug != "pg" else "",
                furnishing=rng.choice(["unfurnished", "semi", "semi", "fully"]),
                possession_status="under_construction" if (project and project.status != "ready" and listing_type == "sale") else "ready",
                possession_date=project.possession_date if project and project.status != "ready" else None,
                age_of_property="" if project and project.status != "ready" else rng.choice(["0-1", "1-5", "5-10", "10+"]),
                ownership=rng.choice(["freehold", "freehold", "leasehold"]) if listing_type == "sale" else "",
                parking=rng.choice(["covered", "open", "both"]),
                maintenance_charges=Decimal(rng.choice([1500, 2500, 3500, 5000])) if listing_type != "sale" else None,
                security_deposit=price * 2 if listing_type == "rent" else None,
                status=status, is_verified=rng.random() < 0.55, is_featured=i % 6 == 0,
                rera_id=project.rera_id if project else "",
                views_count=rng.randint(15, 900),
                published_at=published if status != "pending" else None,
                expires_at=published + timedelta(days=90) if status != "pending" else None,
                closed_at=now - timedelta(days=5) if status in ("sold", "rented") else None,
                approved_by=self.admin if status != "pending" else None,
                **fields,
            )
            if ptype.slug == "pg":
                prop.bedrooms = None
            prop.save()
            prop.description = self._description(prop)
            prop.save(update_fields=["description"])
            prop.amenities.set(rng.sample(basic, 5) + (rng.sample(other, 6) if ptype.category == "residential" else []))
            if i < 8:
                prop.expires_at = now + timedelta(days=rng.randint(1, 6))
                prop.save(update_fields=["expires_at"])
        self.stdout.write(f"  {n} demo listings created")

    def _description(self, p):
        lines = [f"{p.title}. This is a demo listing created for the NCR Deal preview and does not represent a real property."]
        if p.bedrooms:
            lines.append(f"The {p.bedrooms} BHK home offers {p.area_display} with {p.bathrooms or 2} bathrooms and {p.get_furnishing_display().lower() or 'flexible'} interiors.")
        else:
            lines.append(f"The space measures {p.area_display}.")
        if p.project_id:
            lines.append(f"It is part of {p.project.name} by {p.project.builder.name}.")
        lines.append(f"{p.locality.name} gives easy access to {p.city.name}'s main roads, markets, schools and hospitals.")
        return "\n\n".join(lines)

    def demo_leads(self):
        if Enquiry.objects.exists():
            return
        rng = self.rng
        names = ["Ankit Sharma", "Pooja Verma", "Rohit Gupta", "Sneha Iyer", "Vikram Singh", "Meera Nair", "Arjun Mehta",
                 "Ritu Chauhan", "Karan Malhotra", "Divya Rao", "Sameer Khan", "Nidhi Joshi"]
        sources = ["property_page", "property_page", "project_page", "contact_page", "whatsapp_click", "call_click"]
        statuses = ["new", "new", "contacted", "interested", "site_visit_scheduled", "negotiation", "won", "lost"]
        props = list(Property.objects.filter(status="approved")[:40])
        now = timezone.now()
        for i in range(36):
            prop = rng.choice(props) if rng.random() < 0.75 else None
            proj = rng.choice(self.projects) if prop is None and rng.random() < 0.6 else None
            src = "project_page" if proj else ("contact_page" if not prop else rng.choice(sources))
            e = Enquiry.objects.create(
                property=prop, project=proj, name=rng.choice(names) + " (demo)", phone=f"98{rng.randint(10000000, 99999999)}",
                email="", message=rng.choice(["Is the price negotiable?", "Please share more photos.", "I want to schedule a site visit this weekend.",
                                               "Is it available for immediate move-in?", ""]),
                enquiry_type=rng.choice(["contact_lister", "site_visit", "callback", "number_reveal"]) if prop else ("brochure" if proj else "general"),
                source=src, consent=True, utm_source=rng.choice(["", "", "google", "facebook"]))
            Enquiry.objects.filter(pk=e.pk).update(created_at=now - timedelta(days=rng.randint(0, 28), hours=rng.randint(0, 20)))
            status = rng.choice(statuses)
            lead = Lead.objects.create(enquiry=e, status=status, assigned_to=rng.choice([self.staff, self.admin]),
                                       priority=rng.choice(["hot", "warm", "warm", "cold"]),
                                       next_follow_up=now + timedelta(days=rng.randint(-3, 5)) if status not in ("won", "lost") else None)
            LeadActivity.objects.create(lead=lead, activity_type="note", note=f"Lead created from {e.get_source_display()}.")
            if status != "new":
                LeadActivity.objects.create(lead=lead, user=self.staff, activity_type="call", note="Called the customer and shared details.")
            if prop:
                Property.objects.filter(pk=prop.pk).update(enquiries_count=prop.enquiries_count + 1)
        if props:
            PropertyReport.objects.get_or_create(property=props[3], reason="price", defaults={"details": "Price looks lower than market (demo report)."})
        self.stdout.write("  demo leads created")
