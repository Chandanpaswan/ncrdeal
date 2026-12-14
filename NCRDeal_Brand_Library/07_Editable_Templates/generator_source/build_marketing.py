import os, shutil
from tpl import *
from brand import C
from illus import ART, pattern_css

MK = f'{LIB}/05_Marketing_Assets'
SOC = f'{LIB}/03_Social_Media_Kit'
r = Renderer()
D, M, L, CR, G = C['deep'], C['mod'], C['laurel'], C['cream'], C['gold']
PAT_D, PAT_L = pattern_css(True), pattern_css(False)

PH = dict(name='Your Name', role='Property Consultant', phone='+91 00000 00000', email='name@ncrdeal.com',
          web='ncrdeal.com', addr='Office address, Delhi NCR')

ICON = {
    'phone': '<path d="M5 3h4l2 5-2.5 1.5a11 11 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2C10 21 3 14 3 5a2 2 0 0 1 2-2z"/>',
    'mail': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
    'web': '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
    'pin': '<path d="M12 21s7-6 7-11a7 7 0 0 0-14 0c0 5 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    'bed': '<path d="M3 18V7M3 13h18v5M21 13a3 3 0 0 0-3-3h-7v3"/><circle cx="7" cy="10.5" r="1.5"/>',
    'bath': '<path d="M4 12h16v3a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4zM6 12V6a2 2 0 0 1 4 0"/>',
    'area': '<rect x="4" y="4" width="16" height="16"/><path d="M4 9h5V4M20 15h-5v5"/>',
}


def ic(name, size, color, sw=1.8):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="{sw}" '
            f'stroke-linecap="round" stroke-linejoin="round" style="flex:none">{ICON[name]}</svg>')


# ================= Business card (90x54 mm + 3 mm bleed) =================
def card_html(px=False):
    # mm-based for print; when px=True the same layout is sized for PNG preview at 300 dpi
    W, H = 96, 60
    front = (f'<section class="pg front" style="position:relative">'
             f'<div style="position:absolute;inset:6mm;border:0.2mm solid {G};opacity:.55"></div>'
             f'<div style="position:absolute;left:0;right:0;top:50%;transform:translateY(-50%);display:flex;justify-content:center">{logo("stacked", "reverse", width=150)}</div></section>')
    rows = ''.join(f'<div style="display:flex;align-items:center;gap:2.2mm;margin-top:1.6mm">{ic(k, 11, M)}<span>{v}</span></div>'
                   for k, v in [('phone', PH['phone']), ('mail', PH['email']), ('web', PH['web']), ('pin', PH['addr'])])
    back = (f'<section class="pg" style="background:{CR};position:relative;color:{D}">'
            f'<div style="position:absolute;left:3mm;top:3mm;bottom:3mm;width:4mm;background:{D}"></div>'
            f'<div style="position:absolute;left:12mm;top:9mm">{logo("horizontal", "color", height=24, tagline=False)}</div>'
            f'<div style="position:absolute;left:12mm;top:20mm"><div class="serif" style="font-size:15pt;font-weight:600;line-height:1">{PH["name"]}</div>'
            f'<div style="font-size:6.5pt;letter-spacing:.2em;text-transform:uppercase;color:{M};font-weight:600;margin-top:1.2mm">{PH["role"]}</div></div>'
            f'<div style="position:absolute;left:12mm;bottom:8mm;font-size:7pt;color:#24453E">{rows}</div>'
            f'<div style="position:absolute;right:9mm;bottom:9mm;width:15mm;height:15mm;border:0.25mm dashed {M};display:flex;align-items:center;justify-content:center;text-align:center;font-size:4.5pt;color:{M};letter-spacing:.08em">QR<br>CODE</div>'
            f'</section>')
    css = (f'@page{{size:{W}mm {H}mm;margin:0}} body{{width:{W}mm;height:auto}}'
           f'.pg{{width:{W}mm;height:{H}mm;overflow:hidden;page-break-after:always}} .front{{background:{D} {PAT_D};background-size:6mm}}')
    return (f'<!doctype html><html><head><meta charset="utf-8"><title>NCR Deal business card</title><style>{BASE_CSS}{css}</style></head>'
            f'<body>{front}{back}</body></html>')


