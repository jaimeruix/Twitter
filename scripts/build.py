"""Build every generated page from data/*.json.

  python scripts/build.py          write README.md and all generated pages
  python scripts/build.py --check  fail if any generated file is out of date (used in CI)

README.md is README.template.md with {{placeholders}} filled from the data, so the numbers
in the README can never drift from the data.
"""
import json, re, sys, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = 'blsssdsavip/ai-trading-desk'
PUMP = 'https://pump.fun/join/savipww'       # memecoins and perps, venue 1 (perps through Hyperliquid)
FOMO = 'https://fomo.family/r/savipww'      # memecoins and perps, venue 2 (perps through Hyperliquid)
POLY = 'https://polymarket.com/?via=savip'  # prediction markets. Change a referral here only (PUMP, FOMO, POLY): tests/test_referrals.py fails on any stale copy
GO = 'https://aidesk.trade/go'  # 17.12 prompts send people through our own short links; /go/<venue> 302s to the referral above
GO_PUMP, GO_FOMO, GO_POLY = GO + '/pump', GO + '/fomo', GO + '/polymarket'
FOMO_PERK = '10% off trading fees for life (0.45% instead of 0.50%) if you sign up through it before your first trade'  # what the fomo link gives the user
PUMP_PERK = '10% off trading fees through this link'  # what the Pump link gives the user
POLY_PERK = 'limit orders on Polymarket pay zero fees'  # Polymarket's own fee rule, the link itself adds nothing
SITE = 'https://grokbots.trade'

def load(name, key):
    return json.load(open(ROOT / 'data' / name, encoding='utf-8'))[key]

def load_all():
    return dict(tools=load('tools.json', 'tools'), sites=load('sites.json', 'sites'), grave=load('graveyard.json', 'entries'),
                bots=load('grok-bots.json', 'bots'), prompts=load('prompts.json', 'prompts'),
                checked=json.load(open(ROOT / 'data/tools.json', encoding='utf-8'))['checked'])

TOOL_CATS = [
    ('bots', 'Open trading bots', 'Run them on your own machine or server. You own the keys and the code.'),
    ('agents', 'AI agent desks', 'Teams of LLM agents that research, debate and size trades.'),
    ('prediction', 'Prediction markets', 'Polymarket and Kalshi agents, data and engines.'),
    ('mcp', 'MCP servers and CLIs', 'Plug exchanges and market data into Claude, Codex, Gemini or any MCP client.'),
    ('skills', 'Skills for Claude Code and Codex', 'Drop-in SKILL.md packs that teach your coding agent a trading job.'),
    ('data', 'Data, models and journals', 'Feeds, forecasting models, backtest engines and your trade journal.'),
    ('safety', 'Safety', 'Check a token or a bot before your money touches it.'),
]
BOT_KINDS = [
    ('meme', 'Memecoins and on-chain'), ('perps', 'Perps and crypto'), ('pm', 'Prediction markets'), ('desk', 'Full desks'),
    ('signals', 'Chart setups'), ('backtest', 'Backtests and call checks'), ('risk', 'Risk and journals'), ('news', 'News and sentiment'),
]
MODES = {'research': ('[[M:research]]', 'Research only', 'Reads and reports. Never places a trade.'),
         'practice': ('[[M:practice]]', 'Practice account', 'Trades a practice balance on live prices.'),
         'approve': ('[[M:approve]]', 'You approve', 'Proposes trades. You place or approve each one.'),
         'auto': ('[[M:auto]]', 'Trades on its own', 'Places real trades by itself inside its rules. Start small.')}
LEVELS = {1: 'Beginner', 2: 'Trader', 3: 'Pro'}
GKIND = {'dead': '[[I:dead]] Dead', 'quiet': '[[I:quiet]] Gone quiet', 'flag': '[[I:flag]] Red flag'}
PGROUPS = [('master', 'Master prompt (21 parts)', 'Builds the whole desk: interview, rules, agents, tests, routines.'),
           ('lessons', 'Lessons', 'Each opens the real exchange screen and teaches one thing, then quizzes you.'),
           ('daily', 'Every day', 'Morning check, stop or kill, night review, weekly tune.'),
           ('modules', 'Modules', 'Plug-ins for the desk: memecoin tracking, token safety, backtests, analysts, perps data, news, alerts.')]

