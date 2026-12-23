"""Draw the README art from data: animated hero (dark + light), category icons and buttons.

Faces are the official Grok Bot shapes and colours from data/grok-bots.json, same as grokbots.trade.
Text in the hero is drawn as outlines (GitHub serves SVG with a CSP that blocks embedded fonts).
Run: python scripts/make_art.py   (needs: pip install fonttools brotli)
"""
import base64, json, math, random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
A = ROOT / 'assets'
SH = json.load(open(A / 'shapes.json', encoding='utf-8'))
BOTS = json.load(open(ROOT / 'data/grok-bots.json', encoding='utf-8'))['bots']
TOOLS = json.load(open(ROOT / 'data/tools.json', encoding='utf-8'))['tools']
PROMPTS = json.load(open(ROOT / 'data/prompts.json', encoding='utf-8'))['prompts']
GRAVE = json.load(open(ROOT / 'data/graveyard.json', encoding='utf-8'))['entries']
LOGO = {k: (A / 'logos' / f'{k}.svg').read_text(encoding='utf-8') for k in ['grok', 'claude', 'openai', 'googlegemini', 'x', 'telegram']}

THEME = {
    'dark': dict(bg='#0a0a0a', fg='#f3f3f1', fg2='#a6a6a2', fg3='#5d5d59', line='rgba(255,255,255,.10)', eye='#0b0b0b', black='#f3f3f1', btn='#0a0a0a'),
    'light': dict(bg='#f3f3f1', fg='#0a0a0a', fg2='#4a4a46', fg3='#8f8f8a', line='rgba(0,0,0,.10)', eye='#0b0b0b', black='#0a0a0a', btn='#ffffff'),
}

_FONTS = {}

def _font(name, wght):
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont
    if (name, wght) not in _FONTS:
        _FONTS[(name, wght)] = instantiateVariableFont(TTFont(A / 'fonts' / f'{name}.woff2'), {'wght': wght})
    return _FONTS[(name, wght)]

def outline(txt, x, y, size, fill, name='host-grotesk', wght=400, ls=0.0):
    """Text as one SVG path, with the font's kerning pairs ignored. Returns (svg, width)."""
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    f = _font(name, wght)
    gs, cmap, hmtx = f.getGlyphSet(), f.getBestCmap(), f['hmtx']
    k = size / f['head'].unitsPerEm
    pen = SVGPathPen(gs, ntos=lambda v: f'{v:.1f}'.rstrip('0').rstrip('.'))
    cx = 0.0
    for ch in txt:
        g = cmap.get(ord(ch), 'space')
        gs[g].draw(TransformPen(pen, (k, 0, 0, -k, x + cx, y)))
        cx += hmtx[g][0] * k + ls
    return f'<path fill="{fill}" d="{pen.getCommands()}"/>', cx - ls

def path_of(svg):
    import re
    return re.findall(r' d="([^"]+)"', svg)

def logo(name, x, y, size, fill):
    ps = ''.join(f'<path d="{d}"/>' for d in path_of(LOGO[name]))
    return f'<g transform="translate({x} {y}) scale({size / 24})" fill="{fill}">{ps}</g>'

def face(b, x, y, size, th, i, rnd):
    sh = SH[b['shape']]
    col = b['color'] or '#777777'
    r, g, b_ = (int(col[i:i + 2], 16) / 255 for i in (1, 3, 5))
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b_
    eye = th['eye']
    if lum < 0.08 or lum > 0.85:  # black and white coats flip with the theme
        col = th['black']
        if th['black'] == '#0a0a0a': eye = '#f3f3f1'
    s = size / 100
    eyes = ''.join(f'<path d="{e}"/>' for e in sh['e'])
    bob = 5.5 + rnd.random() * 4
    blink = 4 + rnd.random() * 5
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})"><g class="bob" style="animation-duration:{bob:.1f}s;animation-delay:-{rnd.random() * bob:.1f}s">'
            f'<path fill="{col}" d="{sh["h"]}"/><g class="lk"><g class="bl" fill="{eye}" style="animation-duration:{blink:.1f}s;animation-delay:-{rnd.random() * blink:.1f}s">{eyes}</g></g></g></g>')