BC = f'{MK}/01_Business_Card'
r.pdf(card_html(), f'{BC}/NCRDeal_Business_Card_Print_96x60mm_with_3mm_Bleed.pdf', 'business_card', '96mm', '60mm')
# PNG previews: render each side at 300 dpi (96mm = 1134 px)
hp = f'{HTML_DIR}/business_card.html'
pg = r.b.new_page(viewport={'width': 363, 'height': 227}, device_scale_factor=3.125)
pg.goto('file://' + hp)
pg.evaluate('document.fonts.ready')
secs = pg.query_selector_all('section')
secs[0].screenshot(path=f'{BC}/NCRDeal_Business_Card_Front_300dpi.png')
secs[1].screenshot(path=f'{BC}/NCRDeal_Business_Card_Back_300dpi.png')
pg.close()

# ================= Letterhead A4 =================
def letterhead_html():
    contact = ' &nbsp;·&nbsp; '.join([PH['phone'], PH['email'], PH['web']])
    return (f'<!doctype html><html><head><meta charset="utf-8"><title>NCR Deal letterhead</title><style>{BASE_CSS}'
            f'@page{{size:A4;margin:0}} body{{width:210mm}} .pg{{width:210mm;height:297mm;position:relative;background:#fff;color:#1F2D2A;overflow:hidden}}'
            f'</style></head><body><div class="pg">'
            f'<div style="position:absolute;left:0;top:0;bottom:0;width:6mm;background:{D}"></div>'
            f'<div style="position:absolute;left:22mm;top:16mm">{logo("horizontal", "color", height=56, tagline=True)}</div>'
            f'<div style="position:absolute;right:20mm;top:20mm;text-align:right;font-size:8pt;line-height:1.7;color:{M}">{PH["addr"]}<br>{PH["phone"]}<br>{PH["email"]}</div>'
            f'<div style="position:absolute;left:22mm;right:20mm;top:42mm;height:0.4mm;background:{G}"></div>'
            f'<div style="position:absolute;left:22mm;right:20mm;top:56mm;font-size:10.5pt;line-height:1.7">'
            f'<p>Date: ____________</p><p style="margin-top:6mm">To,<br>[Recipient name]<br>[Address]</p>'
            f'<p style="margin-top:6mm"><b>Subject:</b> [Subject line]</p><p style="margin-top:6mm">Dear [Name],</p>'
            f'<p style="margin-top:4mm;color:#6B7B76">[Write your letter here.]</p>'
            f'<p style="margin-top:30mm">Warm regards,<br><br><b>{PH["name"]}</b><br>{PH["role"]}, NCR Deal</p></div>'
            f'<div style="position:absolute;left:22mm;right:20mm;bottom:14mm;border-top:0.3mm solid {L};padding-top:3mm;display:flex;justify-content:space-between;font-size:7.5pt;color:{M};letter-spacing:.06em">'
            f'<span>NCR DEAL · DELHI NCR REAL ESTATE</span><span>{contact}</span></div>'
            f'</div></body></html>')


LH = f'{MK}/02_Letterhead'
r.pdf(letterhead_html(), f'{LH}/NCRDeal_Letterhead_A4.pdf', 'letterhead_a4', '210mm', '297mm')
pg = r.b.new_page(viewport={'width': 794, 'height': 1123}, device_scale_factor=2)
pg.goto('file://' + f'{HTML_DIR}/letterhead_a4.html')
pg.evaluate('document.fonts.ready')
pg.screenshot(path=f'{LH}/NCRDeal_Letterhead_A4_Preview.png', clip={'x': 0, 'y': 0, 'width': 794, 'height': 1123})
pg.close()

