"""Render PNG versions of the hero (banner + social preview) with headless Chrome. No window opens.
Run: python scripts/render_png.py [path-to-chrome]
"""
import subprocess, sys, tempfile, os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHROME = sys.argv[1] if len(sys.argv) > 1 else r'C:/Program Files/Google/Chrome/Application/chrome.exe'

def shot(svg, out, w=1280, h=640, pause=False, scale=1):
    html = Path(tempfile.gettempdir()) / f'render_{out.stem}.html'
    style = '*{animation-play-state:paused!important}' if pause else ''
    html.write_text(f'<!doctype html><html><head><style>html,body{{margin:0;background:transparent}}{style}</style></head>'
                    f'<body><img src="{svg.resolve().as_uri()}" width="{w}" height="{h}"></body></html>', encoding='utf-8')
    prof = Path(tempfile.gettempdir()) / 'render_chrome_profile'
    subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', f'--user-data-dir={prof}',
                    '--default-background-color=00000000', f'--window-size={w},{h}', f'--force-device-scale-factor={scale}', '--virtual-time-budget=1500',
                    f'--screenshot={out.resolve()}', html.as_uri()], check=True, capture_output=True, timeout=90)
    html.unlink()
    print('wrote', out, out.stat().st_size)

if __name__ == '__main__':
    for m in ('dark', 'light'):
        shot(ROOT / f'assets/hero-{m}.svg', ROOT / f'assets/banner-{m}.png')
    shot(ROOT / 'assets/hero-dark.svg', ROOT / 'assets/social-preview.png')
    # buttons as 2x PNG: GitHub serves SVG with a CSP that blocks the embedded Pump and fomo logos
    import re
    for f in sorted((ROOT / 'assets/buttons').glob('*.svg')):
        w = int(re.search(r'width="(\d+)"', f.read_text(encoding='utf-8')).group(1))
        shot(f, f.with_suffix('.png'), w, 48, scale=2)
