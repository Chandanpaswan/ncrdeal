"""Seed data for development and demos.

Locality names are real places in Delhi NCR; coordinates, pincodes and average prices are
approximate *sample* values. Builders, projects, listings, people and RERA IDs are fictional
demo records. Replace all of it with verified data before launch (see README).
"""

STATES = [("Delhi", "delhi", "DL"), ("Uttar Pradesh", "uttar-pradesh", "UP"), ("Haryana", "haryana", "HR")]

# name, slug, state code, lat, lng, art, tagline
CITIES = [
    ("Noida", "noida", "UP", 28.5355, 77.3910, "skyline", "Planned sectors, Aqua Line metro and the Noida Expressway"),
    ("Gurugram", "gurgaon", "HR", 28.4595, 77.0266, "tower", "Corporate hub with Golf Course Road and Dwarka Expressway"),
    ("Greater Noida", "greater-noida", "UP", 28.4744, 77.5040, "apartments", "Wide roads, affordable homes and the upcoming Jewar airport"),
    ("Delhi", "delhi", "DL", 28.6139, 77.2090, "villa", "Established colonies, builder floors and the capital's best address"),
    ("Ghaziabad", "ghaziabad", "UP", 28.6692, 77.4538, "apartments", "Value homes with metro and RRTS connectivity to Delhi"),
    ("Faridabad", "faridabad", "HR", 28.4089, 77.3178, "villa", "Spacious plots and floors along the Aravalli edge"),
]

# city slug -> [(name, type, lat, lng, pincode, avg_psf, featured)]
LOCALITIES = {
    "noida": [
        ("Sector 150", "sector", 28.4196, 77.4895, "201310", 9800, True),
        ("Sector 137", "sector", 28.5089, 77.4089, "201305", 8200, True),
        ("Sector 76", "sector", 28.5672, 77.3870, "201304", 10500, True),
        ("Sector 62", "sector", 28.6270, 77.3649, "201309", 9000, False),
        ("Sector 18", "sector", 28.5708, 77.3260, "201301", 15500, False),
        ("Sector 128", "sector", 28.5226, 77.3490, "201304", 16500, True),
        ("Sector 44", "sector", 28.5534, 77.3389, "201303", 14500, False),
        ("Sector 75", "sector", 28.5763, 77.3833, "201304", 10200, False),
        ("Sector 168", "sector", 28.4946, 77.4295, "201305", 8800, False),
        ("Sector 50", "sector", 28.5717, 77.3640, "201301", 13500, False),
    ],
    "gurgaon": [
        ("DLF Phase 3", "area", 28.4930, 77.0939, "122002", 14000, True),
        ("Golf Course Road", "highway", 28.4530, 77.0960, "122002", 24000, True),
        ("Golf Course Extension Road", "highway", 28.4120, 77.0970, "122011", 15500, True),
        ("Sohna Road", "highway", 28.4100, 77.0420, "122018", 11000, False),
        ("Dwarka Expressway", "highway", 28.4700, 77.0050, "122006", 12000, True),
        ("Sector 57", "sector", 28.4230, 77.0750, "122003", 13000, False),
        ("Sector 82", "sector", 28.3900, 76.9600, "122004", 9500, False),
        ("South City 1", "area", 28.4600, 77.0600, "122001", 13500, False),
        ("Sector 65", "sector", 28.4013, 77.0700, "122102", 16000, False),
    ],
    "greater-noida": [
        ("Greater Noida West", "area", 28.6036, 77.4309, "201318", 7200, True),
        ("Pari Chowk", "area", 28.4670, 77.5130, "201310", 6500, False),
        ("Alpha 1", "sector", 28.4744, 77.5126, "201310", 6200, False),
        ("Omega 1", "sector", 28.4580, 77.5230, "201310", 5800, False),
        ("Knowledge Park", "area", 28.4600, 77.4900, "201310", 6000, False),
        ("Yamuna Expressway", "highway", 28.4000, 77.5500, "203201", 5500, True),
        ("Techzone 4", "sector", 28.5950, 77.4400, "201318", 7000, False),
    ],
    "delhi": [
        ("Dwarka", "area", 28.5921, 77.0460, "110075", 13500, True),
        ("Vasant Kunj", "colony", 28.5293, 77.1530, "110070", 19000, True),
        ("Greater Kailash", "colony", 28.5482, 77.2380, "110048", 30000, True),
        ("Rohini", "area", 28.7383, 77.0822, "110085", 12000, False),
        ("Saket", "colony", 28.5245, 77.2066, "110017", 24000, False),
        ("Janakpuri", "colony", 28.6219, 77.0878, "110058", 15000, False),
        ("Lajpat Nagar", "colony", 28.5677, 77.2433, "110024", 21000, False),
        ("Mayur Vihar", "area", 28.6046, 77.2947, "110091", 12500, False),
        ("Pitampura", "colony", 28.7041, 77.1310, "110034", 16000, False),
        ("Chhattarpur", "village", 28.4996, 77.1797, "110074", 9000, False),
    ],
    "ghaziabad": [
        ("Indirapuram", "area", 28.6460, 77.3695, "201014", 7800, True),
        ("Raj Nagar Extension", "area", 28.7016, 77.4378, "201017", 5200, True),
        ("Vaishali", "area", 28.6450, 77.3400, "201010", 8500, False),
        ("Crossings Republik", "area", 28.6290, 77.4370, "201016", 4800, False),
        ("Vasundhara", "area", 28.6600, 77.3700, "201012", 7000, False),
        ("Siddharth Vihar", "area", 28.6700, 77.4300, "201009", 5600, False),
    ],
    "faridabad": [
        ("Sector 15", "sector", 28.3950, 77.3200, "121007", 8000, False),
        ("Greater Faridabad", "area", 28.4000, 77.3500, "121002", 5200, True),
        ("Sector 21C", "sector", 28.4180, 77.2990, "121001", 7500, False),
        ("Sector 81", "sector", 28.3950, 77.3650, "121002", 5000, False),
        ("Surajkund", "area", 28.4835, 77.2845, "121009", 9500, True),
        ("Sector 37", "sector", 28.4600, 77.3100, "121003", 6000, False),
    ],
}