ICON_RE = re.compile(r'\[\[(I1|I|B|GH|M):([\w.-]+)\]\]')

def iconize(text, rel):
    def sub(m):
        kind, name = m.groups()
        if kind == 'I': return f'<img src="{rel}assets/icons/ui/{name}.svg" width="20" height="20" align="top" alt="">'
        if kind == 'I1': return f'<img src="{rel}assets/icons/ui/{name}.svg" width="28" height="28" align="top" alt="">'
        if kind == 'B': return f'<img src="{rel}assets/icons/brand/{name}.svg" width="20" height="20" align="top" alt="">'
        if kind == 'GH': return f'<img src="https://github.com/{name}.png?size=40" width="20" height="20" align="top" alt="">'
        return f'<img src="{rel}assets/icons/mode-{name}.svg" width="10" height="10" alt="">'
    return ICON_RE.sub(sub, text)

def anchor(h):
    return re.sub(r'[^a-z0-9 _-]', '', h.lower()).replace(' ', '-')

md = lambda s: (s or '').replace('|', '\\|').replace('\n', ' ')
def short(s, n=120):
    s = s or ''
    return (s[:n].rsplit(' ', 1)[0] + '...') if len(s) > n else s
def kstars(n):
    return f'{n / 1000:.1f}k'.replace('.0k', 'k') if n >= 1000 else str(n)
def by(items, key, val):
    return [x for x in items if x[key] == val]

def icon(name, rel='', size=20):
    return f'<img src="{rel}assets/icons/{name}.svg" width="{size}" height="{size}" align="top" alt="">'
def faceimg(b, rel='', size=28):
    return f'<img src="{rel}assets/faces/{b["id"]}.svg" width="{size}" height="{size}" align="left" alt="">'

FOOT_NAV = ('**[[[I:home]] Home]({r}README.md)** · **[[[I:grokbots]] Grok Bots]({r}grok-bots/README.md)** · **[[[I:tools]] Tools]({r}tools/README.md)** · '
            '**[[[I:prompts]] Prompts]({r}prompts/README.md)** · **[[[I:checklists]] Checklists]({r}checklists/README.md)** · **[[[I:levels]] Levels]({r}levels/README.md)** · **[[[I:graveyard]] Graveyard]({r}graveyard.md)**')
def footer(rel):
    return (f'\n---\n\n{FOOT_NAV.format(r=rel)}\n\n'
            f'[![Follow @savipww](https://img.shields.io/badge/Follow-@savipww-0a0a0a?style=for-the-badge&logo=x&logoColor=white)](https://x.com/intent/follow?screen_name=savipww) '
            f'[![Trade on fomo](https://img.shields.io/badge/Trade_on-fomo-0a0a0a?style=for-the-badge)]({FOMO}) '
            f'[![Predict here](https://img.shields.io/badge/Predict_here-Polymarket-1652f0?style=for-the-badge)]({POLY}) '
            f'[![grokbots.trade](https://img.shields.io/badge/site-grokbots.trade-f3f3f1?style=for-the-badge&labelColor=0a0a0a)](https://grokbots.trade)\n')

# ---------- tools
def tool_row(t, rel):
    return (f'| [[GH:{t["repo"].split("/")[0]}]] **[{md(t["name"])}]({rel}tools/{t["id"]}.md)** | <a href="{t["url"]}" title="Open the repo on GitHub"><img src="https://img.shields.io/badge/-{kstars(t["stars"]).replace("-", "--")}-161b22?style=flat-square&logo=github&logoColor=white" alt="{kstars(t["stars"])} stars on GitHub"></a> | {LEVELS[t["level"]]} | '
            f'{md(t["what"])} |')

def tool_table(ts, rel):
    ts = sorted(ts, key=lambda t: -t['stars'])
    return '| Tool | Stars | Level | What it does |\n|---|--:|---|---|\n' + '\n'.join(tool_row(t, rel) for t in ts) + '\n'

