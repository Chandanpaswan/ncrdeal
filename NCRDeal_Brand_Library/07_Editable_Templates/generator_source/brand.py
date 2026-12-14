"""NCR Deal brand constants + vector logo builders (text outlined to paths)."""
import os
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen

FONTS = os.path.expanduser('~/.fonts')
C = dict(
    deep='#0A3B35', mod='#2A6151', laurel='#AAB7AA', cream='#FAF7F0', gold='#D8C2A4',
    white='#FFFFFF', black='#111111',
)
PALETTE = [
    ('Deep Bluish Green', '#0A3B35', 'Primary'),
    ('Moderate Green', '#2A6151', 'Secondary'),
    ('Laurel Green', '#AAB7AA', 'Support'),
    ('Light Cream', '#FAF7F0', 'Background'),
    ('Tuscan Gold', '#D8C2A4', 'Accent'),
]
TAGLINE = 'DELHI NCR REAL ESTATE'

_fonts = {}


def _font(weight, family='plus-jakarta-sans'):
    key = (family, weight)
    if key not in _fonts:
        path = f'{FONTS}/{family}-latin-{weight}-normal.ttf'
        data = open(path, 'rb').read()
        _fonts[key] = (TTFont(path), hb.Font(hb.Face(data)), data)
    return _fonts[key]


def text_path(text, size, weight=800, tracking=0.0, x=0.0, y=0.0, family='plus-jakarta-sans'):
    """Return (svg path d, advance width, bounds) for text with baseline at y."""
    tt, hbf, _ = _font(weight, family)
    upem = tt['head'].unitsPerEm
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hbf, buf, {'kern': True, 'liga': True})
    gs = tt.getGlyphSet()
    order = tt.getGlyphOrder()
    s = size / upem
    pen = SVGPathPen(gs)
    bp = BoundsPen(gs)
    cx = 0.0
    n = len(buf.glyph_infos)
    for i, (info, pos) in enumerate(zip(buf.glyph_infos, buf.glyph_positions)):
        name = order[info.codepoint]
        t = (s, 0, 0, -s, x + (cx + pos.x_offset) * s, y - pos.y_offset * s)
        gs[name].draw(TransformPen(pen, t))
        gs[name].draw(TransformPen(bp, t))
        cx += pos.x_advance
        if i < n - 1:
            cx += tracking / s
    return pen.getCommands(), cx * s, bp.bounds


def cap_height(size, weight=800, family='plus-jakarta-sans'):
    tt = _font(weight, family)[0]
    return tt['OS/2'].sCapHeight / tt['head'].unitsPerEm * size


PIN = 'M32 2C15.4 2 2 15.2 2 31.6C2 53 32 78 32 78S62 53 62 31.6C62 15.2 48.6 2 32 2Z'

# colour schemes for the mark + wordmark
SCHEMES = {
    'color':   dict(pin=C['deep'], house=C['cream'], door=C['deep'], roof=C['gold'], ncr=C['deep'], deal=C['mod'], tag=C['mod']),
    'reverse': dict(pin=C['gold'], house=C['deep'], door=C['gold'], roof=C['deep'], ncr=C['cream'], deal=C['gold'], tag=C['laurel']),
    'mono-black': dict(mono=C['black']),
    'mono-green': dict(mono=C['deep']),
    'mono-white': dict(mono=C['white']),
}


def mark(scheme='color', x=0, y=0, scale=1.0, simple=False, uid='m'):
    """The pin+house mark in a 64x80 box. simple=True drops the door (small sizes)."""
    sc = SCHEMES[scheme]
    g = f'<g transform="translate({x:.2f} {y:.2f}) scale({scale:.4f})">'
    if 'mono' in sc:
        col = sc['mono']
        door = '' if simple else '<rect x="29" y="37" width="6" height="10" fill="white"/>'
        sw = 7 if simple else 5
        g += (f'<mask id="{uid}" maskUnits="userSpaceOnUse" x="0" y="0" width="64" height="80">'
              f'<path d="{PIN}" fill="white"/>'
              f'<rect x="21" y="31" width="22" height="16" fill="black"/>{door}'
              f'<polyline points="15,34 32,18 49,34" fill="none" stroke="black" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'
              f'</mask><path d="{PIN}" fill="{col}" mask="url(#{uid})"/>')
    else:
        door = '' if simple else f'<rect x="29" y="37" width="6" height="10" fill="{sc["door"]}"/>'
        sw = 7 if simple else 5
        g += (f'<path d="{PIN}" fill="{sc["pin"]}"/>'
              f'<rect x="21" y="31" width="22" height="16" fill="{sc["house"]}"/>{door}'
              f'<polyline points="15,34 32,18 49,34" fill="none" stroke="{sc["roof"]}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>')
    return g + '</g>'


