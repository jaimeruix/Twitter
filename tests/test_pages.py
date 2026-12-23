import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
MD = [p for p in ROOT.rglob('*.md') if '_work' not in p.parts and '.git' not in p.parts]
TXT = [p for p in (ROOT / 'prompts').rglob('*.txt')]


def test_relative_links_resolve():
    broken = []
    for p in MD:
        for target in re.findall(r'\]\(([^)\s]+)\)|(?:src|srcset|href)="([^"]+)"', p.read_text(encoding='utf-8')):
            t = target[0] or target[1]
            if re.match(r'^(https?:|mailto:|#|\{\{)', t): continue
            path = unquote(t.split('#')[0].split('?')[0])  # ?v=<hash> on images only busts caches
            if path and not (p.parent / path).exists(): broken.append(f'{p.relative_to(ROOT)} -> {t}')
    assert broken == []


def test_no_long_dashes_or_smart_quotes():
    bad = []
    for p in MD + TXT:
        for ch in ('—', '–', '…', '“', '”'):
            if ch in p.read_text(encoding='utf-8'): bad.append(f'{p.relative_to(ROOT)} has {ch!r}')
    assert bad == []


def test_no_profit_promises_in_our_pages():
    words = ['guaranteed profit', 'risk free', 'risk-free', 'get rich', 'passive income']
    hits = [f'{p.relative_to(ROOT)}: {w}' for p in MD for w in words if w in p.read_text(encoding='utf-8').lower()]
    assert hits == []
