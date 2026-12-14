import os, subprocess
from tpl import *
from brand import C, app_icon_svg
from illus import ART, pattern_css

SOC = f'{LIB}/03_Social_Media_Kit'
BAN = f'{LIB}/04_Social_Banner_Collection'
r = Renderer()

# ---------- copy for the 10 banner themes ----------
BANNERS = [
    ('01_Delhi_NCR_Real_Estate', 'NCR Deal', 'Delhi NCR <em>real estate</em>, simplified', 'Buy, sell and rent verified properties across Delhi, Gurugram, Noida, Faridabad and Ghaziabad.', 'Explore at ncrdeal.com', 'skyline', True, None),
    ('02_Buy_Your_Dream_Home', 'Buy a home', 'Buy your <em>dream home</em>', 'Apartments, builder floors and villas matched to your budget and preferred location.', 'View homes', 'villa', False, None),
    ('03_Residential_Properties', 'Residential properties', 'Homes for <em>every chapter</em> of life', 'Ready-to-move and under-construction apartments, independent floors and plots.', 'Browse residential', 'apartments', True, None),
    ('04_Commercial_Properties', 'Commercial properties', 'Commercial spaces <em>built for growth</em>', 'Offices, retail shops, showrooms and co-working spaces in prime business districts.', 'Browse commercial', 'tower', False, None),
    ('05_Luxury_Properties', 'Luxury collection', 'Luxury living, <em>redefined</em>', 'Penthouses, farmhouses and premium villas at the most sought-after addresses.', 'Request a private viewing', 'villa', True, 'Exclusive'),
    ('06_Property_Investment', 'Investment opportunities', 'Invest in <em>NCR’s growth</em>', 'Explore properties along new expressways, metro corridors and emerging business hubs.', 'Talk to an expert', 'chart', False, None),
    ('07_Find_Your_Perfect_Property', 'Property search', 'Find your <em>perfect property</em>', 'Search by city, budget and property type, then shortlist in minutes.', 'Start your search', 'floorplan', True, None),
    ('08_Sell_And_Rent', 'Sell &amp; rent', 'Sell or rent, <em>without the hassle</em>', 'List your property and reach serious buyers and tenants across Delhi NCR.', 'List your property', 'floorplan', False, None),
    ('09_New_Property_Launches', 'New launches', 'New property <em>launches</em>', 'Be among the first to explore upcoming projects and launch offers.', 'Register interest', 'tower', True, 'New launch'),
]


def brand_promo(w, h, dark=True):
    t = theme(dark)
    u = min(w, h) / 100
    R = w / h
    lw = w * (0.62 if R < 1.45 else 0.36)
    art = ART['skyline'](dark=dark, seed=11)
    css = f'.root{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:{t["bg"]} {t["pat"]};background-size:{6*u:.0f}px}}'
    body = (f'<div class="root"><div style="position:absolute;inset:{2.4*u:.1f}px;border:1px solid {t["rule"]};opacity:.45"></div>'
            f'<div class="art" style="position:absolute;left:0;right:0;bottom:0;height:{h*(0.28 if R < 1.45 else 0.26):.0f}px;opacity:.9">{art}</div>'
            f'<div style="position:absolute;left:0;right:0;top:{h*(0.14 if R<1.45 else 0.1):.0f}px;display:flex;flex-direction:column;align-items:center;text-align:center">'
            f'{logo("stacked", t["scheme"], width=lw*0.62)}'
            f'<div style="width:{8*u:.0f}px;height:2px;background:{t["em"]};margin:{4*u:.0f}px 0 {3*u:.0f}px"></div>'
            f'<div class="serif" style="color:{t["fg"]};font-size:{u*(6.4 if R<1.45 else 5.0):.0f}px;font-weight:500;font-style:italic;line-height:1.15;max-width:{w*0.8:.0f}px">Your trusted property partner in Delhi NCR</div>'
            f'<div style="margin-top:{3*u:.0f}px;color:{t["em"]};font-weight:700;letter-spacing:.24em;font-size:{u*2.2:.1f}px">NCRDEAL.COM</div>'
            f'</div></div>')
    return page(w, h, body, css)


