"""Public market data, no keys. A bar is [day_ts, open, high, low, close, volume, trades, taker_buy_volume];
the last two are None for stocks. Only completed UTC days are returned."""
import json, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CACHE = Path(__file__).parent / 'cache'
BINANCE = 'https://data-api.binance.vision/api/v3/'
DAY = 86400
latency = []


def get(url, tries=5):
    for n in range(tries):
        t = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=15) as r:
                out = json.load(r)
            latency.append(time.time() - t)
            return out
        except (OSError, ValueError):
            if n == tries - 1: raise
            time.sleep(1.5 * (n + 1))


def crypto_bars(sym, today):
    out, start = [], 0
    while True:
        rows = get(f'{BINANCE}klines?symbol={sym}USDT&interval=1d&limit=1000&startTime={start}')
        out += [[r[0] // 1000, *map(float, r[1:6]), r[8], float(r[9])] for r in rows if r[0] // 1000 < today]
        if len(rows) < 1000: return out
        start = rows[-1][0] + 1


def stock_bars(sym, today):
    d = get(f'https://query2.finance.yahoo.com/v8/finance/chart/{sym}?interval=1d&period1=1420070400&period2={int(time.time())}')
    r = d['chart']['result'][0]; q = r['indicators']['quote'][0]
    rows = zip(r['timestamp'], q['open'], q['high'], q['low'], q['close'], q['volume'])
    return [[x[0] // DAY * DAY, *x[1:], None, None] for x in rows if None not in x and x[0] // DAY * DAY < today]


def load(cfg):
    """All markets as {name: bars}, cached per day. Returns (bars, failed names)."""
    today = int(time.time()) // DAY * DAY
    CACHE.mkdir(exist_ok=True)

    def one(job):
        sym, fn = job
        f = CACHE / f'{sym}-{today}.json'
        if f.exists(): return sym, json.loads(f.read_text())
        try: bars = fn(sym, today)
        except (OSError, ValueError, KeyError, TypeError): return sym, None
        for old in CACHE.glob(f'{sym}-*.json'): old.unlink()
        f.write_text(json.dumps(bars))
        return sym, bars

    with ThreadPoolExecutor(6) as p: a = list(p.map(one, [(s, crypto_bars) for s in cfg['crypto']]))
    with ThreadPoolExecutor(3) as p: a += list(p.map(one, [(s, stock_bars) for s in cfg['stocks']]))
    return {s: b for s, b in a if b}, [s for s, b in a if not b]


def quotes(coin):
    """Best (bid, ask) in dollars per venue. Binance quotes are in USDT and are converted by the caller."""
    def safe(f):
        try: return f()
        except (OSError, ValueError, KeyError): return None
    def bn():
        r = get(f'{BINANCE}ticker/bookTicker?symbol={coin}USDT', 2); return float(r['bidPrice']), float(r['askPrice'])
    def cb():
        r = get(f'https://api.exchange.coinbase.com/products/{coin}-USD/ticker', 2); return float(r['bid']), float(r['ask'])
    def kr(): return kraken(coin)
    return {k: v for k, v in (('binance', safe(bn)), ('coinbase', safe(cb)), ('kraken', safe(kr))) if v}


def kraken(coin):
    r = get(f'https://api.kraken.com/0/public/Ticker?pair={coin}USD', 2)['result']
    r = next(iter(r.values())); return float(r['b'][0]), float(r['a'][0])


def recent_trades(coin):
    """Last 1000 aggregated trades: (ts, usd value, 'buy' or 'sell')."""
    rows = get(f'{BINANCE}aggTrades?symbol={coin}USDT&limit=1000')
    return [(r['T'] / 1000, float(r['p']) * float(r['q']), 'sell' if r['m'] else 'buy') for r in rows]