# locality slug -> [(name, type, km)] — metro stations and airports (approximate distances)
LANDMARKS = {
    "sector-150": [("Sector 148 Metro (Aqua Line)", "metro", 2.5), ("Noida International Airport, Jewar", "airport", 45)],
    "sector-137": [("Sector 137 Metro (Aqua Line)", "metro", 0.5), ("Indira Gandhi International Airport", "airport", 40)],
    "sector-76": [("Sector 76 Metro (Aqua Line)", "metro", 0.4), ("Sector 18 market", "mall", 6)],
    "sector-128": [("Sector 137 Metro (Aqua Line)", "metro", 3.5), ("Okhla Bird Sanctuary Metro", "metro", 5)],
    "sector-18": [("Noida Sector 18 Metro (Blue Line)", "metro", 0.3), ("DLF Mall of India", "mall", 1.5)],
    "sector-62": [("Noida Sector 62 Metro (Blue Line)", "metro", 0.8), ("Electronic City Metro", "metro", 1.5)],
    "greater-noida-west": [("Noida Sector 52 Metro", "metro", 9), ("Noida International Airport, Jewar", "airport", 60)],
    "pari-chowk": [("Pari Chowk Metro (Aqua Line)", "metro", 0.3), ("Noida International Airport, Jewar", "airport", 38)],
    "alpha-1": [("Alpha 1 Metro (Aqua Line)", "metro", 0.5)],
    "yamuna-expressway": [("Noida International Airport, Jewar", "airport", 20), ("Pari Chowk Metro (Aqua Line)", "metro", 12)],
    "dlf-phase-3": [("Cyber City Rapid Metro", "metro", 1.5), ("Indira Gandhi International Airport", "airport", 12), ("Cyber Hub", "it_park", 1.5)],
    "golf-course-road": [("Sector 53-54 Rapid Metro", "metro", 0.8), ("Indira Gandhi International Airport", "airport", 18)],
    "golf-course-extension-road": [("Sector 55-56 Rapid Metro", "metro", 5), ("Indira Gandhi International Airport", "airport", 24)],
    "dwarka-expressway": [("Dwarka Sector 21 Metro", "metro", 6), ("Indira Gandhi International Airport", "airport", 10)],
    "sohna-road": [("HUDA City Centre Metro", "metro", 7)],
    "dwarka": [("Dwarka Sector 21 Metro (Blue Line)", "metro", 1), ("Indira Gandhi International Airport", "airport", 8)],
    "vasant-kunj": [("Chhattarpur Metro (Yellow Line)", "metro", 4), ("Indira Gandhi International Airport", "airport", 8)],
    "greater-kailash": [("Kailash Colony Metro (Violet Line)", "metro", 1), ("Nehru Place", "it_park", 2.5)],
    "saket": [("Saket Metro (Yellow Line)", "metro", 0.8), ("Select Citywalk", "mall", 0.5)],
    "rohini": [("Rohini West Metro (Red Line)", "metro", 1)],
    "indirapuram": [("Vaishali Metro (Blue Line)", "metro", 4), ("Shipra Mall", "mall", 1)],
    "vaishali": [("Vaishali Metro (Blue Line)", "metro", 0.7)],
    "raj-nagar-extension": [("Ghaziabad RRTS Station", "metro", 7)],
    "surajkund": [("Badarpur Border Metro (Violet Line)", "metro", 7)],
    "greater-faridabad": [("Sector 28 Faridabad Metro (Violet Line)", "metro", 6)],
}