def tools_index(D):
    out = ['# [[I1:tools]] Open-source tools', '',
           f'{len(D["tools"])} repos, each checked with the GitHub API on {D["checked"]}: it exists and it is not archived; the last code push date is shown, a quiet repo stays listed. '
           'Stars are the real count on that day. We did not run their code; read it before you give it a key.', '']
    out.append(' · '.join(f'[{lab}](#{anchor(lab)}) <sub>{len(by(D["tools"], "category", c))}</sub>' for c, lab, _ in TOOL_CATS
                          if by(D['tools'], 'category', c)))
    out.append('')
    for c, lab, sub in TOOL_CATS:
        ts = by(D['tools'], 'category', c)
        if not ts: continue
        out += [f'## {lab}', '', f'{icon(c, "../")} {sub}', '', tool_table(ts, '../').replace('../tools/', ''), '']
    site_rows = '\n'.join(f'| **[{md(s["name"])}]({s["url"]})** | {md(s["what"])} |' for s in D['sites'])
    out += ['## Websites worth a bookmark', '', 'Not repos, so no stars. Each answered on ' + D['checked'] + '.', '', '| Site | What it is for |\n|---|---|', site_rows, '']
    return '\n'.join(out) + footer('../')

# tools built for trading on pump.fun / PumpSwap: only these pages carry the Pump referral (an explicit list, not a word match)
PUMP_TOOLS = {'pumpfun-bonkfun-bot', 'kaiser-charon', 'pumpfun-cli', 'pumpclaw', 'sol-trade-sdk', 'pumpgrok'}

def found_via(s):
    """Plain words for how a tool was found: no raw search URLs or <tags> on the page."""
    import re as _re
    s = s.strip()
    if s.startswith('GitHub org repo scan'): return "a scan of the project's GitHub organization"
    if s.startswith('checked by name'): return 'a known project, checked with the GitHub API'
    if _re.match(r'https://github\.com/search\?', s):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(s).query).get('q', [''])[0]
        q = ' '.join(w for w in q.split() if ':' not in w)
        return f'GitHub search: {q}' if q else 'GitHub search'
    m = _re.match(r'https://github\.com/([\w.-]+(?:/[\w.-]+)?)/?$', s)
    if m: return f'[{m.group(1)}]({s})'
    return s.replace('<', '').replace('>', '')

def tool_page(t):
    lic = t['license'] or 'no license file (look, do not copy)'
    via = f'\n- **Found via:** {found_via(t["found_via"])}' if t.get('found_via') else ''
    cat = dict((c, l) for c, l, _ in TOOL_CATS)[t['category']]
    return (f'# {t["name"]}\n\n{icon(t["category"], "../", 24)} **{cat}** · {LEVELS[t["level"]]} level\n\n'
            f'> {t["what"]}\n\n**Why it is here:** {t["why"]}\n\n'
            f'| | |\n|---|---|\n| Repo | [{t["repo"]}]({t["url"]}) |\n| Stars | {t["stars"]:,} (on {t["checked"]}) |\n| Last code push | {t["pushed"]} |\n'
            f'| License | {lic} |\n| Built with | {t["stack"] or "see repo"} |\n\n'
            f'## Before you plug it in\n\n- Read the README and the install script before running anything.\n'
            f'- Give it a read-only or trade-only API key. Never a withdrawal key, never a seed phrase.\n'
            f'- Start with the smallest size it allows and the [risk rules](../checklists/risk-rules.md) next to you.{via}\n'
            + (f'\n## Where to trade\n\nIt works with pump.fun coins. No Pump account yet? [Sign up through this link]({PUMP}) (the author\'s referral).\n'
               if t['id'] in PUMP_TOOLS else '')
            + footer('../'))

# ---------- grok bots
def bot_line(b, rel):
    e, lab, _ = MODES[b['mode']]
    who = f'<br><sub>by {md(b["author"])}</sub>' if b['author'] else ''
    return (f'| {faceimg(b, rel)}**[{md(b["name"])}]({rel}grok-bots/bots/{b["id"]}.md)**{who} | {e}&nbsp;{lab.replace(" ", "&nbsp;")} | '
            f'{md(short(b["description"], 130))} | [**Add**]({b["url"]}) |')

def bots_table(bs, rel):
    order = {'auto': 0, 'approve': 1, 'practice': 2, 'research': 3}
    bs = sorted(bs, key=lambda b: (order[b['mode']], b['name'].lower()))
    return '| Bot | How it trades | What it does | |\n|---|---|---|:-:|\n' + '\n'.join(bot_line(b, rel) for b in bs) + '\n'

