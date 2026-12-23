"""Validate data/*.json against data/schema/ and check cross-file rules. Exit 1 on any problem.
Needs: pip install jsonschema
"""
import json, sys
from pathlib import Path
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
PAIRS = {'tools.json': 'tools.schema.json', 'grok-bots.json': 'grok-bots.schema.json', 'prompts.json': 'prompts.schema.json',
         'sites.json': 'sites.schema.json', 'graveyard.json': 'graveyard.schema.json'}
BANNED = ['—', '–', 'guaranteed profit', 'risk free', 'risk-free', '100x guaranteed']

def problems():
    out = []
    data = {}
    for d, s in PAIRS.items():
        doc = json.load(open(ROOT / 'data' / d, encoding='utf-8'))
        data[d] = doc
        v = Draft202012Validator(json.load(open(ROOT / 'data/schema' / s, encoding='utf-8')))
        out += [f'{d}: {"/".join(map(str, e.path))}: {e.message}' for e in v.iter_errors(doc)]
    tools, bots = data['tools.json']['tools'], data['grok-bots.json']['bots']
    for name, items, key in [('tools', tools, 'id'), ('tools', tools, 'repo'), ('bots', bots, 'id'), ('bots', bots, 'url'),
                             ('prompts', data['prompts.json']['prompts'], 'file'), ('graveyard', data['graveyard.json']['entries'], 'repo')]:
        seen = set()
        for x in items:
            k = x[key].lower()
            if k in seen: out.append(f'duplicate {name} {key}: {x[key]}')
            seen.add(k)
    live = {t['repo'].lower() for t in tools}
    out += [f'{g["repo"]} is both listed and in the graveyard' for g in data['graveyard.json']['entries'] if g['repo'].lower() in live]
    for p in data['prompts.json']['prompts']:
        f = ROOT / p['file']
        if not f.exists(): out.append(f'missing prompt file {p["file"]}')
        elif len(f.read_text(encoding='utf-8')) != p['chars']: out.append(f'{p["file"]}: chars in prompts.json is out of date')
    for b in bots:
        if not (ROOT / 'assets/faces' / f'{b["id"]}.svg').exists(): out.append(f'missing face for bot {b["id"]}')
    for d in PAIRS:
        raw = (ROOT / 'data' / d).read_text(encoding='utf-8').lower()
        out += [f'{d}: banned text {w!r}' for w in BANNED if w in raw]
    return out

if __name__ == '__main__':
    p = problems()
    for x in p: print('ERROR', x)
    if p: sys.exit(1)
    print('data is valid')