LOCALITY_GUIDES = {
    "sector-150": (
        "<p>Sector 150 sits along the Noida–Greater Noida Expressway and is known for its low-density planning: a large share of the sector is reserved for green areas and sports facilities, so most societies here are surrounded by open space. Housing is almost entirely in high-rise group housing societies, many of them premium, with 2, 3 and 4 BHK apartments.</p>"
        "<p>The sector suits buyers who want newer construction, larger layouts and a quieter environment while staying within reach of Noida's office clusters and the upcoming Noida International Airport at Jewar.</p>",
        "Noida–Greater Noida Expressway frontage\nAqua Line metro stations at Sector 148 and 147 nearby\nAround 45 minutes to Noida International Airport (Jewar)\nDirect road access to Sector 18, Sector 62 and Delhi via the DND / Kalindi Kunj",
        "Large green and sports areas\nNewer, premium high-rise societies\nGood expressway connectivity",
        "Daily shopping and schools still developing\nMetro station is not walkable from every society",
    ),
    "dlf-phase-3": (
        "<p>DLF Phase 3 is one of Gurugram's most established neighbourhoods, right next to Cyber City and Cyber Hub. It has a mix of independent houses, builder floors and some apartment blocks, and is popular with working professionals who want to live within minutes of the office.</p>"
        "<p>The rental market is strong because of the nearby corporate offices, which makes it a common choice for investors looking for steady rental demand.</p>",
        "Next to Cyber City and NH-48\nRapid Metro and Yellow Line within easy reach\nAbout 12 km to IGI Airport",
        "Walk or short drive to Cyber City offices\nStrong rental demand\nMature neighbourhood with markets and services",
        "Traffic at peak hours\nOlder building stock in parts",
    ),
    "greater-noida-west": (
        "<p>Greater Noida West, also called Noida Extension, is one of the largest affordable and mid-segment housing markets in Delhi NCR. It is dominated by large group housing societies with 2 and 3 BHK apartments, many of them completed in the last decade.</p>"
        "<p>Prices per square foot are lower than central Noida, which attracts first-time buyers and families. Social infrastructure such as schools, hospitals and malls has grown quickly alongside the residential societies.</p>",
        "Connected to Noida via the Noida–Greater Noida link roads and FNG corridor\nProposed metro extension to Noida Sector 52\nAround 30 minutes to Sector 18 Noida in normal traffic",
        "Affordable prices per sq ft\nLarge choice of ready-to-move societies\nGrowing schools, hospitals and malls",
        "Metro line still under planning\nTraffic congestion at main junctions",
    ),
    "dwarka": (
        "<p>Dwarka is a planned sub-city in south-west Delhi made up of numbered sectors, with a large share of cooperative group housing (CGHS) societies and DDA flats. It offers wide roads, parks and good metro access on the Blue Line and the Airport Express Line.</p>"
        "<p>Its closeness to IGI Airport and Gurugram makes it popular with families and professionals working in either city.</p>",
        "Blue Line metro across sectors and the Airport Express Line at Dwarka Sector 21\nAbout 8 km to IGI Airport\nUrban Extension Road and Dwarka Expressway to Gurugram",
        "Planned layout with parks\nExcellent metro and airport access\nEstablished schools and markets",
        "Older society buildings in some sectors\nLimited new supply",
    ),
}