SIZES = [('Square_1080x1080', 1080, 1080), ('Portrait_1080x1350', 1080, 1350), ('Landscape_1920x1080', 1920, 1080)]
for slug, eb, title, sub, cta, art, dark, badge in BANNERS:
    for sname, w, h in SIZES:
        r.png(hero(w, h, eb, title, sub, cta, art, dark, badge), w, h, f'{BAN}/{sname}/NCRDeal_{slug}_{w}x{h}.png', f'banner_{slug}_{w}x{h}')
for sname, w, h in SIZES:
    r.png(brand_promo(w, h, True), w, h, f'{BAN}/{sname}/NCRDeal_10_Brand_Promotion_{w}x{h}.png', f'banner_brand_{w}x{h}')
    r.png(brand_promo(w, h, False), w, h, f'{BAN}/{sname}/NCRDeal_10_Brand_Promotion_Light_{w}x{h}.png', f'banner_brand_light_{w}x{h}')
print('banners done')


# ---------- helpers ----------
def pp(folder, size, name='Profile_Picture'):
    """Circle-safe profile picture (square file; platforms crop to circle)."""
    svg = app_icon_svg(size, radius_ratio=0, circle=False)
    tmp = f'/tmp/pp_{size}.svg'
    open(tmp, 'w').write(svg)
    os.makedirs(folder, exist_ok=True)
    subprocess.run(['rsvg-convert', '-w', str(size), tmp, '-o', f'{folder}/NCRDeal_{name}_{size}x{size}.png'], check=True)


def centered_cover(w, h, dark=True, line='Buy · Sell · Rent across Delhi NCR', safe_w=None):
    """Logo + line centred inside a safe area, skyline along the bottom (for crop-heavy covers)."""
    t = theme(dark)
    u = min(w, h) / 100
    sw = safe_w or w * 0.5
    art = ART['skyline'](dark=dark, seed=5)
    css = f'.root{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:{t["bg"]} {t["pat"]};background-size:{6*u:.0f}px}}'
    body = (f'<div class="root"><div class="art" style="position:absolute;left:0;right:0;bottom:0;height:{h*0.36:.0f}px">{art}</div>'
            f'<div style="position:absolute;left:50%;top:{h*0.36:.0f}px;transform:translate(-50%,-50%);width:{sw:.0f}px;display:flex;flex-direction:column;align-items:center;text-align:center">'
            f'{logo("horizontal", t["scheme"], width=sw*0.62)}'
            f'<div class="serif" style="margin-top:{sw*0.035:.0f}px;color:{t["fg"]};font-style:italic;font-weight:500;font-size:{sw*0.05:.0f}px">{line}</div>'
            f'</div></div>')
    return page(w, h, body, css)


def youtube_banner():
    w, h = 2560, 1440
    t = theme(True)
    art = ART['skyline'](dark=True, seed=3)
    css = f'.root{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:{t["bg"]} {t["pat"]};background-size:86px}}'
    body = (f'<div class="root"><div class="art" style="position:absolute;left:0;right:0;bottom:0;height:520px;opacity:.9">{ART["skyline"](dark=True, seed=9)}</div>'
            f'<div style="position:absolute;left:507px;top:508px;width:1546px;height:423px;display:flex;align-items:center;justify-content:space-between;padding:0 40px">'
            f'{logo("horizontal", "reverse", height=150, tagline=True)}'
            f'<div style="text-align:right"><div class="serif" style="color:#FAF7F0;font-size:62px;font-weight:600;line-height:1.05">Property tours, <em style="color:#D8C2A4">market insights</em></div>'
            f'<div style="margin-top:18px;color:#C9D2C9;font-size:26px;letter-spacing:.18em;font-weight:600">NEW VIDEOS EVERY WEEK · NCRDEAL.COM</div></div>'
            f'</div></div>')
    return page(w, h, body, css)