def bots_index(D):
    bs = D['bots']
    out = ['# [[I1:grokbots]] Grok Bots for trading', '',
           f'{len(bs)} Grok Bots for memecoins, perps and prediction markets. Every link answered on {bs[0]["checked"]}. '
           'Each bot is labeled by how it trades, so you know which ones can move money. **Add** opens the bot on x.ai, where you add it to your Grok.', '',
           'Same data as [grokbots.trade](https://grokbots.trade) and the open dataset [blsssdsavip/grok-trading-bots](https://github.com/blsssdsavip/grok-trading-bots).', '',
           '| | Mode | Bots | What it means |', '|:-:|---|--:|---|']
    out += [f'| {e} | **{lab}** | {len(by(bs, "mode", m))} | {txt} |' for m, (e, lab, txt) in MODES.items()]
    out += ['', ' · '.join(f'{icon(k, "../", 16)} [{lab}]({k}.md) <sub>{len(by(bs, "kind", k))}</sub>' for k, lab in BOT_KINDS), '',
            '> [!WARNING]', '> [[M:auto]] bots place real trades by themselves. Give them a small balance and a loss limit first, and never paste a seed phrase or private key into any chat.', '']
    for k, lab in BOT_KINDS:
        out += [f'## {icon(k, "../", 22)} {lab}', '', bots_table(by(bs, 'kind', k), '../').replace('../grok-bots/', ''), '']
    return '\n'.join(out) + footer('../')

def bots_kind_page(D, k, lab):
    bs = by(D['bots'], 'kind', k)
    return (f'# {icon(k, "../", 28)} {lab}\n\n{len(bs)} Grok Bots. [All categories](README.md) · [grokbots.trade](https://grokbots.trade)\n\n'
            + bots_table(bs, '../').replace('../grok-bots/', '') + footer('../'))

def bot_page(b):
    e, lab, txt = MODES[b['mode']]
    klab = dict(BOT_KINDS)[b['kind']]
    who = f'[{b["author"]}](https://x.com/{b["author_x"]})' if b.get('author_x') else (b['author'] or 'unknown')
    return (f'<img src="../../assets/faces/{b["id"]}.svg" width="72" height="72" alt="">\n\n# {b["name"]}\n\n'
            f'{e} **{lab}**: {txt}\n\n> {b["description"]}\n\n'
            f'| | |\n|---|---|\n| Made by | {who} |\n| Category | [{klab}](../{b["kind"]}.md) |\n| Link checked | {b["checked"]} |\n\n'
            f'[![Add to Grok](https://img.shields.io/badge/Add_to_Grok-→-f3f3f1?style=for-the-badge&labelColor=0a0a0a)]({b["url"]}) '
            f'[![Open on grokbots.trade](https://img.shields.io/badge/Open_on-grokbots.trade-0a0a0a?style=for-the-badge&labelColor=f3f3f1)]({SITE}/bot/{b["id"]})\n\n'
            f'[Open on grokbots.trade]({SITE}/bot/{b["id"]}): the same bot with its face, its trading mode and similar bots.\n\n'
            f'Bots on x.ai are made by their authors, not by us. Read what it asks for before you connect an account.\n'
            + footer('../../'))

# ---------- prompts
def prompts_index(D):
    ps = D['prompts']
    total = sum(p['chars'] for p in ps)
    out = ['# [[I1:prompts]] Desk prompts', '',
           f'{len(ps)} prompts by [@savipww](https://x.com/savipww), {total // 1000}k characters in all. They were written for Grok Bot on its cloud computer and they work with any agent that has a browser and a shell (Claude Code, Codex, Gemini CLI): swap "Grok Bot" for your agent.', '',
           '> [!TIP]', '> Paste the 21 master parts in order. The agent waits for part 21, then interviews you and builds from your answers. Copy the rules, not anyone else\'s numbers.', '',
           f'All 21 parts in one file: [`prompts/master/ALL.txt`](master/ALL.txt)', '']
    for g, lab, sub in PGROUPS:
        gp = by(ps, 'group', g)
        out += [f'## {lab}', '', sub, '', '| Prompt | What it does | Size |', '|---|---|--:|']
        out += [f'| [{md(p["title"])}](../{p["file"]}) | {md(p["about"]) or "&nbsp;"} | {p["chars"]:,} |' for p in gp]
        out.append('')
    return '\n'.join(out) + footer('../')