# ================= Email signature =================
ES = f'{MK}/03_Email_Signature'
os.makedirs(ES, exist_ok=True)
sig = f'''<!-- NCR Deal email signature. 1) Upload NCRDeal_Email_Logo.png to your website (e.g. https://ncrdeal.com/assets/).
     2) Replace LOGO_URL below and the placeholder name/role/phone/email. 3) Open this file in a browser, select all, copy, paste into Gmail/Outlook signature settings. -->
<table cellpadding="0" cellspacing="0" border="0" style="font-family:Arial,Helvetica,sans-serif;color:#0A3B35;font-size:13px;line-height:1.5">
<tr>
<td style="padding-right:18px;border-right:2px solid #D8C2A4;vertical-align:middle"><a href="https://ncrdeal.com"><img src="LOGO_URL/NCRDeal_Email_Logo.png" width="150" alt="NCR Deal" style="display:block;border:0"></a></td>
<td style="padding-left:18px;vertical-align:middle">
<div style="font-family:Georgia,serif;font-size:18px;font-weight:bold;color:#0A3B35">{PH['name']}</div>
<div style="font-size:11px;letter-spacing:2px;text-transform:uppercase;color:#2A6151;padding-bottom:6px">{PH['role']} · NCR Deal</div>
<div>📞 <a href="tel:+910000000000" style="color:#0A3B35;text-decoration:none">{PH['phone']}</a></div>
<div>✉️ <a href="mailto:{PH['email']}" style="color:#0A3B35;text-decoration:none">{PH['email']}</a></div>
<div>🌐 <a href="https://ncrdeal.com" style="color:#2A6151;font-weight:bold;text-decoration:none">ncrdeal.com</a> · Delhi NCR Real Estate</div>
</td></tr></table>
'''
sig = sig.replace('📞 ', '').replace('✉️ ', '').replace('🌐 ', '')
open(f'{ES}/NCRDeal_Email_Signature.html', 'w').write(sig)
s, _ = logo_svg('horizontal', 'color', False, pad=4)
open('/tmp/email_logo.svg', 'w').write(s)
os.system(f'rsvg-convert -w 450 /tmp/email_logo.svg -o "{ES}/NCRDeal_Email_Logo.png"')
prev = page(720, 200, f'<div style="background:#fff;width:720px;height:200px;padding:40px">{sig.replace("LOGO_URL/NCRDeal_Email_Logo.png", "../../05_Marketing_Assets/03_Email_Signature/NCRDeal_Email_Logo.png")}</div>')
r.png(prev, 720, 200, f'{ES}/NCRDeal_Email_Signature_Preview.png', 'email_signature_preview')


# ================= Listing template (photo slot) =================
def listing(w, h, dark=False, tag='For Sale', title='3 BHK Apartment', loc='Sector 00, Gurugram', price='₹ 0.00 Cr', specs=('3 Beds', '3 Baths', '1,850 sq ft')):
    t = theme(dark)
    u = min(w, h) / 100
    R = w / h
    photo_h = h * (0.5 if R > 0.9 else 0.52 if R > 0.7 else 0.5)
    spec_html = ''.join(f'<div style="display:flex;align-items:center;gap:{1.2*u:.0f}px">{ic(k, 3.4*u, t["em"])}<span>{v}</span></div>'
                        for k, v in zip(['bed', 'bath', 'area'], specs))
    body = (f'<div class="root"><div class="photo" style="position:absolute;left:0;top:0;right:0;height:{photo_h:.0f}px;background:{L};overflow:hidden">'
            f'<div class="art" style="position:absolute;left:12%;right:12%;bottom:0;height:80%;opacity:.55">{ART["villa"](dark=False)}</div>'
            f'<div style="position:absolute;left:50%;top:{photo_h*0.38:.0f}px;transform:translate(-50%,-50%);color:{D};font-weight:700;letter-spacing:.2em;font-size:{2*u:.0f}px;background:rgba(250,247,240,.85);padding:{1*u:.0f}px {2*u:.0f}px;border-radius:999px">REPLACE WITH PROPERTY PHOTO</div></div>'
            f'<div style="position:absolute;left:{5*u:.0f}px;top:{4*u:.0f}px">{logo("horizontal", "color", height=6*u, tagline=False)}</div>'
            f'<div style="position:absolute;right:{5*u:.0f}px;top:{4*u:.0f}px;background:{G};color:{D};font-weight:800;letter-spacing:.14em;font-size:{2.3*u:.0f}px;padding:{1.1*u:.0f}px {2.2*u:.0f}px;border-radius:999px;text-transform:uppercase">{tag}</div>'
            f'<div style="position:absolute;left:{6*u:.0f}px;right:{6*u:.0f}px;top:{photo_h + 5*u:.0f}px">'
            f'<div style="color:{t["eyebrow"]};font-weight:600;letter-spacing:.24em;font-size:{2.2*u:.0f}px;text-transform:uppercase">{loc}</div>'
            f'<div class="serif" style="color:{t["fg"]};font-size:{8.5*u:.0f}px;font-weight:600;line-height:1.05;margin-top:{1.2*u:.0f}px">{title}</div>'
            f'<div style="display:flex;gap:{4*u:.0f}px;color:{t["sub"]};font-size:{2.9*u:.0f}px;margin-top:{3*u:.0f}px">{spec_html}</div>'
            f'<div style="display:flex;justify-content:space-between;align-items:center;margin-top:{4.5*u:.0f}px;border-top:1px solid {t["rule"]};padding-top:{3.5*u:.0f}px">'
            f'<div class="serif" style="color:{t["em"]};font-size:{7*u:.0f}px;font-weight:700">{price}</div>'
            f'<div style="background:{t["cta_bg"]};color:{t["cta_fg"]};font-weight:700;font-size:{2.6*u:.0f}px;padding:{1.6*u:.0f}px {3.2*u:.0f}px;border-radius:999px">Enquire · ncrdeal.com</div></div></div></div>')
    css = f'.root{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:{t["bg"]} {t["pat"]};background-size:{6*u:.0f}px}}'
    return page(w, h, body, css)


