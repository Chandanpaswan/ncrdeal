"""Create clearly-labelled sample content for local development.

The listings created by this command are demonstrations, not real inventory.
Every property is flagged ``is_sample=True`` and shows a "Sample listing" label
on the public site until an administrator replaces it.
"""

from decimal import Decimal

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from properties.models import (
    Amenity,
    FAQ,
    Guide,
    Location,
    Property,
    PropertyCategory,
    PropertyImage,
    SiteConfig,
)

BASE_DIR = settings.BASE_DIR
PROPERTY_IMAGE_DIR = BASE_DIR / "static" / "seed" / "properties"
GUIDE_IMAGE_DIR = BASE_DIR / "static" / "seed" / "guides"


CATEGORIES = [
    {
        "name": "Apartment",
        "slug": "apartment",
        "is_commercial": False,
        "order": 1,
        "intro": (
            "Apartments are the most common home type across Delhi NCR. Compare "
            "carpet and built-up areas, floor level, maintenance charges and "
            "connectivity before shortlisting a building."
        ),
    },
    {
        "name": "Independent house",
        "slug": "independent-house",
        "is_commercial": False,
        "order": 2,
        "intro": (
            "Independent houses offer land ownership and more private outdoor "
            "space. Check mutation records, construction approvals and access "
            "roads carefully before negotiating."
        ),
    },
    {
        "name": "Villa",
        "slug": "villa",
        "is_commercial": False,
        "order": 3,
        "intro": (
            "Villas in Gurugram, Noida and Greater Noida range from compact "
            "townhouses to large gated-community homes. Confirm plot area, "
            "maintenance terms and clubhouse charges."
        ),
    },
    {
        "name": "Penthouse",
        "slug": "penthouse",
        "is_commercial": False,
        "order": 4,
        "intro": (
            "Penthouses add terrace space and top-floor privacy. Verify terrace "
            "rights, waterproofing, lift access and the actual saleable area."
        ),
    },
    {
        "name": "Residential plot",
        "slug": "residential-plot",
        "is_commercial": False,
        "order": 5,
        "intro": (
            "Residential plots suit buyers who want to build later. Confirm the "
            "authority or developer, plot dimensions, sanctions and transfer rules."
        ),
    },
    {
        "name": "Office space",
        "slug": "office-space",
        "is_commercial": True,
        "order": 6,
        "intro": (
            "Office space in Delhi NCR varies widely by floor plate, parking and "
            "building grade. Compare rent per square foot as well as fit-out costs."
        ),
    },
    {
        "name": "Shop or showroom",
        "slug": "shop-showroom",
        "is_commercial": True,
        "order": 7,
        "intro": (
            "Retail space depends on frontage, footfall and permitted use. Ask for "
            "the occupancy certificate and check local trade restrictions."
        ),
    },
    {
        "name": "Warehouse",
        "slug": "warehouse",
        "is_commercial": True,
        "order": 8,
        "intro": (
            "Warehouses are usually leased by clear height, floor loading and "
            "truck access. Confirm power load, fire compliance and lease terms."
        ),
    },
]