def yt_thumb(title, kicker, art, dark=True):
    w, h = 1280, 720
    t = theme(dark)
    css = f'.root{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:{t["bg"]} {t["pat"]};background-size:60px}} h1 em{{color:{t["em"]};font-style:italic}}'
    body = (f'<div class="root"><div class="art" style="position:absolute;right:30px;bottom:0;width:500px;height:520px">{ART[art](dark=dark)}</div>'
            f'<div style="position:absolute;left:60px;top:56px">{logo("horizontal", t["scheme"], height=54, tagline=False)}</div>'
            f'<div style="position:absolute;left:60px;top:190px;width:640px"><div style="display:inline-block;background:{t["em"]};color:{t["bg"]};font-weight:800;font-size:28px;letter-spacing:.08em;padding:10px 22px;border-radius:10px;margin-bottom:22px">{kicker}</div>'
            f'<h1 class="serif" style="color:{t["fg"]};font-size:86px;line-height:.98;font-weight:700">{title}</h1></div></div>')
    return page(w, h, body, css)


def highlight(label, icon_paths):
    w, h = 1080, 1920
    css = f'.root{{position:relative;width:{w}px;height:{h}px;background:#0A3B35 {pattern_css(True)};background-size:70px}}'
    body = (f'<div class="root"><div style="position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:560px;height:560px;border-radius:50%;border:4px solid #D8C2A4;display:flex;align-items:center;justify-content:center">'
            f'<svg width="300" height="300" viewBox="0 0 48 48" fill="none" stroke="#D8C2A4" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">{icon_paths}</svg></div>'
            f'<div style="position:absolute;left:0;right:0;top:1340px;text-align:center;color:#FAF7F0;font-weight:700;font-size:52px;letter-spacing:.3em">{label.upper()}</div></div>')
    return page(w, h, body, css)


ICONS = {
    'Buy': '<path d="M6 22 24 7l18 15"/><path d="M11 18v22h26V18"/><path d="M20 40V28h8v12"/>',
    'Rent': '<circle cx="16" cy="24" r="8"/><path d="M24 24h18M36 24v6M41 24v5"/>',
    'Sell': '<path d="M26 6h14v14L22 38 8 24z"/><circle cx="33" cy="13" r="2.5"/>',
    'Commercial': '<rect x="10" y="6" width="20" height="36"/><path d="M30 18h10v24H30M16 13h2M22 13h2M16 20h2M22 20h2M16 27h2M22 27h2M18 42v-7h4v7"/>',
    'Launches': '<path d="M24 6l4.5 11.5L40 19l-9 7.5 3 12L24 32l-10 6.5 3-12L8 19l11.5-1.5z"/>',
    'Contact': '<path d="M14 6h7l3 9-5 3a24 24 0 0 0 11 11l3-5 9 3v7a4 4 0 0 1-4 4C21 38 10 27 10 10a4 4 0 0 1 4-4z"/>',
}

# ---------- 1 Instagram ----------
IG = f'{SOC}/01_Instagram'
pp(IG, 1080)
r.png(hero(1080, 1080, 'Delhi NCR Real Estate', 'Find your <em>perfect property</em>', 'Homes, offices and investments across Delhi NCR.', 'Link in bio', 'floorplan', True), 1080, 1080, f'{IG}/NCRDeal_Instagram_Post_Square_1080x1080.png', 'ig_post_sq')
r.png(hero(1080, 1350, 'Buy a home', 'Buy your <em>dream home</em>', 'Apartments, builder floors and villas matched to your budget.', 'Link in bio', 'villa', False), 1080, 1350, f'{IG}/NCRDeal_Instagram_Post_Portrait_1080x1350.png', 'ig_post_pt')
r.png(hero(1080, 1920, 'New launches', 'New property <em>launches</em>', 'Swipe up to explore upcoming projects.', 'Explore now', 'tower', True, 'New'), 1080, 1920, f'{IG}/NCRDeal_Instagram_Story_1080x1920.png', 'ig_story')
for lab, ic in ICONS.items():
    r.png(highlight(lab, ic), 1080, 1920, f'{IG}/Highlight_Covers/NCRDeal_Highlight_{lab}_1080x1920.png', f'ig_hl_{lab}')

