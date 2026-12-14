"""NCR Deal brand book (A4 landscape PDF) + colour/type reference sheet."""
from tpl import *
from brand import C, PALETTE, logo_svg
from illus import ART, pattern_css

D, M, L, CR, G = C['deep'], C['mod'], C['laurel'], C['cream'], C['gold']
BOOK = f'{LIB}/01_Brand_Book'
IMG = 'file://' + LIB


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def cmyk(h):
    r, g, b = [x / 255 for x in rgb(h)]
    k = 1 - max(r, g, b)
    if k == 1:
        return 0, 0, 0, 100
    return tuple(round(v * 100) for v in ((1 - r - k) / (1 - k), (1 - g - k) / (1 - k), (1 - b - k) / (1 - k), k))


def lum(h):
    def ch(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb(h)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


css = f'''
@page{{size:297mm 210mm;margin:0}}
body{{width:297mm;color:#1E302C}}
.pg{{width:297mm;height:210mm;position:relative;overflow:hidden;page-break-after:always;background:#fff}}
.pg.dark{{background:{D} {pattern_css(True)};background-size:16mm;color:{CR}}}
.pg.cream{{background:{CR}}}
.in{{position:absolute;left:20mm;right:20mm;top:18mm;bottom:16mm}}
.sec{{font-size:7.5pt;letter-spacing:.3em;text-transform:uppercase;color:{M};font-weight:700}}
.dark .sec{{color:{G}}}
h2{{font-family:'Cormorant Garamond',serif;font-weight:600;font-size:34pt;line-height:1.02;color:{D};margin-top:3mm}}
.dark h2{{color:{CR}}}
h2 em{{color:{M};font-style:italic}} .dark h2 em{{color:{G}}}
h3{{font-size:10.5pt;font-weight:700;color:{D};margin-bottom:1.5mm}}
.dark h3{{color:{G}}}
p,li{{font-size:9.5pt;line-height:1.6}}
.lead{{font-size:12pt;line-height:1.55;color:#33504A}}
.dark .lead{{color:#D3DBD3}}
.muted{{color:#5B716B}}
.foot{{position:absolute;left:20mm;right:20mm;bottom:8mm;display:flex;justify-content:space-between;font-size:6.5pt;letter-spacing:.2em;color:#7F918C;text-transform:uppercase}}
.dark .foot{{color:{L}}}
.grid{{display:grid;gap:7mm}}
.box{{border:0.3mm solid #E3E0D6;border-radius:3mm;display:flex;align-items:center;justify-content:center;position:relative}}
.lab{{font-size:7pt;letter-spacing:.16em;text-transform:uppercase;color:{M};font-weight:700;margin-top:2.5mm}}
.dark .lab{{color:{G}}}
table{{border-collapse:collapse;width:100%;font-size:8.5pt}}
th{{text-align:left;font-size:7pt;letter-spacing:.14em;text-transform:uppercase;color:{M};border-bottom:0.4mm solid {D};padding:2mm 2mm}}
td{{border-bottom:0.2mm solid #E6E3DA;padding:1.8mm 2mm;vertical-align:top}}
.rule{{width:14mm;height:0.6mm;background:{G};margin:5mm 0}}
.x{{position:absolute;top:2mm;right:2mm;width:6mm;height:6mm;border-radius:50%;background:#B42318;color:#fff;font-weight:800;font-size:8pt;display:flex;align-items:center;justify-content:center}}
.ok{{position:absolute;top:2mm;right:2mm;width:6mm;height:6mm;border-radius:50%;background:#2A6151;color:#fff;font-weight:800;font-size:8pt;display:flex;align-items:center;justify-content:center}}
'''

pages = []
n = [0]


def P(content, cls='', section=''):
    n[0] += 1
    foot = f'<div class="foot"><span>NCR Deal · Brand Guidelines · Edition 1.0</span><span>{section}{" · " if section else ""}{n[0]:02d}</span></div>' if n[0] > 1 else ''
    pages.append(f'<section class="pg {cls}">{content}{foot}</section>')


def L_(layout, scheme, h=None, w=None, tag=True):
    return logo(layout, scheme, height=h, width=w, tagline=tag)


# 1 cover
P(f'''<div style="position:absolute;left:0;right:0;bottom:0;height:62mm;opacity:.85" class="art">{ART["skyline"](dark=True, seed=13)}</div>
<div style="position:absolute;left:24mm;top:24mm">{L_("horizontal", "reverse", h=70)}</div>
<div style="position:absolute;left:24mm;top:78mm"><div class="sec" style="color:{G}">Brand guidelines &amp; identity system</div>
<div class="serif" style="font-size:58pt;font-weight:600;line-height:.95;margin-top:4mm;color:{CR}">The NCR Deal<br><em style="color:{G}">brand book</em></div>
<div style="margin-top:6mm;font-size:9pt;letter-spacing:.2em;color:{L}">EDITION 1.0 · 2026 · NCRDEAL.COM</div></div>''', 'dark')

# 2 contents
toc = ['Brand introduction', 'Vision, mission &amp; positioning', 'Brand personality', 'The logo', 'Logo versions', 'Light &amp; dark backgrounds',
       'Icon, app icon &amp; favicon', 'Clear space &amp; minimum size', 'Logo do’s', 'Logo don’ts', 'Typography', 'Colour palette',
       'Colour combinations', 'Background guidelines', 'Tone of voice', 'Communication style', 'Graphic elements', 'Website &amp; digital',
       'Social media', 'Platform size guide', 'Stationery', 'Asset library']
items = ''.join(f'<div style="display:flex;gap:4mm;border-bottom:0.2mm solid #E6E3DA;padding:2.1mm 0;font-size:9.5pt"><span style="color:{G};font-weight:700;width:8mm">{i+3:02d}</span><span>{t}</span></div>' for i, t in enumerate(toc))
P(f'''<div class="in" style="display:grid;grid-template-columns:1fr 1.4fr;gap:16mm"><div><div class="sec">Contents</div><h2>Inside this <em>guide</em></h2>
<p class="lead" style="margin-top:6mm">This guide explains how to present NCR Deal consistently, from the logo on a website header to a WhatsApp status update.</p>
<p class="muted" style="margin-top:4mm">Every asset referenced here is in the NCR Deal brand asset library that accompanies this document.</p></div>
<div style="columns:2;column-gap:10mm">{items}</div></div>''', 'cream', 'Contents')

# 3 intro
P(f'''<div class="in" style="display:grid;grid-template-columns:1.1fr 1fr;gap:16mm"><div><div class="sec">01 · Brand introduction</div>
<h2>Delhi NCR real estate, <em>simplified</em></h2><div class="rule"></div>
<p class="lead">NCR Deal (ncrdeal.com) is a real estate platform focused entirely on Delhi NCR. It helps people buy, sell and rent residential and commercial property across Delhi, Gurugram, Noida, Greater Noida, Faridabad and Ghaziabad.</p>
<p style="margin-top:4mm">One region, understood deeply. The brand pairs the confidence of a premium advisor with the clarity of a modern digital product, so a first-time buyer and a seasoned investor both feel at home.</p></div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:5mm;align-content:center">
{''.join(f'<div style="background:{CR};border-radius:3mm;padding:6mm"><div class="serif" style="font-size:20pt;color:{M};font-weight:600">{a}</div><p class="muted" style="font-size:8.5pt">{b}</p></div>' for a, b in [("Buy", "Apartments, builder floors, villas and plots"), ("Sell", "List property and reach serious buyers"), ("Rent", "Homes and offices for tenants and owners"), ("Invest", "Commercial and growth-corridor opportunities")])}
</div></div>''', '', 'Introduction')

# 4 vision mission positioning
P(f'''<div class="in"><div class="sec">02 · Vision, mission &amp; positioning</div><h2>Why we <em>exist</em></h2>
<div class="grid" style="grid-template-columns:repeat(3,1fr);margin-top:10mm">
<div><h3>Vision</h3><p>To be the most trusted name in Delhi NCR real estate, the first place people turn to when they think about property in the region.</p></div>
<div><h3>Mission</h3><p>To make every property decision in Delhi NCR clear, transparent and confident through verified listings, local expertise and honest guidance.</p></div>
<div><h3>Positioning</h3><p>For home buyers, tenants, owners and investors in Delhi NCR, NCR Deal is the regional property partner that combines deep local knowledge with a simple, premium digital experience.</p></div></div>
<div style="margin-top:12mm;background:{D};color:{CR};border-radius:3mm;padding:8mm 10mm;display:flex;align-items:center;gap:10mm">
<div class="serif" style="font-size:22pt;font-style:italic;color:{G};flex:none">Brand promise</div>
<p style="font-size:11pt;color:{CR}">Local expertise you can trust, for every property decision in Delhi NCR.</p></div>
<p class="muted" style="margin-top:5mm;font-size:8pt">Draft statements — review and adjust wording with your team before publishing.</p></div>''', 'cream', 'Positioning')

# 5 personality
traits = [('Premium', 'Refined materials: serif display type, generous space, gold used sparingly.'), ('Trustworthy', 'Verified facts, clear prices, no exaggeration.'),
          ('Modern', 'Clean digital layouts and a confident geometric wordmark.'), ('Professional', 'Precise, organised, knowledgeable about the market.'),
          ('Elegant', 'Calm compositions with restrained colour and fine hairlines.'), ('Reliable', 'Consistent everywhere, from WhatsApp to a printed letterhead.')]
P(f'''<div class="in"><div class="sec">03 · Brand personality</div><h2>Six traits, <em>one voice</em></h2>
<div class="grid" style="grid-template-columns:repeat(3,1fr);margin-top:10mm;gap:6mm">
{''.join(f'<div style="border-top:0.5mm solid {G};padding-top:4mm"><div class="serif" style="font-size:20pt;font-weight:600;color:{CR}">{a}</div><p style="color:#D3DBD3;margin-top:1mm">{b}</p></div>' for a, b in traits)}
</div></div>''', 'dark', 'Personality')

# 6 the logo
P(f'''<div class="in" style="display:grid;grid-template-columns:1.25fr 1fr;gap:14mm;align-items:center">
<div class="box" style="height:150mm;background:{CR};border:none">{L_("horizontal", "color", w=430)}</div>
<div><div class="sec">04 · The logo</div><h2>A place to <em>call home</em></h2><div class="rule"></div>
<p><b>The mark</b> unites a location pin and a house: the right property, in the right place in Delhi NCR.</p>
<p style="margin-top:3mm"><b>The roofline</b> is drawn in Tuscan Gold, a quiet signal of value and quality.</p>
<p style="margin-top:3mm"><b>The wordmark</b> is set in Plus Jakarta Sans ExtraBold. “NCR” in Deep Bluish Green grounds the region; “Deal” in Moderate Green carries the action.</p>
<p style="margin-top:3mm"><b>The tagline</b> “Delhi NCR Real Estate” is justified to the full width of the wordmark.</p>
<p class="muted" style="margin-top:4mm;font-size:8pt">Always use the supplied master artwork. Never retype or redraw the logo.</p></div></div>''', '', 'Logo')

# 7 versions
vers = [('horizontal', True, 'Primary · horizontal', 210), ('stacked', True, 'Secondary · stacked / vertical', 120), ('horizontal', False, 'Horizontal · no tagline', 200),
        ('icon', False, 'Icon only', 34), ('wordmark', True, 'Wordmark', 180), ('stacked', False, 'Stacked · no tagline', 100)]
cells = ''.join(f'<div><div class="box" style="height:52mm;background:{CR};border:none">{L_(l, "color", w=w, tag=t) if l != "icon" else L_(l, "color", h=110, tag=False)}</div><div class="lab">{lab}</div></div>' for l, t, lab, w in vers)
P(f'''<div class="in"><div class="sec">05 · Logo versions</div><h2>The logo <em>family</em></h2>
<div class="grid" style="grid-template-columns:repeat(3,1fr);margin-top:7mm;gap:6mm 7mm">{cells}</div></div>''', '', 'Logo versions')

# 8 backgrounds
bgv = [('color', CR, 'Full colour · light backgrounds'), ('reverse', D, 'Reverse · dark backgrounds'), ('mono-white', M, 'White · dark or photo backgrounds'),
       ('mono-green', '#FFFFFF', 'One colour Deep Green'), ('mono-black', '#FFFFFF', 'Black · fax, stamps, newsprint'), ('mono-white', '#111111', 'White · black backgrounds')]
cells = ''.join(f'<div><div class="box" style="height:50mm;background:{bg};border-color:#E3E0D6">{L_("horizontal", s, w=200)}</div><div class="lab">{lab}</div></div>' for s, bg, lab in bgv)
P(f'''<div class="in"><div class="sec">06 · Light &amp; dark backgrounds</div><h2>Choose the version for <em>the background</em></h2>
<div class="grid" style="grid-template-columns:repeat(3,1fr);margin-top:7mm;gap:6mm 7mm">{cells}</div></div>''', '', 'Logo colour')

# 9 icon, app, favicon
P(f'''<div class="in"><div class="sec">07 · Icon, app icon &amp; favicon</div><h2>The mark, <em>on its own</em></h2>
<div style="display:flex;gap:12mm;align-items:flex-end;margin-top:12mm">
<div><img src="{IMG}/02_Logo_Package/App_Icon/NCRDeal_AppIcon_Rounded_512px.png" style="width:52mm;display:block"><div class="lab">App icon · 1024 px master</div></div>
<div><img src="{IMG}/02_Logo_Package/App_Icon/NCRDeal_AppIcon_Circle_512px.png" style="width:40mm;display:block"><div class="lab">Social profile (circle-safe)</div></div>
<div><img src="{IMG}/02_Logo_Package/App_Icon/NCRDeal_AppIcon_Cream_Rounded_512px.png" style="width:30mm;display:block"><div class="lab">Light variant</div></div>
<div style="display:flex;gap:5mm;align-items:flex-end"><img src="{IMG}/02_Logo_Package/Favicon/android-chrome-512x512.png" style="width:12mm"><img src="{IMG}/02_Logo_Package/Favicon/android-chrome-512x512.png" style="width:8.5mm"><img src="{IMG}/02_Logo_Package/Favicon/android-chrome-512x512.png" style="width:4.5mm"></div>
</div><div class="grid" style="grid-template-columns:repeat(3,1fr);margin-top:12mm">
<p><b>Use the icon</b> where space is square or tiny: app stores, social avatars, browser tabs, watermarks.</p>
<p><b>Favicon</b> uses a simplified mark (no door, heavier roof) so it stays crisp at 16–48 px.</p>
<p><b>Keep it centred</b> with at least 18% padding inside any square or circle crop.</p></div></div>''', 'cream', 'Icon')

# 10 clear space & min size
clr = (f'<div style="position:relative;padding:22mm;background:repeating-linear-gradient(45deg,#F3EFE6 0 2mm,#fff 2mm 4mm);border:0.3mm dashed {M}">'
       f'<div style="background:#fff;outline:0.3mm solid {G};outline-offset:1.5mm">{L_("horizontal", "color", w=300)}</div>'
       f'<div style="position:absolute;left:4mm;top:50%;transform:translateY(-50%);font-family:Cormorant Garamond;font-size:20pt;color:{M};font-style:italic">x</div>'
       f'<div style="position:absolute;top:4mm;left:50%;font-family:Cormorant Garamond;font-size:20pt;color:{M};font-style:italic">x</div></div>')
P(f'''<div class="in" style="display:grid;grid-template-columns:1.2fr 1fr;gap:14mm;align-items:center">
<div>{clr}</div><div><div class="sec">08 · Clear space &amp; minimum size</div><h2>Give it <em>room</em></h2><div class="rule"></div>
<p><b>Clear space:</b> keep an area equal to <b>x</b> free on all sides, where x is the height of the house (body plus roof) inside the mark. No text, edges or graphics may enter it.</p>
<table style="margin-top:6mm"><tr><th>Version</th><th>Digital min.</th><th>Print min.</th></tr>
<tr><td>Horizontal with tagline</td><td>160 px wide</td><td>40 mm wide</td></tr>
<tr><td>Horizontal no tagline</td><td>110 px wide</td><td>28 mm wide</td></tr>
<tr><td>Stacked</td><td>90 px wide</td><td>22 mm wide</td></tr>
<tr><td>Icon / favicon</td><td>16 px</td><td>6 mm</td></tr></table>
<p class="muted" style="margin-top:3mm;font-size:8pt">Below the minimum, drop the tagline or switch to the icon.</p></div></div>''', '', 'Clear space')

# 11 do's
dos = [(CR, L_("horizontal", "color", w=190), 'Full colour on Light Cream or white'), (D, L_("horizontal", "reverse", w=190), 'Reverse version on Deep Bluish Green'),
       (M, L_("horizontal", "mono-white", w=190), 'White version on Moderate Green'), ('#fff', L_("stacked", "color", w=95), 'Stacked logo in tall or square spaces'),
       (L, L_("horizontal", "mono-green", w=190), 'One-colour Deep Green on Laurel'), (D, L_("icon", "reverse", h=90, tag=False), 'Icon alone for avatars and tiny sizes')]
P(f'''<div class="in"><div class="sec">09 · Logo do’s</div><h2>Correct <em>usage</em></h2>
<div class="grid" style="grid-template-columns:repeat(3,1fr);margin-top:7mm;gap:6mm 7mm">
{''.join(f'<div><div class="box" style="height:48mm;background:{bg}"><div class="ok">✓</div>{lg}</div><div class="lab">{lab}</div></div>' for bg, lg, lab in dos)}</div></div>''', '', 'Do')

# 12 don'ts
base = L_("horizontal", "color", w=180)
donts = [('#fff', f'<div style="transform:scaleX(1.45)">{base}</div>', 'Don’t stretch or squash'), ('#fff', f'<div style="transform:rotate(-14deg)">{base}</div>', 'Don’t rotate'),
         ('#fff', f'<div style="filter:hue-rotate(150deg) saturate(2)">{base}</div>', 'Don’t change the colours'), ('#fff', f'<div style="filter:drop-shadow(2mm 2mm 1.2mm rgba(0,0,0,.55))">{base}</div>', 'Don’t add shadows or effects'),
         (D, base, 'Don’t use full colour on dark backgrounds'), ('#fff', f'<div style="display:flex;align-items:center;gap:3mm">{L_("icon", "color", h=60, tag=False)}<span style="font-family:Georgia,serif;font-size:22pt;color:{D}">NCR Deal</span></div>', 'Don’t retype the wordmark'),
         ('#fff', f'<div style="position:absolute;inset:0" class="art">{ART["skyline"](dark=False, seed=2)}</div><div style="position:relative">{base}</div>', 'Don’t place on busy images'),
         ('#fff', f'<div style="opacity:.35">{base}</div>', 'Don’t reduce opacity'), ('#fff', f'<div style="border:0.6mm solid {D};padding:0.5mm">{base}</div>', 'Don’t box in or crowd the clear space')]
P(f'''<div class="in"><div class="sec">10 · Logo don’ts</div><h2>Protect the <em>identity</em></h2>
<div class="grid" style="grid-template-columns:repeat(3,1fr);margin-top:6mm;gap:4mm 7mm">
{''.join(f'<div><div class="box" style="height:31mm;background:{bg};overflow:hidden"><div class="x">✕</div>{lg}</div><div class="lab" style="margin-top:1.5mm">{lab}</div></div>' for bg, lg, lab in donts)}</div></div>''', 'cream', 'Don’t')

# 13 typography
P(f'''<div class="in"><div class="sec">11 · Typography</div><h2>Type with <em>character</em></h2>
<div class="grid" style="grid-template-columns:repeat(3,1fr);margin-top:8mm;gap:8mm">
<div style="border-top:0.5mm solid {D};padding-top:4mm"><div class="lab" style="margin:0 0 2mm">Headings · display</div><div class="serif" style="font-size:40pt;font-weight:600;line-height:1;color:{D}">Cormorant<br><em style="color:{M}">Garamond</em></div>
<p class="muted" style="margin-top:3mm">SemiBold 600 for headlines, Italic for the emphasised phrase. Elegant and premium.</p><div class="serif" style="font-size:16pt;margin-top:2mm;color:{D}">Aa Bb Cc 0123 ₹</div></div>
<div style="border-top:0.5mm solid {D};padding-top:4mm"><div class="lab" style="margin:0 0 2mm">Subheadings · UI · logo</div><div style="font-size:30pt;font-weight:800;line-height:1.05;color:{D};letter-spacing:-.02em">Plus Jakarta<br>Sans</div>
<p class="muted" style="margin-top:3mm">ExtraBold 800 (wordmark only), Bold 700 buttons, SemiBold 600 uppercase eyebrows with wide tracking.</p><div style="font-size:14pt;font-weight:600;margin-top:2mm;color:{D}">Aa Bb Cc 0123 ₹</div></div>
<div style="border-top:0.5mm solid {D};padding-top:4mm"><div class="lab" style="margin:0 0 2mm">Body copy</div><div style="font-size:24pt;font-weight:400;line-height:1.1;color:{D}">Plus Jakarta<br>Sans Regular</div>
<p class="muted" style="margin-top:3mm">Regular 400 and Medium 500 for paragraphs, listings and forms. 1.5–1.6 line height.</p><div style="font-size:13pt;margin-top:2mm;color:{D}">Aa Bb Cc 0123 ₹</div></div></div>
<table style="margin-top:8mm"><tr><th>Style</th><th>Font</th><th>Web size</th><th>Print size</th></tr>
<tr><td>Display / H1</td><td>Cormorant Garamond SemiBold</td><td>48–72 px</td><td>32–48 pt</td></tr>
<tr><td>H2 / H3</td><td>Cormorant Garamond SemiBold</td><td>32 / 24 px</td><td>22 / 16 pt</td></tr>
<tr><td>Eyebrow / label</td><td>Plus Jakarta Sans SemiBold, caps, +0.25em</td><td>12–14 px</td><td>7–8 pt</td></tr>
<tr><td>Body</td><td>Plus Jakarta Sans Regular</td><td>16–18 px</td><td>9.5–11 pt</td></tr></table>
<p class="muted" style="margin-top:2mm;font-size:7.5pt">Both families are free Google Fonts (SIL Open Font License). Fallbacks: Georgia (serif), Arial (sans) — e.g. in email signatures.</p></div>''', '', 'Typography')

# 14 colour palette
sw = ''
for name, hx, role in PALETTE:
    r_, g_, b_ = rgb(hx)
    c_, m_, y_, k_ = cmyk(hx)
    fg = CR if lum(hx) < 0.3 else D
    sw += (f'<div><div style="height:78mm;background:{hx};border-radius:3mm 3mm 0 0;padding:5mm;color:{fg};display:flex;flex-direction:column;justify-content:flex-end;{"border:0.3mm solid #E3E0D6" if hx==CR else ""}">'
           f'<div style="font-size:7pt;letter-spacing:.2em;text-transform:uppercase;font-weight:700;opacity:.85">{role}</div><div class="serif" style="font-size:17pt;font-weight:600;line-height:1.05">{name}</div></div>'
           f'<div style="background:{CR};border-radius:0 0 3mm 3mm;padding:4mm 5mm;font-size:8pt;line-height:1.75"><b>HEX</b> {hx}<br><b>RGB</b> {r_} · {g_} · {b_}<br><b>CMYK</b> {c_} · {m_} · {y_} · {k_}</div></div>')
P(f'''<div class="in"><div class="sec">12 · Colour palette</div><h2>The official <em>palette</em></h2>
<div class="grid" style="grid-template-columns:repeat(5,1fr);margin-top:8mm;gap:5mm">{sw}</div>
<p class="muted" style="margin-top:4mm;font-size:7.5pt">CMYK values are calculated conversions for reference. Ask your printer for a proof (or match to the nearest Pantone) before large print runs.</p></div>''', '', 'Colour')

# 15 combinations + proportions
pairs = [(D, CR), (D, G), (CR, D), (CR, M), (M, CR), (L, D), (G, D), ('#FFFFFF', M)]
cells = ''.join(f'<div style="background:{bg};color:{fg};border-radius:2.5mm;padding:5mm;height:30mm;display:flex;flex-direction:column;justify-content:space-between;{"border:0.3mm solid #E3E0D6" if bg in (CR, "#FFFFFF") else ""}">'
                f'<div class="serif" style="font-size:16pt;font-weight:600">Aa · Find your home</div><div style="font-size:7pt;letter-spacing:.1em">{fg} on {bg} · {contrast(bg, fg):.1f}:1 {"AA" if contrast(bg, fg) >= 4.5 else "AA large"}</div></div>' for bg, fg in pairs)
P(f'''<div class="in"><div class="sec">13 · Colour combinations</div><h2>Proportion &amp; <em>pairing</em></h2>
<div style="display:flex;height:12mm;border-radius:2mm;overflow:hidden;margin-top:7mm;font-size:7pt;font-weight:700;letter-spacing:.1em">
<div style="flex:45;background:{D};color:{CR};display:flex;align-items:center;padding-left:3mm">DEEP GREEN 45%</div><div style="flex:30;background:{CR};color:{D};display:flex;align-items:center;padding-left:3mm;border:0.3mm solid #E3E0D6">CREAM 30%</div>
<div style="flex:12;background:{M};color:{CR};display:flex;align-items:center;padding-left:3mm">MODERATE 12%</div><div style="flex:8;background:{L};color:{D};display:flex;align-items:center;padding-left:2mm">LAUREL 8%</div><div style="flex:5;background:{G}"></div></div>
<p class="muted" style="font-size:8pt;margin-top:2mm">Tuscan Gold ≈5%: accents, hairlines, highlights and CTAs on dark backgrounds — never large fills of body text.</p>
<div class="grid" style="grid-template-columns:repeat(4,1fr);margin-top:6mm;gap:4mm">{cells}</div>
<p class="muted" style="font-size:7.5pt;margin-top:3mm">Contrast ratios per WCAG 2.1. Use “AA large” pairings only for text 24 px / 18 pt and above.</p></div>''', '', 'Colour')

# 16 backgrounds
bgs = [(f'background:{D} {pattern_css(True)};background-size:10mm', 'Primary dark', 'Deep Bluish Green with the roofline pattern. Hero areas, social, covers.'),
       (f'background:{CR} {pattern_css(False)};background-size:10mm', 'Primary light', 'Light Cream with optional pattern. Listings, documents, light posts.'),
       (f'background:#fff', 'Clean white', 'Forms, dashboards, letterheads and long reading.'),
       (f'background:{M}', 'Accent field', 'Moderate Green for bands, banners and section breaks; white or cream text.')]
P(f'''<div class="in"><div class="sec">14 · Background guidelines</div><h2>Calm, <em>confident</em> grounds</h2>
<div class="grid" style="grid-template-columns:repeat(4,1fr);margin-top:8mm;gap:6mm">
{''.join(f'<div><div style="height:60mm;border-radius:3mm;border:0.3mm solid #E3E0D6;{s}"></div><h3 style="margin-top:3mm">{a}</h3><p class="muted">{b}</p></div>' for s, a, b in bgs)}</div>
<div class="grid" style="grid-template-columns:repeat(3,1fr);margin-top:6mm"><p><b>Photography:</b> bright, natural light; real NCR homes and skylines; straight verticals; no heavy filters.</p>
<p><b>Text on photos:</b> add a Deep Green overlay at 55–70% opacity, or place text on a solid panel.</p><p><b>Avoid:</b> gradients between brand colours, neon tints and busy textures behind the logo.</p></div></div>''', 'cream', 'Backgrounds')

# 17 tone of voice
P(f'''<div class="in"><div class="sec">15 · Tone of voice</div><h2>Speak like a trusted <em>local advisor</em></h2>
<div class="grid" style="grid-template-columns:repeat(4,1fr);margin-top:9mm;gap:6mm">
{''.join(f'<div style="border-top:0.5mm solid {G};padding-top:4mm"><h3>{a}</h3><p style="color:#D3DBD3">{b}</p></div>' for a, b in [("Clear", "Plain words, short sentences. Explain jargon like carpet area or RERA."), ("Honest", "Real prices, real photos, no hype. We never promise returns."), ("Warm", "Respectful and helpful, like a knowledgeable friend."), ("Local", "We name sectors, metro lines and expressways. We know NCR.")])}</div>
<table style="margin-top:9mm;color:{CR}"><tr><th style="color:{G};border-color:{G}">We say</th><th style="color:{G};border-color:{G}">We avoid</th></tr>
<tr><td style="border-color:#2A6151">“3 BHK, 1,850 sq ft, Sector 00, Gurugram — ₹0.00 Cr.”</td><td style="border-color:#2A6151">“Best-ever luxury mega deal!!! Hurry!!!”</td></tr>
<tr><td style="border-color:#2A6151">“Let’s find a home that fits your budget.”</td><td style="border-color:#2A6151">“Guaranteed 30% returns in one year.”</td></tr>
<tr><td style="border-color:#2A6151">“Book a free site visit.”</td><td style="border-color:#2A6151">“Click here NOW before it’s gone.”</td></tr></table></div>''', 'dark', 'Voice')

# 18 communication style
P(f'''<div class="in" style="display:grid;grid-template-columns:1fr 1fr;gap:14mm"><div><div class="sec">16 · Communication style</div><h2>Words that <em>work</em></h2><div class="rule"></div>
<h3>Headline formula</h3><p>Simple promise + one italic emphasis. “Buy your <i>dream home</i>.” “Commercial spaces <i>built for growth</i>.”</p>
<h3 style="margin-top:5mm">Calls to action</h3><p>Verb first, 2–4 words: Explore homes · Book a site visit · List your property · Talk to an expert · Register interest.</p>
<h3 style="margin-top:5mm">Formatting</h3><ul style="padding-left:5mm"><li>Indian number formats: ₹85 Lakh, ₹1.2 Cr, 1,850 sq ft.</li><li>Sentence case for headlines; caps only for short eyebrows.</li><li>Hashtags: #NCRDeal #DelhiNCRRealEstate #GurugramHomes #NoidaProperty.</li></ul></div>
<div style="display:grid;gap:5mm;align-content:center">
{''.join(f'<div style="background:{CR};border-radius:3mm;padding:5mm 6mm"><div class="lab" style="margin:0 0 1.5mm">{a}</div><p>{b}</p></div>' for a, b in [("Instagram caption", "New in Sector 00, Gurugram: a bright 3 BHK close to the metro. Tap the link in bio for photos, floor plan and price. #NCRDeal"), ("WhatsApp reply", "Hi! Thanks for reaching out to NCR Deal. Could you share your preferred location and budget? We’ll send matching options today."), ("LinkedIn post", "Delhi NCR’s new metro corridors are reshaping where people live and work. Here are three micro-markets we are watching this quarter."), ("Email subject", "Your shortlist: 5 homes in Noida within your budget")])}</div></div>''', '', 'Style')

# 19 graphic elements
P(f'''<div class="in"><div class="sec">17 · Graphic elements</div><h2>Supporting <em>visuals</em></h2>
<div class="grid" style="grid-template-columns:repeat(3,1fr);margin-top:7mm;gap:7mm">
<div><div style="height:52mm;border-radius:3mm;background:{D} {pattern_css(True)};background-size:9mm"></div><h3 style="margin-top:3mm">Roofline pattern</h3><p class="muted">The roof chevron from the mark, repeated at 6–8% opacity. Texture, never decoration on top of text.</p></div>
<div><div style="height:52mm;border-radius:3mm;background:{D};position:relative"><div style="position:absolute;inset:5mm;border:0.3mm solid {G};opacity:.6"></div></div><h3 style="margin-top:3mm">Gold hairline frame</h3><p class="muted">A fine inset frame (~2.5% of the shortest side) gives social posts a premium, editorial finish.</p></div>
<div><div style="height:52mm;border-radius:3mm;background:{CR};display:flex;gap:3mm;padding:4mm" class="art"><div style="flex:1">{ART["villa"](dark=False)}</div><div style="flex:1">{ART["tower"](dark=False)}</div></div><h3 style="margin-top:3mm">Architectural line art</h3><p class="muted">Villa, apartments, tower, skyline, floor plan and growth chart illustrations. Use with or instead of photography.</p></div></div>
<div style="display:flex;gap:6mm;margin-top:6mm;align-items:center"><span style="background:{G};color:{D};font-weight:800;font-size:7pt;letter-spacing:.14em;padding:1.6mm 3.6mm;border-radius:99px">NEW LAUNCH</span>
<span style="background:{D};color:{CR};font-weight:700;font-size:8pt;padding:2.4mm 5mm;border-radius:99px">Explore homes</span><span style="border:0.3mm solid {D};color:{D};font-weight:700;font-size:8pt;padding:2.2mm 5mm;border-radius:99px">Book a visit</span>
<p class="muted" style="font-size:8pt">Badges and pill buttons: fully rounded, Plus Jakarta Sans Bold.</p></div></div>''', '', 'Elements')

# 20 web & digital
P(f'''<div class="in" style="display:grid;grid-template-columns:1fr 1.15fr;gap:12mm"><div><div class="sec">18 · Website &amp; digital</div><h2>Digital <em>experience</em></h2><div class="rule"></div>
<table><tr><th>Token</th><th>Value</th></tr>
<tr><td>--brand-primary</td><td>#0A3B35 · header, footer, hero</td></tr><tr><td>--brand-secondary</td><td>#2A6151 · links, active states</td></tr>
<tr><td>--brand-accent</td><td>#D8C2A4 · CTAs on dark, badges</td></tr><tr><td>--surface</td><td>#FAF7F0 · page background</td></tr>
<tr><td>--border</td><td>#AAB7AA at 40% · dividers</td></tr><tr><td>Radius</td><td>12 px cards · 999 px buttons</td></tr><tr><td>Spacing</td><td>8 px grid (8/16/24/32/48/64)</td></tr></table>
<p style="margin-top:4mm"><b>Header:</b> horizontal logo without tagline, 36–44 px tall. <b>Favicon:</b> supplied set + manifest. <b>Accessibility:</b> body text ≥ 4.5:1 contrast, visible focus rings in Moderate Green.</p></div>
<div style="border-radius:3mm;overflow:hidden;border:0.3mm solid #E3E0D6;background:{CR}">
<div style="background:{D};height:12mm;display:flex;align-items:center;justify-content:space-between;padding:0 5mm">{L_("horizontal", "reverse", h=26, tag=False)}<div style="display:flex;gap:4mm;font-size:7pt;color:{CR}"><span>Buy</span><span>Rent</span><span>Sell</span><span>Commercial</span><span style="background:{G};color:{D};padding:1mm 3mm;border-radius:99px;font-weight:700">Post property</span></div></div>
<div style="padding:6mm 6mm 4mm;background:{D};color:{CR}"><div class="serif" style="font-size:22pt;font-weight:600;line-height:1">Find your <em style="color:{G}">perfect property</em></div>
<div style="display:flex;margin-top:4mm;background:#fff;border-radius:99px;padding:1.2mm;gap:2mm;font-size:7pt;color:#6B7B76;align-items:center"><span style="flex:1;padding-left:3mm">City, sector or project…</span><span style="background:{D};color:{CR};border-radius:99px;padding:2mm 4mm;font-weight:700">Search</span></div></div>
<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:3mm;padding:5mm">
{''.join(f'<div style="background:#fff;border-radius:2.5mm;overflow:hidden;border:0.2mm solid #E3E0D6"><div style="height:16mm;background:{L}" class="art">{ART[a](dark=False)}</div><div style="padding:2.4mm"><div style="font-size:5.5pt;letter-spacing:.14em;color:{M};font-weight:700">{loc}</div><div class="serif" style="font-size:10pt;font-weight:600;color:{D}">{t}</div><div style="font-size:7pt;font-weight:700;color:{M}">₹ [Price]</div></div></div>' for a, loc, t in [("villa", "GURUGRAM", "4 BHK Villa"), ("apartments", "NOIDA", "3 BHK Apartment"), ("tower", "DELHI", "Office Space")])}
</div></div></div>''', 'cream', 'Digital')

# 21 social media guidelines
thumbs = ['04_Social_Banner_Collection/Square_1080x1080/NCRDeal_01_Delhi_NCR_Real_Estate_1080x1080.png', '05_Marketing_Assets/05_Instagram_Post_Templates/NCRDeal_IG_Post_01_Property_Listing_1080x1350.png',
          '04_Social_Banner_Collection/Square_1080x1080/NCRDeal_02_Buy_Your_Dream_Home_1080x1080.png', '05_Marketing_Assets/05_Instagram_Post_Templates/NCRDeal_IG_Post_04_Buyer_Tip_1080x1350.png',
          '04_Social_Banner_Collection/Square_1080x1080/NCRDeal_07_Find_Your_Perfect_Property_1080x1080.png', '04_Social_Banner_Collection/Square_1080x1080/NCRDeal_04_Commercial_Properties_1080x1080.png']
P(f'''<div class="in" style="display:grid;grid-template-columns:1fr 1.1fr;gap:12mm"><div><div class="sec">19 · Social media</div><h2>A consistent <em>feed</em></h2><div class="rule"></div>
<ul style="padding-left:5mm"><li><b>Profile picture:</b> the gold-on-green icon on every platform, so NCR Deal is recognisable at a glance.</li>
<li><b>Grid rhythm:</b> alternate dark and light posts; one listing, one insight, one brand post.</li>
<li><b>Templates:</b> keep layouts and type; change only copy and photos.</li>
<li><b>Safe zones:</b> keep text 6% in from edges; stories leave the top 250 px and bottom 340 px clear.</li>
<li><b>Handles:</b> use @ncrdeal (or the closest available) everywhere.</li></ul></div>
<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:2.5mm;align-content:center">{''.join(f'<div style="aspect-ratio:1;overflow:hidden;border-radius:1.5mm"><img src="{IMG}/{t}" style="width:100%;height:100%;object-fit:cover"></div>' for t in thumbs)}</div></div>''', '', 'Social')

# 22 platform size table
rows = [('Instagram', '1080×1080 profile', '—', 'Post 1080×1080 / 1080×1350 · Story 1080×1920 · Highlights'),
        ('Facebook', '720×720', '1640×624', 'Post 1200×630 / 1080×1080'), ('LinkedIn', '400×400 logo', '1128×191 company · 1584×396 personal', 'Post 1200×627'),
        ('YouTube', '800×800', '2560×1440 (safe 1546×423)', 'Thumbnail 1280×720 · Watermark 150×150 · End screen 1920×1080'),
        ('X (Twitter)', '400×400', '1500×500', 'Post 1600×900'), ('Pinterest', '400×400', 'Board cover 1000×1000', 'Pin 1000×1500 (2:3)'),
        ('WhatsApp Business', '640×640', '1920×1080 (keep centre third)', 'Status 1080×1920 · Catalogue 1080×1080'),
        ('Telegram', '640×640', 'Channel header 1280×720', 'Post 1280×720'), ('Threads', '1080×1080 (synced with Instagram)', '—', 'Post 1080×1350 / 1080×1080'),
        ('Google Business Profile', '720×720 logo', '1920×1080 / 1024×576 (16:9)', 'Post 1200×900 (4:3)')]
P(f'''<div class="in"><div class="sec">20 · Platform size guide</div><h2>Sizes used in <em>the kit</em></h2>
<table style="margin-top:6mm"><tr><th>Platform</th><th>Profile</th><th>Cover / header</th><th>Posts &amp; other</th></tr>
{''.join(f'<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td><td>{d}</td></tr>' for a, b, c, d in rows)}</table>
<p class="muted" style="margin-top:3mm;font-size:7.5pt">Platforms change their specs from time to time; check each platform’s help pages before a major refresh.</p></div>''', 'cream', 'Sizes')

# 23 stationery
P(f'''<div class="in"><div class="sec">21 · Stationery</div><h2>Print &amp; <em>correspondence</em></h2>
<div style="display:flex;gap:9mm;margin-top:8mm;align-items:flex-start">
<div style="display:flex;flex-direction:column;gap:5mm"><img src="{IMG}/05_Marketing_Assets/01_Business_Card/NCRDeal_Business_Card_Front_300dpi.png" style="width:78mm;box-shadow:0 2mm 5mm rgba(0,0,0,.15)">
<img src="{IMG}/05_Marketing_Assets/01_Business_Card/NCRDeal_Business_Card_Back_300dpi.png" style="width:78mm;box-shadow:0 2mm 5mm rgba(0,0,0,.15)"><div class="lab">Business card · 90 × 54 mm + 3 mm bleed</div></div>
<div><img src="{IMG}/05_Marketing_Assets/02_Letterhead/NCRDeal_Letterhead_A4_Preview.png" style="width:82mm;box-shadow:0 2mm 5mm rgba(0,0,0,.15)"><div class="lab">Letterhead · A4</div></div>
<div><img src="{IMG}/05_Marketing_Assets/03_Email_Signature/NCRDeal_Email_Signature_Preview.png" style="width:72mm;border:0.2mm solid #E3E0D6"><div class="lab">Email signature · HTML</div>
<p class="muted" style="margin-top:5mm;font-size:8pt">Print on 350–400 gsm matte card for business cards and 100 gsm uncoated paper for letterheads. Optional upgrade: gold foil for the roofline on the card front.</p></div></div></div>''', '', 'Stationery')

# 24 library
P(f'''<div class="in" style="display:grid;grid-template-columns:1fr 1fr;gap:14mm"><div><div class="sec">22 · Asset library</div><h2>Where to <em>find everything</em></h2><div class="rule"></div>
<p>All files ship in the <b>NCRDeal_Brand_Library</b> folder. Logos are supplied as outlined SVG and PDF (vector, scalable to any size) plus transparent PNGs from 500 to 4000 px.</p>
<p style="margin-top:3mm">Editable templates are HTML files that use the bundled fonts: open one in Chrome, edit the text and export.</p></div>
<div style="font-family:ui-monospace,Menlo,monospace;font-size:8.5pt;line-height:1.9;background:{CR};border-radius:3mm;padding:6mm 7mm;color:{D}">
NCRDeal_Brand_Library/<br>├─ 01_Brand_Book<br>├─ 02_Logo_Package<br>│&nbsp;&nbsp;├─ SVG · PDF_Vector · PNG_Transparent<br>│&nbsp;&nbsp;├─ PNG_With_Background · App_Icon · Favicon<br>├─ 03_Social_Media_Kit (10 platforms)<br>├─ 04_Social_Banner_Collection<br>├─ 05_Marketing_Assets<br>├─ 06_Brand_Reference_Sheet<br>└─ 07_Editable_Templates</div></div>''', 'cream', 'Library')

# 25 back cover
P(f'''<div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center">{L_("stacked", "reverse", w=260)}
<div style="margin-top:10mm;font-size:9pt;letter-spacing:.3em;color:{G}">NCRDEAL.COM</div></div>''', 'dark')

html = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>NCR Deal Brand Book</title><style>{BASE_CSS}{css}</style></head><body>{"".join(pages)}</body></html>')

r = Renderer()
r.pdf(html, f'{BOOK}/NCRDeal_Brand_Book.pdf', 'brand_book', '297mm', '210mm')

# ---------- reference sheet (1 page A4 landscape + PNG) ----------
sheet_sw = ''.join(
    f'<div style="flex:1"><div style="height:60mm;background:{hx};border-radius:3mm;{"border:0.3mm solid #E3E0D6" if hx==CR else ""}"></div>'
    f'<div class="serif" style="font-size:14pt;font-weight:600;margin-top:2mm;color:{D}">{nm}</div><div style="font-size:8pt;line-height:1.7">HEX {hx}<br>RGB {" · ".join(map(str, rgb(hx)))}<br>CMYK {" · ".join(map(str, cmyk(hx)))}</div></div>'
    for nm, hx, _ in PALETTE)
sheet = (f'<!doctype html><html><head><meta charset="utf-8"><title>NCR Deal reference sheet</title><style>{BASE_CSS}{css}</style></head><body>'
         f'<section class="pg"><div class="in"><div style="display:flex;justify-content:space-between;align-items:center">{L_("horizontal", "color", h=58)}<div class="sec">Brand reference sheet</div></div>'
         f'<div style="display:flex;gap:5mm;margin-top:12mm">{sheet_sw}</div>'
         f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8mm;margin-top:10mm">'
         f'<div><div class="lab" style="margin:0 0 1mm">Headings</div><div class="serif" style="font-size:26pt;font-weight:600;color:{D}">Cormorant <em style="color:{M}">Garamond</em></div><p class="muted">SemiBold 600 · Italic for emphasis</p></div>'
         f'<div><div class="lab" style="margin:0 0 1mm">Subheadings &amp; UI</div><div style="font-size:21pt;font-weight:700;color:{D}">Plus Jakarta Sans</div><p class="muted">SemiBold 600 · Bold 700 · ExtraBold 800 (logo)</p></div>'
         f'<div><div class="lab" style="margin:0 0 1mm">Body</div><div style="font-size:18pt;color:{D}">Plus Jakarta Sans Regular</div><p class="muted">400 / 500 · line height 1.5–1.6</p></div></div>'
         f'<p class="muted" style="margin-top:8mm;font-size:8pt">Tagline: Delhi NCR Real Estate · Personality: premium, trustworthy, modern, professional, elegant, reliable · ncrdeal.com</p></div></section></body></html>')
REF = f'{LIB}/06_Brand_Reference_Sheet'
r.pdf(sheet, f'{REF}/NCRDeal_Colour_and_Typography_Reference.pdf', 'reference_sheet', '297mm', '210mm')
pg = r.b.new_page(viewport={'width': 1123, 'height': 794}, device_scale_factor=2)
pg.goto('file://' + f'{HTML_DIR}/reference_sheet.html')
pg.evaluate('document.fonts.ready')
pg.screenshot(path=f'{REF}/NCRDeal_Colour_and_Typography_Reference.png', clip={'x': 0, 'y': 0, 'width': 1123, 'height': 794})
pg.close()
r.close()
print('book pages', n[0])