PROPERTY_TYPES = [
    # name, plural, slug, plural_slug, category, icon, art, has_bedrooms
    ("Apartment", "Flats", "apartment", "flats", "residential", "bi-building", "apartments", True),
    ("Builder Floor", "Builder Floors", "builder-floor", "builder-floors", "residential", "bi-buildings", "apartments", True),
    ("Villa / Independent House", "Villas", "villa", "villas", "residential", "bi-house-door", "villa", True),
    ("Penthouse", "Penthouses", "penthouse", "penthouses", "residential", "bi-gem", "skyline", True),
    ("Studio Apartment", "Studio Apartments", "studio-apartment", "studio-apartments", "residential", "bi-door-closed", "apartments", False),
    ("Serviced Apartment", "Serviced Apartments", "serviced-apartment", "serviced-apartments", "residential", "bi-cup-hot", "apartments", True),
    ("Residential Plot", "Plots", "residential-plot", "plots", "residential", "bi-bounding-box", "plot", False),
    ("Farm House", "Farm Houses", "farm-house", "farm-houses", "residential", "bi-tree", "villa", True),
    ("PG / Co-living", "PG & Co-living", "pg", "pg-coliving", "residential", "bi-people", "apartments", False),
    ("Office Space", "Office Spaces", "office", "office-space", "commercial", "bi-briefcase", "tower", False),
    ("Shop", "Shops", "shop", "shops", "commercial", "bi-shop", "tower", False),
    ("Showroom", "Showrooms", "showroom", "showrooms", "commercial", "bi-shop-window", "tower", False),
    ("Co-working Space", "Co-working Spaces", "coworking", "coworking-space", "commercial", "bi-laptop", "tower", False),
    ("Warehouse", "Warehouses", "warehouse", "warehouses", "commercial", "bi-box-seam", "tower", False),
    ("Commercial Land", "Commercial Land", "commercial-land", "commercial-land", "commercial", "bi-map", "plot", False),
    ("Agricultural Land", "Agricultural Land", "agricultural-land", "agricultural-land", "agricultural", "bi-flower1", "plot", False),
]

# name, icon, category, is_filter
AMENITIES = [
    ("Lift", "bi-arrow-down-up", "basic", True), ("Power Backup", "bi-lightning-charge", "basic", True),
    ("Car Parking", "bi-car-front", "basic", True), ("24x7 Water Supply", "bi-droplet", "basic", False),
    ("Piped Gas", "bi-fire", "basic", False), ("Modular Kitchen", "bi-egg-fried", "basic", False),
    ("Air Conditioning", "bi-snow", "basic", False), ("Wardrobes", "bi-door-closed", "basic", False),
    ("Wi-Fi Connectivity", "bi-wifi", "basic", False), ("Intercom", "bi-telephone", "basic", False),
    ("Rain Water Harvesting", "bi-cloud-drizzle", "basic", False), ("Waste Disposal", "bi-recycle", "basic", False),
    ("Visitor Parking", "bi-p-square", "basic", False), ("EV Charging", "bi-ev-station", "basic", False),
    ("Servant Room", "bi-person", "basic", False), ("Study Room", "bi-book", "basic", False),
    ("Pooja Room", "bi-flower2", "basic", False), ("Vastu Compliant", "bi-compass", "basic", False),
    ("Gated Society", "bi-door-open", "society", False), ("Club House", "bi-house-heart", "society", False),
    ("Community Hall", "bi-people", "society", False), ("Shopping Centre", "bi-bag", "society", False),
    ("Maintenance Staff", "bi-tools", "society", False), ("Banquet Hall", "bi-balloon", "society", False),
    ("Day Care / Creche", "bi-emoji-smile", "society", False), ("Library", "bi-journal-bookmark", "society", False),
    ("ATM", "bi-credit-card", "society", False), ("Pet Friendly", "bi-heart", "society", False),
    ("Senior Citizen Area", "bi-person-walking", "society", False), ("Laundry", "bi-basket", "society", False),
    ("24x7 Security", "bi-shield-check", "safety", True), ("CCTV", "bi-camera-video", "safety", False),
    ("Fire Fighting System", "bi-fire", "safety", False), ("Earthquake Resistant", "bi-building-check", "safety", False),
    ("Video Door Phone", "bi-camera", "safety", False), ("Smart Lock", "bi-lock", "safety", False),
    ("Swimming Pool", "bi-water", "leisure", True), ("Gymnasium", "bi-heart-pulse", "leisure", True),
    ("Kids Play Area", "bi-balloon-heart", "leisure", False), ("Park / Garden", "bi-tree", "leisure", False),
    ("Jogging Track", "bi-signpost-split", "leisure", False), ("Tennis Court", "bi-trophy", "leisure", False),
    ("Badminton Court", "bi-trophy", "leisure", False), ("Basketball Court", "bi-dribbble", "leisure", False),
    ("Cricket Pitch", "bi-award", "leisure", False), ("Yoga / Meditation Area", "bi-peace", "leisure", False),
    ("Indoor Games", "bi-controller", "leisure", False), ("Spa / Sauna", "bi-droplet-half", "leisure", False),
    ("Amphitheatre", "bi-music-note-beamed", "leisure", False), ("Cafeteria", "bi-cup-hot", "leisure", False),
    ("Mini Theatre", "bi-film", "leisure", False), ("Barbecue Area", "bi-fire", "leisure", False),
    ("Rooftop Terrace", "bi-brightness-high", "leisure", False), ("Skating Rink", "bi-snow2", "leisure", False),
    ("Squash Court", "bi-trophy", "leisure", False), ("Golf Course Access", "bi-flag", "leisure", False),
    ("Sky Lounge", "bi-cloud-sun", "leisure", False), ("Business Centre", "bi-briefcase", "society", False),
    ("Concierge", "bi-bell", "society", False), ("Reflexology Park", "bi-flower3", "leisure", False),
]

