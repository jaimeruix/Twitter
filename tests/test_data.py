import json
from pathlib import Path
import validate

ROOT = Path(__file__).resolve().parent.parent


def test_data_matches_schema_and_rules():
    assert validate.problems() == []


def test_tools_are_checked_and_dated():
    # 15.12: no 60-day rule. A quiet repo stays on the list; every tool carries its last push date and the check date
    d = json.load(open(ROOT / 'data/tools.json', encoding='utf-8'))
    from datetime import date
    checked = date.fromisoformat(d['checked'])
    for t in d['tools']:
        assert date.fromisoformat(t['pushed']) <= checked, f"{t['repo']} pushed after the check date"
        assert t['checked'] == d['checked'], f"{t['repo']} was not re-checked on {d['checked']}"


def test_every_listed_page_exists():
    tools = json.load(open(ROOT / 'data/tools.json', encoding='utf-8'))['tools']
    bots = json.load(open(ROOT / 'data/grok-bots.json', encoding='utf-8'))['bots']
    missing = [t['id'] for t in tools if not (ROOT / 'tools' / f"{t['id']}.md").exists()]
    missing += [b['id'] for b in bots if not (ROOT / 'grok-bots/bots' / f"{b['id']}.md").exists()]
    assert missing == []
