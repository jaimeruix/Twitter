<div align="center">

<a href="https://github.com/{{REPO}}">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">
    <img alt="AI Trading Desk: a full trading desk on any AI model, in one repo. {{N_BOTS}} Grok Bots, {{N_TOOLS}} open-source tools, {{N_PROMPTS}} desk prompts." src="assets/hero-light.svg" width="100%">
  </picture>
</a>

<br>

[![Grok Bots](https://img.shields.io/badge/Grok_Bots-{{N_BOTS}}-f3f3f1?style=flat-square&labelColor=0a0a0a)](grok-bots/README.md)
[![Tools](https://img.shields.io/badge/open--source_tools-{{N_TOOLS}}-00c972?style=flat-square&labelColor=0a0a0a)](tools/README.md)
[![MCP](https://img.shields.io/badge/MCP_servers-{{N_MCP}}-ff9800?style=flat-square&labelColor=0a0a0a)](tools/README.md#mcp-servers-and-clis)
[![Prompts](https://img.shields.io/badge/desk_prompts-{{N_PROMPTS}}-9159fe?style=flat-square&labelColor=0a0a0a)](prompts/README.md)
[![Graveyard](https://img.shields.io/badge/graveyard-{{N_GRAVE}}-777777?style=flat-square&labelColor=0a0a0a)](graveyard.md)
[![Verified](https://img.shields.io/badge/last_verified-{{CHECKED_BADGE}}-1084fe?style=flat-square&labelColor=0a0a0a)](CHANGELOG.md)
[![Checks](https://img.shields.io/github/actions/workflow/status/{{REPO}}/checks.yml?branch=main&style=flat-square&label=checks&labelColor=0a0a0a&logo=github)](https://github.com/{{REPO}}/actions/workflows/checks.yml)
[![License](https://img.shields.io/badge/license-MIT_+_CC_BY_4.0-f3f3f1?style=flat-square&labelColor=0a0a0a)](LICENSE)

<a href="https://x.com/intent/follow?screen_name=savipww"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/buttons/follow-dark.png"><img alt="Follow @savipww on X" src="assets/buttons/follow-light.png" height="48"></picture></a>&nbsp;
<a href="{{FOMO}}"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/buttons/trade-dark.png"><img alt="Trade on fomo" src="assets/buttons/trade-light.png" height="48"></picture></a>&nbsp;
<a href="{{POLY}}"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/buttons/predict-dark.png"><img alt="Predict here on Polymarket" src="assets/buttons/predict-light.png" height="48"></picture></a>&nbsp;
<a href="https://grokbots.trade"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/buttons/site-dark.png"><img alt="grokbots.trade" src="assets/buttons/site-light.png" height="48"></picture></a>&nbsp;<a href="https://aidesk.trade"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/buttons/desk-dark.png"><img alt="aidesk.trade" src="assets/buttons/desk-light.png" height="48"></picture></a>&nbsp;
<a href="https://t.me/+GrPfolvACZg2OTMy"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/buttons/telegram-dark.png"><img alt="Telegram" src="assets/buttons/telegram-light.png" height="48"></picture></a>

<sub>fomo through the Trade on fomo link: {{FOMO_PERK}}. {{POLY_PERK_CAP}}.</sub>

**[[[I:grokbots]] Grok Bots](grok-bots/README.md)** &nbsp;·&nbsp;
**[[[I:tools]] Tools](tools/README.md)** &nbsp;·&nbsp;
**[[[I:prompts]] Prompts](prompts/README.md)** &nbsp;·&nbsp;
**[[[I:checklists]] Checklists](checklists/README.md)** &nbsp;·&nbsp;
**[[[I:levels]] Levels](levels/README.md)** &nbsp;·&nbsp;
**[[[I:quick]] 10-minute desk](checklists/desk-in-10-minutes.md)** &nbsp;·&nbsp;
**[[[I:guides]] Guides](guides/README.md)** &nbsp;·&nbsp;
**[[[I:graveyard]] Graveyard](graveyard.md)** &nbsp;·&nbsp;
**[[[I:layers]] Desk on aidesk.trade](https://aidesk.trade)**

<sub>Star it so you can find it again. New bots and tools land here as they are checked, posted first on <a href="https://x.com/savipww">@savipww</a>.</sub>

</div>

---

## [[I:info]] What is this?

Everything people sell as a "trading desk" in paid groups, laid out in the open: the bots, the agents, the data feeds, the prompts that tie them together and the rules that keep you alive. Pick any brain: Grok, Claude, Codex or Gemini. The desk is the same.

- [[I:grokbots]] **{{N_BOTS}} Grok Bots**, every link checked, each labeled by how it trades: {{N_RESEARCH}} research only, {{N_APPROVE}} wait for your click, {{N_AUTO}} trade on their own.
- [[I:tools]] **{{N_TOOLS}} open-source tools** with {{STARS_SUM}} GitHub stars between them: bots, agent desks, prediction market engines, data feeds. None archived; a quiet repo stays with its last push date.
- [[I:hands]] **{{N_MCP}} MCP servers and CLIs** and **{{N_SKILLS}} skill packs**, so Claude Code, Codex or Gemini CLI can read markets and talk to exchanges.
- [[I:prompts]] **{{N_PROMPTS}} desk prompts**: a 21-part master prompt that interviews you and builds the desk, {{N_LESSONS}} lessons, {{N_DAILY}} daily routines and {{N_MODULES}} modules.
- [[I:checklists]] **Checklists** for rugs, fake bots, risk and going live, plus [levels](levels/README.md) from first bot to your own engine.
- [[I:graveyard]] **A graveyard of {{N_GRAVE}}**: archived repos, stale wrappers and the volume-bot spam that fills other lists.

> [!TIP]
> **Fastest path:** add 3 research bots from [Grok Bots](grok-bots/README.md) (research bots can't place an order), then paste [lesson 1](prompts/lessons/lesson-01-read-the-fomo-perps-screen.txt) into Grok Bot. Ten minutes, no code, no money at risk. The full path is in [desk in 10 minutes](checklists/desk-in-10-minutes.md).

[![Ask Claude: build my trading desk](https://img.shields.io/badge/Ask_Claude:_build_my_trading_desk-→-D97757?style=for-the-badge&logo=claude&logoColor=white)]({{ASK_CLAUDE}})
[![Ask Grok: build my trading desk](https://img.shields.io/badge/Ask_Grok:_build_my_trading_desk-→-0a0a0a?style=for-the-badge&logoColor=white)]({{ASK_GROK}})

<sub>Opens a chat with the prompt filled in. It asks you 3 questions and picks your starter desk from this repo.</sub>

[[I:layers]] **The whole desk on one page:** tools by category, every prompt with a Copy button, checklists and levels at [aidesk.trade](https://aidesk.trade).

---

## [[I:path]] Pick your path

| I want... | Start with | Then |
|---|---|---|
| [[I:learn]] **To learn without risking money** | [Lessons 1 to 4](prompts/README.md#lessons) | [Level 1](levels/README.md#level-1--beginner-watch-and-learn-week-1) |
| <img src="assets/icons/meme.svg" width="20" height="20" align="top" alt=""> **An edge on memecoins** | [{{N_MEME}} memecoin Grok Bots](grok-bots/meme.md) | [Rug and scam checklist](checklists/rug-and-scam.md) |
| <img src="assets/icons/perps.svg" width="20" height="20" align="top" alt=""> **To trade perps with an AI co-pilot** | [{{N_PERPS}} perps Grok Bots](grok-bots/perps.md) | [Master prompt](prompts/master/ALL.txt) on <img src="assets/logos/fomo.png" width="20" height="20" align="top" alt=""> [fomo]({{FOMO}}) |
| <img src="assets/icons/pm.svg" width="20" height="20" align="top" alt=""> **Prediction markets** | [{{N_PM}} bots and tools](tools/README.md#prediction-markets) | [[GH:Kalshi]] [[GH:Polymarket]] [Kalshi and Polymarket bots](grok-bots/pm.md) |
| [[I:terminal]] **Claude Code or Codex to run my desk** | [AGENTS.md](AGENTS.md) + [skills/trading-desk](skills/trading-desk/SKILL.md) | [MCP servers](tools/README.md#mcp-servers-and-clis) |
| [[I:server]] **My own bot on my own server** | [Open trading bots](tools/README.md#open-trading-bots) | [Before you go live](checklists/before-you-go-live.md) |
| [[I:lab]] **To test an idea before money** | [Data, models and journals](tools/README.md#data-models-and-journals) | [Risk rules](checklists/risk-rules.md) |

**Or use a coding agent.** Open this repo in Claude Code, Codex or Gemini CLI and say: *set up my trading desk*. It follows [AGENTS.md](AGENTS.md): asks what you trade, installs only what you pick, writes your rules to `DESK_RULES.md` and stops before any order. Grok Bot users: [GROKBOT.md](GROKBOT.md).

---

## [[I:layers]] The desk, layer by layer

| Layer | What does the job | Where |
|---|---|---|
| [[I:brain]] **Brain** | Any model: [[B:grok]] Grok, [[B:claude]] Claude, [[B:openai]] GPT/Codex, [[B:googlegemini]] Gemini | [AGENTS.md](AGENTS.md) · [GROKBOT.md](GROKBOT.md) |
| [[I:eyes]] **Eyes** | Grok Bots that watch news, wallets, funding and odds for you | [Grok Bots](grok-bots/README.md) |
| [[I:hands]] **Hands** | MCP servers and CLIs that read markets and place orders on [[GH:hyperliquid-dex]] Hyperliquid, [[B:binance]] Binance, [[GH:Kalshi]] Kalshi, [[GH:Polymarket]] Polymarket and more | [MCP servers](tools/README.md#mcp-servers-and-clis) |
| [[I:engine]] **Engine** | Open bots and agent desks that run your rules 24/7 | [Bots](tools/README.md#open-trading-bots) · [Agents](tools/README.md#ai-agent-desks) |
| [[I:playbook]] **Playbook** | Prompts that interview you, build, test and report | [Prompts](prompts/README.md) |
| [[I:brakes]] **Brakes** | Risk rules, kill switch, scam checks | [Checklists](checklists/README.md) |
| [[I:venue]] **Venue** | Where the orders go. Memecoins and perps (perps go through Hyperliquid): <img src="assets/logos/fomo.png" width="20" height="20" align="top" alt=""> fomo, where savipww trades ({{FOMO_SHORT}} through the link). Prediction markets: <img src="assets/logos/polymarket.png" width="20" height="20" align="top" alt=""> Polymarket, where {{POLY_PERK_SHORT}} | [Trade on fomo]({{FOMO}}) · [Predict here]({{POLY}}) |

### [[I:compare]] How this compares

| | This repo | Paid "desk" group | One bot on its own |
|---|---|---|---|
| Price | Free | Monthly fee | Free or fee |
| You can read every line | Yes | No | Sometimes |
| Works with any model | [[B:grok]] [[B:claude]] [[B:openai]] [[B:googlegemini]] | Whatever they chose | One |
| Risk rules and kill switch | [Written out](checklists/risk-rules.md), yours to set | Their call | Rarely |
| Tells you what it dropped and why | [{{N_GRAVE}} entries](graveyard.md) | No | No |
| Promises returns | Never | Often | Often |

---

## [[I:grokbots]] Grok Bots

{{N_BOTS}} bots in 8 categories. [[M:research]] research only · [[M:practice]] practice account · [[M:approve]] you approve · [[M:auto]] trades on its own. Each one has its own page and an **Add** link.

| Category | Bots | By mode | Most hands-on |
|---|--:|---|---|
{{KINDS_ROWS}}

<sub>Browse them with filters on [grokbots.trade](https://grokbots.trade), or get the raw data in [`data/grok-bots.json`](data/grok-bots.json).</sub>

---

## [[I:tools]] Open-source tools

{{N_TOOLS}} repos, each checked with the GitHub API on {{CHECKED}}: exists, not archived, real star count; the last code push date sits next to each repo. We did not run them: read the code before you hand anything a key.

| Shelf | Tools | What is on it |
|---|--:|---|
{{CAT_ROWS}}

{{TOOL_SECTIONS}}
---

## [[I:prompts]] Prompts

{{N_PROMPTS}} prompts by [@savipww](https://x.com/savipww). Written for Grok Bot, they work in any agent with a browser and a shell.

| Set | What you get |
|---|---|
| [**Master prompt**](prompts/master/ALL.txt) (21 parts) | Interviews you with 9 questions, writes your desk rules, builds the agents, tests them, sets routines. Nothing moves money until you type LIVE. |
| [**Lessons**](prompts/README.md#lessons) ({{N_LESSONS}}) | Each opens the real exchange screen and teaches one thing: margin, liquidation, funding, stops, memecoin safety. Then a quiz. |
| [**Every day**](prompts/README.md#every-day) ({{N_DAILY}}) | Morning check, stop/flat/kill, why did it lose, weekly tune. |
| [**Modules**](prompts/README.md#modules) ({{N_MODULES}}) | Memecoin tracking, token safety, backtests, analyst agents, perps data, news, alerts. |
| [**Skill**](skills/trading-desk/SKILL.md) | The desk rules packed as a SKILL.md for Claude Code and Codex. |

---

## [[I:checklists]] Checklists

| | |
|---|---|
| [[I:bomb]] [Rug and scam](checklists/rug-and-scam.md) | 12 checks before you buy any token |
| [[I:mask]] [Fake bots and repos](checklists/fake-bots-and-repos.md) | How to spot bought stars, drainer "snipers" and clone bots |
| [[I:brakes]] [Risk rules](checklists/risk-rules.md) | The numbers to write down before the first order, with a calculator |
| [[I:quick]] [Desk in 10 minutes](checklists/desk-in-10-minutes.md) | From zero to a working research desk, no code |
| [[I:golive]] [Before you go live](checklists/before-you-go-live.md) | The gate between practice and real orders |

### [[I:shield]] Safety tools

| Tool | Stars | Level | What it does |
|---|--:|---|---|
{{SAFETY_ROWS}}

| Site | What it is for |
|---|---|
{{SITE_ROWS}}

---

## [[I:graveyard]] The graveyard

{{N_GRAVE}} repos you will see in other lists that we left out: {{GRAVE_TOP}}, and more. [See all and why →](graveyard.md)

---

## [[I:contribute]] Contribute

Found a bot, a tool or a dead link? [Open an issue](https://github.com/{{REPO}}/issues/new/choose) or send a PR: edit one entry in [`data/tools.json`](data/tools.json), run `python scripts/build.py`, done. Rules in [CONTRIBUTING.md](CONTRIBUTING.md). Credits for data and ideas we reused are in [CREDITS.md](CREDITS.md).

## [[I:license]] License and disclaimer

Code MIT, written content and data CC BY 4.0. Bot names, descriptions and faces belong to their authors and to xAI, quoted to identify each bot, and are not covered by that license. Each linked tool keeps its own license, logos belong to their owners. This is not financial advice: bots lose money too, leverage can take the whole margin, and nobody here will ask for your keys. Full text in [DISCLAIMER.md](DISCLAIMER.md).

---

<div align="center">

**New bots, tools and desk setups, posted first on X.**

<a href="https://x.com/intent/follow?screen_name=savipww"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/buttons/follow-dark.png"><img alt="Follow @savipww on X" src="assets/buttons/follow-light.png" height="48"></picture></a>&nbsp;
<a href="{{FOMO}}"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/buttons/trade-dark.png"><img alt="Trade on fomo" src="assets/buttons/trade-light.png" height="48"></picture></a>&nbsp;
<a href="{{POLY}}"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/buttons/predict-dark.png"><img alt="Predict here on Polymarket" src="assets/buttons/predict-light.png" height="48"></picture></a>&nbsp;
<a href="https://grokbots.trade"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/buttons/site-dark.png"><img alt="grokbots.trade" src="assets/buttons/site-light.png" height="48"></picture></a>&nbsp;<a href="https://aidesk.trade"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/buttons/desk-dark.png"><img alt="aidesk.trade" src="assets/buttons/desk-light.png" height="48"></picture></a>&nbsp;
<a href="https://t.me/+GrPfolvACZg2OTMy"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/buttons/telegram-dark.png"><img alt="Telegram" src="assets/buttons/telegram-light.png" height="48"></picture></a>

<sub>Made by <a href="https://x.com/savipww">@savipww</a> · <a href="https://grokbots.trade">grokbots.trade</a> · Last verified {{CHECKED}} · Not affiliated with xAI, Anthropic, OpenAI, Google or any project listed</sub>

</div>