# other AI agents in the same field: official Simple Icons marks on brand-colour tiles, plus Clawd,
# the Claude Code mascot, drawn from the block characters Claude Code prints on start.
AGENTS = [('claude', 'D97757'), ('anthropic', '191919'), ('openai', '000000'), ('googlegemini', '8E75B2'), ('cursor', '000000'),
          ('perplexity', '1FB8CD'), ('mistralai', 'FA520F'), ('meta', '0467DF'), ('ollama', '000000'), ('huggingface', 'FFD21E'),
          ('deepseek', '5786FE'), ('githubcopilot', '000000'), ('qwen', '6950EF'), ('windsurf', '0B100F'), ('openrouter', '94A3B8')]
AGENT_PATH = {k: path_of((A / 'logos/agents' / f'{k}.svg').read_text(encoding='utf-8'))[0] for k, _ in AGENTS}
CLAWD = [' ▐▛███▜▌', '▝▜█████▛▘', '  ▘▘ ▝▝']
QUAD = {' ': '', '█': 'abcd', '▐': 'bd', '▌': 'ac', '▛': 'abc', '▜': 'abd', '▝': 'b', '▘': 'a', '▖': 'c', '▗': 'd'}

def _sway(rnd):
    # about half of the marks rock a few degrees, each at its own pace
    if rnd.random() < 0.55:
        d = 6 + rnd.random() * 5
        return f' class="sw" style="animation-duration:{d:.1f}s;animation-delay:-{rnd.random() * d:.1f}s"'
    return ''

def _angle(rnd):
    return (rnd.random() * 2 - 1) ** 1 * 25  # natural spread, -25 to +25 degrees

def clawd(cx, cy, size, rnd):
    # each character cell is 1 wide and 2 tall, split into 4 quadrants a b / c d
    rects = ''
    for row, line in enumerate(CLAWD):
        for col, ch in enumerate(line):
            for q in QUAD[ch]:
                qx = col + (0.5 if q in 'bd' else 0); qy = row * 2 + (1 if q in 'cd' else 0)
                rects += f'<rect x="{qx}" y="{qy}" width="0.56" height="1.06"/>'
    k = size / 9
    bob = 5.5 + rnd.random() * 4
    return (f'<g transform="translate({cx:.1f} {cy:.1f}) rotate({_angle(rnd):.1f})"><g class="bob" style="animation-duration:{bob:.1f}s;animation-delay:-{rnd.random() * bob:.1f}s">'
            f'<g filter="url(#glow)"><g{_sway(rnd)}><g transform="scale({k:.3f}) translate(-4.5 -3)" fill="#D97757" shape-rendering="crispEdges">{rects}</g></g></g></g></g>')

def agent_mark(name, hexcol, cx, cy, size, th, rnd):
    col = '#' + hexcol
    r, g, b_ = (int(col[i:i + 2], 16) / 255 for i in (1, 3, 5))
    if 0.2126 * r + 0.7152 * g + 0.0722 * b_ < 0.12: col = th['fg']  # dark marks: white on dark, black on light
    bob = 5.5 + rnd.random() * 4
    return (f'<g transform="translate({cx:.1f} {cy:.1f}) rotate({_angle(rnd):.1f})"><g class="bob" style="animation-duration:{bob:.1f}s;animation-delay:-{rnd.random() * bob:.1f}s">'
            f'<g filter="url(#glow)"><g{_sway(rnd)}><path transform="scale({size / 24:.3f}) translate(-12 -12)" fill="{col}" d="{AGENT_PATH[name]}"/></g></g></g></g>')

