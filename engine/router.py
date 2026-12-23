"""Central router: combines module scores, then a single book sizes, opens, stops and closes every trade.
The backtest and the paper account run this same code. There is no code here that can reach a broker."""
from . import signals

DAY = 86400


def route(bars, weights):
    """Weighted mean of the modules that have data. Returns (combined scores, {module: scores or None})."""
    parts = {k: signals.MODULES[k](bars) for k in weights}
    on = [k for k in parts if parts[k] is not None]; w = sum(weights[k] for k in on)
    return [sum(weights[k] * parts[k][i] for k in on) / w for i in range(len(bars))], parts


class Book:
    """Simulated account. Its whole state is JSON, so a paper run can stop and resume."""

    def __init__(self, cfg, state=None, halt=True):
        if cfg['mode'] != 'paper': raise ValueError('only paper mode exists: live trading is not implemented')
        self.r, self.c, self.enter, self.halt, self.crypto = cfg['risk'], cfg['costs'], cfg['enter'], halt, set(cfg['crypto'])
        e = cfg['start_equity']
        self.s = state or dict(cash=e, peak=e, pos={}, blocked={}, streak=0, half=0, halted=False, fees=0.0, curve=[], trades=[])

    def side_cost(self, m): return self.c['crypto_side'] if m in self.crypto else self.c['stock_side']

    def equity(self): return self.s['cash'] + sum(p['side'] * p['units'] * (p['last'] - p['entry']) for p in self.s['pos'].values())

    def _close(self, m, px, day, why):
        s, p = self.s, self.s['pos'].pop(m); fee = p['units'] * px * self.side_cost(m)
        gross = p['side'] * p['units'] * (px - p['entry']); s['cash'] += gross - fee; s['fees'] += fee
        pnl = gross - fee - p['paid']; s['trades'].append([m, p['side'], p['day'], day, p['entry'], px, round(pnl, 4), why])
        s['streak'] = s['streak'] + 1 if pnl < 0 else 0
        if s['streak'] == self.r['streak']: s['half'], s['streak'] = 10, 0

    def step(self, day, bars, score, atr):
        """One UTC day. bars: that day's bar per market. score, atr: values known at the previous close."""
        s, r = self.s, self.r; before = self.equity()
        for m in list(s['blocked']):                       # after a stop, wait until the signal goes away
            if m in score and score[m] * s['blocked'][m] <= 0: del s['blocked'][m]
        for m in list(s['pos']):
            if m in bars:
                p = s['pos'][m]; p['last'] = o = bars[m][1]
                if p['side'] * (o - p['stop']) <= 0: s['blocked'][m] = p['side']; self._close(m, o, day, 'stop')
                elif score.get(m, p['side']) * p['side'] <= 0: self._close(m, o, day, 'signal')
        eq = self.equity(); s['peak'] = max(s['peak'], eq)
        if self.halt and eq < s['peak'] * (1 - r['halt_drawdown']): s['halted'] = True
        if eq > before * (1 - r['daily_loss']) and not s['halted'] and eq > 0:
            picks = sorted((m for m in bars if abs(score.get(m, 0)) >= self.enter and atr.get(m)), key=lambda m: (-abs(score[m]), m))
            for m in picks:
                side = 1 if score[m] > 0 else -1
                if len(s['pos']) >= r['max_positions']: break
                if m in s['pos'] or m in s['blocked'] or (side < 0 and m not in self.crypto): continue
                o, d = bars[m][1], r['stop_atr'] * atr[m]
                used = sum(p['units'] * p['last'] for p in s['pos'].values())
                risk = r['per_trade'] / 2 if s['half'] > 0 else r['per_trade']
                units = min(eq * risk / d, eq * r['max_leverage'] / o, max(0, eq * r['max_exposure'] - used) / o)
                if units * o < 1 or d >= o: continue
                s['half'] = max(0, s['half'] - 1); fee = units * o * self.side_cost(m); s['cash'] -= fee; s['fees'] += fee
                s['pos'][m] = dict(side=side, units=units, entry=o, stop=o - side * d, last=o, paid=fee, day=day)
        for m in list(s['pos']):
            if m not in bars: continue
            p = s['pos'][m]; _, o, h, l, c = bars[m][:5]
            if p['side'] > 0 and m in self.crypto:
                f = p['units'] * o * self.c['long_funding_day']; s['cash'] -= f; p['paid'] += f
            if (l <= p['stop']) if p['side'] > 0 else (h >= p['stop']):
                s['blocked'][m] = p['side']; self._close(m, p['stop'], day, 'stop')
            else: p['last'] = c
        eq = self.equity(); s['peak'] = max(s['peak'], eq); s['curve'].append([day, round(eq, 4)])


class Feed:
    """Bars, scores and ATR of every market, served day by day without looking ahead."""

    def __init__(self, bars, scores):
        self.b, self.score = bars, scores
        self.atr = {m: signals.atr(b) for m, b in bars.items()}
        self.ix = {m: {x[0]: i for i, x in enumerate(b)} for m, b in bars.items()}

    def days(self, t0, t1): return sorted({t for ix in self.ix.values() for t in ix if t0 <= t < t1})

    def run(self, book, days, scores=None):
        sc = scores or self.score
        for t in days:
            bars, s, a = {}, {}, {}
            for m, ix in self.ix.items():
                i = ix.get(t)
                if i is not None and i > signals.WARM: bars[m] = self.b[m][i]; s[m] = sc[m][i-1]; a[m] = self.atr[m][i-1]
            book.step(t, bars, s, a)
        return book
