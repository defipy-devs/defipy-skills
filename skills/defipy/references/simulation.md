# Simulation

Pick the simplest tool that answers the question:

- **Only the price matters**: `SimulatePriceMove`. No trades, no fork.
- **A given sequence of trades**: fork, `Swap`, measure.
- **A spread of outcomes**: many forks with random trades.
- **An external market price**: a price path, with arbitrage pulling the pool along.

Seed `numpy` so that a run can be repeated. State the assumed trade sizes and volatility next to the result: they drive it, and fee income above all.

## Many futures from one pool

A single estimate hides how lopsided the result is. An LP's upside against holding is a little fee income, and the downside is large.

```python
import copy
import numpy as np
from defipy import Swap
from defipy.twin import MockProvider, StateTwinBuilder

rng = np.random.default_rng(9)
snapshot = MockProvider().snapshot("eth_dai_v2")
lp = StateTwinBuilder().build(snapshot)
eth, dai = lp.factory.token_from_exchange[lp.name].values()

results = []
for _ in range(200):
    fork = copy.deepcopy(lp)
    for _ in range(100):
        token = eth if rng.random() < 0.5 else dai
        Swap().apply(fork, token, "trader", 0.01 * rng.exponential() * fork.get_reserve(token))
    price = fork.get_price(eth)
    pool_value = fork.get_reserve(eth) * price + fork.get_reserve(dai)
    held = snapshot.reserve0 * price + snapshot.reserve1
    results.append(pool_value / held - 1)       # the same for any share of the pool

low, mid, high = np.percentile(results, [5, 50, 95])
print(f"against holding: 5% {low:.2%}, median {mid:.2%}, 95% {high:.2%}")
print(f"ahead of holding in {np.mean(np.array(results) > 0):.0%} of futures")
```

This works as it is while nobody adds or removes liquidity. Otherwise track the position's own LP tokens with `AnalyzePosition`. A fork takes milliseconds: start with 50 and scale up when the answer is stable. A few hundred futures leave an error of several percentage points on a probability.

## A price path with arbitrage

`BrownianModel` makes market prices, `TokenDeltaModel(m)` random trade sizes that average `m/5`, and `CorrectReserves` plays the arbitrageur who moves the pool to the market price. Without an arbitrageur, the pool's price wanders off by itself.

```python
import numpy as np
from defipy import (AddLiquidity, BrownianModel, CorrectReserves, Swap, TokenDeltaModel,
                    UniswapImpLoss)
from defipy.twin import StateTwinBuilder, V2PoolSnapshot

np.random.seed(42)
steps = 250
prices = BrownianModel(10).gen_gbms(mu=0.1, sigma=0.5, n_step=steps, n_paths=1, T=1).flatten()

lp = StateTwinBuilder().build(V2PoolSnapshot(
    pool_id="sim", token0_name="TKN", token1_name="USD",
    reserve0=1000, reserve1=1000 * prices[0]))
tkn, usd = lp.factory.token_from_exchange[lp.name].values()

AddLiquidity().apply(lp, tkn, "me", 10)
position = UniswapImpLoss(lp, lp.get_last_liquidity_deposit())
arbitrage, size = CorrectReserves(lp, x0=prices[0]), TokenDeltaModel(20)

for price in prices[1:]:
    Swap().apply(lp, tkn, "trader", size.delta())
    Swap().apply(lp, usd, "trader", price * size.delta())
    arbitrage.apply(price)

assert abs(lp.get_price(tkn) / prices[-1] - 1) < 1e-3   # the pool follows the market
print(f"loss {position.apply(fees=False):.2%}, with fees {position.apply(fees=True):.2%}")
```

- `mu` and `sigma` are per unit of `T`: with `T=1`, yearly drift and volatility over `n_step` steps. `gen_gbms` returns `n_step + 1` rows, one column per path.
- On V3, pass a tick range to `CorrectReserves.apply(price, lwr_tick, upr_tick)` around the current price, and the position's own ticks to `UniswapImpLoss`. It raises `ValueError` for a price beyond the pool's liquidity.
- One path is one story. Repeat over many before concluding anything about a strategy, and don't tune a strategy on the stretch it is judged on.

## Expected impermanent loss

For a V2 or other full-range position and a price that follows geometric Brownian motion:

```python
import numpy as np

mu, sigma, t = 0.0, 0.5, 1.0
z = np.random.default_rng(1).standard_normal(200_000)
alpha = np.exp((mu - sigma**2 / 2) * t + sigma * np.sqrt(t) * z)
print(f"{np.mean(2 * np.sqrt(alpha) / (1 + alpha) - 1):.2%}")    # about -3.1%
print(f"{np.exp(-sigma**2 * t / 8) - 1:.2%}")                    # closed form, only without drift
```

## Returns and APY

```python
from defipy import CompoundReturn, ConstantIPS

rate = ConstantIPS().calc_ips(1, 1.002, 86400)          # start, end, seconds
apy = CompoundReturn().apply(1, ConstantIPS.SECONDS_YEAR, rate) - 1
print(f"{apy:.2%}")                                     # 107.46% for 0.2% a day
```

Annualising a few good days compounds them for a year. Give the measured return and its period next to any APY.
