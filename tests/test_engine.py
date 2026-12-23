"""Offline tests of the paper engine: no network, synthetic bars."""
import json, math
from pathlib import Path
import pytest
from engine import router, signals

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / 'engine/config.json').read_text())
D = 86400


def bars(n=400, seed=1, drift=.002):
    p, out = 100.0, []
    for i in range(n):
        o = p; p *= 1 + drift + .02 * math.sin(i * 1.7 + seed)
        out.append([i * D, o, max(o, p) * 1.01, min(o, p) * .99, p, 1000 + i % 7, 50 + i % 5, 500 + 100 * math.sin(i / 9 + seed)])
    return out


def test_live_mode_is_refused():
    with pytest.raises(ValueError): router.Book({**CFG, 'mode': 'live'})


@pytest.mark.parametrize('name', [*signals.MODULES, 'channel'])
def test_scores_bounded_and_no_lookahead(name):
    b = bars(); f = getattr(signals, name); full, cut = f(b), f(b[:320])
    assert all(-1 <= x <= 1 for x in full) and full[:320] == pytest.approx(cut)


def test_stocks_have_no_flow_or_whales():
    b = [x[:6] + [None, None] for x in bars()]
    combined, parts = router.route(b, CFG['weights'])
    assert parts['flow'] is None and parts['whales'] is None and any(combined)


def test_size_risks_two_percent_and_stop_closes():
    k = router.Book(CFG); day = lambda o, h, l, c: {'BTC': [0, o, h, l, c]}
    k.step(0, day(100, 101, 99, 100), {'BTC': 1}, {'BTC': 2})
    p = k.s['pos']['BTC']; assert p['stop'] == 94 and p['units'] * 6 == pytest.approx(20)
    k.step(D, day(100, 100, 90, 92), {'BTC': 1}, {'BTC': 2})
    assert not k.s['pos'] and -21.5 < k.s['trades'][0][6] < -20 and k.s['trades'][0][7] == 'stop'
    k.step(2 * D, day(92, 93, 91, 92), {'BTC': 1}, {'BTC': 2}); assert not k.s['pos']      # blocked after a stop


def test_gap_through_stop_fills_at_open():
    k = router.Book(CFG); k.step(0, {'BTC': [0, 100, 101, 99, 100]}, {'BTC': 1}, {'BTC': 2})
    k.step(D, {'BTC': [D, 80, 81, 79, 80]}, {'BTC': 1}, {'BTC': 2}); assert k.s['trades'][0][5] == 80


def test_limits_positions_and_stock_shorts():
    ms = ['BTC', 'ETH', 'SOL', 'XRP', 'AAPL']; b = {m: [0, 100, 101, 99, 100] for m in ms}
    k = router.Book(CFG); k.step(0, b, {m: -1 for m in ms}, {m: 2 for m in ms})
    assert len(k.s['pos']) == 3 and 'AAPL' not in k.s['pos']


def test_drawdown_halt_stops_new_trades():
    k = router.Book(CFG); k.s['peak'] = 2000
    k.step(0, {'BTC': [0, 100, 101, 99, 100]}, {'BTC': 1}, {'BTC': 2}); assert k.s['halted'] and not k.s['pos']


def test_streak_halves_size():
    k = router.Book(CFG); k.s['half'] = 10
    k.step(0, {'BTC': [0, 100, 101, 99, 100]}, {'BTC': 1}, {'BTC': 2}); assert k.s['pos']['BTC']['units'] * 6 == pytest.approx(10)


def test_equity_equals_trades_and_resume_matches():
    b = {'BTC': bars(), 'ETH': bars(seed=4, drift=-.002)}
    f = router.Feed(b, {m: router.route(x, CFG['weights'])[0] for m, x in b.items()}); days = f.days(0, 10 ** 9)
    full = f.run(router.Book(CFG), days)
    half = f.run(router.Book(CFG), days[:300]); back = f.run(router.Book(CFG, json.loads(json.dumps(half.s))), days[300:])
    assert back.s['curve'] == full.s['curve'] and full.s['trades']
    open_ = sum(p['side'] * p['units'] * (p['last'] - p['entry']) - p['paid'] for p in full.s['pos'].values())
    assert full.equity() == pytest.approx(1000 + sum(t[6] for t in full.s['trades']) + open_, abs=.01)