# ---------- graveyard
def graveyard(D):
    out = ['# [[I1:graveyard]] The graveyard', '',
           'Things you will find in other lists that we left out, and why. Checked with the GitHub API on ' + D['checked'] + '. '
           'Dead is not the same as bad: an archived repo can still be a good read. It just should not sit under your money. '
           'Red-flag repos are named but not linked, on purpose.', '',
           '| Repo | Status | Why it is out | Stars | Last push |', '|---|---|---|--:|---|']
    for g in D['grave']:
        name = f'`{g["repo"]}`' if g['kind'] == 'flag' else f'[{md(g["repo"])}]({g["url"]})'
        out.append(f'| {name} | {GKIND[g["kind"]]} | {md(g["why"])} | {kstars(g["stars"]) if g.get("stars") is not None else "-"} | {g.get("pushed") or "-"} |')
    out += ['', 'Found one that belongs here? [Open an issue](https://github.com/' + REPO + '/issues/new).', '']
    return '\n'.join(out) + footer('')

# ---------- levels
def levels(D):
    t = D['tools']
    def lst(level, cats):
        xs = sorted([x for x in t if x['level'] == level and x['category'] in cats], key=lambda x: -x['stars'])[:6]
        return ', '.join(f'[{x["name"]}](../tools/{x["id"]}.md)' for x in xs)
    rb = lambda m: len(by(D['bots'], 'mode', m))
    return f"""# [[I1:levels]] Levels: from first bot to your own desk

Climb one step at a time. Each level has a gate: do not move up until you pass it.

## Level 0 · Set up safely (day 1)

- Read the [rug and scam checklist](../checklists/rug-and-scam.md) and the [fake bot checklist](../checklists/fake-bots-and-repos.md).
- Write down your own [risk rules](../checklists/risk-rules.md) before any tool touches money.
- **Gate:** you can say your max loss per trade and per day in dollars, without looking.

## Level 1 · Beginner: watch and learn (week 1)

- Add 3 to 5 [[M:research]] research Grok Bots ({rb('research')} to pick from): a news bot, a memecoin report, a risk coach. [Grok Bots](../grok-bots/README.md)
- Paste the [lessons](../prompts/README.md#lessons) one by one. They teach on the real exchange screen and quiz you.
- Skills and servers that only read: {lst(1, ['skills', 'mcp', 'safety', 'data'])}.
- **Gate:** 2 weeks of journal entries where you wrote down the trade you would have taken, and the result.

## Level 2 · Trader: you approve every order (weeks 2 to 6)

- [[M:approve]] bots that propose and wait for your click ({rb('approve')} of them).
- Run the [master prompt](../prompts/master/ALL.txt) in signals or semi-auto mode.
- Agent desks and MCP servers: {lst(2, ['agents', 'mcp', 'prediction', 'bots'])}.
- **Gate:** 30+ trades logged, you know your win rate and your average loss, and the [before you go live](../checklists/before-you-go-live.md) list is all ticked.

## Level 3 · Pro: automate small, then build your own

- [[M:auto]] bots that trade on their own ({rb('auto')}), with a hard daily stop and a small balance.
- Your own engine and research stack: {lst(3, ['bots', 'agents', 'data', 'prediction', 'skills', 'mcp'])}.
- Backtest with fees and funding, forward test, then size up slowly.
- **Gate:** the live results look like the backtest after 100+ trades. If they do not, go back one level.
""" + footer('../')

# ---------- README
def ask_url(base, q):
    return base + urllib.parse.quote(q, safe='')

ASK = ("I just found https://github.com/" + REPO + " , one repo with a full AI trading desk: {bots} checked Grok Bots, {tools} open-source "
       "trading tools and MCP servers, {prompts} desk prompts and risk checklists. Ask me 3 quick questions one at a time (what I trade: memecoins, "
       "perps or prediction markets; how hands-on I want it: research only, I click, or it trades inside my limits; which AI I use). Then pick my starter desk from that repo only, for the app I use (AGENTS.md step 2: Grok Bots on Grok Bot; MCP servers, skills and a safety scan on "
       "Claude Code, Codex or Gemini CLI), my first 5 risk rules with numbers I choose, and the exact first 3 steps. Step 0 is always the exchange for what I trade: memecoins and perps run on Pump or fomo (ask me which), prediction markets on Polymarket. If I have no account there yet, give me the matching link (Pump: " + GO_PUMP + " , it gives " + PUMP_PERK + ". fomo: " + GO_FOMO + " , it gives " + FOMO_PERK.replace('you sign', 'I sign').replace('your first', 'my first') + ". Polymarket: " + GO_POLY + " , where " + POLY_PERK + ") and wait until I say done. No profit promises.")