LOCATIONS = [
    {
        "city": "Gurugram",
        "locality": "Sector 65",
        "intro": (
            "Sector 65 sits on Golf Course Extension Road and is popular with "
            "families looking for apartments close to schools, offices and the "
            "Southern Peripheral Road."
        ),
        "seo_title": "Property in Sector 65 Gurugram | NCRDeal.in",
        "seo_description": (
            "Browse apartments and homes in Sector 65, Gurugram. Compare sample "
            "listings, sizes and prices on NCRDeal.in."
        ),
    },
    {
        "city": "Gurugram",
        "locality": "Golf Course Road",
        "intro": (
            "Golf Course Road connects DLF phases with Golf Course Extension Road. "
            "It has a mix of apartments, villas and commercial developments."
        ),
    },
    {
        "city": "Gurugram",
        "locality": "Sector 42",
        "intro": (
            "Sector 42 is an established address near Golf Course Road with mature "
            "infrastructure and a mix of residential formats."
        ),
    },
    {
        "city": "Noida",
        "locality": "Sector 150",
        "intro": (
            "Sector 150 is planned around the Noida-Greater Noida Expressway with "
            "sports facilities, green areas and newer residential projects."
        ),
        "seo_title": "Property in Sector 150 Noida | NCRDeal.in",
        "seo_description": (
            "Explore apartments and plots in Sector 150, Noida. See sample "
            "listings and compare sizes, prices and project status."
        ),
    },
    {
        "city": "Noida",
        "locality": "Sector 128",
        "intro": (
            "Sector 128 is a developed residential sector near the Noida Expressway "
            "with metro access and established retail."
        ),
    },
    {
        "city": "Noida",
        "locality": "Sector 62",
        "intro": (
            "Sector 62 is a major office and education hub with metro connectivity "
            "and steady demand for rental homes and workplaces."
        ),
    },
    {
        "city": "Greater Noida",
        "locality": "Sector 1",
        "intro": (
            "Greater Noida West and the older sectors offer comparatively lower "
            "entry prices, larger plots and improving infrastructure."
        ),
    },
    {
        "city": "Ghaziabad",
        "locality": "Indirapuram",
        "intro": (
            "Indirapuram is a mature Ghaziabad locality with schools, markets and "
            "direct road links to Delhi and Noida."
        ),
    },
    {
        "city": "Ghaziabad",
        "locality": "Sahibabad",
        "intro": (
            "Sahibabad has industrial and logistics activity alongside residential "
            "colonies, with good access to Delhi and Noida."
        ),
    },
    {
        "city": "Faridabad",
        "locality": "Sector 76",
        "intro": (
            "Sector 76 in Greater Faridabad is close to the expressway and offers "
            "apartments and commercial spaces aimed at local families."
        ),
    },
    {
        "city": "Delhi",
        "locality": "Dwarka",
        "intro": (
            "Dwarka is a planned sub-city in west Delhi with metro access, wide "
            "roads and a mix of apartment societies."
        ),
    },
]


AMENITIES = [
    ("Swimming pool", "pool", 1),
    ("Covered parking", "local_parking", 2),
    ("24x7 security", "security", 3),
    ("Power backup", "power", 4),
    ("Gymnasium", "fitness_center", 5),
    ("Clubhouse", "nightlife", 6),
    ("Lift", "elevator", 7),
    ("Landscaped garden", "park", 8),
    ("Children's play area", "child_care", 9),
    ("CCTV", "videocam", 10),
    ("Fire safety", "fire_extinguisher", 11),
    ("Visitor parking", "directions_car", 12),
]


