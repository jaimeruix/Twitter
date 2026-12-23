"""Check every external link in data/*.json and the hand-written pages.

A link fails on 404, 410, a 5xx that repeats, or a DNS/TLS error.
401, 403, 429 and 999 mean the site blocks robots or rate-limits us: reported as skipped, not failed.
Run: python scripts/check_links.py [--only-data] [--workers 16]
"""
import json, re, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = 'Mozilla/5.0 (link-check; +https://github.com/blsssdsavip/ai-trading-desk)'
SKIP_HOSTS = ('github.com/blsssdsavip/ai-trading-desk', 'img.shields.io', 'claude.ai/new', 'grok.com/?q', 'x.com/intent')
BLOCKED = {401, 403, 429, 999}

def collect(only_data=False):
    urls = set()
    for f in (ROOT / 'data').glob('*.json'):
        if f.name == 'graveyard.json': continue  # dead by definition, status is written next to each entry
        d = json.load(open(f, encoding='utf-8'))
        for items in d.values():
            if not isinstance(items, list): continue
            for x in items:
                if x.get('kind') == 'flag': continue
                if x.get('url', '').startswith('http'): urls.add(x['url'])
    if not only_data:
        pages = [ROOT / 'README.template.md', *[p for p in ROOT.glob('*.md') if p.name not in ('graveyard.md', 'README.md')], *(ROOT / 'checklists').glob('*.md'), *(ROOT / 'guides').glob('*.md')]
        for p in pages:
            for u in re.findall(r'\((https?://[^)\s]+)\)|href="(https?://[^"]+)"', p.read_text(encoding='utf-8')):
                u = u[0] or u[1]
                if '{{' not in u: urls.add(u)
    return sorted(u for u in urls if not any(h in u for h in SKIP_HOSTS))

def check(url, tries=2):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': '*/*'})
            with urllib.request.urlopen(req, timeout=20) as r:
                return url, r.status, 'ok'
        except urllib.error.HTTPError as e:
            if e.code in BLOCKED: return url, e.code, 'skipped'
            if e.code in (404, 410): return url, e.code, 'fail'
            last = (e.code, 'fail')
        except Exception as e:
            last = (0, f'fail ({type(e).__name__})')
        time.sleep(2 * (i + 1))
    return url, last[0], last[1]

def main():
    workers = int(sys.argv[sys.argv.index('--workers') + 1]) if '--workers' in sys.argv else 16
    urls = collect('--only-data' in sys.argv)
    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(check, urls))
    bad = [r for r in res if r[2].startswith('fail')]
    skipped = [r for r in res if r[2] == 'skipped']
    for u, c, s in bad + skipped: print(f'{s:22} {c:>3} {u}')
    print(f'{len(res)} links: {len(res) - len(bad) - len(skipped)} ok, {len(skipped)} skipped (bot wall or rate limit), {len(bad)} failed')
    sys.exit(1 if bad else 0)

if __name__ == '__main__':
    main()