def tip(w, h, n, title, body_txt, dark=True):
    t = theme(dark)
    u = min(w, h) / 100
    css = f'.root{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:{t["bg"]} {t["pat"]};background-size:{6*u:.0f}px}} em{{color:{t["em"]}}}'
    body = (f'<div class="root"><div style="position:absolute;inset:{2.4*u:.0f}px;border:1px solid {t["rule"]};opacity:.45"></div>'
            f'<div style="position:absolute;left:{7*u:.0f}px;top:{7*u:.0f}px">{logo("horizontal", t["scheme"], height=6*u, tagline=False)}</div>'
            f'<div style="position:absolute;right:{7*u:.0f}px;top:{6*u:.0f}px;color:{t["em"]};font-weight:600;letter-spacing:.24em;font-size:{2.2*u:.0f}px">BUYER TIP #{n:02d}</div>'
            f'<div class="serif" style="position:absolute;left:{7*u:.0f}px;top:{h*0.2:.0f}px;color:{t["em"]};font-size:{34*u:.0f}px;line-height:.8;font-weight:500">{n:02d}</div>'
            f'<div style="position:absolute;left:{7*u:.0f}px;right:{7*u:.0f}px;bottom:{10*u:.0f}px">'
            f'<div class="serif" style="color:{t["fg"]};font-size:{8*u:.0f}px;font-weight:600;line-height:1.05">{title}</div>'
            f'<p style="color:{t["sub"]};font-size:{3.2*u:.0f}px;line-height:1.5;margin-top:{3*u:.0f}px">{body_txt}</p>'
            f'<div style="margin-top:{4*u:.0f}px;color:{t["em"]};font-weight:700;letter-spacing:.2em;font-size:{2.2*u:.0f}px">SAVE THIS POST · NCRDEAL.COM</div></div></div>')
    return page(w, h, body, css)


def contact_card(w, h, dark=True, headline='Let’s find your <em>next property</em>'):
    t = theme(dark)
    u = min(w, h) / 100
    rows = ''.join(f'<div style="display:flex;align-items:center;gap:{2*u:.0f}px;margin-top:{2.4*u:.0f}px">{ic(k, 4.4*u, t["em"])}<span>{v}</span></div>'
                   for k, v in [('phone', PH['phone']), ('mail', PH['email']), ('web', PH['web'])])
    css = f'.root{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:{t["bg"]} {t["pat"]};background-size:{6*u:.0f}px}} em{{color:{t["em"]}}}'
    body = (f'<div class="root"><div style="position:absolute;inset:{2.4*u:.0f}px;border:1px solid {t["rule"]};opacity:.45"></div>'
            f'<div style="position:absolute;left:{7*u:.0f}px;top:{8*u:.0f}px">{logo("horizontal", t["scheme"], height=7*u, tagline=False)}</div>'
            f'<div style="position:absolute;left:{7*u:.0f}px;right:{7*u:.0f}px;top:{h*0.3:.0f}px">'
            f'<div class="serif" style="color:{t["fg"]};font-size:{10*u:.0f}px;font-weight:600;line-height:1.02">{headline}</div>'
            f'<div style="color:{t["sub"]};font-size:{3.6*u:.0f}px;margin-top:{5*u:.0f}px">{rows}</div></div>'
            f'<div class="art" style="position:absolute;left:0;right:0;bottom:0;height:{h*0.22:.0f}px">{ART["skyline"](dark=dark, seed=21)}</div></div>')
    return page(w, h, body, css)


