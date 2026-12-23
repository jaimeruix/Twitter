"""Three slow strategies, fixed before looking at any result. Nothing is tuned afterwards.

    python research/slow_strategies.py

A  trend     long while close > SMA200, else flat. Checked on Mondays.
B  channel   long on a 55-day high, short on a 55-day low, exit on the opposite 20-day extreme. Checked daily.
C  momentum  long while the 90-day return is positive, else flat. Checked on Mondays.

All: signal on a completed UTC day, trade at the next open, stop 3 x ATR14 from entry, 2% of equity at risk, 3x cap,
half size for 10 trades after 4 losses in a row. After a stop, wait for the signal to change before entering again.
Costs per side 0.05% fee + 0.05% slippage; longs pay 0.03% a day of funding, shorts receive none.

Pass marks, all needed (main book BTC + ETH, exam 2024-01-01 to today):
1 net profit before 2024   2 net profit in the exam   3 exam Sharpe above buy and hold (50/50 spot)
4 exam Sharpe above 95% of 300 runs with the same signals shifted in time   5 profit in at least 4 of 6 other coins in the exam
"""
import random, statistics as st
from datetime import datetime, timezone
import backtest_breakout as b

MAIN = ('BTC-USD', 'ETH-USD')
OTHER = ('SOL-USD', 'BNB-USD', 'XRP-USD', 'ADA-USD', 'LTC-USD', 'DOGE-USD')
EXAM = int(datetime(2024, 1, 1, tzinfo=timezone.utc).timestamp())


def signals(c, kind):
    cl, out, s = [x[4] for x in c], [0] * len(c), 0
    for i in range(200, len(c)):
        monday = datetime.fromtimestamp(c[i][0], timezone.utc).weekday() == 0
        if kind == 'A' and monday: s = int(cl[i] > st.fmean(cl[i-199:i+1]))
        if kind == 'C' and monday: s = int(cl[i] > cl[i-90])
        if kind == 'B':
            hi55, lo55 = max(x[2] for x in c[i-55:i]), min(x[3] for x in c[i-55:i])
            hi20, lo20 = max(x[2] for x in c[i-20:i]), min(x[3] for x in c[i-20:i])
            if s > 0 and cl[i] < lo20 or s < 0 and cl[i] > hi20: s = 0
            if cl[i] > hi55: s = 1
            elif cl[i] < lo55: s = -1
        out[i] = s
    return out


def book(data, sig, atrs, t0, t1):
    """Daily marked-to-market book. Returns (final equity from 1000, Sharpe, max drawdown, trade results)."""
    idx = {s: {x[0]: i for i, x in enumerate(c)} for s, c in data.items()}
    days = sorted({t for s in idx for t in idx[s] if t0 <= t < t1})
    cash, pos, blocked, curve, res, streak, half = 1000.0, {}, {}, [1000.0], [], 0, 0

    def close(s, px):
        nonlocal cash, streak, half
        p = pos.pop(s); pnl = p['side'] * p['u'] * (px - p['e']) - p['u'] * px * b.COST
        cash += pnl; tot = pnl - p['paid']; res.append(tot)
        streak = streak + 1 if tot < 0 else 0
        if streak == b.STREAK: half, streak = 10, 0

    for t in days:
        for s, c in data.items():
            i = idx[s].get(t)
            if not i or i < 201: continue
            want, (_, o, h, l, cl) = sig[s][i-1], c[i]
            if s in blocked and want != blocked[s]: del blocked[s]
            if s in pos and want != pos[s]['side']: close(s, o)
            if s not in pos and want and s not in blocked:
                eq = cash + sum(p['side'] * p['u'] * (p['last'] - p['e']) for p in pos.values())
                d = 3 * atrs[s][i-1]; f = b.RISK / 2 if half > 0 else b.RISK; half = max(0, half - 1)
                u = min(eq * f / d, eq * b.MAXLEV / o); fee = u * o * b.COST; cash -= fee
                pos[s] = dict(side=want, u=u, e=o, stop=o - want * d, paid=fee, last=o)
            if s in pos:
                p = pos[s]
                if p['side'] > 0: f = p['u'] * o * b.LONG_FUND; cash -= f; p['paid'] += f
                if (l <= p['stop']) if p['side'] > 0 else (h >= p['stop']):
                    blocked[s] = p['side']; close(s, min(p['stop'], o) if p['side'] > 0 else max(p['stop'], o))
                else: p['last'] = cl
        curve.append(cash + sum(p['side'] * p['u'] * (p['last'] - p['e']) for p in pos.values()))
    return stats(curve) + (res,)


def stats(curve):
    r = [y / x - 1 for x, y in zip(curve, curve[1:])]; sd = st.pstdev(r)
    peak = dd = 0
    for x in curve: peak = max(peak, x); dd = max(dd, 1 - x / peak)
    return curve[-1] / curve[0] * 1000, (st.fmean(r) / sd * 365 ** .5 if sd else 0), dd


def hold(data, t0, t1):
    cols = [{x[0]: x[4] for x in c if t0 <= x[0] < t1} for c in data.values()]
    days = sorted(set.intersection(*map(set, cols)))
    return stats([sum(k[t] / k[days[0]] for k in cols) for t in days])


if __name__ == '__main__':
    data = {s: b.candles(s) for s in MAIN + OTHER}
    atrs = {s: [0] * 14 + [b.atr(c, i) for i in range(14, len(c))] for s, c in data.items()}
    main = {s: data[s] for s in MAIN}; END = 10 ** 11
    f = lambda x: f'1000->{x[0]:6.0f} Sharpe={x[1]:+.2f} maxDD={x[2]:4.0%}'
    bh = hold(main, EXAM, END)
    print('buy and hold 50/50 spot, before 2024', f(hold(main, 0, EXAM)), '| exam', f(bh))
    for k, name in (('A', 'trend'), ('B', 'channel'), ('C', 'momentum')):
        sig = {s: signals(c, k) for s, c in data.items()}
        dev, ex = book(main, sig, atrs, 0, EXAM), book(main, sig, atrs, EXAM, END)
        sh, g = [], random.Random(1)
        for _ in range(300):
            z = {}
            for s in MAIN:
                j = next(i for i, x in enumerate(data[s]) if x[0] >= EXAM) - 1
                w = sig[s][j:]; q = g.randrange(60, len(w) - 60); z[s] = sig[s][:j] + w[q:] + w[:q]
            sh.append(book(main, z, atrs, EXAM, END)[1])
        pct = sum(ex[1] > x for x in sh) / 300
        oth = {s: book({s: data[s]}, sig, atrs, EXAM, END) for s in OTHER}; good = sum(x[0] > 1000 for x in oth.values())
        marks = [dev[0] > 1000, ex[0] > 1000, ex[1] > bh[1], pct >= .95, good >= 4]
        print(f'\n{k} {name}\n  before 2024 {f(dev)} trades={len(dev[3])}\n  EXAM        {f(ex)} trades={len(ex[3])} wins={sum(x > 0 for x in ex[3])}')
        print(f'  beats {pct:.0%} of shifted signals | other coins up: {good}/6', {s[:-4]: round(x[0]) for s, x in oth.items()})
        print('  marks', marks, 'PASS' if all(marks) else 'FAIL')
