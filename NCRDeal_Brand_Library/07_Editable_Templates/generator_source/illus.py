"""Architectural vector illustrations in brand colours (stand-ins for photography)."""
import random

DEEP, MOD, LAUREL, CREAM, GOLD = '#0A3B35', '#2A6151', '#AAB7AA', '#FAF7F0', '#D8C2A4'


def _pal(dark):
    if dark:
        return dict(back=MOD, back_op=0.45, mid=MOD, front='#12483F', win=GOLD, win_off='#1E5A4C', line=GOLD, fill='#0F443D', glass='#1B5446')
    return dict(back=LAUREL, back_op=0.55, mid=LAUREL, front=MOD, win=CREAM, win_off='#3A7563', line=DEEP, fill='#EFE9DD', glass='#DCE2D9')


def skyline(dark=True, seed=7, density=1.0):
    """Delhi NCR style skyline of residential & glass towers. viewBox 1000x400, bottom-anchored."""
    p = _pal(dark)
    r = random.Random(seed)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 400" preserveAspectRatio="xMidYMax slice">']
    # back layer
    x = -10
    while x < 1010:
        w = r.uniform(34, 70)
        h = r.uniform(120, 300)
        out.append(f'<rect x="{x:.1f}" y="{400-h:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{p["back"]}" opacity="{p["back_op"]}"/>')
        x += w + r.uniform(4, 16)
    # front layer with windows
    x = -6
    while x < 1006:
        w = r.uniform(46, 96) / density
        h = r.uniform(90, 250)
        top = 400 - h
        kind = r.random()
        out.append(f'<rect x="{x:.1f}" y="{top:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{p["front"]}"/>')
        if kind < 0.3:  # stepped crown
            out.append(f'<rect x="{x+w*0.2:.1f}" y="{top-14:.1f}" width="{w*0.6:.1f}" height="14" fill="{p["front"]}"/>')
        cols = max(2, int(w // 14))
        rows = int(h // 16)
        cw = w / cols
        for i in range(cols):
            for j in range(1, rows):
                lit = r.random() < 0.28
                out.append(f'<rect x="{x+i*cw+cw*0.28:.1f}" y="{top+j*16-8:.1f}" width="{cw*0.44:.1f}" height="7" fill="{p["win"] if lit else p["win_off"]}" opacity="{0.95 if lit else 0.7}"/>')
        x += w + r.uniform(6, 20)
    out.append(f'<rect x="0" y="398" width="1000" height="2" fill="{p["line"]}" opacity="0.8"/>')
    out.append('</svg>')
    return ''.join(out)


def villa(dark=True):
    """Modern two-storey villa, line art. viewBox 520x300, bottom-anchored."""
    p = _pal(dark)
    L = p['line']
    g = p['glass']
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 300" preserveAspectRatio="xMidYMax meet">
<g fill="none" stroke="{L}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round">
<rect x="70" y="150" width="300" height="140" fill="{p['fill']}"/>
<rect x="190" y="70" width="230" height="80" fill="{p['fill']}"/>
<line x1="170" y1="70" x2="440" y2="70" stroke-width="5"/>
<line x1="50" y1="150" x2="390" y2="150" stroke-width="5"/>
<rect x="210" y="88" width="120" height="50" fill="{g}"/>
<line x1="250" y1="88" x2="250" y2="138"/><line x1="290" y1="88" x2="290" y2="138"/>
<rect x="345" y="88" width="58" height="50" fill="{g}"/>
<rect x="90" y="175" width="150" height="100" fill="{g}"/>
<line x1="140" y1="175" x2="140" y2="275"/><line x1="190" y1="175" x2="190" y2="275"/>
<rect x="265" y="190" width="45" height="100" fill="{g}"/><circle cx="302" cy="242" r="2.5" fill="{L}"/>
<rect x="330" y="175" width="25" height="60"/>
<rect x="370" y="210" width="80" height="80" fill="{p['fill']}"/>
<line x1="370" y1="232" x2="450" y2="232"/><line x1="370" y1="254" x2="450" y2="254"/><line x1="370" y1="276" x2="450" y2="276"/>
<line x1="20" y1="290" x2="500" y2="290" stroke-width="2.6"/>
<path d="M470 290V215"/><circle cx="470" cy="200" r="26" fill="{p['fill']}"/><circle cx="455" cy="214" r="15" fill="{p['fill']}"/>
<path d="M36 290V240"/><ellipse cx="36" cy="228" rx="16" ry="24" fill="{p['fill']}"/>
</g></svg>'''


def tower(dark=True, badge=False):
    """Commercial glass towers. viewBox 360x460, bottom-anchored."""
    p = _pal(dark)
    L = p['line']
    fins = ''.join(f'<line x1="{140+i*16}" y1="{40+i*0}" x2="{140+i*16}" y2="450" stroke="{L}" stroke-width="1.2" opacity="0.7"/>' for i in range(1, 8))
    floors = ''.join(f'<line x1="140" y1="{60+j*24}" x2="268" y2="{60+j*24}" stroke="{L}" stroke-width="0.8" opacity="0.45"/>' for j in range(16))
    floors2 = ''.join(f'<line x1="40" y1="{170+j*22}" x2="130" y2="{170+j*22}" stroke="{L}" stroke-width="0.8" opacity="0.45"/>' for j in range(13))
    floors3 = ''.join(f'<line x1="278" y1="{230+j*20}" x2="340" y2="{230+j*20}" stroke="{L}" stroke-width="0.8" opacity="0.45"/>' for j in range(11))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 460" preserveAspectRatio="xMidYMax meet">
<g stroke-linejoin="round">
<polygon points="40,150 130,130 130,450 40,450" fill="{p['glass']}" stroke="{L}" stroke-width="2"/>{floors2}
<polygon points="278,215 340,205 340,450 278,450" fill="{p['glass']}" stroke="{L}" stroke-width="2"/>{floors3}
<polygon points="140,40 268,20 268,450 140,450" fill="{p['fill']}" stroke="{L}" stroke-width="2.4"/>
<polygon points="140,40 268,20 268,30 140,50" fill="{L}"/>
{fins}{floors}
<rect x="182" y="410" width="44" height="40" fill="{p['glass']}" stroke="{L}" stroke-width="2"/>
<line x1="10" y1="450" x2="350" y2="450" stroke="{L}" stroke-width="2.6"/>
</g></svg>'''


def apartments(dark=True):
    """Residential mid-rise blocks with balconies. viewBox 480x320."""
    p = _pal(dark)
    L = p['line']
    els = []
    for bx, by, bw, rows in [(40, 70, 170, 9), (230, 120, 210, 7)]:
        els.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{310-by}" fill="{p["fill"]}" stroke="{L}" stroke-width="2.2"/>')
        rh = (310 - by - 20) / rows
        cols = 3 if bw < 200 else 4
        cw = bw / cols
        for j in range(rows):
            for i in range(cols):
                x = bx + i * cw + 8
                y = by + 12 + j * rh
                els.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cw-16:.1f}" height="{rh*0.55:.1f}" fill="{p["glass"]}" stroke="{L}" stroke-width="1.1"/>')
                els.append(f'<line x1="{x-3:.1f}" y1="{y+rh*0.72:.1f}" x2="{x+cw-13:.1f}" y2="{y+rh*0.72:.1f}" stroke="{L}" stroke-width="2"/>')
    els.append(f'<line x1="10" y1="310" x2="470" y2="310" stroke="{L}" stroke-width="2.6"/>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 320" preserveAspectRatio="xMidYMax meet">{"".join(els)}</svg>'


def floorplan(dark=True, pin=True):
    """Floor plan line drawing with a location pin. viewBox 360x260."""
    p = _pal(dark)
    L = p['line']
    pin_svg = ''
    if pin:
        pin_svg = (f'<g transform="translate(232 54) scale(0.9)"><path d="M32 2C15.4 2 2 15.2 2 31.6C2 53 32 78 32 78S62 53 62 31.6C62 15.2 48.6 2 32 2Z" fill="{GOLD if dark else DEEP}"/>'
                   f'<rect x="21" y="31" width="22" height="16" fill="{DEEP if dark else CREAM}"/>'
                   f'<polyline points="15,34 32,18 49,34" fill="none" stroke="{DEEP if dark else GOLD}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></g>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 260" preserveAspectRatio="xMidYMid meet">
<g fill="none" stroke="{L}" stroke-linecap="square">
<rect x="20" y="20" width="320" height="220" stroke-width="6" fill="{p['fill']}"/>
<path d="M150 20V110M20 110H95M125 110H210M240 110H340M210 110V240M150 160V240M20 160H60M90 160H150" stroke-width="4"/>
<path d="M95 110A30 30 0 0 1 125 80M60 160A30 30 0 0 0 90 190M210 140A30 30 0 0 0 240 110" stroke-width="1.4" stroke-dasharray="3 3"/>
<rect x="40" y="40" width="70" height="50" stroke-width="1.4"/><rect x="40" y="40" width="70" height="14" stroke-width="1.4"/>
<rect x="250" y="160" width="70" height="60" rx="6" stroke-width="1.4"/>
<circle cx="180" cy="200" r="16" stroke-width="1.4"/>
<path d="M165 40h40v30h-40z" stroke-width="1.4"/>
</g>{pin_svg}</svg>'''


def chart(dark=True):
    """Rising bars + arrow for investment. viewBox 360x260."""
    p = _pal(dark)
    L = p['line']
    bars = ''.join(f'<rect x="{40+i*56}" y="{230-h}" width="34" height="{h}" fill="{p["glass"] if i < 4 else L}" stroke="{L}" stroke-width="2"/>' for i, h in enumerate([50, 80, 105, 140, 185]))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 260" preserveAspectRatio="xMidYMax meet">{bars}
<polyline points="40,170 110,140 170,118 230,80 310,30" fill="none" stroke="{L}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
<polyline points="288,28 312,28 312,52" fill="none" stroke="{L}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
<line x1="20" y1="230" x2="340" y2="230" stroke="{L}" stroke-width="2.6"/></svg>'''


ART = dict(skyline=skyline, villa=villa, tower=tower, apartments=apartments, floorplan=floorplan, chart=chart)


def pattern_css(dark=True, size=64):
    """Subtle roofline chevron pattern as a CSS background (data URI svg)."""
    col = '%23D8C2A4' if dark else '%230A3B35'
    op = 0.07 if dark else 0.06
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='{size}' height='{size}' viewBox='0 0 64 64'>"
           f"<polyline points='16,40 32,26 48,40' fill='none' stroke='{col}' stroke-opacity='{op}' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/></svg>")
    import base64
    svg = svg.replace('%23', '#')
    return 'url(data:image/svg+xml;base64,' + base64.b64encode(svg.encode()).decode() + ')'