def story_question(w=1080, h=1920):
    t = theme(True)
    opts = ''.join(f'<div style="border:2px solid {G};color:{CR};border-radius:999px;padding:30px 44px;font-size:40px;font-weight:600;margin-top:28px">{o}</div>'
                   for o in ['Buy a home', 'Rent a home', 'Commercial space', 'Investment property'])
    css = f'.root{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:{D} {PAT_D};background-size:70px}}'
    body = (f'<div class="root"><div style="position:absolute;left:90px;top:150px">{logo("horizontal", "reverse", height=72, tagline=False)}</div>'
            f'<div style="position:absolute;left:90px;right:90px;top:420px"><div style="color:{G};letter-spacing:.28em;font-weight:600;font-size:30px">QUICK QUESTION</div>'
            f'<div class="serif" style="color:{CR};font-size:118px;font-weight:600;line-height:1;margin-top:24px">What are you <em style="color:{G}">looking for?</em></div>'
            f'<div style="margin-top:60px">{opts}</div>'
            f'<div style="color:#C9D2C9;font-size:30px;margin-top:60px">Tip: add an Instagram poll sticker over the options.</div></div></div>')
    return page(w, h, body, css)


# ================= WhatsApp promotional creatives =================
WA = f'{MK}/04_WhatsApp_Promotional_Creatives'
r.png(hero(1080, 1920, 'Buy a home', 'Your <em>dream home</em> is a message away', 'Share your budget and preferred location on WhatsApp. We’ll send matching homes.', 'Chat with NCR Deal', 'villa', True), 1080, 1920, f'{WA}/NCRDeal_WA_Status_Buy_1080x1920.png', 'wa_promo_buy')
r.png(hero(1080, 1920, 'Rent', 'Homes for rent across <em>Delhi NCR</em>', 'Furnished and semi-furnished options in Gurugram, Noida, Delhi and more.', 'Message us today', 'apartments', False), 1080, 1920, f'{WA}/NCRDeal_WA_Status_Rent_1080x1920.png', 'wa_promo_rent')
r.png(hero(1080, 1920, 'New launch', 'New launches, <em>first look</em>', 'Reply “LAUNCH” to receive upcoming project details.', 'Reply LAUNCH', 'tower', True, 'New'), 1080, 1920, f'{WA}/NCRDeal_WA_Status_New_Launch_1080x1920.png', 'wa_promo_launch')
r.png(listing(1080, 1080, False), 1080, 1080, f'{WA}/NCRDeal_WA_Property_Listing_Template_1080x1080.png', 'wa_listing')
r.png(contact_card(1080, 1080, True), 1080, 1080, f'{WA}/NCRDeal_WA_Contact_Card_1080x1080.png', 'wa_contact')

