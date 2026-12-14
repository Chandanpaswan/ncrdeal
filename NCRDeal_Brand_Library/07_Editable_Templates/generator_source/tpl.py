"""HTML templates + headless-Chrome renderer for NCR Deal assets."""
import os, re
from brand import logo_svg, mark, app_icon_svg, C
from illus import ART, pattern_css

LIB = '/home/claude/NCRDeal_Brand_Library'
TPL = f'{LIB}/07_Editable_Templates'
HTML_DIR = f'{TPL}/html'
FONT_REL = '../fonts'

FONT_FACES = ''.join(
    f"@font-face{{font-family:'{fam}';src:url('{FONT_REL}/{file}-latin-{w}-{st}.ttf');font-weight:{w};font-style:{st}}}"
    for fam, file in [('Plus Jakarta Sans', 'plus-jakarta-sans'), ('Cormorant Garamond', 'cormorant-garamond')]
    for w in ([400, 500, 600, 700, 800] if 'jakarta' in file else [400, 500, 600, 700])
    for st in ['normal', 'italic']
)

BASE_CSS = FONT_FACES + '''
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:transparent}
body{font-family:'Plus Jakarta Sans',sans-serif;-webkit-font-smoothing:antialiased;text-rendering:geometricPrecision}
.serif{font-family:'Cormorant Garamond',serif}
.art svg{width:100%;height:100%;display:block}
'''


def logo(layout='horizontal', scheme='color', height=None, width=None, tagline=True):
    svg, (w, h) = logo_svg(layout, scheme, tagline)
    if height:
        width = w / h * height
    elif width:
        height = h / w * width
    return re.sub(r'width="[\d.]+" height="[\d.]+"', f'width="{width:.1f}" height="{height:.1f}"', svg, count=1)


def mark_svg(scheme='reverse', height=80, simple=False, uid='mk'):
    s = height / 80
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{64*s:.1f}" height="{height}" viewBox="0 0 64 80">{mark(scheme, uid=uid, simple=simple)}</svg>'


def page(w, h, body, extra_css='', title='NCR Deal'):
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title}</title>'
            f'<style>{BASE_CSS}body{{width:{w}px;height:{h}px;overflow:hidden}}{extra_css}</style></head>'
            f'<body>{body}</body></html>')


def theme(dark):
    if dark:
        return dict(bg=C['deep'], fg=C['cream'], em=C['gold'], eyebrow=C['gold'], sub='#C9D2C9', cta_bg=C['gold'], cta_fg=C['deep'],
                    rule=C['gold'], scheme='reverse', pat=pattern_css(True))
    return dict(bg=C['cream'], fg=C['deep'], em=C['mod'], eyebrow=C['mod'], sub='#3E5C54', cta_bg=C['deep'], cta_fg=C['cream'],
                rule=C['mod'], scheme='color', pat=pattern_css(False))