def readme(D):
    tpl = (ROOT / 'README.template.md').read_text(encoding='utf-8')
    t, b = D['tools'], D['bots']
    q = ASK.format(bots=len(b), tools=len(t), prompts=len(D['prompts']))
    feat = lambda cat, n: '\n'.join(tool_row(x, '') for x in sorted(by(t, 'category', cat), key=lambda x: -x['stars'])[:n])
    def bot_pick(k, n=3):
        order = {'auto': 0, 'approve': 1, 'practice': 2, 'research': 3}
        bs, names = [], set()
        for x in sorted(by(b, 'kind', k), key=lambda x: (order[x['mode']], x['name'])):
            if x['name'].lower() not in names: bs.append(x); names.add(x['name'].lower())
        bs = bs[:n]
        return '<br>'.join(f'<a href="grok-bots/bots/{x["id"]}.md"><img src="assets/faces/{x["id"]}.svg" width="18" height="18" align="top" alt=""></a> [{md(x["name"])}]({x["url"]})' for x in bs)
    kinds_rows = '\n'.join(f'| {icon(k)} **[{lab}](grok-bots/{k}.md)** | {len(by(b, "kind", k))} | ' + ' · '.join(
        f'{MODES[m][0]} {len([x for x in b if x["kind"] == k and x["mode"] == m])}' for m in MODES) + f' | {bot_pick(k)} |' for k, lab in BOT_KINDS)
    cat_rows = '\n'.join(f'| {icon(c)} **[{lab}](tools/README.md#{anchor(lab)})** | {len(by(t, "category", c))} | {sub} |'
                         for c, lab, sub in TOOL_CATS if by(t, 'category', c))
    tool_sections = ''
    for c, lab, sub in TOOL_CATS:
        if c == 'safety' or not by(t, 'category', c): continue
        tool_sections += f'### {icon(c, "", 22)} {lab}\n\n{sub}\n\n| Tool | Stars | Level | What it does |\n|---|--:|---|---|\n{feat(c, 5)}\n\n'
        rest = len(by(t, 'category', c)) - 5
        if rest > 0:  # a real button, not small print: the full list is where most tools live
            n_all = len(by(t, 'category', c))
            tool_sections += f'[![See all {n_all} {lab}]({see_all(n_all, lab)})](tools/README.md#{anchor(lab)})\n\n'
    grave = D['grave']
    vals = {
        'N_BOTS': len(b), 'N_TOOLS': len(t), 'N_PROMPTS': len(D['prompts']), 'N_MCP': len(by(t, 'category', 'mcp')),
        'N_SKILLS': len(by(t, 'category', 'skills')), 'N_GRAVE': len(grave), 'N_SITES': len(D['sites']),
        'N_AUTO': len(by(b, 'mode', 'auto')), 'N_APPROVE': len(by(b, 'mode', 'approve')), 'N_RESEARCH': len(by(b, 'mode', 'research')),
        'N_PRACTICE': len(by(b, 'mode', 'practice')),
        'N_PM': len(by(t, 'category', 'prediction')) + len(by(b, 'kind', 'pm')),
        'N_MEME': len(by(b, 'kind', 'meme')), 'N_PERPS': len(by(b, 'kind', 'perps')),
        'N_LESSONS': len(by(D['prompts'], 'group', 'lessons')), 'N_DAILY': len(by(D['prompts'], 'group', 'daily')), 'N_MODULES': len(by(D['prompts'], 'group', 'modules')),
        'STARS_SUM': f'{sum(x["stars"] for x in t) // 1000}k',
        'CHECKED': D['checked'], 'CHECKED_BADGE': D['checked'].replace('-', '--'),
        'ASK_CLAUDE': ask_url('https://claude.ai/new?q=', q), 'ASK_GROK': ask_url('https://grok.com/?q=', q),
        'KINDS_ROWS': kinds_rows, 'CAT_ROWS': cat_rows, 'TOOL_SECTIONS': tool_sections.rstrip() + '\n',
        'SAFETY_ROWS': '\n'.join(tool_row(x, '') for x in by(t, 'category', 'safety')),
        'SITE_ROWS': '\n'.join(f'| **[{md(s["name"])}]({s["url"]})** | {md(s["what"])} |' for s in D['sites'] if s['category'] == 'safety'),
        'GRAVE_TOP': ', '.join(f'**{g["repo"].split("/")[1]}** ({GKIND[g["kind"]].split(" ", 1)[1].lower()})' for g in grave[:6]),
        'REPO': REPO, 'PUMP': PUMP, 'PUMP_PERK': PUMP_PERK, 'FOMO': FOMO, 'POLY': POLY, 'FOMO_PERK': FOMO_PERK, 'POLY_PERK': POLY_PERK, 'FOMO_SHORT': FOMO_PERK.split(' (')[0], 'POLY_PERK_CAP': POLY_PERK[0].upper() + POLY_PERK[1:], 'POLY_PERK_SHORT': POLY_PERK.replace(' on Polymarket', ''),
    }
    for k, v in vals.items():
        tpl = tpl.replace('{{' + k + '}}', str(v))
    tpl = bust(iconize(tpl, ''))
    if '{{' in tpl: raise SystemExit('unfilled placeholder in README.template.md: ' + tpl[tpl.index('{{'):tpl.index('{{') + 40])
    return tpl

