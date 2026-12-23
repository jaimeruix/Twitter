"""Daily paper run: updates two fictional accounts, scans live prices and rebuilds the dashboard. No real orders.

    python -m engine.paper

Each run processes every completed UTC day since the last one, with the same code as the backtest. Fills use that
day's open, so a trade shows up the day after. Accounts: "motor" (all modules, all markets) and "canal"
(55/20-day channel, BTC and ETH)."""
import json, statistics as st, time
from datetime import datetime, timezone
from pathlib import Path
from . import dashboard, data, router, signals

HERE = Path(__file__).parent
STATE = HERE / 'state/paper.json'


def arbitrage(cfg):
    """Best cross-venue spread per coin after estimated taker fees. Ignores transfer time, depth and slippage."""
    fee, out = cfg['arbitrage']['taker_fee_estimate'], []
    try: usdt = sum(data.kraken('USDT')) / 2
    except (OSError, ValueError, KeyError): return out
    for c in cfg['arbitrage']['coins']:
        q = data.quotes(c)
        if 'binance' in q: q['binance'] = tuple(x * usdt for x in q['binance'])
        best = max(((q[s][0] * (1 - fee[s]) / (q[b][1] * (1 + fee[b])) - 1, q[s][0] / q[b][1] - 1, b, s) for b in q for s in q if b != s), default=None)
        if best: out.append(dict(coin=c, net=best[0], gross=best[1], buy=best[2], sell=best[3]))
    return out


def big_trades(cfg):
    out = []
    for c in ('BTC', 'ETH', 'SOL'):
        try: out += [dict(coin=c, ts=t, usd=u, side=s) for t, u, s in data.recent_trades(c) if u >= cfg['big_trade_usd']]
        except (OSError, ValueError, KeyError): pass
    return sorted(out, key=lambda x: -x['usd'])[:8]


def main():
    cfg = json.loads((HERE / 'config.json').read_text()); today = int(time.time()) // data.DAY * data.DAY
    saved = json.loads(STATE.read_text()) if STATE.exists() else dict(start=today, next=today, accounts={})
    bars, failed = data.load(cfg)
    if not {'BTC', 'ETH'} <= set(bars): raise SystemExit('no BTC or ETH data: state left untouched, run again later')
    stale = [m for m in saved['accounts'].get('motor', {}).get('pos', {}) if m not in bars]
    if stale: raise SystemExit(f'no data for open positions {stale}: state left untouched, run again later')
    routed = {m: router.route(b, cfg['weights']) for m, b in bars.items()}
    pair = {m: bars[m] for m in ('BTC', 'ETH')}
    feeds = {'motor': router.Feed(bars, {m: r[0] for m, r in routed.items()}), 'canal': router.Feed(pair, {m: signals.channel(b) for m, b in pair.items()})}
    books = {}
    for name, f in feeds.items():
        books[name] = f.run(router.Book(cfg, saved['accounts'].get(name)), f.days(saved['next'], today))
    btc = {x[0]: x for x in bars['BTC']}; first = btc.get(saved['start'])
    bench = [[t, round(1000 * btc[t][4] / first[1], 1)] for t in sorted(btc) if t >= saved['start']] if first else []
    saved = dict(start=saved['start'], next=today, accounts={k: b.s for k, b in books.items()})
    STATE.write_text(json.dumps(saved, indent=1) + '\n')
    sig = sorted(((m, feeds['motor'].score[m][-1], {k: (v[-1] if v else None) for k, v in routed[m][1].items()}) for m in bars), key=lambda x: -abs(x[1]))
    for m, side in (('BTC', feeds['canal'].score['BTC'][-1]), ('ETH', feeds['canal'].score['ETH'][-1])): print('canal', m, side)
    view = dict(now=datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC'), start=saved['start'], markets=len(bars), failed=failed, bench=bench,
                accounts={k: dict(s=b.s, equity=b.equity()) for k, b in books.items()}, signals=sig[:12], enter=cfg['enter'],
                active={k: sum(1 for r in routed.values() if r[1][k]) for k in cfg['weights']}, arb=arbitrage(cfg), big=big_trades(cfg), big_min=cfg['big_trade_usd'],
                latency=round(1000 * st.median(data.latency)) if data.latency else None, bt=json.loads((HERE / 'backtest.json').read_text()))
    (HERE / 'dashboard.html').write_text(dashboard.page(view), encoding='utf-8')
    for k, b in books.items(): print(k, 'equity', round(b.equity(), 2), 'open', list(b.s['pos']), 'closed', len(b.s['trades']), 'halted', b.s['halted'])
    print('failed markets', failed, '| arbitrage over 0 after fees', [a for a in view['arb'] if a['net'] > 0])


if __name__ == '__main__': main()