BUILDERS = [
    ("Aravali Heights Developers", 2004, "A Delhi NCR developer focused on mid-rise and high-rise group housing in Noida and Greater Noida."),
    ("Yamuna Greens Group", 2011, "Builds value-for-money housing along the Yamuna Expressway and in Greater Noida West."),
    ("Capital Crest Realty", 1998, "Premium residential and commercial developments in Gurugram and South Delhi."),
    ("Indraprastha Homes", 2008, "Builder floors and boutique apartment projects across Delhi, Ghaziabad and Faridabad."),
    ("Sapphire Spaces", 2015, "Grade-A office and retail spaces in Noida and Gurugram business districts."),
]

# name, builder idx, city, locality name, type, status, units, towers, land, art, possession (Y, M), configs [(unit, super, carpet, price)]
PROJECTS = [
    ("Aravali Woods", 0, "noida", "Sector 150", "residential", "under_construction", 820, 7, "11 acres", "skyline", (2027, 12),
     [("2 BHK", 1250, 820, 12500000), ("3 BHK", 1720, 1150, 17200000), ("4 BHK", 2450, 1650, 26000000)]),
    ("Aravali Residency", 0, "noida", "Sector 76", "residential", "ready", 540, 5, "6.5 acres", "apartments", None,
     [("2 BHK", 1100, 720, 11000000), ("3 BHK", 1450, 980, 14800000)]),
    ("Yamuna Greens Phase 2", 1, "greater-noida", "Yamuna Expressway", "residential", "new_launch", 1200, 10, "15 acres", "skyline", (2029, 6),
     [("1 BHK", 650, 430, 3400000), ("2 BHK", 1050, 690, 5600000), ("3 BHK", 1450, 960, 7800000)]),
    ("Greens Avenue", 1, "greater-noida", "Greater Noida West", "residential", "under_construction", 960, 9, "9 acres", "apartments", (2027, 3),
     [("2 BHK", 1015, 680, 7200000), ("3 BHK", 1395, 930, 9900000), ("3 BHK + Study", 1595, 1060, 11400000)]),
    ("Crest One", 2, "gurgaon", "Golf Course Extension Road", "residential", "under_construction", 460, 4, "8 acres", "tower", (2028, 9),
     [("3 BHK", 2100, 1400, 42000000), ("4 BHK", 2900, 1950, 58000000), ("Penthouse", 5200, 3500, 115000000)]),
    ("Crest Gardens", 2, "gurgaon", "Dwarka Expressway", "residential", "ready", 700, 6, "10 acres", "skyline", None,
     [("2 BHK", 1350, 880, 15500000), ("3 BHK", 1850, 1210, 21500000)]),
    ("Indraprastha Floors", 3, "delhi", "Dwarka", "residential", "ready", 48, 12, "1.2 acres", "villa", None,
     [("3 BHK Floor", 1600, 1250, 21000000), ("4 BHK Floor", 2100, 1650, 28500000)]),
    ("Indraprastha Vista", 3, "ghaziabad", "Indirapuram", "residential", "under_construction", 380, 4, "4 acres", "apartments", (2027, 6),
     [("2 BHK", 1150, 760, 8900000), ("3 BHK", 1550, 1020, 12000000)]),
    ("Sapphire Business Park", 4, "noida", "Sector 62", "commercial", "ready", 320, 2, "3 acres", "tower", None,
     [("Office 500 sq ft", 500, 350, 5500000), ("Office 1,000 sq ft", 1000, 700, 10500000), ("Retail shop", 350, 280, 9000000)]),
    ("Sapphire Square", 4, "gurgaon", "Sohna Road", "commercial", "upcoming", 260, 1, "2.5 acres", "tower", (2029, 12),
     [("Retail shop", 300, 220, 12000000), ("Office suite", 800, 560, 11200000)]),
    ("Aravali Enclave", 0, "faridabad", "Greater Faridabad", "residential", "under_construction", 420, 5, "6 acres", "apartments", (2027, 9),
     [("2 BHK", 1080, 710, 6200000), ("3 BHK", 1480, 980, 8400000)]),
    ("Yamuna Heights", 1, "ghaziabad", "Raj Nagar Extension", "residential", "ready", 600, 6, "7 acres", "skyline", None,
     [("2 BHK", 1000, 660, 5000000), ("3 BHK", 1350, 890, 6600000)]),
]