# ================= Instagram post & story templates =================
IGP = f'{MK}/05_Instagram_Post_Templates'
r.png(listing(1080, 1350, False), 1080, 1350, f'{IGP}/NCRDeal_IG_Post_01_Property_Listing_1080x1350.png', 'igp_listing')
r.png(listing(1080, 1350, True, 'For Rent', '2 BHK Builder Floor', 'Block X, Noida', '₹ 00,000 / month', ('2 Beds', '2 Baths', '1,100 sq ft')), 1080, 1350, f'{IGP}/NCRDeal_IG_Post_02_Rental_Listing_1080x1350.png', 'igp_rent')
r.png(hero(1080, 1350, 'Just launched', 'A new address in <em>Gurugram</em>', '[Project name] · [Configuration] · [Starting price]', 'DM for details', 'tower', True, 'New launch'), 1080, 1350, f'{IGP}/NCRDeal_IG_Post_03_New_Launch_1080x1350.png', 'igp_launch')
r.png(tip(1080, 1350, 1, 'Check the RERA registration <em>before you book</em>', 'Every registered project has a RERA number. Look it up on your state’s RERA website to see approvals and timelines.', True), 1080, 1350, f'{IGP}/NCRDeal_IG_Post_04_Buyer_Tip_1080x1350.png', 'igp_tip')
r.png(tip(1080, 1080, 2, 'Visit at <em>different times</em> of day', 'Traffic, noise and light change through the day. See the property in the morning and the evening before deciding.', False), 1080, 1080, f'{IGP}/NCRDeal_IG_Post_05_Buyer_Tip_Square_1080x1080.png', 'igp_tip2')
r.png(hero(1080, 1080, 'Site visit', 'Book a <em>free site visit</em>', 'Pick a date and our team will take you around.', 'DM “VISIT”', 'floorplan', False), 1080, 1080, f'{IGP}/NCRDeal_IG_Post_06_Site_Visit_1080x1080.png', 'igp_visit')
r.png(contact_card(1080, 1080, True), 1080, 1080, f'{IGP}/NCRDeal_IG_Post_07_Contact_1080x1080.png', 'igp_contact')
IGS = f'{MK}/06_Instagram_Story_Templates'
r.png(listing(1080, 1920, True), 1080, 1920, f'{IGS}/NCRDeal_IG_Story_01_Listing_1080x1920.png', 'igs_listing')
r.png(story_question(), 1080, 1920, f'{IGS}/NCRDeal_IG_Story_02_Question_1080x1920.png', 'igs_question')
r.png(hero(1080, 1920, 'New launch', 'Coming soon to <em>Noida</em>', '[Project name] · Register early for launch prices.', 'Tap the link sticker', 'apartments', False, 'Coming soon'), 1080, 1920, f'{IGS}/NCRDeal_IG_Story_03_Launch_1080x1920.png', 'igs_launch')
r.png(contact_card(1080, 1920, False, 'Talk to a <em>property expert</em>'), 1080, 1920, f'{IGS}/NCRDeal_IG_Story_04_Contact_1080x1920.png', 'igs_contact')

# ================= YouTube channel branding extras =================
YT = f'{MK}/07_YouTube_Channel_Branding'
os.makedirs(YT, exist_ok=True)
for f in os.listdir(f'{SOC}/04_YouTube'):
    shutil.copy(f'{SOC}/04_YouTube/{f}', f'{YT}/{f}')


def endscreen():
    w, h = 1920, 1080
    css = f'.root{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:{D} {PAT_D};background-size:70px}}'
    box = lambda x, y, ww, hh, lab: (f'<div style="position:absolute;left:{x}px;top:{y}px;width:{ww}px;height:{hh}px;border:2px dashed {G};border-radius:{hh//2 if ww==hh else 14}px;'
                                     f'display:flex;align-items:center;justify-content:center;color:{G};font-size:22px;letter-spacing:.18em;opacity:.8">{lab}</div>')
    body = (f'<div class="root"><div style="position:absolute;left:0;right:0;top:120px;text-align:center">{logo("horizontal", "reverse", height=90, tagline=False)}'
            f'<div class="serif" style="color:{CR};font-size:64px;margin-top:30px;font-style:italic">Thanks for watching</div></div>'
            + box(150, 420, 760, 428, 'VIDEO ELEMENT') + box(1010, 420, 760, 428, 'PLAYLIST ELEMENT') + box(885, 900, 150, 150, 'SUBSCRIBE') +
            f'<div style="position:absolute;left:0;right:0;bottom:40px;text-align:center;color:{G};font-weight:700;letter-spacing:.24em;font-size:24px"></div></div>')
    return page(w, h, body, css)


