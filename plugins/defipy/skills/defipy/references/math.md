# Formulas

Use these to check a result by a second route or to explain it. `x`, `y` are the reserves of the first and second token, `P = y/x` the price of the first in the second, `L` liquidity, `g = 1 - fee`, `a = P_new / P_entry`.

## Uniswap V2

- Invariant: `x*y = L^2` when no fees have accrued.
- Swap `dx` in: `dy = g*dx*y / (x + g*dx)`.
- Share of the pool: `dL/L` of both reserves.
- Position against holding, in the second token and relative to half the deposit: LP `2*sqrt(a)`, holding `1 + a`.
- Impermanent loss: `2*sqrt(a)/(1 + a) - 1`. Landmarks: -20% price gives -0.6%, -50% gives -5.7%, x2 gives -5.7%, x4 gives -20%.
- Break-even: fees must reach `(holding value) * |loss|`.

## Uniswap V3

For a range `[Pa, Pb]` with the price inside:

- Amounts: `x = L*(1/sqrt(P) - 1/sqrt(Pb))`, `y = L*(sqrt(P) - sqrt(Pa))`. Below the range the position is all first token (put `P = Pa` in `x`), above it all second token (put `P = Pb` in `y`).
- Swap within one tick range: `dy` in gives `sqrt(P') = sqrt(P) + g*dy/L`; `dx` in gives `1/sqrt(P') = 1/sqrt(P) + g*dx/L`.
- Price of a tick: `P = 1.0001^tick`. From a contract, `P = (sqrtPriceX96 / 2^96)^2`, times `10^(decimals0 - decimals1)` for a human price.
- Capital efficiency against full range: `2 / (2 - sqrt(Pa/P) - sqrt(P/Pb))`.
- Impermanent loss, always valid: value the amounts at the new price and divide by the value of the entry amounts at that price.
- Shortcut for a range centred on the entry price (`Pa = P/r`, `Pb = P*r`) while the price stays inside: the V2 loss times `sqrt(r)/(sqrt(r) - 1)`. Here `r = sqrt(Pb/Pa)`. Using `Pb/Pa` instead gives about half the true loss.

## Balancer (weights `w`)

- Invariant: product of `reserve_i^w_i`.
- Swap: `out = y*(1 - (x/(x + g*dx))^(wx/wy))`.
- Spot price of the first in the second: `(y/wy)/(x/wx)`.
- Impermanent loss with `w` the weight of the token whose price moves: `a^w/(w*a + 1 - w) - 1`. At `w = 0.5` this is the V2 formula; 80/20 pools lose less.

## Stableswap (Curve)

- Invariant for `n` coins: `A*n^n*S + D = A*D*n^n + D^(n+1)/(n^n * product)`, with `S` the sum of balances. `D` is found by iteration.
- Curve contracts and papers scale `A` differently (by a power of `n`), so compare a hand calculation with a `Swap` before relying on it.
- Large `A` acts like a constant sum near the peg (little slippage). Far from it the pool ends up holding mostly the weak coin.

## Value of LP tokens in one token (indexing)

Withdraw both tokens, then swap one into the other at the reduced pool. For V2, `dL` LP tokens out of `L` pay this much of the second token, with `s = dL/L`:

`dy = s*y + g*s*x*(1 - s)*y / ((1 - s)*x + g*s*x)`

Solving for `dL` is a quadratic. `LPQuote` in [pools.md](pools.md#quotes-and-lp-token-value) solves both directions for V2 and V3. The shortcut `2*s*y` ignores the fee and price impact, and at `s = 1` claims twice what the pool holds.

## Prices and returns

- Geometric Brownian motion: `P_t = P_0 * exp((mu - sigma^2/2)*t + sigma*W_t)`.
- Expected LP value over expected holding value, less one: `exp(-sigma^2*t/8)/cosh(mu*t/2) - 1`. It equals the expected impermanent loss only when `mu = 0`; with drift, simulate.
- APY: `(final/initial)^(year/period) - 1`.