BLOG_CATEGORIES = [
    ("Buying Guide", "buying-guide", "Step-by-step help for buying a home in Delhi NCR."),
    ("Locality Guide", "locality-guide", "Neighbourhood guides with connectivity, prices and lifestyle."),
    ("Market News", "market-news", "Launches, infrastructure and price trends across Delhi NCR."),
    ("Legal", "legal", "RERA, stamp duty, registration and documentation explained."),
    ("Home Loans", "home-loans", "EMI, eligibility and tips for getting the best home loan."),
    ("Vastu", "vastu", "Traditional Vastu guidance for homes and offices."),
]

BLOG_POSTS = [
    ("Resale Flat Checklist: 12 Documents to Verify in Delhi NCR", "buying-guide", "skyline-light-2",
     "Before you pay a token amount for a resale flat, check these documents to avoid legal trouble later.",
     """<p>Buying a resale flat can be faster and cheaper than waiting for an under-construction project, but the paperwork needs more care. Use this checklist before you pay any token amount.</p>
<h2>Ownership and title</h2>
<ul><li><strong>Sale deed / conveyance deed</strong> in the seller's name, registered at the sub-registrar office.</li>
<li><strong>Chain of previous sale deeds</strong> so you can trace the title back to the original allotment.</li>
<li><strong>Allotment letter and builder-buyer agreement</strong>, if the seller was the first buyer from the developer.</li></ul>
<h2>Approvals and society</h2>
<ul><li><strong>Occupancy certificate (OC)</strong> and completion certificate for the tower.</li>
<li><strong>Approved building plan</strong>, so you know the flat has no unauthorised additions.</li>
<li><strong>Society or RWA no-objection certificate</strong> and a no-dues letter for maintenance.</li></ul>
<h2>Money and loans</h2>
<ul><li><strong>Loan closure letter</strong> and original documents from the seller's bank, if the flat was mortgaged.</li>
<li><strong>Encumbrance search</strong> at the sub-registrar office to confirm there are no other charges.</li>
<li><strong>Latest property tax, electricity and water bills</strong> paid in full.</li></ul>
<h2>Identity and authority</h2>
<ul><li>PAN and Aadhaar of every seller, and a registered power of attorney if someone signs on their behalf.</li>
<li>Consent of all co-owners or legal heirs, if the property was inherited.</li></ul>
<p>Ask a property lawyer to review the set before you sign the agreement to sell. NCR Deal's team can connect you with one if needed.</p>"""),
    ("RERA Explained: What Every Home Buyer in UP and Haryana Should Know", "legal", "plot-light",
     "How the Real Estate (Regulation and Development) Act protects buyers, and how to check a project's RERA registration.",
     """<p>The Real Estate (Regulation and Development) Act, 2016 (RERA) requires most residential and commercial projects to be registered with the state's real estate regulatory authority before they are advertised or sold.</p>
<h2>What RERA registration gives you</h2>
<ul><li>The approved plan, layout and specifications are published and cannot be changed without consent of buyers as required by the Act.</li>
<li>A large share of the money collected from buyers must be kept in a separate account and used for that project.</li>
<li>The promised possession date is on record, and buyers can complain to the authority if it is missed.</li>
<li>Agents who sell registered projects must themselves be registered with RERA.</li></ul>
<h2>How to check a project</h2>
<p>Search the project or promoter name on the state RERA portal: UP RERA for Noida, Greater Noida and Ghaziabad; HRERA (Gurugram or Panchkula) for Gurugram and Faridabad; and Delhi RERA for projects in Delhi. Compare the registration number, possession date and approved plans with what the sales team shows you.</p>
<p>On NCR Deal, projects and listings show their RERA ID where the lister provides one. Always verify it on the official portal before paying.</p>"""),
    ("Home Loan Eligibility: How Banks Work Out How Much You Can Borrow", "home-loans", "chart-light",
     "Banks look at income, existing EMIs, age and credit score. Here is how the calculation usually works.",
     """<p>Most lenders cap your total EMIs, including the new home loan, at a share of your monthly income, often in the range of 40% to 60% depending on income level and the lender's policy.</p>
<h2>The basic calculation</h2>
<ol><li>Take your net monthly income.</li><li>Multiply by the lender's allowed EMI ratio (for example 50%).</li><li>Subtract EMIs you already pay on car, personal or other loans.</li><li>The remainder is the EMI you can afford; the bank converts it into a loan amount using the interest rate and tenure.</li></ol>
<p>Try it with our <a href="/tools/home-loan-eligibility/">home loan eligibility calculator</a>.</p>
<h2>What else matters</h2>
<ul><li><strong>Credit score:</strong> a higher score usually means better rates and approval odds.</li>
<li><strong>Age and tenure:</strong> lenders limit tenure so the loan ends before retirement age.</li>
<li><strong>Loan-to-value:</strong> banks lend only a share of the property value, so you need a down payment.</li>
<li><strong>Co-applicant:</strong> adding an earning spouse or parent can increase eligibility.</li></ul>"""),
    ("Sector 150 Noida: Locality Guide for Home Buyers", "locality-guide", "skyline-dark-1",
     "Green, low-density and premium: what living in Sector 150 is like, who it suits and what to check before you buy.",
     """<p>Sector 150 is one of Noida's most talked-about residential sectors, largely because of how much of its land is set aside for green and sports areas. Here is what buyers should know.</p>
<h2>Who it suits</h2>
<p>Families and professionals who want a newer apartment in a low-density setting, and who are comfortable driving to work in Noida, Greater Noida or Delhi via the expressway.</p>
<h2>Connectivity</h2>
<p>The sector is on the Noida–Greater Noida Expressway. Aqua Line metro stations at Sector 147 and 148 are nearby, and the upcoming Noida International Airport at Jewar is reachable via the Yamuna Expressway.</p>
<h2>Before you buy</h2>
<ul><li>Check the tower's occupancy certificate status for ready flats.</li><li>Compare carpet area, not only super area, between societies.</li><li>Visit at peak hours to see real travel times to your office.</li></ul>
<p>See <a href="/noida/sector-150/">current listings and prices in Sector 150</a>.</p>"""),
    ("Stamp Duty and Registration in Delhi NCR: A Quick Guide", "legal", "plot-dark",
     "Stamp duty differs between Delhi, Uttar Pradesh and Haryana, and women buyers often pay less. Here is how it works.",
     """<p>When you buy property you pay stamp duty and a registration fee to the state government, calculated on the higher of the agreed price and the government circle rate.</p>
<h2>How it differs across NCR</h2>
<p>Delhi, Uttar Pradesh (Noida, Greater Noida, Ghaziabad) and Haryana (Gurugram, Faridabad) each set their own rates. Several states charge women buyers a lower stamp duty, and joint ownership between a man and a woman may get an in-between rate.</p>
<p>Rates and concessions change from time to time, so always confirm with the sub-registrar office or a lawyer before you budget. Our <a href="/tools/stamp-duty-calculator/">stamp duty calculator</a> uses rates that the NCR Deal team keeps up to date.</p>
<h2>Tips</h2>
<ul><li>Check the circle rate for the locality; if it is higher than your deal price, duty is charged on the circle rate.</li>
<li>Budget for stamp duty and registration on top of the property price; banks do not usually fund it.</li></ul>"""),
    ("Vastu Basics for a New Apartment", "vastu", "villa-light",
     "Simple, practical Vastu pointers people commonly look for when choosing a flat.",
     """<p>Many buyers in Delhi NCR consider Vastu when choosing a home. Whether you follow it closely or not, these are the points people most often ask about.</p>
<ul><li><strong>Entrance:</strong> many prefer north- or east-facing main doors.</li>
<li><strong>Kitchen:</strong> the south-east corner is traditionally preferred.</li>
<li><strong>Master bedroom:</strong> the south-west is commonly recommended.</li>
<li><strong>Pooja room:</strong> the north-east is traditionally considered ideal.</li>
<li><strong>Light and air:</strong> good natural light and cross-ventilation matter in any tradition.</li></ul>
<p>Use the <em>Facing</em> filter on NCR Deal search to shortlist flats by direction.</p>"""),
]