# ---------- 2 Facebook ----------
FB = f'{SOC}/02_Facebook'
pp(FB, 720)
r.png(hero(1640, 624, 'NCR Deal · Delhi NCR Real Estate', 'Delhi NCR <em>real estate</em>, simplified', '', '', 'skyline', True), 1640, 624, f'{FB}/NCRDeal_Facebook_Cover_1640x624.png', 'fb_cover')
r.png(hero(1200, 630, 'Sell &amp; rent', 'Sell or rent, <em>without the hassle</em>', 'Reach serious buyers and tenants across Delhi NCR.', 'List your property', 'floorplan', False), 1200, 630, f'{FB}/NCRDeal_Facebook_Post_Link_1200x630.png', 'fb_post')
r.png(hero(1080, 1080, 'Residential', 'Homes for <em>every chapter</em> of life', 'Ready-to-move and under-construction homes.', 'Browse homes', 'apartments', True), 1080, 1080, f'{FB}/NCRDeal_Facebook_Post_Square_1080x1080.png', 'fb_post_sq')

# ---------- 3 LinkedIn ----------
LI = f'{SOC}/03_LinkedIn'
pp(LI, 400, 'Company_Logo')
r.png(hero(1128, 191, 'NCR Deal · ncrdeal.com', 'Delhi NCR <em>real estate</em>, simplified', '', '', 'skyline', True), 1128, 191, f'{LI}/NCRDeal_LinkedIn_Company_Cover_1128x191.png', 'li_company')
r.png(hero(1584, 396, 'NCR Deal · Delhi NCR Real Estate', 'Your trusted <em>property partner</em>', '', '', 'tower', True, left_frac=0.3), 1584, 396, f'{LI}/NCRDeal_LinkedIn_Personal_Banner_1584x396.png', 'li_personal')
r.png(hero(1200, 627, 'Investment opportunities', 'Invest in <em>NCR’s growth</em>', 'Properties along new expressways, metro corridors and business hubs.', 'Talk to an expert', 'chart', False), 1200, 627, f'{LI}/NCRDeal_LinkedIn_Post_1200x627.png', 'li_post')

# ---------- 4 YouTube ----------
YT = f'{SOC}/04_YouTube'
pp(YT, 800)
r.png(youtube_banner(), 2560, 1440, f'{YT}/NCRDeal_YouTube_Channel_Banner_2560x1440.png', 'yt_banner')
for i, (ti, k, a, d) in enumerate([('Inside a <em>Gurugram</em> 3BHK', 'PROPERTY TOUR', 'apartments', True),
                                    ('Is now the time to <em>invest?</em>', 'MARKET UPDATE', 'chart', False),
                                    ('Luxury villas <em>under the spotlight</em>', 'LUXURY', 'villa', True)], 1):
    r.png(yt_thumb(ti, k, a, d), 1280, 720, f'{YT}/NCRDeal_YouTube_Thumbnail_Template_{i}_1280x720.png', f'yt_thumb_{i}')
s, _ = logo_svg('icon', 'mono-white', False, pad=6)
open('/tmp/wm.svg', 'w').write(s)
subprocess.run(['rsvg-convert', '-w', '150', '-h', '150', '--keep-aspect-ratio', '/tmp/wm.svg', '-o', f'{YT}/NCRDeal_YouTube_Watermark_150x150.png'], check=True)
subprocess.run(['convert', f'{YT}/NCRDeal_YouTube_Watermark_150x150.png', '-background', 'none', '-gravity', 'center', '-extent', '150x150', f'{YT}/NCRDeal_YouTube_Watermark_150x150.png'], check=True)

# ---------- 5 X ----------
XX = f'{SOC}/05_X_Twitter'
pp(XX, 400)
r.png(hero(1500, 500, 'NCR Deal · ncrdeal.com', 'Find your <em>perfect property</em>', '', '', 'skyline', True), 1500, 500, f'{XX}/NCRDeal_X_Header_1500x500.png', 'x_header')
r.png(hero(1600, 900, 'Delhi NCR Real Estate', 'Buy, sell &amp; rent <em>with confidence</em>', 'Verified listings across Delhi, Gurugram, Noida, Faridabad and Ghaziabad.', 'ncrdeal.com', 'apartments', True), 1600, 900, f'{XX}/NCRDeal_X_Post_1600x900.png', 'x_post')

