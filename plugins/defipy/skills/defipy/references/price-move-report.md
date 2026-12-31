# Report a price move on a V2 or V3 position

For "I put $10k into ETH/USDC at 3000 and ETH is now 2400". Copy the code as it is, change only the inputs in its last lines, and run it. It handles units and tick rounding, and stops if DeFiPy and the closed-form formula disagree.

Prices are the second token per first token (USDC per ETH), and money is in the second token.

```python
from math import sqrt
from defipy import SimulatePriceMove, UniV3Helper
from defipy.twin import StateTwinBuilder, V2PoolSnapshot, V3PoolSnapshot

SPACING = {100: 1, 500: 10, 3000: 60, 10000: 200}
POOL_X = 1e6                    # size of the synthetic pool; the loss does not depend on it

def amounts(price, low, high):
    """Token amounts of one unit of liquidity. No range means full range."""
    if low is None:
        return 1 / sqrt(price), sqrt(price)
    p = min(max(price, low), high)
    return 1 / sqrt(p) - 1 / sqrt(high), sqrt(p) - sqrt(low)

def report(entry, now, deposit, price_range=None, fee_tier=3000):
    if min(entry, now, deposit, *(price_range or [1])) <= 0:
        raise ValueError("prices and the deposit must be positive")
    pool = dict(pool_id="report", token0_name="X", token1_name="Y",
                reserve0=POOL_X, reserve1=POOL_X * entry)
    low = high = None
    ticks = ()
    if price_range:
        spacing = SPACING[fee_tier]
        ticks = tuple(round(UniV3Helper().price_to_tick(p) / spacing) * spacing
                      for p in price_range)
        if ticks[0] >= ticks[1]:
            raise ValueError("the range is reversed, or narrower than one tick spacing")
        low, high = (1.0001 ** t for t in ticks)
        snapshot = V3PoolSnapshot(**pool, fee=fee_tier, tick_spacing=spacing)
    else:
        snapshot = V2PoolSnapshot(**pool)

    x, y = amounts(entry, low, high)
    size = deposit / (x * entry + y)            # liquidity that the deposit buys
    x, y = x * size, y * size
    result = SimulatePriceMove().apply(
        StateTwinBuilder().build(snapshot), now / entry - 1, size, *ticks)
    value = result.new_value * now              # DeFiPy answers in the first token
    held = x * now + y

    x_now, y_now = (size * a for a in amounts(now, low, high))
    if abs(value - (x_now * now + y_now)) > 1e-4 * deposit:
        raise RuntimeError("DeFiPy and the closed form disagree. Check the DeFiPy version.")
    return {
        "range after tick rounding": (low, high) if price_range else "full",
        "in range, earning fees": low <= now < high if price_range else True,
        "deposited (first, second token)": (x, y),
        "position holds now": (x_now, y_now),
        "position value": value,
        "value if held": held,
        "impermanent loss, %": 100 * (value / held - 1),
        "change since deposit, %": 100 * (value / deposit - 1),
        "fees needed to match holding": max(held - value, 0.0),
    }

result = report(entry=3000, now=2400, deposit=10000, price_range=(2700, 3300), fee_tier=500)
for name, value in result.items():
    print(f"{name}: {value}")
```

Leave out `price_range` and `fee_tier` for V2 or a full range. This example gives a position value of 8,228.32, an impermanent loss of -9.09%, and a position that is out of range and holds only the first token.

Fees earned and gas are not included. Say so in the answer, and give both the loss against holding and the change since the deposit.