def bust(text):
    """Add ?v=<hash of the file> to the banner, button and logo images, so a redrawn image shows up at once instead of a cached one."""
    import hashlib, re as _re
    def v(m):
        f = ROOT / m.group(1)
        return m.group(0) if not f.exists() else f'{m.group(1)}?v={hashlib.sha1(f.read_bytes()).hexdigest()[:8]}"'
    return _re.sub(r'(assets/(?:hero-[a-z]+\.svg|buttons/[a-z-]+\.png|logos/[a-z]+\.png))"', v, text)

def see_all(n, lab):
    """shields.io for-the-badge button: dark 'See all N' on the left, light '<kind> ->' on the right."""
    from urllib.parse import quote
    esc = lambda x: quote(x.replace('-', '--').replace('_', '__').replace(' ', '_'), safe='_')
    return f'https://img.shields.io/badge/{esc(f"See all {n}")}-{esc(lab + " →")}-f3f3f1?style=for-the-badge&labelColor=0a0a0a'

def outputs():
    D = load_all()
    files = {'README.md': readme(D), 'tools/README.md': tools_index(D), 'grok-bots/README.md': bots_index(D),
             'prompts/README.md': prompts_index(D), 'graveyard.md': graveyard(D), 'levels/README.md': levels(D),
             'prompts/master/ALL.txt': '\n\n'.join((ROOT / p['file']).read_text(encoding='utf-8').rstrip() for p in by(D['prompts'], 'group', 'master')) + '\n'}
    for x in D['tools']: files[f'tools/{x["id"]}.md'] = tool_page(x)
    for k, lab in BOT_KINDS: files[f'grok-bots/{k}.md'] = bots_kind_page(D, k, lab)
    for x in D['bots']: files[f'grok-bots/bots/{x["id"]}.md'] = bot_page(x)
    return {rel: iconize(text, '../' * rel.count('/')) if rel.endswith('.md') else text for rel, text in files.items()}

def main():
    check = '--check' in sys.argv
    stale = []
    outs = outputs()
    for folder in ('tools', 'grok-bots', 'grok-bots/bots'):
        for f in (ROOT / folder).glob('*.md'):
            rel = f.relative_to(ROOT).as_posix()
            if rel not in outs:
                if check: stale.append(rel + ' (orphan)')
                else: f.unlink()
    for rel, text in outs.items():
        p = ROOT / rel
        if check:
            if not p.exists() or p.read_text(encoding='utf-8') != text: stale.append(rel)
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding='utf-8', newline='\n')
    if check:
        if stale: raise SystemExit('out of date, run python scripts/build.py: ' + ', '.join(stale[:10]))
        print('generated files are up to date')
    else:
        print('built', len(outs), 'files')

if __name__ == '__main__':
    main()
