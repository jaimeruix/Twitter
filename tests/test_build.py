import json
from pathlib import Path
import build

ROOT = Path(__file__).resolve().parent.parent


def test_generated_files_are_up_to_date():
    stale = [rel for rel, text in build.outputs().items() if (ROOT / rel).read_text(encoding='utf-8') != text]
    assert stale == [], 'run python scripts/build.py'


def test_readme_numbers_come_from_data():
    readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    tools = json.load(open(ROOT / 'data/tools.json', encoding='utf-8'))['tools']
    bots = json.load(open(ROOT / 'data/grok-bots.json', encoding='utf-8'))['bots']
    prompts = json.load(open(ROOT / 'data/prompts.json', encoding='utf-8'))['prompts']
    assert f'**{len(bots)} Grok Bots**' in readme
    assert f'**{len(tools)} open-source tools**' in readme
    assert f'**{len(prompts)} desk prompts**' in readme
    assert f'Grok_Bots-{len(bots)}-' in readme
    assert '{{' not in readme


def test_hero_shows_current_numbers():
    for mode in ('dark', 'light'):
        svg = (ROOT / f'assets/hero-{mode}.svg').read_text(encoding='utf-8')
        bots = json.load(open(ROOT / 'data/grok-bots.json', encoding='utf-8'))['bots']
        tools = json.load(open(ROOT / 'data/tools.json', encoding='utf-8'))['tools']
        assert f'data-n="{len(bots)}"' in svg and f'data-n="{len(tools)}"' in svg