FAQS = [
    ("Buying", "Is it free to search and contact sellers on NCR Deal?", "Yes. Searching, viewing listings and sending enquiries is free. To see a lister's phone number you only need to share your name and mobile number."),
    ("Buying", "How do I know a listing is genuine?", "Every new or edited listing is checked by the NCR Deal team before it goes live. Look for the Verified badge, which means our team has confirmed key details, and the RERA ID on projects. You can report any listing that looks wrong."),
    ("Buying", "What do the Owner, Agent and Builder badges mean?", "They show who posted the listing: the property owner directly, a real estate agent or broker, or the developer of the project."),
    ("Renting", "Can I find PG and co-living options?", "Yes. Choose Rent and then PG / Co-living in the property type filter, or search a locality and pick PG."),
    ("Listing", "How much does it cost to post a property?", "Posting a property is free. Fill in the 4-step form, add up to 20 photos and submit. Our team reviews it, usually within a few hours."),
    ("Listing", "How long does my listing stay live?", "Listings stay live for 90 days. We remind you 7 days and 1 day before expiry, and you can renew from your dashboard in one click."),
    ("Listing", "Why was my listing rejected?", "We send the reason by email and in your dashboard. Common reasons are missing photos, unrealistic price or wrong locality. Edit the listing and resubmit."),
    ("Account", "Can I log in without a password?", "Yes. Choose Login with OTP, enter your mobile number and type the 6-digit code we send by SMS."),
    ("Account", "How do I delete my account and data?", "Go to Dashboard → Settings → Delete account. We remove your personal data in line with the Digital Personal Data Protection Act, 2023."),
]

