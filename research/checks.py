"""Checks on backtest_breakout.py: hourly fills for the last ~2 years, recent years per variant, sizing rules on and off.

    python research/checks.py
"""
import json, time, urllib.request, statistics as st
from datetime import datetime, timezone
import backtest_breakout as b

D = lambda ts: datetime.fromtimestamp(ts, timezone.utc).strftime('%Y-%m-%d')


def hourly(sym):
    for i in range(6):
        try:
            u = f'https://query2.finance.yahoo.com/v8/finance/chart/{sym}?interval=1h&range=729d'
            r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20))['chart']['result'][0]
            q = r['indicators']['quote'][0]
            return [c for c in zip(r['timestamp'], q['open'], q['high'], q['low'], q['close']) if None not in c]
        except OSError: time.sleep(4)
    raise SystemExit('hourly data unavailable')


def run_hourly(c, h, sym, mult, rr, sides=(1, -1)):
    """Same signal from daily bars, but entry, stop and target are found on hourly bars."""
    out, free, j = [], 0, 0
    cl = [x[4] for x in c]
    for i in range(200, len(c)):
        t0 = c[i][0] + 86400
        if t0 < h[0][0] or t0 < free: continue
        s50, s200, a = st.fmean(cl[i-49:i+1]), st.fmean(cl[i-199:i+1]), b.atr(c, i) * mult
        side = 1 if cl[i] > max(s50, s200) else -1 if cl[i] < min(s50, s200) else 0
        if side not in sides: continue
        trig = c[i][2] * (1 + b.OFFSET) if side > 0 else c[i][3] * (1 - b.OFFSET)
        while j < len(h) and h[j][0] < t0: j += 1
        k = j
        while k < len(h) and h[k][0] < t0 + b.LIFE * 86400:
            if (h[k][2] >= trig) if side > 0 else (h[k][3] <= trig):
                e = max(trig, h[k][1]) if side > 0 else min(trig, h[k][1])
                stop, tgt = e - side * a, e + side * a * rr
                for m in range(k, len(h)):
                    _, o, hi, lo, _ = h[m]
                    if (lo <= stop) if side > 0 else (hi >= stop): px = stop if m == k else (min(stop, o) if side > 0 else max(stop, o))
                    elif (hi >= tgt) if side > 0 else (lo <= tgt): px = tgt
                    else: continue
                    ret = side * (px - e) / e - 2 * b.COST - (b.LONG_FUND * (m - k + 1) / 24 if side > 0 else 0)
                    d0 = lambda x: h[x][0] // 86400 * 86400
                    out.append(dict(sym=sym, t0=d0(k), t1=d0(m), side=side, r=ret / (a / e), ret=ret, d=a / e)); free = h[m][0] + 3600
                    break
                else: free = 9e18
                break
            k += 1
    return out


if __name__ == '__main__':
    S = ('BTC-USD', 'ETH-USD'); data = {s: b.candles(s) for s in S}; hr = {s: hourly(s) for s in S}
    print('hourly from', D(hr['BTC-USD'][0][0])); start = hr['BTC-USD'][0][0]
    key = lambda t: t['t0']
    print('-- hourly fills vs daily fills, same period')
    for m, rr in ((1, 2), (1.5, 2), (2, 2), (2, 3)):
        t = sorted((x for s in S for x in run_hourly(data[s], hr[s], s, m, rr)), key=key)
        d = sorted((x for s in S for x in b.run(data[s], s, mult=m, rr=rr) if x['t0'] >= start), key=key)
        print(b.line(f'HOURLY {m}ATR {rr}R', t)); print(b.line(f' daily {m}ATR {rr}R', d))
        if (m, rr) == (1, 2):
            sh = sorted((x for s in S for x in run_hourly(data[s], hr[s], s, m, rr, (-1,))), key=key)
            print(b.line('HOURLY short only (trade 1)', sh)); print(b.line(f'HOURLY last 100 since {D(t[-100]["t0"])}', t[-100:]))
            print(b.line('HOURLY last 100 shorts', sh[-100:]))
    print('-- daily fills, before 2021 / from 2021')
    for m, rr in ((1, 2), (1.5, 2), (2, 2), (2, 3)):
        a = sorted((x for s in S for x in b.run(data[s], s, mult=m, rr=rr)), key=key)
        for n, f in (('<2021', lambda x: D(x['t0']) < '2021'), ('>=2021', lambda x: D(x['t0']) >= '2021')): print(b.line(f'{m}ATR {rr}R {n}', [x for x in a if f(x)]))
    print('-- plain 2% per trade, without streak and daily rules')
    a = sorted((x for s in S for x in b.run(data[s], s)), key=key)
    for n, f in (('all', lambda x: 1), ('2018', lambda x: D(x['t0'])[:4] == '2018')):
        e = 1000
        for x in a:
            if f(x): e *= 1 + .02 * x['r']
        print(n, round(e), b.line('with desk rules', [x for x in a if f(x)]))
