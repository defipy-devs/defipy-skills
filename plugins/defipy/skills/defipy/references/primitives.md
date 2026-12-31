# The 21 primitives

Arguments are those of `.apply()`. Settings in brackets go in the constructor. All results are dataclasses, so `dataclasses.asdict(result)` gives a dictionary for JSON.

Contents: [positions](#positions) · [price moves](#price-moves) · [safety](#pool-safety) · [trades](#trades) · [allocation](#allocation) · [portfolio](#portfolio) · [example](#a-v3-position-from-start-to-finish)

LP amounts are in human units. From a chain, divide a V2 LP balance by 10^18, and a V3 position's raw `liquidity` by 10^((decimals0 + decimals1)/2), which is 10^12 for USDC/WETH.

## Positions

**`AnalyzePosition`** `(lp, lp_init_amt, entry_x_amt, entry_y_amt, lwr_tick=None, upr_tick=None, holding_period_days=None)` · V2, V3
Returns `current_value`, `hold_value`, `il_percentage`, `il_with_fees`, `fee_income`, `net_pnl`, `real_apr`, `diagnosis`. `lp` is the pool *today*; the entry amounts are what went in. `diagnosis` is `net_positive` (ahead of holding), `fee_compensated` (behind, but fees recovered over half the loss) or `il_dominant`.

**`AnalyzeBalancerPosition`** `(lp, lp_init_amt, entry_base_amt, entry_opp_amt, holding_period_days=None)` · Balancer, two tokens
Same fields plus `base_tkn_name`, `opp_tkn_name`, `base_weight`, `alpha`. Values are in the second token.

**`AnalyzeStableswapPosition`** `(lp, lp_init_amt, entry_amounts, holding_period_days=None)` · Stableswap, two tokens
Same fields plus `token_names`, `A`, `alpha`, `per_token_init`, `per_token_current`. Each token counts as 1.

**`FindBreakEvenPrice`** `(lp, lp_init_amt, fee_income, lwr_tick=None, upr_tick=None)` · V2, V3
Returns `break_even_price_down`, `break_even_price_up`, `break_even_alpha_down`, `break_even_alpha_up`, `fee_to_entry_ratio`, `upside_hedged`. Measures from the price of the pool it is given, so pass a twin at the *entry* price. `fee_income` is in the first token.

**`FindBreakEvenTime`** `(lp, lp_init_amt, entry_x_amt, entry_y_amt, holding_period_days, lwr_tick=None, upr_tick=None)` · V2, V3 `[blocks_per_day=7200]`
Returns `current_il_drag` (positive), `fee_income_to_date`, `fee_rate_per_day`, `days_to_break_even`, `blocks_to_break_even`, `already_broken_even`, `diagnosis`. Pass *today's* pool. Days count from entry, not from today, and assume a constant fee rate.

## Price moves

**`SimulatePriceMove`** `(lp, price_change_pct, position_size_lp, lwr_tick=None, upr_tick=None)` · V2, V3
**`SimulateBalancerPriceMove`** `(lp, price_change_pct, lp_init_amt)` · Balancer
**`SimulateStableswapPriceMove`** `(lp, price_change_pct, lp_init_amt)` · Stableswap at its peg; raises `ValueError` if the pool is already off peg, as most live pools slightly are
Return `new_price_ratio`, `new_value`, `il_at_new_price`, `value_change_pct`, `fee_projection` (always `None`). The move and the loss are measured from the pool's current price, not from entry. V2 and V3 values are in the first token, the other two in the second. To compare protocols, compare the loss, or convert a V2 change with `(1 + value_change_pct)*new_price_ratio - 1`.

**`CheckTickRangeStatus`** `(lp, lwr_tick, upr_tick)` · V3
Returns `current_tick`, `lower_tick`, `upper_tick`, `pct_to_lower`, `pct_to_upper`, `in_range`, `range_width_pct`. A negative distance means the price is past that edge. Out of range, a position earns no fees.

**`AssessDepegRisk`** `(lp, lp_init_amt, depeg_token, depeg_levels=None, compare_v2=True)` · Stableswap, two tokens
Returns `depeg_token`, `protocol_type`, `n_assets`, `current_peg_deviation` and `scenarios`, each with `depeg_pct`, `peg_price`, `lp_value_at_depeg`, `hold_value_at_depeg`, `il_pct`, `v2_il_comparison`. `il_pct` is `None` when the pool can't reach that price, so handle it before formatting. Stableswap loses several times more than V2 in a depeg: it keeps buying the weak coin near one.

## Pool safety

**`CheckPoolHealth`** `(lp, recent_window=20)` · V2, V3
Returns `version`, `token0_name`, `token1_name`, `spot_price`, `reserve0`, `reserve1`, `total_liquidity`, `tvl_in_token0`, `tvl_in_token1`, `total_fee0`, `total_fee1`, `num_swaps`, `fee_accrual_rate_recent`, `num_lps`, `top_lp_share_pct`, `has_activity`, `fee_pips`, `tick_current`.

**`DetectRugSignals`** `(lp, lp_concentration_threshold=0.9, tvl_floor=10.0)` · V2, V3
Returns `tvl_suspiciously_low`, `single_sided_concentration`, `inactive_with_liquidity`, `signals_detected`, `risk_level` (`low`, `medium`, `high`, `critical` for 0 to 3 signals), `details`, `pool_health`. `tvl_floor` is in the first token.

A twin is one snapshot with one placeholder provider and no swap history. Synthetic pools are therefore flagged as risky with nothing wrong, and on live twins concentration and activity are `None`. Never call a real pool safe or a rug on this alone: take holders and swaps from chain data, and read `details`, not just `risk_level`. Contract risks such as hidden mint functions are outside its scope.

**`DetectFeeAnomaly`** `(lp, token_in, test_amount=None)` · V2 `[discrepancy_threshold_bps=10.0]`
Returns `stated_fee_bps`, `test_amount`, `theoretical_output`, `actual_output`, `discrepancy_bps`, `direction`, `anomaly_detected`. A twin uses the standard formula, so this only finds something on a modified exchange class.

## Trades

**`CalculateSlippage`** `(lp, token_in, amount_in)` · V2, V3
Returns `spot_price`, `execution_price`, `slippage_pct`, `slippage_cost`, `price_impact_pct`, `max_size_at_1pct` (V2 only). Slippage is the average price against the displayed one and includes the pool fee. Price impact is how far the pool's price moves.

**`DetectMEV`** `(lp, token_in, amount_in, actual_output)` · V2, V3 `[frontrun_threshold_bps=50.0]`
Returns `theoretical_output`, `actual_output`, `extraction_amount`, `extraction_pct`, `extraction_bps`, `direction`, `likely_frontrun`. The twin must show the pool just before the trade; another block reports ordinary market movement as extraction. A shortfall isn't proof: an ordinary trade landing first looks the same.

## Allocation

**`OptimalDepositSplit`** `(lp, token_in, amount_in)` · V2
Returns `optimal_fraction` to swap first, `swap_amount_in`, `swap_amount_out`, `deposit_amount_in`, `deposit_amount_out`, `expected_lp_tokens`, `slippage_cost`, `slippage_pct`.

**`EvaluateRebalance`** `(lp, token_out, position_size_lp)` · V2
Cost of leaving into one token and coming back: `current_value`, `withdrawal_direct_out`, `withdrawal_swap_amount_in`, `withdrawal_swap_amount_out`, `withdrawal_total_out`, `withdrawal_slippage_cost`, `withdrawal_slippage_pct`, the matching `redeposit_*` fields, `expected_lp_tokens_after`, `total_slippage_cost`, `total_slippage_pct`, `lp_delta`.

**`EvaluateTickRanges`** `(lp, candidates, split_comparison=None)` with `TickRangeCandidate(lwr_tick, upr_tick, name=None)` · V3 `[price_shock=0.1]`
Returns `ranges` (each with `capital_efficiency`, `il_exposure`, `fee_capture_pct`, `range_width_pct`), `fee_per_il_rank`, `optimal_range`, `split_vs_single`. The ranking ignores that a range earns nothing once the price leaves it, so it favours narrow ranges. Weigh it against how often the price would leave, for example with the futures in [simulation.md](simulation.md).

**`CompareFeeTiers`** `(candidates)` with `FeeTierCandidate(lp, position_size_lp, lwr_tick, upr_tick, name=None)` · V3
Returns `pair`, `numeraire`, `tiers` (each with `fee_tier_bps`, `pool_tvl_in_token0`, `observed_fee_yield`, `in_range`, `range_width_pct`), `ranking_by_observed_fee_yield`, `ranking_by_tvl`, `notes`. The fee yield needs a pool that has traded.

**`CompareProtocols`** `(lp_a, lp_b, amount, token_in=None)` · all four `[price_shock=0.1, v3_range_pct=0.1]`
Returns `pool_a` and `pool_b` (each with `protocol`, `il_at_shock` as a positive number, `slippage_at_amount`, `tvl_in_token_in`), `il_advantage`, `slippage_advantage`, `notes`. Slippage is `None` for Balancer and Stableswap: compare those with `Swap` on forks.

## Portfolio

**`AggregatePortfolio`** `(positions)` · all four
Takes `PortfolioPosition(lp=, lp_init_amt=, entry_x_amt=, entry_y_amt=, lwr_tick=None, upr_tick=None, name=None, holding_period_days=None)`, or `entry_amounts=[...]` for Stableswap. Returns `numeraire`, `total_value`, `total_hold_value`, `total_fees`, `total_net_pnl`, `positions`, `pnl_ranking`, `shared_exposure_warnings`. Totals are in the first token, which all positions must share.

## A V3 position from start to finish

```python
import copy
from defipy import (AddLiquidity, AnalyzePosition, CheckTickRangeStatus,
                    SimulatePriceMove, UniV3Helper)
from defipy.twin import StateTwinBuilder, V3PoolSnapshot

spacing = 10                                    # 0.05% tier
lp = StateTwinBuilder().build(V3PoolSnapshot(
    pool_id="weth_usdc", token0_name="WETH", token1_name="USDC",
    reserve0=1000, reserve1=3_000_000, fee=500, tick_spacing=spacing))
weth, usdc = lp.factory.token_from_exchange[lp.name].values()

tick = lambda price: UniV3Helper().price_to_tick(price) // spacing * spacing
lower, upper = tick(2700), tick(3300)

# Deposit 1.5 WETH and the matching USDC on a fork, and read what went in
pool = copy.deepcopy(lp)
AddLiquidity().apply(pool, weth, "me", 1.5, lower, upper)
size = pool.get_last_liquidity_deposit()        # position size for the primitives
entry_weth = pool.get_reserve(weth) - lp.get_reserve(weth)
entry_usdc = pool.get_reserve(usdc) - lp.get_reserve(usdc)
print(f"{entry_weth:.2f} WETH + {entry_usdc:.2f} USDC")

print(CheckTickRangeStatus().apply(pool, lower, upper).in_range)
print(AnalyzePosition().apply(pool, size, entry_weth, entry_usdc, lower, upper).net_pnl)
for move in (-0.05, -0.20, 0.20):               # the last two leave the range
    s = SimulatePriceMove().apply(pool, move, size, lower, upper)
    usd = s.new_value * lp.get_price(weth) * s.new_price_ratio
    print(f"{move:+.0%}: IL {s.il_at_new_price:.2%}, worth {usd:,.0f} USDC")
```

Twins work with human prices, while on-chain ticks include the tokens' decimals. For a real position in a pool whose decimals differ, convert its ticks first, or the range ends up nowhere near the price:

```python
from math import log

def twin_tick(chain_tick, decimals0, decimals1, spacing):
    shift = (decimals0 - decimals1) * log(10) / log(1.0001)
    return round((chain_tick + shift) / spacing) * spacing

print(twin_tick(196250, 6, 18, 10))     # USDC/WETH: -80070, or 0.000333 WETH per USDC
```
