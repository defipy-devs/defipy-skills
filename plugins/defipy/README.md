# DeFiPy

Exact math for DeFi liquidity pools and LP positions, computed on State Twins with the [DeFiPy](https://defipy.org) Python SDK.

A State Twin is an in-memory, replayable copy of an on-chain liquidity pool that an agent can fork, trade against and reason over without touching the chain. Introduced by [Ian C. Moore (2026)](https://arxiv.org/abs/2605.11522).

Language models often get pool math subtly wrong, and a wrong impermanent loss looks as plausible as a right one. With this plugin, Claude builds a twin of the pool, computes the answer with the protocol's own math, checks it a second way, and reports it with its unit and assumptions. It covers Uniswap V2 and V3, Balancer, and Curve-style Stableswap.

## What you can ask

- "I put $10,000 into ETH/USDC at 3,000 and ETH is now 2,400. What did I lose against holding?"
- "Build a State Twin of this pool and show me 200 possible outcomes for my position."
- "What will it cost me to sell 10 ETH into a pool with 1,000 ETH and 3,000,000 USDC?"
- "Compare a 2,700 to 3,300 range with full range on Uniswap V3 if ETH drops 20%."
- "What happens to my Curve position if USDC falls to 0.95?"
- "Write an MCP server that gives my agent slippage quotes for these two pools."

## What you need

Python 3.10 or later, and the open-source `defipy` package, version 2.4.0 or later. Claude can install it, or you can follow the [installation guide](https://github.com/defipy-devs/defipy#-install). Reading live pools also needs your own RPC endpoint, given in the environment variable `DEFIPY_LIVE_RPC`.

## What it runs and connects to

- **Instructions only.** The plugin holds Markdown files. It has no scripts, hooks, servers or background processes. Claude writes and runs Python for your question, some of it copied from examples in those files.
- **Python packages.** Claude may install `defipy` and its dependencies from PyPI, the public Python package index.
- **Your RPC endpoint, for live pools only.** Claude's code reads the endpoint's URL from `DEFIPY_LIVE_RPC` and sends it read requests for pool addresses. Your RPC provider sees those requests. All other pool math runs offline.
- **No data collection.** The plugin has no telemetry, collects no personal data and sends nothing to the DeFiPy project. See the [privacy policy](https://github.com/defipy-devs/defipy-skills/blob/main/plugins/defipy/PRIVACY.md).

## Limits and safety

- **Read-only.** The plugin never signs or sends a transaction, and never asks for a private key or seed phrase. DeFiPy has one class that can send transactions, `ExecuteScript`, which runs your own Foundry scripts. The plugin tells Claude to use it only on a local test node.
- **Your settings stay yours.** If you ask for an MCP server, Claude shows you the code and leaves registering it to you.
- **Results are estimates of a snapshot.** They go stale as the pool moves, leave out gas, and can be wrong for large trades on live V3 pools.
- **Not advice.** Results are measurements and scenarios, not financial advice, and a health check can't show that a pool is safe.

## Support and license

Report problems in the [issue tracker](https://github.com/defipy-devs/defipy-skills/issues). Licensed under Apache-2.0.