def hero(w, h, eyebrow, title, sub='', cta='Explore at ncrdeal.com', art='skyline', dark=True, badge=None,
         footer='ncrdeal.com', show_logo=True, art_kw=None, left_frac=0.28):
    """Adaptive hero creative: landscape, square, portrait and strip layouts."""
    t = theme(dark)
    R = w / h
    u = min(w, h) / 100
    art_svg = ART[art](dark=dark, **(art_kw or {})) if art else ''
    frame = f'position:absolute;inset:{2.4*u:.1f}px;border:{max(1,u*0.12):.1f}px solid {t["rule"]};opacity:.45;pointer-events:none'
    badge_html = ''
    if badge:
        badge_html = (f'<div style="display:inline-block;background:{t["em"]};color:{t["bg"]};font-weight:700;letter-spacing:.14em;'
                      f'text-transform:uppercase;font-size:{max(11,1.9*u):.1f}px;padding:{0.9*u:.1f}px {1.8*u:.1f}px;border-radius:999px;margin-bottom:{2.2*u:.1f}px">{badge}</div>')

    def text_block(ts, align='left', maxw='100%'):
        eb = f'<div style="color:{t["eyebrow"]};font-weight:600;letter-spacing:.28em;text-transform:uppercase;font-size:{max(ts*0.22, u*2.0):.1f}px;margin-bottom:{ts*0.28:.1f}px">{eyebrow}</div>' if eyebrow else ''
        sb = f'<p style="color:{t["sub"]};font-size:{max(ts*0.32, u*2.9):.1f}px;line-height:1.45;margin-top:{ts*0.3:.1f}px;max-width:{maxw}">{sub}</p>' if sub else ''
        cb = (f'<div style="display:inline-block;margin-top:{ts*0.42:.1f}px;background:{t["cta_bg"]};color:{t["cta_fg"]};font-weight:700;'
              f'font-size:{max(ts*0.25, u*2.4):.1f}px;letter-spacing:.04em;padding:{ts*0.19:.1f}px {ts*0.4:.1f}px;border-radius:999px">{cta}</div>') if cta else ''
        return (f'<div style="text-align:{align}">{badge_html}{eb}<h1 class="serif" style="color:{t["fg"]};font-weight:600;font-size:{ts:.1f}px;'
                f'line-height:1.02;letter-spacing:-.01em;max-width:{maxw}">{title}</h1>{sb}{cb}</div>')

    css = f'.root{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:{t["bg"]} {t["pat"]};background-size:{6*u:.0f}px}} h1 em{{color:{t["em"]};font-style:italic}}'
    pad = 6 * u
    if R > 2.6:  # strip (LinkedIn cover, X header, personal banners)
        ts = min(h * 0.17, w * 0.04)
        body = (f'<div class="root"><div style="{frame}"></div>'
                f'<div class="art" style="position:absolute;right:0;bottom:0;width:{w*0.32:.0f}px;height:{h*0.88:.0f}px;-webkit-mask-image:linear-gradient(90deg,transparent,#000 35%)">{art_svg}</div>'
                f'<div style="position:absolute;left:{w*left_frac:.0f}px;top:50%;transform:translateY(-50%);width:{w*0.42:.0f}px">{text_block(ts)}</div>'
                f'</div>')
    elif R >= 1.45:  # landscape
        ts = min(h * 0.105, w * 0.055)
        lg = logo('horizontal', t['scheme'], height=h * 0.07, tagline=False) if show_logo else ''
        body = (f'<div class="root"><div style="{frame}"></div>'
                f'<div class="art" style="position:absolute;right:{pad*0.6:.0f}px;bottom:{2.4*u:.0f}px;width:{w*0.47:.0f}px;height:{h*0.74:.0f}px">{art_svg}</div>'
                f'<div style="position:absolute;left:{pad:.0f}px;top:{pad:.0f}px">{lg}</div>'
                f'<div style="position:absolute;left:{pad:.0f}px;top:52%;transform:translateY(-50%);width:{w*0.46:.0f}px">{text_block(ts)}</div>'
                f'<div style="position:absolute;left:{pad:.0f}px;bottom:{pad*0.85:.0f}px;color:{t["sub"]};font-size:{u*1.9:.1f}px;letter-spacing:.2em;font-weight:600;text-transform:uppercase">{footer}</div>'
                f'</div>')
    else:  # square / portrait
        ts = w * (0.088 if R > 0.9 else 0.1 if R > 0.7 else 0.108)
        lg = logo('horizontal', t['scheme'], height=w * 0.068, tagline=False) if show_logo else ''
        art_h = h * (0.34 if R > 0.9 else 0.40 if R > 0.7 else 0.42)
        top_pad = pad * (1 if R > 0.7 else 1.6)
        body = (f'<div class="root"><div style="{frame}"></div>'
                f'<div style="position:absolute;left:{pad:.0f}px;top:{top_pad:.0f}px">{lg}</div>'
                f'<div style="position:absolute;left:{pad:.0f}px;right:{pad:.0f}px;top:{top_pad + w*0.068 + (8 if R>0.7 else 18)*u:.0f}px">{text_block(ts, maxw="92%")}</div>'
                f'<div class="art" style="position:absolute;left:{pad*0.6:.0f}px;right:{pad*0.6:.0f}px;bottom:{2.4*u + (0 if R>0.7 else 4*u):.0f}px;height:{art_h:.0f}px">{art_svg}</div>'
                f'</div>')
    return page(w, h, body, css)


def profile_pic(size, circle_safe=True, bg=C['deep']):
    return app_icon_svg(size, radius_ratio=0, bg=bg)


class Renderer:
    def __init__(self):
        from playwright.sync_api import sync_playwright
        self._p = sync_playwright().start()
        self.b = self._p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--disable-gpu'])
        os.makedirs(HTML_DIR, exist_ok=True)

    def png(self, html, w, h, out, name, transparent=False, jpg=False):
        hp = f'{HTML_DIR}/{name}.html'
        open(hp, 'w').write(html)
        pg = self.b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=1)
        pg.goto('file://' + hp)
        pg.evaluate('document.fonts.ready')
        pg.wait_for_timeout(60)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        pg.screenshot(path=out, omit_background=transparent, type='jpeg' if jpg else 'png', quality=92 if jpg else None,
                      clip={'x': 0, 'y': 0, 'width': w, 'height': h})
        pg.close()

    def pdf(self, html, out, name, width, height):
        hp = f'{HTML_DIR}/{name}.html'
        open(hp, 'w').write(html)
        pg = self.b.new_page()
        pg.goto('file://' + hp)
        pg.evaluate('document.fonts.ready')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        pg.pdf(path=out, width=width, height=height, print_background=True, margin={'top': '0', 'right': '0', 'bottom': '0', 'left': '0'})
        pg.close()

    def close(self):
        self.b.close()
        self._p.stop()