r.png(endscreen(), 1920, 1080, f'{YT}/NCRDeal_YouTube_End_Screen_1920x1080.png', 'yt_endscreen')
r.png(brand_card := page(1920, 1080, f'<div style="width:1920px;height:1080px;background:{D} {PAT_D};background-size:70px;display:flex;flex-direction:column;align-items:center;justify-content:center">'
                         f'{logo("stacked", "reverse", width=520)}</div>'), 1920, 1080, f'{YT}/NCRDeal_YouTube_Intro_Title_Card_1920x1080.png', 'yt_intro')

# ================= LinkedIn / Facebook covers (copies for convenience) =================
CV = f'{MK}/08_LinkedIn_and_Facebook_Covers'
os.makedirs(CV, exist_ok=True)
for src in [f'{SOC}/03_LinkedIn/NCRDeal_LinkedIn_Company_Cover_1128x191.png', f'{SOC}/03_LinkedIn/NCRDeal_LinkedIn_Personal_Banner_1584x396.png',
            f'{SOC}/02_Facebook/NCRDeal_Facebook_Cover_1640x624.png']:
    shutil.copy(src, CV)

# ================= Website promotional banners =================
WB = f'{MK}/09_Website_Banners'
r.png(hero(1920, 700, 'Delhi NCR Real Estate', 'Find your <em>perfect property</em> in Delhi NCR', 'Verified homes, offices and plots across Delhi, Gurugram, Noida, Faridabad and Ghaziabad.', 'Search properties', 'skyline', True, show_logo=False, left_frac=0.08), 1920, 700, f'{WB}/NCRDeal_Web_Hero_1920x700.png', 'web_hero')
r.png(hero(1920, 700, 'Luxury collection', 'Luxury living, <em>redefined</em>', 'Penthouses, farmhouses and premium villas.', 'View collection', 'villa', False, show_logo=False, left_frac=0.08), 1920, 700, f'{WB}/NCRDeal_Web_Hero_Luxury_1920x700.png', 'web_hero_lux')
r.png(hero(1200, 400, '', 'List your property <em>for free</em>', '', 'Post property', 'floorplan', True, left_frac=0.06), 1200, 400, f'{WB}/NCRDeal_Web_Section_Banner_1200x400.png', 'web_section')
r.png(hero(750, 1000, 'Delhi NCR Real Estate', 'Find your <em>perfect property</em>', 'Homes, offices and plots across Delhi NCR.', 'Search now', 'apartments', True), 750, 1000, f'{WB}/NCRDeal_Web_Mobile_Hero_750x1000.png', 'web_mobile')