def place(rnd, n, box, rmin, rmax, avoid):
    pts = []
    tries = 0
    while len(pts) < n and tries < 40000:
        tries += 1
        r = rmin + (rmax - rmin) * rnd.random() ** 2.2
        x = box[0] + r + rnd.random() * (box[2] - box[0] - 2 * r)
        y = box[1] + r + rnd.random() * (box[3] - box[1] - 2 * r)
        if any(ax0 - r < x < ax1 + r and ay0 - r < y < ay1 + r for ax0, ay0, ax1, ay1 in avoid): continue
        if all(math.hypot(x - px, y - py) > r + pr + 7 for px, py, pr in pts): pts.append((x, y, r))
    return pts

def hero(mode):
    th = THEME[mode]
    rnd = random.Random(158)
    W, H = 1280, 640
    pts = place(rnd, 110, (520, -10, 1300, 650), 15, 44, [])
    order = sorted(range(len(BOTS)), key=lambda i: rnd.random())
    # ~30% of the field: other agents, spread evenly; Grok Bots stay the majority
    rnd2 = random.Random(2026)
    slots = [i for i in sorted(range(len(pts)), key=lambda i: rnd2.random()) if 15 < pts[i][2] < 45 and pts[i][0] > 640][:33]
    big = sorted(slots, key=lambda i: -pts[i][2])[:2]
    slots = big + [i for i in slots if i not in big]
    pick = {i: k for k, i in enumerate(slots)}
    faces = ''
    for i, (x, y, r) in enumerate(pts):
        if i in pick:
            k = pick[i]
            if k in (0, 1): faces += clawd(x, y, 2 * r * 1.05, rnd2)
            else:
                name, hx = AGENTS[k % len(AGENTS)]
                faces += agent_mark(name, hx, x, y, 2 * r * 0.86, th, rnd2)
        else:
            faces += face(BOTS[order[i % len(BOTS)]], x - r, y - r, 2 * r, th, i, rnd)
    n_tools = len(TOOLS); n_bots = len(BOTS); n_prompts = len(PROMPTS)
    stats = [(str(n_bots), 'Grok Bots'), (str(n_tools), 'open-source tools'), (str(n_prompts), 'desk prompts')]
    sx = 72; st = ''
    for num, lab in stats:
        st += f'<g class="num" data-n="{num}">' + outline(num, sx, 482, 40, th['fg'], wght=600, ls=-1.2)[0] + '</g>' + outline(lab, sx, 508, 14, th['fg2'], 'jetbrains-mono', 400)[0]
        sx += 168
    models = ''
    mx = 72
    for k, lab in [('grok', 'Grok'), ('claude', 'Claude'), ('openai', 'Codex'), ('googlegemini', 'Gemini')]:
        t, tw = outline(lab, mx + 28, 564, 18, th['fg'], wght=500)
        models += logo(k, mx, 548, 20, th['fg']) + t
        mx += 28 + tw + 26
    mascot = (f'<g transform="translate(72 64) scale(1.05)"><path d="M32 3.5v9M32 51.5v9" stroke="{th["fg"]}" stroke-width="3.6" stroke-linecap="round"/>'
              f'<rect x="15" y="12.5" width="34" height="39" rx="13" fill="{th["fg"]}"/><g class="bl" style="animation-duration:5.2s" fill="{th["bg"]}">'
              f'<rect x="23.2" y="26" width="5.4" height="11.5" rx="2.7" transform="rotate(-24 25.9 31.75)"/><rect x="35.4" y="23.6" width="5.4" height="11.5" rx="2.7" transform="rotate(-24 38.1 29.35)"/></g></g>')
    css = f""".bob{{animation:bob ease-in-out infinite alternate}}
.bl{{transform-box:fill-box;transform-origin:center;animation:bl linear infinite}}
.lk{{animation:lk 9s cubic-bezier(.16,1,.3,1) infinite}}
@keyframes bob{{from{{transform:translateY(-3px)}}to{{transform:translateY(3px)}}}}
@keyframes bl{{0%,93%,100%{{transform:scaleY(1)}}96%{{transform:scaleY(.08)}}}}
@keyframes sw{{0%,100%{{transform:rotate(-5deg)}}50%{{transform:rotate(5deg)}}}}
.sw{{transform-box:fill-box;transform-origin:center;animation:sw ease-in-out infinite}}
@keyframes lk2{{0%,12%{{transform:translate(0,0)}}20%,46%{{transform:translate(-2px,1px)}}54%,70%{{transform:translate(1px,-1px)}}78%,100%{{transform:translate(0,0)}}}}
.lk2{{animation:lk2 9s cubic-bezier(.16,1,.3,1) infinite}}
@keyframes lk{{0%,12%{{transform:translate(0,0)}}20%,46%{{transform:translate(-9px,2px)}}54%,70%{{transform:translate(5px,-4px)}}78%,100%{{transform:translate(0,0)}}}}
@media (prefers-reduced-motion:reduce){{.bob,.bl,.lk,.lk2,.sw{{animation:none}}}}"""
    glow_op = '.55' if mode == 'dark' else '.35'
    glow = (f'<filter id="glow" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur in="SourceGraphic" stdDeviation="3" result="b"/>'
            f'<feComponentTransfer in="b" result="g"><feFuncA type="linear" slope="{glow_op}"/></feComponentTransfer>'
            f'<feMerge><feMergeNode in="g"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
    fade = glow + (f'<linearGradient id="fd" x1="0" x2="1" y1="0" y2="0"><stop offset=".40" stop-color="{th["bg"]}" stop-opacity="1"/>'
            f'<stop offset=".62" stop-color="{th["bg"]}" stop-opacity="0"/></linearGradient>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="AI Trading Desk: a full trading desk on any AI model, in one repo">
<defs><style>{css}</style>{fade}<clipPath id="c"><rect width="{W}" height="{H}" rx="24"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="{th['bg']}"/>
<g>{faces}</g><rect width="{W}" height="{H}" fill="url(#fd)"/>
{mascot}
{outline('AI Trading', 66, 262, 104, th['fg'], wght=600, ls=-3.2)[0]}
{outline('Desk', 66, 362, 104, th['fg'], wght=600, ls=-3.2)[0]}
{outline('A full trading desk on any AI model, in one repo.', 72, 412, 25, th['fg2'], wght=400, ls=-0.2)[0]}
{st}
<line x1="72" x2="560" y1="534" y2="534" stroke="{th['line']}"/>
{models}
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="24" fill="none" stroke="{th['line']}"/></g></svg>
"""

# category marks: one official Grok Bot shape per category, same look as the site's faces
CATS = {
    'bots': ('hex', '#00C972'), 'agents': ('squircle', '#1084FE'), 'prediction': ('gem', '#9159FE'), 'mcp': ('tablet', '#FF9800'),
    'skills': ('star', '#FF309B'), 'data': ('pebble', '#00BCA6'), 'safety': ('shield', '#FF263C'), 'prompts': ('cloud', '#f3f3f1'),
    'meme': ('blob', '#FF309B'), 'perps': ('hex', '#00C972'), 'pm': ('gem', '#9159FE'), 'news': ('teardrop', '#FF6700'),
    'risk': ('shield', '#FF263C'), 'desk': ('squircle', '#1084FE'), 'backtest': ('wedge', '#FF9800'), 'signals': ('tablet', '#00BCA6'),
    'graveyard': ('heart', '#777777'), 'levels': ('star', '#FF9800'),
}

def cat_icon(shape, col):
    sh = SH[shape]
    eyes = ''.join(f'<path fill="#0b0b0b" d="{e}"/>' for e in sh['e'])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-14 -14 128 128" width="40" height="40"><rect x="-14" y="-14" width="128" height="128" rx="30" fill="#141414"/>'
            f'<path fill="{col}" d="{sh["h"]}"/>{eyes}</svg>\n')

def button(label, mode, icon=None, img=None, accent=None, w=None):
    th = THEME[mode]
    pad = 22; gap = 10; isz = 20
    tw = outline(label, 0, 0, 16.5, '#000', wght=600)[1]
    w = w or int(pad * 2 + (isz + gap if (icon or img) else 0) + tw + 2)
    bg = accent or th['fg']; fg = th['bg'] if not accent else '#ffffff'
    if accent is None and mode == 'dark': bg, fg = '#f3f3f1', '#0a0a0a'
    if accent is None and mode == 'light': bg, fg = '#0a0a0a', '#f3f3f1'
    ic = ''
    if icon: ic = logo(icon, pad, 14, isz, fg)
    if img: ic = f'<image x="{pad}" y="14" width="{isz}" height="{isz}" href="data:image/png;base64,{img}" clip-path="url(#r)"/>'
    tx = pad + ((isz + gap) if (icon or img) else 0)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 48" width="{w}" height="48"><defs>'
            f'<clipPath id="r"><rect x="{pad}" y="14" width="{isz}" height="{isz}" rx="5"/></clipPath></defs>'
            f'<rect width="{w}" height="48" rx="24" fill="{bg}"/>{ic}'
            + outline(label, tx, 30.5, 16.5, fg, wght=600)[0] + '</svg>\n')

def ghost(label, mode, icon=None):
    th = THEME[mode]
    pad = 22; gap = 10; isz = 18
    tw = outline(label, 0, 0, 16.5, '#000', wght=500)[1]
    w = int(pad * 2 + (isz + gap if icon else 0) + tw + 2)
    ic = logo(icon, pad, 15, isz, th['fg']) if icon else ''
    tx = pad + ((isz + gap) if icon else 0)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 48" width="{w}" height="48"><defs></defs>'
            f'<rect x=".75" y=".75" width="{w - 1.5}" height="46.5" rx="23.25" fill="{th["btn"]}" stroke="{th["fg3"]}" stroke-width="1.5"/>{ic}'
            + outline(label, tx, 30.5, 16.5, th['fg'], wght=500)[0] + '</svg>\n')

# UI icons: Lucide line icons (ISC) on the same dark tile as the category marks, readable on light and dark GitHub
G, B, P, O, K, T, R, W, O2, M = '#00C972', '#1084FE', '#9159FE', '#FF9800', '#FF309B', '#00BCA6', '#FF263C', '#f3f3f1', '#FF6700', '#a6a6a2'
UI = {'home': ('house', W), 'grokbots': ('bot', G), 'tools': ('wrench', O), 'prompts': ('scroll-text', P), 'checklists': ('list-checks', G),
      'levels': ('trending-up', O), 'quick': ('zap', O2), 'guides': ('book-open', B), 'graveyard': ('ghost', M), 'info': ('sparkles', K),
      'path': ('route', B), 'layers': ('layers', T), 'compare': ('scale', W), 'brain': ('brain', K), 'eyes': ('eye', T), 'hands': ('plug', O),
      'engine': ('cog', B), 'playbook': ('book-open-text', P), 'brakes': ('shield-check', R), 'venue': ('landmark', W), 'key': ('key-round', O),
      'shield': ('shield', R), 'rocket': ('rocket', K), 'contribute': ('git-pull-request', G), 'license': ('file-text', W), 'star': ('star', O),
      'learn': ('graduation-cap', T), 'terminal': ('terminal', W), 'server': ('server', B), 'lab': ('flask-conical', P), 'bomb': ('bomb', R),
      'mask': ('venetian-mask', P), 'golive': ('circle-play', G), 'flame': ('flame', O2), 'candles': ('candlestick-chart', G), 'dice': ('dice-5', P),
      'heart': ('heart-handshake', K), 'dead': ('ghost', M), 'quiet': ('moon', B), 'flag': ('flag', R)}

def ui_icon(lucide, color):
    import re
    src = (A / 'src/lucide' / f'{lucide}.svg').read_text(encoding='utf-8')
    inner = re.search(r'<svg[^>]*>(.*)</svg>', src, re.S).group(1).replace('currentColor', color).replace('stroke-width="2"', 'stroke-width="2.4"')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="40" height="40"><rect width="128" height="128" rx="30" fill="#141414"/>'
            f'<g transform="translate(18 18) scale(3.833)">{inner}</g></svg>\n')

def brand_icon(name, hexcol):
    col = '#' + hexcol
    r, g, b_ = (int(col[i:i + 2], 16) / 255 for i in (1, 3, 5))
    if 0.2126 * r + 0.7152 * g + 0.0722 * b_ < 0.12: col = '#f3f3f1'
    d = path_of((A / 'logos/agents' / f'{name}.svg').read_text(encoding='utf-8'))[0]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="40" height="40"><rect width="128" height="128" rx="30" fill="#141414"/>'
            f'<path transform="translate(22 22) scale(3.5)" fill="{col}" d="{d}"/></svg>\n')

def brand_icon_path(d, col):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="40" height="40"><rect width="128" height="128" rx="30" fill="#141414"/>'
            f'<path transform="translate(22 22) scale(3.5)" fill="{col}" d="{d}"/></svg>\n')

MODE_DOT = {'research': '#00C972', 'practice': '#1084FE', 'approve': '#FFC400', 'auto': '#FF263C'}

def main():
    (A / 'icons/ui').mkdir(parents=True, exist_ok=True)
    for k, (lu, c) in UI.items():
        (A / 'icons/ui' / f'{k}.svg').write_text(ui_icon(lu, c), encoding='utf-8', newline='\n')
    (A / 'icons/brand').mkdir(parents=True, exist_ok=True)
    for k, hx in AGENTS + [('binance', 'F0B90B')]:
        (A / 'icons/brand' / f'{k}.svg').write_text(brand_icon(k, hx), encoding='utf-8', newline='\n')
    (A / 'icons/brand/grok.svg').write_text(brand_icon_path(path_of(LOGO['grok'])[0], '#f3f3f1'), encoding='utf-8', newline='\n')
    for m, c in MODE_DOT.items():
        (A / 'icons' / f'mode-{m}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 12 12" width="12" height="12"><circle cx="6" cy="6" r="5" fill="{c}"/></svg>\n', encoding='utf-8', newline='\n')
    for m in THEME:
        (A / f'hero-{m}.svg').write_text(hero(m), encoding='utf-8', newline='\n')
    (A / 'icons').mkdir(exist_ok=True)
    for k, (s, c) in CATS.items():
        (A / 'icons' / f'{k}.svg').write_text(cat_icon(s, c), encoding='utf-8', newline='\n')
    pump = base64.b64encode((A / 'logos/pump.png').read_bytes()).decode()
    fomo = base64.b64encode((A / 'logos/fomo.png').read_bytes()).decode()
    poly = base64.b64encode((A / 'logos/polymarket.png').read_bytes()).decode()
    (A / 'buttons').mkdir(exist_ok=True)
    for m in THEME:
        (A / 'buttons' / f'follow-{m}.svg').write_text(button('Follow @savipww', m, icon='x'), encoding='utf-8', newline='\n')
        (A / 'buttons' / f'pump-{m}.svg').write_text(pump_img('Trade on Pump', pump), encoding='utf-8', newline='\n')
        (A / 'buttons' / f'trade-{m}.svg').write_text(ghost_img('Trade on fomo', m, fomo), encoding='utf-8', newline='\n')
        (A / 'buttons' / f'predict-{m}.svg').write_text(poly_img('Predict here', poly), encoding='utf-8', newline='\n')
        (A / 'buttons' / f'site-{m}.svg').write_text(site_btn('grokbots.trade', m), encoding='utf-8', newline='\n')
        (A / 'buttons' / f'desk-{m}.svg').write_text(site_btn('aidesk.trade', m), encoding='utf-8', newline='\n')
        (A / 'buttons' / f'telegram-{m}.svg').write_text(ghost('Telegram', m, icon='telegram'), encoding='utf-8', newline='\n')
    print('hero, icons, buttons written')

def ghost_img(label, mode, img):
    th = THEME[mode]
    pad = 22; gap = 10; isz = 22
    w = int(pad * 2 + isz + gap + outline(label, 0, 0, 16.5, '#000', wght=500)[1] + 2)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 48" width="{w}" height="48"><defs>'
            f'<clipPath id="r"><rect x="{pad}" y="13" width="{isz}" height="{isz}" rx="6"/></clipPath></defs>'
            f'<rect x=".75" y=".75" width="{w - 1.5}" height="46.5" rx="23.25" fill="{th["btn"]}" stroke="{th["fg3"]}" stroke-width="1.5"/>'
            f'<image x="{pad}" y="13" width="{isz}" height="{isz}" href="data:image/png;base64,{img}" clip-path="url(#r)"/>'
            + outline(label, pad + isz + gap, 30.5, 16.5, th['fg'], wght=500)[0] + '</svg>\n')

def poly_img(label, img):
    # Polymarket blue in both themes, so prediction markets read as a separate venue next to the trade buttons
    return venue_img(label, img, '#1652f0', '#ffffff')

def pump_img(label, img):
    # Pump green in both themes, dark text for contrast on the light green
    return venue_img(label, img, '#86efac', '#0a0a0a', ring='#0a0a0a')

def venue_img(label, img, fill, fg, ring='#ffffff'):
    pad = 22; gap = 10; isz = 22
    w = int(pad * 2 + isz + gap + outline(label, 0, 0, 16.5, '#000', wght=600)[1] + 2)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 48" width="{w}" height="48"><defs>'
            f'<clipPath id="r"><rect x="{pad}" y="13" width="{isz}" height="{isz}" rx="6"/></clipPath></defs>'
            f'<rect width="{w}" height="48" rx="24" fill="{fill}"/>'
            f'<image x="{pad}" y="13" width="{isz}" height="{isz}" href="data:image/png;base64,{img}" clip-path="url(#r)"/>'
            f'<rect x="{pad}" y="13" width="{isz}" height="{isz}" rx="6" fill="none" stroke="{ring}" stroke-opacity=".35"/>'
            + outline(label, pad + isz + gap, 30.5, 16.5, fg, wght=600)[0] + '</svg>\n')

# grokbots.trade mascot (same as the site header), drawn in the button text colour; eyes keep the button fill
MASCOT = ('<path d="M32 3.5v9" stroke="currentColor" stroke-width="3.6" stroke-linecap="round"/>'
          '<path d="M32 51.5v9" stroke="currentColor" stroke-width="3.6" stroke-linecap="round"/>'
          '<rect x="15" y="12.5" width="34" height="39" rx="13" fill="currentColor"/>'
          '<g fill="{eye}"><rect x="23.2" y="26" width="5.4" height="11.5" rx="2.7" transform="rotate(-24 25.9 31.75)"/>'
          '<rect x="35.4" y="23.6" width="5.4" height="11.5" rx="2.7" transform="rotate(-24 38.1 29.35)"/></g>')

def site_btn(label, mode):
    th = THEME[mode]
    pad = 20; gap = 9; isz = 22
    w = int(pad * 2 + isz + gap + outline(label, 0, 0, 16.5, '#000', wght=500)[1] + 2)
    icon = (f'<svg x="{pad}" y="13" width="{isz}" height="{isz}" viewBox="0 0 64 64" color="{th["fg"]}">'
            + MASCOT.format(eye=th['btn']) + '</svg>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 48" width="{w}" height="48">'
            f'<rect x=".75" y=".75" width="{w - 1.5}" height="46.5" rx="23.25" fill="{th["btn"]}" stroke="{th["fg3"]}" stroke-width="1.5"/>{icon}'
            + outline(label, pad + isz + gap, 30.5, 16.5, th['fg'], wght=500)[0] + '</svg>\n')

if __name__ == '__main__':
    main()