PROPERTIES = [
    {
        "slug": "sample-3bhk-apartment-sector-65-gurugram",
        "title": "3BHK apartment near Golf Course Extension Road",
        "category": "apartment",
        "city": "Gurugram",
        "locality": "Sector 65",
        "listing_type": "sale",
        "price": Decimal("24000000"),
        "area": Decimal("1850"),
        "area_unit": "sqft",
        "bedrooms": 3,
        "bathrooms": 3,
        "balconies": 2,
        "parking": 1,
        "furnishing": "semi-furnished",
        "floor": "9 of 18",
        "possession_status": "ready",
        "description": (
            "A three-bedroom apartment in a gated society off Golf Course "
            "Extension Road. The layout separates the living and dining areas and "
            "includes a utility balcony. This sample record is included so you can "
            "test search, enquiry and dashboard features before adding real stock."
        ),
        "project_name": "Sample Heights",
        "builder_name": "",
        "nearby_places": "Sample data only. Replace with verified schools, hospitals and metro access.",
        "amenities": ["Swimming pool", "Covered parking", "24x7 security", "Power backup", "Gymnasium"],
        "image": "p1.jpg",
        "is_featured": True,
        "is_verified": False,
        "address": "Sector 65, Gurugram, Haryana",
    },
    {
        "slug": "sample-5bhk-villa-golf-course-road-gurugram",
        "title": "5BHK villa with private lawn on Golf Course Road",
        "category": "villa",
        "city": "Gurugram",
        "locality": "Golf Course Road",
        "listing_type": "sale",
        "price": Decimal("87500000"),
        "area": Decimal("5200"),
        "area_unit": "sqft",
        "bedrooms": 5,
        "bathrooms": 6,
        "balconies": 3,
        "parking": 2,
        "furnishing": "furnished",
        "floor": "Ground + 2",
        "possession_status": "ready",
        "description": (
            "An independent villa with a private lawn, covered parking and staff "
            "room. This is a clearly labelled sample listing used for demonstration "
            "purposes and must be replaced with verified inventory before launch."
        ),
        "project_name": "Sample Enclave",
        "nearby_places": "Sample data only.",
        "amenities": ["Swimming pool", "Covered parking", "24x7 security", "Landscaped garden", "Clubhouse"],
        "image": "p2.jpg",
        "is_featured": True,
        "is_verified": False,
        "address": "Golf Course Road, Gurugram, Haryana",
    },
    {
        "slug": "sample-3bhk-apartment-sector-150-noida",
        "title": "3BHK apartment with park view in Sector 150",
        "category": "apartment",
        "city": "Noida",
        "locality": "Sector 150",
        "listing_type": "sale",
        "price": Decimal("16500000"),
        "area": Decimal("1650"),
        "area_unit": "sqft",
        "bedrooms": 3,
        "bathrooms": 3,
        "balconies": 2,
        "parking": 1,
        "furnishing": "unfurnished",
        "floor": "12 of 24",
        "possession_status": "under-construction",
        "description": (
            "A park-facing three-bedroom apartment in a project planned around "
            "Sector 150. Possession timelines and approvals must be verified with "
            "the developer. This sample record is not a real offer."
        ),
        "project_name": "Sample Greens",
        "nearby_places": "Sample data only.",
        "amenities": ["Swimming pool", "Gymnasium", "Children's play area", "Landscaped garden", "Lift"],
        "image": "p3.jpg",
        "is_featured": True,
        "is_verified": False,
        "address": "Sector 150, Noida, Uttar Pradesh",
    },
    {
        "slug": "sample-residential-plot-greater-noida",
        "title": "Residential plot in a planned Greater Noida sector",
        "category": "residential-plot",
        "city": "Greater Noida",
        "locality": "Sector 1",
        "listing_type": "sale",
        "price": Decimal("9500000"),
        "area": Decimal("300"),
        "area_unit": "sqyd",
        "bedrooms": None,
        "bathrooms": None,
        "furnishing": "",
        "possession_status": "ready",
        "description": (
            "A sample residential plot with a regular shape and road access. Plot "
            "dimensions, authority approvals and transfer permissions must be "
            "checked independently before any payment."
        ),
        "nearby_places": "Sample data only.",
        "amenities": ["24x7 security", "Landscaped garden"],
        "image": "p4.jpg",
        "is_featured": False,
        "is_verified": False,
        "address": "Sector 1, Greater Noida, Uttar Pradesh",
    },
    {
        "slug": "sample-rental-apartment-sector-128-noida",
        "title": "Furnished 3BHK apartment for rent in Sector 128",
        "category": "apartment",
        "city": "Noida",
        "locality": "Sector 128",
        "listing_type": "rent",
        "price": Decimal("55000"),
        "area": Decimal("1750"),
        "area_unit": "sqft",
        "bedrooms": 3,
        "bathrooms": 3,
        "balconies": 1,
        "parking": 1,
        "furnishing": "furnished",
        "floor": "6 of 14",
        "possession_status": "ready",
        "description": (
            "A furnished rental apartment with wardrobes, modular kitchen and air "
            "conditioning in the bedrooms. Rent, deposit and maintenance terms in "
            "this sample record are illustrative only."
        ),
        "nearby_places": "Sample data only.",
        "amenities": ["Lift", "Covered parking", "Power backup", "24x7 security"],
        "image": "p5.jpg",
        "is_featured": False,
        "is_verified": False,
        "address": "Sector 128, Noida, Uttar Pradesh",
    },
    {
        "slug": "sample-office-space-sector-62-noida",
        "title": "Plug-and-play office space in Sector 62",
        "category": "office-space",
        "city": "Noida",
        "locality": "Sector 62",
        "listing_type": "rent",
        "price": Decimal("120000"),
        "area": Decimal("2400"),
        "area_unit": "sqft",
        "bedrooms": None,
        "bathrooms": 2,
        "furnishing": "semi-furnished",
        "floor": "4 of 10",
        "possession_status": "ready",
        "description": (
            "A sample office floor with workstations, a meeting room and two "
            "washrooms. Confirm permitted use, power load, parking allocation and "
            "lease conditions before signing."
        ),
        "nearby_places": "Sample data only.",
        "amenities": ["Lift", "Power backup", "Fire safety", "Covered parking"],
        "image": "p6.jpg",
        "is_featured": False,
        "is_verified": False,
        "address": "Sector 62, Noida, Uttar Pradesh",
    },
    {
        "slug": "sample-independent-house-faridabad",
        "title": "4BHK independent house in Greater Faridabad",
        "category": "independent-house",
        "city": "Faridabad",
        "locality": "Sector 76",
        "listing_type": "sale",
        "price": Decimal("13500000"),
        "area": Decimal("2200"),
        "area_unit": "sqft",
        "bedrooms": 4,
        "bathrooms": 4,
        "parking": 1,
        "furnishing": "semi-furnished",
        "floor": "Ground + 2",
        "possession_status": "ready",
        "description": (
            "A sample independent house with a small front courtyard and covered "
            "parking. Verify ownership papers, structural condition and approved "
            "building plans before proceeding."
        ),
        "nearby_places": "Sample data only.",
        "amenities": ["Covered parking", "Power backup", "24x7 security"],
        "image": "p1.jpg",
        "is_featured": False,
        "is_verified": False,
        "address": "Sector 76, Faridabad, Haryana",
    },
    {
        "slug": "sample-shop-indirapuram-ghaziabad",
        "title": "Ground-floor shop in a Ghaziabad market",
        "category": "shop-showroom",
        "city": "Ghaziabad",
        "locality": "Indirapuram",
        "listing_type": "rent",
        "price": Decimal("35000"),
        "area": Decimal("450"),
        "area_unit": "sqft",
        "bedrooms": None,
        "bathrooms": 1,
        "furnishing": "unfurnished",
        "floor": "Ground",
        "possession_status": "ready",
        "description": (
            "A sample ground-floor retail unit with road frontage. Confirm local "
            "trade permissions, signage rules and the exact carpet area with the "
            "owner before agreeing terms."
        ),
        "nearby_places": "Sample data only.",
        "amenities": ["Power backup", "CCTV", "Fire safety"],
        "image": "p2.jpg",
        "is_featured": False,
        "is_verified": False,
        "address": "Indirapuram, Ghaziabad, Uttar Pradesh",
    },
    {
        "slug": "sample-penthouse-sector-42-gurugram",
        "title": "4BHK penthouse with terrace in Sector 42",
        "category": "penthouse",
        "city": "Gurugram",
        "locality": "Sector 42",
        "listing_type": "sale",
        "price": Decimal("62000000"),
        "area": Decimal("3800"),
        "area_unit": "sqft",
        "bedrooms": 4,
        "bathrooms": 5,
        "balconies": 2,
        "parking": 2,
        "furnishing": "semi-furnished",
        "floor": "Top floor",
        "possession_status": "ready",
        "description": (
            "A sample duplex penthouse with a private terrace and double-height "
            "living room. Check terrace ownership, waterproofing and lift access "
            "during due diligence."
        ),
        "nearby_places": "Sample data only.",
        "amenities": ["Swimming pool", "Clubhouse", "Lift", "24x7 security", "Covered parking"],
        "image": "p3.jpg",
        "is_featured": False,
        "is_verified": False,
        "address": "Sector 42, Gurugram, Haryana",
    },
    {
        "slug": "sample-2bhk-apartment-dwarka-delhi",
        "title": "2BHK apartment in a Dwarka society",
        "category": "apartment",
        "city": "Delhi",
        "locality": "Dwarka",
        "listing_type": "sale",
        "price": Decimal("11500000"),
        "area": Decimal("1150"),
        "area_unit": "sqft",
        "bedrooms": 2,
        "bathrooms": 2,
        "balconies": 1,
        "parking": 1,
        "furnishing": "unfurnished",
        "floor": "3 of 8",
        "possession_status": "ready",
        "description": (
            "A sample two-bedroom apartment in a cooperative society with lift and "
            "stilt parking. Confirm society dues, transfer charges and lease deeds "
            "before making an offer."
        ),
        "nearby_places": "Sample data only.",
        "amenities": ["Lift", "Covered parking", "24x7 security", "Power backup"],
        "image": "p5.jpg",
        "is_featured": False,
        "is_verified": False,
        "address": "Dwarka, New Delhi, Delhi",
    },
    {
        "slug": "sample-warehouse-sahibabad-ghaziabad",
        "title": "Warehouse with truck access in Sahibabad",
        "category": "warehouse",
        "city": "Ghaziabad",
        "locality": "Sahibabad",
        "listing_type": "rent",
        "price": Decimal("140000"),
        "area": Decimal("5000"),
        "area_unit": "sqft",
        "bedrooms": None,
        "bathrooms": 1,
        "furnishing": "",
        "floor": "Ground",
        "possession_status": "ready",
        "description": (
            "A sample warehouse with a wide entrance and clear internal height. "
            "Verify fire compliance, permitted storage and floor loading with the "
            "owner and local authority."
        ),
        "nearby_places": "Sample data only.",
        "amenities": ["Power backup", "Fire safety", "CCTV"],
        "image": "p4.jpg",
        "is_featured": False,
        "is_verified": False,
        "address": "Sahibabad, Ghaziabad, Uttar Pradesh",
    },
    {
        "slug": "sample-retail-shop-faridabad",
        "title": "Retail shop near a Faridabad residential sector",
        "category": "shop-showroom",
        "city": "Faridabad",
        "locality": "Sector 76",
        "listing_type": "sale",
        "price": Decimal("8500000"),
        "area": Decimal("600"),
        "area_unit": "sqft",
        "bedrooms": None,
        "bathrooms": 1,
        "furnishing": "unfurnished",
        "floor": "Ground",
        "possession_status": "ready",
        "description": (
            "A sample retail unit suitable for a local service business. Check the "
            "approved use, frontage, parking and occupancy certificate before "
            "negotiating a sale."
        ),
        "nearby_places": "Sample data only.",
        "amenities": ["Power backup", "CCTV"],
        "image": "p6.jpg",
        "is_featured": False,
        "is_verified": False,
        "address": "Sector 76, Faridabad, Haryana",
    },
]


