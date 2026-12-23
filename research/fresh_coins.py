"""The 1.5 ATR stop, 2R variant was picked after seeing BTC and ETH. Here it runs unchanged on coins not used before.

    python research/fresh_coins.py
"""
from datetime import datetime, timezone
import backtest_breakout as b

COINS = ('SOL-USD', 'BNB-USD', 'XRP-USD', 'ADA-USD', 'LTC-USD', 'DOGE-USD')
Y = lambda t: datetime.fromtimestamp(t['t0'], timezone.utc).year

if __name__ == '__main__':
    data = {s: b.candles(s) for s in COINS}
    for m in (1.5, 1):
        tr = sorted((t for s, c in data.items() for t in b.run(c, s, mult=m)), key=lambda t: t['t0'])
        print(f'== stop {m} ATR, target 2R. avgR matters here; the 1000-> column ignores the 3-position limit')
        print(b.line('all years', tr)); print(b.line('since 2021', [t for t in tr if Y(t) >= 2021])); print(b.line('since 2025', [t for t in tr if Y(t) >= 2025]))
        for s in COINS: print(b.line(' since 2021 ' + s, [t for t in tr if t['sym'] == s and Y(t) >= 2021]))
