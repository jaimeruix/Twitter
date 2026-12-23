"""Risk calculator for the desk rules. Pure Python, no dependencies.

    python examples/risk_calc.py --account 1000 --risk 1 --entry 100000 --stop 98500 --leverage 5 --max-leverage 40

Prints the position size that loses exactly your risk at the stop, the margin it needs,
and where liquidation sits, so you can check the stop is hit long before liquidation.
"""
import argparse


def position_size(account, risk_pct, entry, stop):
    """Position size in dollars that loses risk_pct of account if the stop fills at its price."""
    if account <= 0 or risk_pct <= 0: raise ValueError('account and risk must be positive')
    if entry <= 0 or stop <= 0 or entry == stop: raise ValueError('entry and stop must be positive and different')
    stop_distance = abs(entry - stop) / entry
    return account * risk_pct / 100 / stop_distance


def margin_needed(size, leverage):
    if leverage < 1: raise ValueError('leverage is at least 1')
    return size / leverage


def liquidation_price(entry, leverage, side, max_leverage):
    """Rough isolated liquidation price when maintenance margin is half the initial margin at max leverage
    (how Hyperliquid-style venues set it). The number on your exchange panel always wins."""
    if leverage > max_leverage: raise ValueError('leverage above the venue max')
    distance = 1 / leverage - 1 / (2 * max_leverage)
    if side == 'long': return entry * (1 - distance)
    if side == 'short': return entry * (1 + distance)
    raise ValueError('side is long or short')


def stop_before_liquidation(entry, stop, leverage, max_leverage, buffer_pct=0.5):
    """True when the stop sits at least buffer_pct of price before liquidation."""
    side = 'long' if stop < entry else 'short'
    liq = liquidation_price(entry, leverage, side, max_leverage)
    gap = (stop - liq) / entry * 100 if side == 'long' else (liq - stop) / entry * 100
    return gap >= buffer_pct


def daily_stop_hit(trades_pnl, account, max_daily_loss_pct):
    """True when today's realized losses reach the daily limit: the desk stops opening trades."""
    return -sum(p for p in trades_pnl if p < 0) >= account * max_daily_loss_pct / 100


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    a.add_argument('--account', type=float, required=True, help='perps cash in $')
    a.add_argument('--risk', type=float, required=True, help='risk per trade in %% of account')
    a.add_argument('--entry', type=float, required=True)
    a.add_argument('--stop', type=float, required=True)
    a.add_argument('--leverage', type=float, default=3)
    a.add_argument('--max-leverage', type=float, default=40, help='the venue max for this market')
    x = a.parse_args()
    size = position_size(x.account, x.risk, x.entry, x.stop)
    side = 'long' if x.stop < x.entry else 'short'
    liq = liquidation_price(x.entry, x.leverage, side, x.max_leverage)
    print(f'side            {side}')
    print(f'position size   ${size:,.2f}')
    print(f'margin needed   ${margin_needed(size, x.leverage):,.2f} at {x.leverage:g}x')
    print(f'loss at stop    ${x.account * x.risk / 100:,.2f} (plus fees and slippage)')
    print(f'liquidation     ~{liq:,.2f}')
    print('stop vs liq     ' + ('OK, stop is hit first' if stop_before_liquidation(x.entry, x.stop, x.leverage, x.max_leverage) else 'DANGER: lower the leverage or move the stop'))
    if margin_needed(size, x.leverage) > x.account:
        print('WARNING         this size needs more margin than the account holds: take a smaller risk or a wider stop')