def _colors(scheme):
    sc = SCHEMES[scheme]
    if 'mono' in sc:
        return sc['mono'], sc['mono'], sc['mono']
    return sc['ncr'], sc['deal'], sc['tag']


def wordmark_paths(scheme, x, baseline, size, tagline=True, tag_gap=None):
    """'NCR' + 'Deal' (+ justified tagline). Returns (svg, width, bottom)."""
    ncr_c, deal_c, tag_c = _colors(scheme)
    tr = -0.025 * size
    d1, w1, _ = text_path('NCR', size, 800, tr, x, baseline)
    d2, w2, _ = text_path('Deal', size, 800, tr, x + w1 + tr, baseline)
    width = w1 + tr + w2
    svg = f'<path d="{d1}" fill="{ncr_c}"/><path d="{d2}" fill="{deal_c}"/>'
    bottom = baseline
    if tagline:
        tsize = size * 0.18
        _, tw0, _ = text_path(TAGLINE, tsize, 600, 0)
        n = len(TAGLINE)
        track = (width - tw0) / (n - 1)
        gap = tag_gap if tag_gap is not None else size * 0.36
        tb = baseline + gap
        d3, _, _ = text_path(TAGLINE, tsize, 600, track, x + size * 0.02, tb)
        svg += f'<path d="{d3}" fill="{tag_c}"/>'
        bottom = tb
    return svg, width, bottom


def logo_svg(layout='horizontal', scheme='color', tagline=True, pad=0, bg=None):
    """Full logo as a standalone SVG string. Units are arbitrary; viewBox fits content."""
    uid = f'k{layout}{scheme}{int(tagline)}'.replace('-', '')
    parts = []
    if layout == 'horizontal':
        mh = 80
        size = 62
        ch = cap_height(size)
        gap = 20
        tx = 64 + gap
        if tagline:
            top = 13
            base = top + ch
        else:
            base = 32 + ch / 2 - 2
        wm, ww, bottom = wordmark_paths(scheme, tx, base, size, tagline)
        parts.append(mark(scheme, 0, 0, 1, uid=uid))
        parts.append(wm)
        W, H = tx + ww, mh
    elif layout == 'stacked':
        size = 46
        ch = cap_height(size)
        _, ww, _ = text_path('NCR', size, 800)
        wm_probe, ww, _ = wordmark_paths(scheme, 0, 0, size, False)
        W = max(ww, 64)
        mx = (W - 64) / 2
        parts.append(mark(scheme, mx, 0, 1, uid=uid))
        base = 80 + 18 + ch
        wm, ww, bottom = wordmark_paths(scheme, (W - ww) / 2, base, size, tagline)
        parts.append(wm)
        H = bottom + (2 if tagline else 0)
    elif layout == 'icon':
        parts.append(mark(scheme, 0, 0, 1, uid=uid))
        W, H = 64, 80
    elif layout == 'wordmark':
        size = 62
        ch = cap_height(size)
        wm, ww, bottom = wordmark_paths(scheme, 0, ch, size, tagline)
        parts.append(wm)
        W, H = ww, bottom + 1 if tagline else ch
    else:
        raise ValueError(layout)
    p = pad
    vb = f'{-p:.2f} {-p:.2f} {W + 2 * p:.2f} {H + 2 * p:.2f}'
    bgr = f'<rect x="{-p}" y="{-p}" width="{W + 2 * p}" height="{H + 2 * p}" fill="{bg}"/>' if bg else ''
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" width="{W + 2 * p:.1f}" height="{H + 2 * p:.1f}">'
            f'<title>NCR Deal — Delhi NCR Real Estate</title>{bgr}{"".join(parts)}</svg>'), (W + 2 * p, H + 2 * p)


def app_icon_svg(size=1024, radius_ratio=0.225, bg=C['deep'], scheme='reverse', simple=False, circle=False):
    r = size * radius_ratio
    shape = (f'<circle cx="{size/2}" cy="{size/2}" r="{size/2}" fill="{bg}"/>' if circle
             else f'<rect width="{size}" height="{size}" rx="{r}" fill="{bg}"/>')
    mh = size * (0.62 if not circle else 0.56)
    sc = mh / 80
    mx = (size - 64 * sc) / 2
    my = (size - mh) / 2 + size * 0.01
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">'
            f'{shape}{mark(scheme, mx, my, sc, simple=simple, uid="ai")}</svg>')