TESTIMONIALS = [
    ("Customer name", "Noida", "Placeholder", "This is a placeholder testimonial. Replace it with a real customer review from the admin panel before launch."),
    ("Customer name", "Gurugram", "Placeholder", "Placeholder text for a second review. Add genuine feedback with the customer's permission."),
    ("Customer name", "Ghaziabad", "Placeholder", "Placeholder text for a third review. Testimonials are managed under Content → Testimonials."),
]

PAGES = {
    "about": ("About NCR Deal", "A Delhi NCR property portal built by people who know the region sector by sector.",
              """<p>NCR Deal (ncrdeal.com) helps people buy, rent and sell property across Delhi, Noida, Greater Noida, Gurugram, Ghaziabad and Faridabad. We focus on one region so we can go deeper than national portals: every locality has its own guide, prices and verified listings.</p>
<h2>What we do</h2><ul><li>Verified listings from owners, agents and builders, checked by our team before they go live.</li><li>New project pages with configurations, price lists, floor plans and RERA details.</li><li>Locality guides with connectivity, schools, price ranges and pros and cons.</li><li>Free tools: EMI, loan eligibility, stamp duty and area conversion.</li></ul>
<h2>Our promise</h2><p>Simple search, honest listings, and a fast way to talk to the right person by call or WhatsApp.</p>
<p class="text-muted small">Draft copy: review the vision, mission and positioning before launch.</p>"""),
    "careers": ("Careers", "Help people across Delhi NCR find the right home.",
                """<p>We are a small team of property advisers, content writers and engineers. If you know Delhi NCR real estate and care about doing it honestly, we would like to hear from you.</p><p>Send your CV to <a href="mailto:careers@ncrdeal.com">careers@ncrdeal.com</a> with the role you are interested in.</p>"""),
    "privacy-policy": ("Privacy Policy", "How NCR Deal collects, uses and protects your personal data.",
                       """<p><em>Draft for legal review. Last updated: see page date.</em></p>
<h2>What we collect</h2><p>Name, mobile number, email, enquiry messages, listing details and photos you upload, and technical data such as IP address and device type.</p>
<h2>Why we collect it</h2><p>To show and manage listings, connect buyers and tenants with listers, send OTPs and alerts you ask for, prevent spam and fraud, and improve the site.</p>
<h2>Consent</h2><p>We ask for your consent when you submit an enquiry or create an account, in line with the Digital Personal Data Protection Act, 2023. You can withdraw consent at any time.</p>
<h2>Sharing</h2><p>When you enquire about a property, we share your name and mobile number with that listing's owner, agent or builder. We do not sell your personal data.</p>
<h2>Your rights</h2><p>You can access, correct or delete your data from your dashboard, or by writing to our grievance officer at privacy@ncrdeal.com.</p>
<h2>Retention and security</h2><p>We keep data only as long as needed for these purposes or as required by law, and protect it with encryption in transit, access controls and regular backups.</p>"""),
    "terms": ("Terms of Use", "The rules for using NCR Deal.",
              """<p><em>Draft for legal review.</em></p><h2>Using the site</h2><p>NCR Deal is a platform that connects property seekers with owners, agents and builders. We are not a party to any transaction between users.</p>
<h2>Listings</h2><p>Listers must have the right to advertise the property and must provide accurate details, real photos and RERA numbers where applicable. We may edit, reject or remove any listing.</p>
<h2>Prohibited use</h2><p>No fake listings, spam, scraping of contact details, or misuse of other users' data.</p>
<h2>Liability</h2><p>Information on the site is provided by listers. Verify all details independently before making any payment or decision.</p>"""),
    "disclaimer": ("Disclaimer", "Please read before relying on information on NCR Deal.",
                   """<p>Property details, prices, images and project information on NCR Deal are provided by listers and builders or compiled from public sources and may change without notice. Illustrations on this site are artistic impressions. Calculators give estimates only. Always verify details, approvals and RERA registration on the official portal, and consult a lawyer or financial adviser before making a decision.</p>"""),
}
