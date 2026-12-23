"""Referral links live in one place (scripts/build.py PUMP, FOMO and POLY). Hand-written files carry the literal link,
so a changed referral must be changed everywhere: this test fails on any stale copy."""
import re
from pathlib import Path

import build

ROOT = Path(__file__).resolve().parent.parent
FILES = [p for p in ROOT.rglob('*') if p.is_file() and p.suffix in ('.md', '.txt', '.json', '.py', '.svg')
         and not {'_work', '.git', '__pycache__'} & set(p.parts) and p.name != 'test_referrals.py']


def links(pattern):
    found = {}
    for p in FILES:
        for m in re.findall(pattern, p.read_text(encoding='utf-8', errors='ignore')):
            found.setdefault(m.rstrip('.,;)'), set()).add(str(p.relative_to(ROOT)))
    return found


def test_every_polymarket_link_is_the_referral():
    # app links to markets on polymarket.com are fine; the signup link must be the one in build.py
    bad = {u: f for u, f in links(r'https://polymarket\.com/\?r=[^\s"\'<>)`]+').items() if u != build.POLY}
    assert bad == {}, f'stale Polymarket referral, change it in scripts/build.py and here: {bad}'


def test_every_fomo_link_is_the_referral():
    bad = {u: f for u, f in links(r'https://fomo\.family/r/[^\s"\'<>)`]+').items() if u != build.FOMO}
    assert bad == {}, f'stale fomo referral, change it in scripts/build.py and here: {bad}'


def test_the_referral_is_used():
    assert links(re.escape(build.POLY)), 'POLY is not used anywhere'
    assert links(re.escape(build.FOMO)), 'FOMO is not used anywhere'
    assert links(re.escape(build.PUMP)), 'PUMP is not used anywhere'


def test_every_pumpfun_link_is_the_referral():
    bad = {u: f for u, f in links(r'https://pump\.fun/join/[^\s"\'<>)`]+').items() if u != build.PUMP}
    assert bad == {}, f'stale Pump referral, change it in scripts/build.py and here: {bad}'


def test_perks():
    """The Pump and fomo perks and the Polymarket fee line are written by hand in AGENTS.md, GROKBOT.md and the master prompt:
    they must match scripts/build.py PUMP_PERK, FOMO_PERK and POLY_PERK."""
    root = Path(build.__file__).resolve().parent.parent
    agents = (root / 'AGENTS.md').read_text(encoding='utf-8')
    assert build.FOMO_PERK in agents and build.POLY_PERK in agents and build.PUMP_PERK in agents
    grokbot = (root / 'GROKBOT.md').read_text(encoding='utf-8')
    assert build.FOMO_PERK in grokbot and build.PUMP_PERK in grokbot
    master = (root / 'prompts/master/ALL.txt').read_text(encoding='utf-8')
    assert build.FOMO_PERK.split(' (')[0] in master and '0.45% instead of 0.50%' in master and build.PUMP_PERK in master


def test_pump_is_offered_wherever_fomo_is():
    """Memecoins and perps run on Pump or fomo, the user picks: every hand-written file that sends the fomo signup link
    sends the Pump one too (tool pages built for pump.fun carry only the Pump link, that is fine)."""
    root = Path(build.__file__).resolve().parent.parent
    # 17.12: the README buttons show fomo and Polymarket only; the prompts and guides still offer Pump or fomo
    hand = [root / 'AGENTS.md', root / 'GROKBOT.md', *(root / 'guides').glob('*.md'),
            *(root / 'checklists').glob('*.md'), *(root / 'prompts').rglob('*.txt')]
    alone = [str(p.relative_to(root)) for p in hand
             if build.FOMO in (s := p.read_text(encoding='utf-8')).replace('{{FOMO}}', build.FOMO)
             and build.PUMP not in s.replace('{{PUMP}}', build.PUMP)]
    assert alone == [], f'fomo link without the Pump link: {alone}'


def test_prompts_link_through_our_go_links():
    """17.12: prompts and agent instructions send people through aidesk.trade/go/<venue> (a 302 to the referral),
    never the raw referral link, and wherever they offer fomo they offer Pump too."""
    root = Path(build.__file__).resolve().parent.parent
    hand = [root / 'AGENTS.md', root / 'GROKBOT.md', *(root / 'prompts').rglob('*.txt')]
    raw = re.compile(r'fomo\.family/r/|pump\.fun/join/|polymarket\.com/[^\s]*via=')
    direct = [str(p.relative_to(root)) for p in hand if raw.search(p.read_text(encoding='utf-8'))]
    assert direct == [], f'raw referral link in a prompt: {direct}'
    texts = [p.read_text(encoding='utf-8') for p in hand]
    assert any(build.GO_FOMO in s for s in texts) and any(build.GO_POLY in s for s in texts)
    alone = [str(p.relative_to(root)) for p, s in zip(hand, texts) if build.GO_FOMO in s and build.GO_PUMP not in s]
    assert alone == [], f'fomo go link without the Pump one: {alone}'