# ---------- 6 Pinterest ----------
PI = f'{SOC}/06_Pinterest'
pp(PI, 400)
r.png(hero(1000, 1500, 'Luxury collection', 'Luxury living, <em>redefined</em>', 'Penthouses, farmhouses and premium villas across Delhi NCR.', 'Save &amp; explore', 'villa', True, 'Exclusive'), 1000, 1500, f'{PI}/NCRDeal_Pinterest_Pin_1000x1500.png', 'pin_1')
r.png(hero(1000, 1500, 'Home ideas', 'Find your <em>perfect property</em>', 'Floor plans, neighbourhoods and homes that fit your life.', 'Visit ncrdeal.com', 'floorplan', False), 1000, 1500, f'{PI}/NCRDeal_Pinterest_Pin_2_1000x1500.png', 'pin_2')
r.png(brand_promo(1000, 1000, True), 1000, 1000, f'{PI}/NCRDeal_Pinterest_Board_Cover_1000x1000.png', 'pin_board')

# ---------- 7 WhatsApp Business ----------
WA = f'{SOC}/07_WhatsApp_Business'
pp(WA, 640)
r.png(centered_cover(1920, 1080, True, 'Buy · Sell · Rent across Delhi NCR', safe_w=760), 1920, 1080, f'{WA}/NCRDeal_WhatsApp_Business_Cover_1920x1080.png', 'wa_cover')
r.png(hero(1080, 1920, 'Chat with us', 'Looking for a <em>home?</em>', 'Message us your budget and location — we’ll share matching properties.', 'Message NCR Deal', 'villa', True), 1080, 1920, f'{WA}/NCRDeal_WhatsApp_Status_1080x1920.png', 'wa_status')
r.png(hero(1080, 1080, 'Catalogue', 'Featured <em>properties</em>', 'Tap to view details, photos and price.', 'View catalogue', 'apartments', False), 1080, 1080, f'{WA}/NCRDeal_WhatsApp_Catalogue_Image_1080x1080.png', 'wa_cat')

# ---------- 8 Telegram ----------
TG = f'{SOC}/08_Telegram'
pp(TG, 640)
r.png(hero(1280, 720, 'Channel update', 'This week’s <em>top listings</em>', 'Fresh properties across Delhi NCR, handpicked for you.', 'Open ncrdeal.com', 'skyline', True), 1280, 720, f'{TG}/NCRDeal_Telegram_Channel_Post_1280x720.png', 'tg_post')
r.png(centered_cover(1280, 720, False, 'Delhi NCR property updates, every week', safe_w=820), 1280, 720, f'{TG}/NCRDeal_Telegram_Channel_Header_1280x720.png', 'tg_header')

# ---------- 9 Threads ----------
TH = f'{SOC}/09_Threads'
pp(TH, 1080)
r.png(hero(1080, 1350, 'Market talk', 'What’s next for <em>NCR property?</em>', 'Join the conversation on homes, prices and new launches.', 'Follow NCR Deal', 'chart', True), 1080, 1350, f'{TH}/NCRDeal_Threads_Post_1080x1350.png', 'th_post')
r.png(hero(1080, 1080, 'Delhi NCR Real Estate', 'Your trusted <em>property partner</em>', '', 'ncrdeal.com', 'skyline', False), 1080, 1080, f'{TH}/NCRDeal_Threads_Post_Square_1080x1080.png', 'th_sq')

# ---------- 10 Google Business Profile ----------
GB = f'{SOC}/10_Google_Business_Profile'
pp(GB, 720, 'Logo')
r.png(centered_cover(1920, 1080, True, 'Delhi NCR Real Estate · Buy · Sell · Rent', safe_w=1100), 1920, 1080, f'{GB}/NCRDeal_GBP_Cover_1920x1080.png', 'gbp_cover')
r.png(centered_cover(1024, 576, True, 'Delhi NCR Real Estate · Buy · Sell · Rent', safe_w=600), 1024, 576, f'{GB}/NCRDeal_GBP_Cover_1024x576.png', 'gbp_cover_s')
r.png(hero(1200, 900, 'Visit us', 'Find your <em>perfect property</em>', 'Speak to our Delhi NCR property team today.', 'Call or visit ncrdeal.com', 'floorplan', False), 1200, 900, f'{GB}/NCRDeal_GBP_Post_1200x900.png', 'gbp_post')

r.close()
print('social done')