# ================= Digital ad templates (Google Display + Meta) =================
def ad(w, h, headline='Find your <em>perfect property</em>', cta='Explore', dark=True, art='skyline'):
    t = theme(dark)
    R = w / h
    css = f'.root{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:{t["bg"]} {t["pat"]};background-size:{max(18,min(w,h)*0.12):.0f}px;border:1px solid {t["rule"]}}} em{{color:{t["em"]};font-style:italic}}'
    cta_b = lambda fs: f'<div style="flex:none;background:{t["cta_bg"]};color:{t["cta_fg"]};font-weight:700;font-size:{fs:.0f}px;padding:{fs*0.55:.0f}px {fs*1.1:.0f}px;border-radius:999px;white-space:nowrap">{cta}</div>'
    if w <= 320 and h <= 50:
        body = (f'<div class="root" style="display:flex;align-items:center;justify-content:space-between;padding:0 10px;gap:8px">'
                f'{mark_svg(t["scheme"], height=h*0.7, uid="adm")}'
                f'<div class="serif" style="color:{t["fg"]};font-size:17px;font-weight:600;white-space:nowrap;flex:1">{headline}</div>{cta_b(11)}</div>')
    elif w <= 320 and h <= 100:
        body = (f'<div class="root" style="padding:12px 14px;display:flex;flex-direction:column;justify-content:space-between">'
                f'<div style="display:flex;justify-content:space-between;align-items:center">{logo("horizontal", t["scheme"], height=24, tagline=False)}{cta_b(12)}</div>'
                f'<div class="serif" style="color:{t["fg"]};font-size:25px;font-weight:600;white-space:nowrap">{headline}</div></div>')
    elif R >= 3 and h <= 100:  # leaderboards
        lh = h * (0.42 if h > 60 else 0.5)
        fs = h * (0.3 if h > 60 else 0.32)
        body = (f'<div class="root" style="display:flex;align-items:center;justify-content:space-between;padding:0 {h*0.3:.0f}px;gap:{h*0.3:.0f}px">'
                f'{logo("horizontal", t["scheme"], height=lh, tagline=False)}'
                f'<div class="serif" style="color:{t["fg"]};font-size:{fs:.0f}px;font-weight:600;white-space:nowrap;flex:1;text-align:center">{headline}</div>{cta_b(h*0.17 if h>60 else h*0.24)}</div>')
    elif R <= 0.6:  # skyscrapers
        body = (f'<div class="root"><div style="position:absolute;left:0;right:0;top:{h*0.05:.0f}px;display:flex;justify-content:center">{logo("stacked", t["scheme"], width=w*0.62, tagline=False)}</div>'
                f'<div class="serif" style="position:absolute;left:{w*0.1:.0f}px;right:{w*0.1:.0f}px;top:{h*0.3:.0f}px;color:{t["fg"]};font-size:{w*0.15:.0f}px;font-weight:600;line-height:1.05;text-align:center">{headline}</div>'
                f'<div style="position:absolute;left:0;right:0;top:{h*0.56:.0f}px;display:flex;justify-content:center">{cta_b(w*0.085)}</div>'
                f'<div class="art" style="position:absolute;left:0;right:0;bottom:0;height:{h*0.3:.0f}px">{ART[art](dark=dark)}</div></div>')
    else:  # rectangles & billboards
        big = R > 2
        body = (f'<div class="root"><div style="position:absolute;left:{min(w,h)*0.08:.0f}px;top:{min(w,h)*0.08:.0f}px">{logo("horizontal", t["scheme"], height=min(w,h)*(0.12 if not big else 0.14), tagline=False)}</div>'
                f'<div style="position:absolute;left:{min(w,h)*0.08:.0f}px;{"top:50%;transform:translateY(-35%)" if big else f"top:{h*0.25:.0f}px"};width:{w*(0.5 if big else 0.84):.0f}px">'
                f'<div class="serif" style="color:{t["fg"]};font-size:{min(w,h)*(0.115 if not big else 0.15):.0f}px;font-weight:600;line-height:1.05">{headline}</div>'
                f'<div style="display:flex;margin-top:{min(w,h)*0.045:.0f}px">{cta_b(min(w,h)*0.05)}</div></div>'
                f'<div class="art" style="position:absolute;{"right:0;width:42%;height:80%" if big else "left:0;right:0;height:26%"};bottom:0;opacity:.95">{ART[art](dark=dark)}</div></div>')
    return page(w, h, body, css)


AD = f'{MK}/10_Digital_Ad_Templates'
for (w, h), dark in zip([(300, 250), (336, 280), (728, 90), (970, 250), (300, 600), (160, 600), (320, 50), (320, 100)],
                        [True, False, True, False, True, False, True, False]):
    r.png(ad(w, h, dark=dark), w, h, f'{AD}/Google_Display/NCRDeal_Display_Ad_{w}x{h}.png', f'ad_{w}x{h}')
r.png(hero(1080, 1080, 'Sponsored', 'Buy your <em>dream home</em> in Delhi NCR', 'Apartments, floors and villas matched to your budget.', 'Learn more', 'villa', True), 1080, 1080, f'{AD}/Meta_Ads/NCRDeal_Meta_Feed_Ad_1080x1080.png', 'meta_feed')
r.png(hero(1080, 1350, 'Sponsored', 'Invest in <em>NCR’s growth</em>', 'Properties near new expressways and metro corridors.', 'Learn more', 'chart', False), 1080, 1350, f'{AD}/Meta_Ads/NCRDeal_Meta_Feed_Ad_Portrait_1080x1350.png', 'meta_feed_pt')
r.png(hero(1080, 1920, 'Sponsored', 'New launches, <em>first look</em>', 'Register early for launch prices.', 'Sign up', 'tower', True, 'New'), 1080, 1920, f'{AD}/Meta_Ads/NCRDeal_Meta_Story_Reel_Ad_1080x1920.png', 'meta_story')

r.close()
print('marketing done')
