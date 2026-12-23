"""Backtest of the trade-1 idea with DESK_RULES.md sizing. Rules were fixed before looking at results.

    python research/backtest_breakout.py

Signal (on a completed UTC day): close below SMA50 and SMA200 -> sell stop 0.15% under that day's low.
Mirror for longs (close above both, buy stop above the high). The order lives 2 days.
Stop 1 x ATR14 from entry, target 2 x ATR14. If a daily bar touches stop and target, the stop counts.
Costs per side: 0.05% taker fee + 0.05% slippage. Longs also pay 0.03% a day of funding, shorts receive none.
Prices: Yahoo Finance daily spot candles (UTC), not the perp itself.
"""
import json, random, statistics as st, time, urllib.request
from datetime import datetime, timezone

COST, LONG_FUND, OFFSET, LIFE = 0.001, 0.0003, 0.0015, 2
RISK, MAXLEV, STREAK = 0.02, 3, 4


def candles(sym):
    now = int(time.time()) // 86400 * 86400
    url = f'https://query2.finance.yahoo.com/v8/finance/chart/{sym}?interval=1d&period1=1262304000&period2={now}'
    for i in range(6):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=15))
            break
        except OSError:
            if i == 5: raise
            time.sleep(4)
    r = r['chart']['result'][0]; q = r['indicators']['quote'][0]
    return [c for c in zip(r['timestamp'], q['open'], q['high'], q['low'], q['close']) if None not in c and c[0] < now]


def atr(c, i, n=14):
    return sum(max(c[k][2] - c[k][3], abs(c[k][2] - c[k-1][4]), abs(c[k][3] - c[k-1][4])) for k in range(i-n+1, i+1)) / n


def simulate(c, i, side, entry, dist, rr):
    """Trade filled on bar i. Returns (net R, exit bar, price return after costs)."""
    stop, target = entry - side * dist, entry + side * dist * rr
    for k in range(i, len(c)):
        _, o, h, l, _ = c[k]
        px = None
        if (l <= stop) if side > 0 else (h >= stop):
            px = stop if k == i else (min(stop, o) if side > 0 else max(stop, o))
        elif (h >= target) if side > 0 else (l <= target): px = target
        if px:
            ret = side * (px - entry) / entry - 2 * COST - (LONG_FUND * (k - i + 1) if side > 0 else 0)
            return ret / (dist / entry), k, ret
    return None


def run(c, sym, sides=(1, -1), mult=1.0, rr=2.0, rng=None):
    out, i = [], 200
    cl = [x[4] for x in c]
    while i < len(c) - 1:
        s50, s200, a = st.fmean(cl[i-49:i+1]), st.fmean(cl[i-199:i+1]), atr(c, i)
        side = 1 if cl[i] > max(s50, s200) else -1 if cl[i] < min(s50, s200) else 0
        res = None
        if rng:                                   # baseline: random day and side, entry at next open
            if rng.random() < 0.12:
                side = rng.choice(sides); e = c[i+1][1]; res = (simulate(c, i+1, side, e, a*mult, rr), i+1, side, e, a*mult)
        elif side in sides:
            trig = c[i][2] * (1 + OFFSET) if side > 0 else c[i][3] * (1 - OFFSET)
            for k in range(i+1, min(i+1+LIFE, len(c))):
                if (c[k][2] >= trig) if side > 0 else (c[k][3] <= trig):
                    e = max(trig, c[k][1]) if side > 0 else min(trig, c[k][1])
                    res = (simulate(c, k, side, e, a*mult, rr), k, side, e, a*mult); break
        if res and res[0]:
            (r, x, ret), k, side, e, d = res
            out.append(dict(sym=sym, t0=c[k][0], t1=c[x][0], side=side, r=r, ret=ret, d=d/e)); i = max(x, i+1)
        else: i += 1
    return out


def equity(trades, start=1000.0):
    """Sizes on closed balance at entry; 3x cap; half size for 10 trades after 4 losses in a row; no entry after -4% closed that day."""
    bal = peak = start; dd = 0; streak = half = 0; opened = []; day = {}; fills = 0
    events = sorted([(t['t0'], 1, n) for n, t in enumerate(trades)] + [(t['t1'], 2 if t['t1'] == t['t0'] else 0, n) for n, t in enumerate(trades)])
    size = {}
    for ts, kind, n in events:
        t = trades[n]
        if kind == 1:
            if day.get(ts, 0) <= -0.04 * bal: continue
            f = RISK / 2 if half > 0 else RISK
            half = max(0, half - 1); size[n] = min(bal * f / t['d'], bal * MAXLEV); fills += 1
        elif n in size:
            p = size[n] * t['ret']; bal += p; day[ts] = day.get(ts, 0) + p
            streak = streak + 1 if p < 0 else 0
            if streak == STREAK: half, streak = 10, 0
            peak = max(peak, bal); dd = max(dd, 1 - bal / peak)
    return bal, dd


def line(name, tr):
    if len(tr) < 2: return f'{name:34} n={len(tr)}'
    r = [t['r'] for t in tr]; m = st.fmean(r); se = st.stdev(r) / len(r) ** .5
    bal, dd = equity(tr)
    return f'{name:34} n={len(r):4} win={sum(x > 0 for x in r)/len(r):4.0%} avgR={m:+.3f} (95% {m-1.96*se:+.2f}..{m+1.96*se:+.2f}) 1000->{bal:7.0f} maxDD={dd:4.0%}'


if __name__ == '__main__':
    D = lambda ts: datetime.fromtimestamp(ts, timezone.utc).strftime('%Y-%m-%d')
    data = {s: candles(s) for s in ('BTC-USD', 'ETH-USD')}
    for s, c in data.items(): print(s, len(c), D(c[0][0]), D(c[-1][0]))
    go = lambda **k: sorted((t for s, c in data.items() for t in run(c, s, **k)), key=lambda t: t['t0'])
    both, short, long_ = go(), go(sides=(-1,)), go(sides=(1,))
    print(line('MAIN short only (trade 1)', short)); print(line('MAIN long+short', both)); print(line('long only', long_))
    last = both[-100:]
    print(line(f'last 100 L+S since {D(last[0]["t0"])}', last)); ls = short[-100:]
    print(line(f'last 100 short since {D(ls[0]["t0"])}', ls))
    for s in data: print(line('L+S ' + s, [t for t in both if t['sym'] == s]))
    for y in range(2015, 2027): print(line(f'L+S {y}', [t for t in both if D(t['t0'])[:4] == str(y)]))
    print('-- robustness, all shown, none selected')
    for m in (1, 1.5, 2):
        for rr in (1.5, 2, 3): print(line(f'L+S stop {m}ATR target {rr}R', go(mult=m, rr=rr)))
    print('-- random entries, same exits and costs')
    ms = []
    for seed in range(100):
        g = random.Random(seed); ms.append(st.fmean(t['r'] for s, c in data.items() for t in run(c, s, rng=g)))
    ms.sort(); print(f'avgR median {ms[50]:+.3f}, 5th..95th {ms[5]:+.3f}..{ms[94]:+.3f}; MAIN L+S beats {sum(st.fmean(t["r"] for t in both) > x for x in ms)}/100')
