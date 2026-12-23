"""Signal modules. Each returns one score per bar in [-1, 1], or None when it has no data for that market.
A score at index i uses bars up to i only. Parameters were fixed before any backtest."""
import statistics as st

clip = lambda x: max(-1.0, min(1.0, x))
WARM = 200


def _roll(x, n):
    """Rolling mean and standard deviation of the last n values, None until there are n."""
    out, s, q = [], 0.0, 0.0
    for i, v in enumerate(x):
        s += v; q += v * v
        if i >= n: s -= x[i-n]; q -= x[i-n] ** 2
        out.append((s / n, max(q / n - (s / n) ** 2, 0) ** .5) if i >= n - 1 else None)
    return out


def _rets(b): return [0.0] + [y[4] / x[4] - 1 for x, y in zip(b, b[1:])]


def _imb(b, i, n):
    v = sum(x[5] for x in b[i-n+1:i+1]); return 2 * sum(x[7] for x in b[i-n+1:i+1]) / v - 1 if v else 0.0


def flow(b):
    """Order flow: 7-day taker buy minus sell share, against its own last 180 days."""
    if not b or b[0][7] is None: return None
    im = [_imb(b, i, 7) if i >= 6 else 0.0 for i in range(len(b))]; r = _roll(im, 180)
    return [clip((im[i] - r[i][0]) / r[i][1] / 2) if i >= WARM and r[i][1] else 0.0 for i in range(len(b))]


def momentum(b):
    """90-day return measured in units of its own volatility."""
    r = _roll(_rets(b), 90)
    return [clip((b[i][4] / b[i-90][4] - 1) / (r[i][1] * 90 ** .5)) if i >= WARM and r[i][1] else 0.0 for i in range(len(b))]


def volatility(b):
    """Reversal: leans against a 5-day move larger than 2 standard deviations, else 0."""
    r, out = _roll(_rets(b), 60), []
    for i in range(len(b)):
        z = (b[i][4] / b[i-5][4] - 1) / (r[i-5][1] * 5 ** .5) if i >= WARM and r[i-5][1] else 0.0
        out.append(-clip(z / 4) if abs(z) > 2 else 0.0)
    return out


def whales(b):
    """Proxy for large players: unusual average trade size over 3 days, signed by who was the aggressor.
    It does not identify wallets or people."""
    if not b or b[0][6] is None: return None
    size = [x[5] * x[4] / x[6] if x[6] else 0.0 for x in b]
    r, out = _roll(size, 180), []
    for i in range(len(b)):
        z = (st.fmean(size[i-2:i+1]) - r[i][0]) / r[i][1] if i >= WARM and r[i][1] else 0.0
        out.append(clip(z / 3) * (1 if _imb(b, i, 3) > 0 else -1) if z > 1 else 0.0)
    return out


def channel(b):
    """The 55/20-day channel from research/slow_strategies.py: +1, -1 or 0."""
    out, s = [0.0] * len(b), 0
    for i in range(WARM, len(b)):
        c = b[i][4]; w55, w20 = b[i-55:i], b[i-20:i]
        if s > 0 and c < min(x[3] for x in w20) or s < 0 and c > max(x[2] for x in w20): s = 0
        if c > max(x[2] for x in w55): s = 1
        elif c < min(x[3] for x in w55): s = -1
        out[i] = float(s)
    return out


MODULES = {'flow': flow, 'momentum': momentum, 'volatility': volatility, 'whales': whales}


def atr(b, n=14):
    tr = [b[0][2] - b[0][3]] + [max(y[2] - y[3], abs(y[2] - x[4]), abs(y[3] - x[4])) for x, y in zip(b, b[1:])]
    return [m[0] if m else 0.0 for m in _roll(tr, n)]