FAQS = [
    (
        "How do I shortlist a property on NCRDeal.in?",
        "Use the search filters to choose a transaction type, property category, "
        "location and budget. Open a listing to see its stated area, configuration, "
        "possession status and contact options.",
    ),
    (
        "Are the listings on this website verified?",
        "Only listings marked as verified have completed an internal document "
        "check. Sample listings are clearly labelled and must be replaced before "
        "launch. Always verify ownership papers and approvals independently.",
    ),
    (
        "Can I list my own property?",
        "Yes. Use the List your property form to submit owner or authorised-agent "
        "details, property information and photographs. Submissions remain pending "
        "until a staff member reviews them.",
    ),
    (
        "How do I request a property visit?",
        "Open a property page and use the visit request form. The request is saved "
        "as requested, not confirmed. The team will contact you to agree a date and "
        "time.",
    ),
    (
        "Does contacting you through WhatsApp confirm a booking?",
        "No. The WhatsApp button opens a chat with a prefilled message. A booking "
        "or visit is only confirmed after a team member responds directly.",
    ),
]


GUIDES = [
    {
        "title": "How to compare property prices in Delhi NCR",
        "slug": "compare-property-prices-delhi-ncr",
        "category": "Buying",
        "excerpt": (
            "A practical checklist for comparing quoted prices, carpet area, "
            "maintenance charges and hidden costs across Noida, Gurugram and "
            "Faridabad."
        ),
        "image": "g1.jpg",
        "body": (
            "Start with the unit of comparison. For apartments, ask for carpet area, "
            "built-up area and super built-up area in writing. A lower headline price "
            "can still be more expensive per usable square foot.\n\n"
            "Add the recurring costs: maintenance, parking, club charges, power "
            "backup and expected annual increases. For under-construction projects, "
            "read the payment plan and possession clause rather than relying on the "
            "brochure.\n\n"
            "Finally, compare three or four recent transactions in the same building "
            "or sector. Registry values, asking prices and actual negotiated prices "
            "are different numbers, so ask what each figure represents."
        ),
    },
    {
        "title": "Documents to check before buying a resale home",
        "slug": "documents-before-buying-resale-home",
        "category": "Legal",
        "excerpt": (
            "The core documents a buyer should request for a resale apartment or "
            "house in Delhi NCR, and why each one matters."
        ),
        "image": "g2.jpg",
        "body": (
            "Ask for the chain of title deeds, the current sale deed, property tax "
            "receipts and the society's no-dues certificate. For an independent "
            "house, also review the sanctioned building plan and completion "
            "certificate.\n\n"
            "Check that the seller's identity matches the ownership records. If a "
            "power of attorney is involved, confirm it is registered and still valid. "
            "A lawyer should review the documents before any token amount is paid.\n\n"
            "This guide is general information, not legal advice. Rules and "
            "requirements vary by property type and local authority."
        ),
    },
    {
        "title": "Renting in Noida: what to negotiate before signing",
        "slug": "renting-in-noida-what-to-negotiate",
        "category": "Renting",
        "excerpt": (
            "Rent, security deposit, maintenance, lock-in period and repair "
            "responsibilities are the five terms to settle before signing a leave "
            "and licence agreement."
        ),
        "image": "g3.jpg",
        "body": (
            "Confirm whether maintenance is included in the rent and who pays for "
            "major repairs. Ask for a written inventory of furniture and fixtures, "
            "including working condition and meter readings.\n\n"
            "Read the lock-in period, notice period and deposit refund clause. A "
            "higher deposit is not automatically better for the tenant. Negotiate "
            "the refund timeline and the conditions under which deductions apply.\n\n"
            "Keep a signed copy of the agreement, rent receipts and the move-in "
            "inspection photos. These records make disputes easier to resolve."
        ),
    },
]


