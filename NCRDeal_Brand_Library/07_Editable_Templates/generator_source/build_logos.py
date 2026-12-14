import os, subprocess, json
from brand import logo_svg, app_icon_svg, C

OUT = '/home/claude/NCRDeal_Brand_Library/02_Logo_Package'
LAYOUTS = [
    ('horizontal', True, 'Primary_Horizontal'),
    ('horizontal', False, 'Horizontal_NoTagline'),
    ('stacked', True, 'Stacked_Vertical'),
    ('stacked', False, 'Stacked_NoTagline'),
    ('icon', False, 'Icon_Only'),
    ('wordmark', True, 'Wordmark'),
]
SCHEMES = [
    ('color', 'FullColour_ForLightBG'),
    ('reverse', 'Reverse_Gold_ForDarkBG'),
    ('mono-white', 'White_ForDarkBG'),
    ('mono-green', 'Mono_DeepGreen_ForLightBG'),
    ('mono-black', 'Mono_Black'),
]
BG = {'color': C['cream'], 'reverse': C['deep'], 'mono-white': C['deep'], 'mono-green': C['cream'], 'mono-black': '#FFFFFF'}


def run(*a):
    subprocess.run(a, check=True)


for d in ['SVG', 'PDF_Vector', 'PNG_Transparent', 'PNG_With_Background', 'App_Icon', 'Favicon']:
    os.makedirs(f'{OUT}/{d}', exist_ok=True)

for lay, tag, lname in LAYOUTS:
    for sch, sname in SCHEMES:
        base = f'NCRDeal_{lname}_{sname}'
        svg, (w, h) = logo_svg(lay, sch, tag, pad=0)
        p = f'{OUT}/SVG/{base}.svg'
        open(p, 'w').write(svg)
        run('rsvg-convert', '-f', 'pdf', p, '-o', f'{OUT}/PDF_Vector/{base}.pdf')
        widths = [500, 1000, 2000] + ([4000] if lname.startswith('Primary') else [])
        if lay == 'icon':
            widths = [256, 512, 1024, 2048]
        for wd in widths:
            os.makedirs(f'{OUT}/PNG_Transparent/{lname}', exist_ok=True)
            run('rsvg-convert', '-w', str(wd), p, '-o', f'{OUT}/PNG_Transparent/{lname}/{base}_{wd}px.png')
        # with background, padded = clear space
        pad = 0.25 * min(w, h) if lay != 'icon' else 18
        svgb, _ = logo_svg(lay, sch, tag, pad=pad, bg=BG[sch])
        tmp = f'/tmp/{base}_bg.svg'
        open(tmp, 'w').write(svgb)
        os.makedirs(f'{OUT}/PNG_With_Background/{lname}', exist_ok=True)
        run('rsvg-convert', '-w', '2000' if lay != 'icon' else '1024', tmp, '-o', f'{OUT}/PNG_With_Background/{lname}/{base}_on_bg.png')

# App icons
icons = {
    'NCRDeal_AppIcon_Rounded_1024.svg': app_icon_svg(1024),
    'NCRDeal_AppIcon_Square_iOS_1024.svg': app_icon_svg(1024, radius_ratio=0),
    'NCRDeal_AppIcon_Circle_1024.svg': app_icon_svg(1024, circle=True),
    'NCRDeal_AppIcon_Cream_Rounded_1024.svg': app_icon_svg(1024, bg=C['cream'], scheme='color'),
}
for n, s in icons.items():
    p = f'{OUT}/App_Icon/{n}'
    open(p, 'w').write(s)
    for sz in [1024, 512, 192, 180, 120]:
        run('rsvg-convert', '-w', str(sz), p, '-o', p.replace('_1024.svg', f'_{sz}px.png'))

# Favicons (simplified mark: no door, heavier roof)
F = f'{OUT}/Favicon'
fav = app_icon_svg(512, radius_ratio=0.2, simple=True)
open(f'{F}/favicon.svg', 'w').write(fav)
for sz in [16, 32, 48, 180, 192, 512]:
    run('rsvg-convert', '-w', str(sz), f'{F}/favicon.svg', '-o', f'{F}/favicon-{sz}x{sz}.png')
os.rename(f'{F}/favicon-180x180.png', f'{F}/apple-touch-icon.png')
os.rename(f'{F}/favicon-192x192.png', f'{F}/android-chrome-192x192.png')
os.rename(f'{F}/favicon-512x512.png', f'{F}/android-chrome-512x512.png')
run('convert', f'{F}/favicon-16x16.png', f'{F}/favicon-32x32.png', f'{F}/favicon-48x48.png', f'{F}/favicon.ico')
json.dump({"name": "NCR Deal", "short_name": "NCRDeal", "icons": [
    {"src": "/android-chrome-192x192.png", "sizes": "192x192", "type": "image/png"},
    {"src": "/android-chrome-512x512.png", "sizes": "512x512", "type": "image/png"}],
    "theme_color": "#0A3B35", "background_color": "#FAF7F0", "display": "standalone"},
    open(f'{F}/site.webmanifest', 'w'), indent=2)
open(f'{F}/HTML_head_snippet.txt', 'w').write('''<!-- NCR Deal favicons: copy all files to your site root, then paste in <head> -->
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">
<link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<meta name="theme-color" content="#0A3B35">
''')
print('done')
