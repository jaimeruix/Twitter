"""Exam for the engine. Pass marks were written before the first run and all are needed:
1 net profit before 2024   2 net profit in the exam (2024 on)   3 exam Sharpe above equal-weight buy and hold
4 exam Sharpe above 95% of 100 runs with the signals shifted in time   5 at least 6 of 10 exam windows in profit

    python -m engine.backtest
"""
import json, random, statistics as st, time
from datetime import datetime, timezone
from pathlib import Path
from . import data, router

HERE = Path(__file__).parent
EXAM = int(datetime(2024, 1, 1, tzinfo=timezone.utc).timestamp())


def stats(curve):
    r = [y / x - 1 for x, y in zip(curve, curve[1:])]; sd = st.pstdev(r) if len(r) > 1 else 0
    peak = dd = 0
    for x in curve: peak = max(peak, x); dd = max(dd, 1 - x / peak)
    return dict(final=round(1000 * curve[-1] / curve[0], 1), sharpe=round(st.fmean(r) / sd * 365 ** .5, 2) if sd else 0, dd=round(dd, 3))


def hold(bars, days):
    """Equal weight in every market that already traded on the first day, never rebalanced, no costs."""
    px = {m: {x[0]: x[4] for x in b} for m, b in bars.items() if b[0][0] <= days[0]}
    last, base, out = {}, {}, []
    for t in days:
        for m, p in px.items():
            if t in p: last[m] = p[t]; base.setdefault(m, p[t])
        out.append(1000 * st.fmean(last[m] / base[m] for m in last))
    return out


def main():
    cfg = json.loads((HERE / 'config.json').read_text()); bars, failed = data.load(cfg)
    routed = {m: router.route(b, cfg['weights']) for m, b in bars.items()}
    feed = router.Feed(bars, {m: r[0] for m, r in routed.items()})
    run = lambda days, sc=None, c=cfg: router.Book(c, halt=False) if not days else feed.run(router.Book(c, halt=False), days, sc)
    curve = lambda b: [1000] + [x[1] for x in b.s['curve']]
    d0, d1 = feed.days(0, EXAM), feed.days(EXAM, 10 ** 11)
    d0 = [t for t in d0 if t >= 1514764800]                 # 2018 on: before that there are hardly any crypto bars
    dev, ex, bh = run(d0), run(d1), hold(bars, d1)
    rng, sh = random.Random(1), []
    first = {m: next((i for i, x in enumerate(b) if x[0] >= EXAM), len(b)) - 1 for m, b in bars.items()}
    for _ in range(100):
        q, z = rng.uniform(.1, .9), {}
        for m, s in feed.score.items():
            j = max(first[m], 0); w = s[j:]; k = int(len(w) * q); z[m] = s[:j] + w[k:] + w[:k]
        sh.append(stats(curve(run(d1, z)))['sharpe'])
    n = len(d1) // 10; win = [stats(curve(run(d1[i*n:(i+1)*n])))['final'] for i in range(10)]
    e, d, h = stats(curve(ex)), stats(curve(dev)), stats(bh); pct = sum(e['sharpe'] > x for x in sh) / 100
    marks = [d['final'] > 1000, e['final'] > 1000, e['sharpe'] > h['sharpe'], pct >= .95, sum(x > 1000 for x in win) >= 6]
    solo = {}
    for k in cfg['weights']:                                  # information only, not part of the marks
        sc = {m: r[1][k] or [0.0] * len(bars[m]) for m, r in routed.items()}; solo[k] = stats(curve(run(d1, sc)))
    nofee = json.loads(json.dumps(cfg)); nofee['costs'] = dict.fromkeys(cfg['costs'], 0)
    out = dict(date=datetime.now(timezone.utc).strftime('%Y-%m-%d'), markets=len(bars), failed=failed, dev=d, dev_trades=len(dev.s['trades']),
               exam=e, trades=len(ex.s['trades']), wins=sum(t[6] > 0 for t in ex.s['trades']), fees=round(ex.s['fees'], 1), open_profit=round(ex.equity() - ex.s['cash'], 1),
               hold=h, beats_shifted=pct, windows=win, marks=marks, passed=all(marks), solo=solo, no_costs=stats(curve(run(d1, None, nofee))),
               curve=[[t, round(x[1], 1), round(y, 1)] for t, x, y in zip(d1, ex.s['curve'], bh)][::3])
    (HERE / 'backtest.json').write_text(json.dumps(out))
    print(json.dumps({k: v for k, v in out.items() if k != 'curve'}, indent=1))


if __name__ == '__main__':
    t = time.time(); main(); print(f'{time.time() - t:.0f}s')