class Command(BaseCommand):
    help = "Seed categories, locations, amenities, FAQs, guides and sample properties."

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write("Seeding NCRDeal.in demo content...")

        category_map = {}
        for item in CATEGORIES:
            category, _ = PropertyCategory.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "name": item["name"],
                    "is_commercial": item["is_commercial"],
                    "order": item["order"],
                    "intro": item["intro"],
                    "is_active": True,
                },
            )
            category_map[item["slug"]] = category

        location_map = {}
        for item in LOCATIONS:
            location, _ = Location.objects.update_or_create(
                city=item["city"],
                locality=item["locality"],
                defaults={
                    "intro": item.get("intro", ""),
                    "seo_title": item.get("seo_title", ""),
                    "seo_description": item.get("seo_description", ""),
                    "is_active": True,
                },
            )
            location_map[(item["city"], item["locality"])] = location

        amenity_map = {}
        for name, icon, order in AMENITIES:
            amenity, _ = Amenity.objects.update_or_create(
                name=name, defaults={"icon": icon, "order": order}
            )
            amenity_map[name] = amenity

        for index, (question, answer) in enumerate(FAQS, start=1):
            FAQ.objects.update_or_create(
                question=question,
                defaults={"answer": answer, "order": index, "is_active": True},
            )

        for item in GUIDES:
            guide, created = Guide.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "title": item["title"],
                    "category": item["category"],
                    "excerpt": item["excerpt"],
                    "body": item["body"],
                    "is_published": True,
                    "published_at": timezone.now(),
                },
            )
            self._attach_guide_image(guide, item["image"], created)

        for item in PROPERTIES:
            category = category_map[item["category"]]
            location = location_map[(item["city"], item["locality"])]
            prop, created = Property.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "title": item["title"],
                    "description": item["description"],
                    "listing_type": item["listing_type"],
                    "category": category,
                    "location": location,
                    "address": item["address"],
                    "price": item["price"],
                    "area": item["area"],
                    "area_unit": item["area_unit"],
                    "bedrooms": item["bedrooms"],
                    "bathrooms": item["bathrooms"],
                    "balconies": item.get("balconies"),
                    "parking": item.get("parking"),
                    "furnishing": item["furnishing"],
                    "floor": item.get("floor", ""),
                    "possession_status": item["possession_status"],
                    "listing_status": Property.ListingStatus.ACTIVE,
                    "approval_status": Property.ApprovalStatus.APPROVED,
                    "is_featured": item["is_featured"],
                    "is_verified": False,
                    "is_sample": True,
                    "project_name": item.get("project_name", ""),
                    "builder_name": item.get("builder_name", ""),
                    "nearby_places": item.get("nearby_places", ""),
                    "published_at": timezone.now(),
                },
            )
            prop.amenities.set([amenity_map[name] for name in item["amenities"]])
            self._attach_property_image(prop, item["image"], created)

        config = SiteConfig.load()
        config.tagline = settings.SITE_TAGLINE
        config.phone = settings.SITE_PHONE
        config.phone_link = settings.SITE_PHONE_LINK
        config.whatsapp = settings.SITE_WHATSAPP
        config.email = settings.SITE_EMAIL
        config.address = settings.SITE_ADDRESS
        config.save()

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(PROPERTIES)} sample properties, "
                f"{len(CATEGORIES)} categories and {len(LOCATIONS)} locations."
            )
        )
        self.stdout.write(
            self.style.WARNING(
                "All seeded properties are marked as sample listings. Replace them "
                "with verified inventory before launch."
            )
        )

    def _attach_property_image(self, prop, filename, created):
        if prop.images.exists():
            return
        source = PROPERTY_IMAGE_DIR / filename
        if not source.exists():
            self.stderr.write(f"Missing seed image: {source}")
            return
        image = PropertyImage(
            property=prop,
            caption=f"{prop.title} — sample photograph",
            alt_text=f"{prop.title} sample photograph",
            order=0,
        )
        with source.open("rb") as handle:
            image.image.save(f"seed-{prop.slug}.jpg", File(handle), save=True)

    def _attach_guide_image(self, guide, filename, created):
        if guide.image:
            return
        source = GUIDE_IMAGE_DIR / filename
        if not source.exists():
            self.stderr.write(f"Missing guide image: {source}")
            return
        with source.open("rb") as handle:
            guide.image.save(f"guide-{guide.slug}.jpg", File(handle), save=True)
