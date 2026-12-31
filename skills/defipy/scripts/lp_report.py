#!/usr/bin/env python3
"""What a price move did to a Uniswap V2 or V3 position, against holding.

    python lp_report.py --entry 3000 --now 2400 --deposit 10000
    python lp_report.py --entry 3000 --now 2400 --deposit 10000 --range 2700 3300 --fee-tier 500

Prices are the second token per first token (USDC per ETH). Money is in the second token.
Fees earned and gas are not included. DeFiPy's result is checked against the closed form.
"""
import argparse
import json
import sys
from math import sqrt

from defipy import SimulatePriceMove, UniV3Helper
from defipy.twin import StateTwinBuilder, V2PoolSnapshot, V3PoolSnapshot

SPACING = {100: 1, 500: 10, 3000: 60, 10000: 200}
POOL_X = 1e6    # size of the synthetic pool; the loss does not depend on it


def amounts(price, low, high):
    """Token amounts of one unit of liquidity. No range means full range."""
    if low is None:
        return 1 / sqrt(price), sqrt(price)
    p = min(max(price, low), high)
    return 1 / sqrt(p) - 1 / sqrt(high), sqrt(p) - sqrt(low)


def report(entry, now, deposit, price_range=None, fee_tier=3000):
    pool = dict(pool_id="report", token0_name="X", token1_name="Y",
                reserve0=POOL_X, reserve1=POOL_X * entry)
    low = high = None
    ticks = ()
    if price_range:
        spacing = SPACING[fee_tier]
        ticks = tuple(round(UniV3Helper().price_to_tick(p) / spacing) * spacing
                      for p in price_range)
        if ticks[0] >= ticks[1]:
            raise ValueError("the range is narrower than one tick spacing of this fee tier")
        low, high = (1.0001 ** t for t in ticks)
        snapshot = V3PoolSnapshot(**pool, fee=fee_tier, tick_spacing=spacing)
    else:
        snapshot = V2PoolSnapshot(**pool)

    # Size of the position that the deposit buys at the entry price
    x, y = amounts(entry, low, high)
    size = deposit / (x * entry + y)
    x, y = x * size, y * size

    result = SimulatePriceMove().apply(
        StateTwinBuilder().build(snapshot), now / entry - 1, size, *ticks)
    value = result.new_value * now          # DeFiPy answers in the first token
    held = x * now + y

    x_now, y_now = (size * a for a in amounts(now, low, high))
    expected = x_now * now + y_now
    if abs(value - expected) > 1e-4 * deposit:
        raise RuntimeError(f"DeFiPy gives {value}, the closed form {expected}. "
                           "Check the DeFiPy version before using either.")
    return {
        "deposited_first_token": x, "deposited_second_token": y,
        "held_now_first_token": x_now, "held_now_second_token": y_now,
        "position_value": value, "value_if_held": held,
        "impermanent_loss_pct": 100 * (value / held - 1),
        "change_since_deposit_pct": 100 * (value / deposit - 1),
        "fees_needed_to_match_holding": max(held - value, 0.0),
        "range_after_tick_rounding": [low, high] if price_range else None,
        "in_range": low <= now < high if price_range else True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--entry", type=float, required=True, help="price at the deposit")
    parser.add_argument("--now", type=float, required=True, help="price now, or in the scenario")
    parser.add_argument("--deposit", type=float, required=True, help="total deposit, in the second token")
    parser.add_argument("--range", type=float, nargs=2, metavar=("LOW", "HIGH"),
                        help="V3 price range; leave out for V2 or full range")
    parser.add_argument("--fee-tier", type=int, choices=SPACING, default=3000,
                        help="V3 fee tier, which sets the tick spacing")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if min(args.entry, args.now, args.deposit, *(args.range or [1])) <= 0:
        parser.error("prices and the deposit must be positive")
    if args.range and args.range[0] >= args.range[1]:
        parser.error("LOW must be below HIGH")
    try:
        r = report(args.entry, args.now, args.deposit, args.range, args.fee_tier)
    except (ValueError, RuntimeError) as error:
        sys.exit(f"error: {error}")
    if args.json:
        print(json.dumps(r, indent=2))
        return
    if args.range:
        low, high = r["range_after_tick_rounding"]
        print(f"Range (rounded to ticks)   {low:,.6g} to {high:,.6g}")
        print(f"In range, earning fees     {'yes' if r['in_range'] else 'no'}")
    print(f"Deposited                  {r['deposited_first_token']:,.6g} first + "
          f"{r['deposited_second_token']:,.2f} second token")
    print(f"Position holds now         {r['held_now_first_token']:,.6g} first + "
          f"{r['held_now_second_token']:,.2f} second token")
    print(f"Position value             {r['position_value']:,.2f}")
    print(f"Value if held              {r['value_if_held']:,.2f}")
    print(f"Impermanent loss           {r['impermanent_loss_pct']:.3f}%")
    print(f"Change since deposit       {r['change_since_deposit_pct']:.2f}%")
    print(f"Fees needed to match holding {r['fees_needed_to_match_holding']:,.2f}")
    print("Money is in the second token. Fees earned and gas are not included.")


if __name__ == "__main__":
    main()
