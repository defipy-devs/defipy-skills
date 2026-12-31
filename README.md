# DeFiPy Skills

**DeFiPy skills for AI agents: exact liquidity pool math, on State Twins.**

A *State Twin* is an in-memory copy of a liquidity pool, built from a snapshot of its state. An agent can fork a twin, trade against the fork, shock its price, and compare many possible futures, without sending a transaction or changing the original.

These skills teach an AI agent to work that way with [DeFiPy](https://defipy.org), the Python SDK for agentic DeFi. Instead of estimating pool math, which language models often get subtly wrong, the agent builds a twin, computes the answer with the protocol's own math, checks it a second way, and reports it with its unit and assumptions.

The repository is also a Claude plugin. The skills follow the open [Agent Skills](https://agentskills.io) format, so they work in Claude, Claude Code, Codex, Cursor and other agents that support it.

## Contents

- [Skills in this repository](#skills-in-this-repository)
- [What you can ask](#what-you-can-ask)
- [Install](#install)
- [State Twins in a few lines](#state-twins-in-a-few-lines)
- [What the skill covers](#what-the-skill-covers)
- [Run the scripts yourself](#run-the-scripts-yourself)
- [Live pools](#live-pools)
- [What it runs and connects to](#what-it-runs-and-connects-to)
- [Limits and safety](#limits-and-safety)
- [Repository layout](#repository-layout)
- [Contributing](#contributing)
- [Learn more](#learn-more)
- [License](#license)

## Skills in this repository

| Skill | What it does |
|---|---|
| [`defipy`](skills/defipy/SKILL.md) | Analyzes, simulates and explains AMM pools and LP positions on Uniswap V2 and V3, Balancer and Curve-style Stableswap, using State Twins |

## What you can ask

You don't need to mention DeFiPy. The agent loads the skill when a question is about a pool or an LP position.

- "I put $10,000 into ETH/USDC at 3,000 and ETH is now 2,400. What did I lose against holding?"
- "Build a State Twin of this pool and show me 200 possible outcomes for my position."
- "What will it cost me to sell 10 ETH into a pool with 1,000 ETH and 3,000,000 USDC?"
- "Compare a 2,700 to 3,300 range with full range on Uniswap V3 if ETH drops 20%."
- "What happens to my Curve position if USDC falls to 0.95?"
- "Write an MCP server that gives my agent slippage quotes for these two pools."
- "Review this code that uses `uniswappy`."

To call the skill by name, type `/defipy` in Claude Code or `$defipy` in Codex.

## Install

### With the skills CLI

The [`skills`](https://github.com/vercel-labs/skills) command line tool installs into most agents. It needs Node.js.

```bash
npx skills add defipy-devs/defipy-skills --skill defipy
```

Add `-g` to install for all your projects instead of the current one, or `-a claude-code` to choose the agent.

### By hand

Clone the repository, then copy the skill's folder to where your agent looks for skills:

```bash
git clone https://github.com/defipy-devs/defipy-skills.git
cd defipy-skills

# Claude Code, all projects
mkdir -p ~/.claude/skills && cp -R skills/defipy ~/.claude/skills/

# Codex, all projects
mkdir -p ~/.agents/skills && cp -R skills/defipy ~/.agents/skills/
```

For a single project, use `.claude/skills/` or `.agents/skills/` inside that project. If Claude Code doesn't show the skill, run `/reload-skills`.

### In the Claude app

1. Make a ZIP file of the skill's folder:

   ```bash
   cd skills && zip -r ~/Downloads/defipy.zip defipy
   ```

2. In Claude, turn on code execution under **Settings > Capabilities**. On Team and Enterprise plans, an owner does this for the organization.
3. Go to **Customize > Skills**, click **+**, then **Create skill**, then **Upload a skill**, and choose the ZIP file.

### The Python package

The skill needs Python 3.10 or later and DeFiPy 2.4.0 or later. The agent can install the package itself, or you can do it first:

```bash
pip install 'defipy>=2.4.0'              # pool math, analytics, State Twins
pip install 'defipy[chain]>=2.4.0'       # adds live pools
pip install 'defipy[agentic]>=2.4.0'     # adds live pools and MCP
```

If `gmpy2` fails to build, install its libraries first: `brew install gmp mpfr libmpc` on macOS, or `apt install libgmp-dev libmpfr-dev libmpc-dev` on Debian and Ubuntu.

## State Twins in a few lines

This is the pattern that the skill teaches. It runs offline, with no RPC endpoint or keys.

```python
import copy
from defipy import CalculateSlippage, SimulatePriceMove, Swap
from defipy.twin import StateTwinBuilder, V2PoolSnapshot

snapshot = V2PoolSnapshot(pool_id="eth_usdc", token0_name="ETH", token1_name="USDC",
                          reserve0=1000, reserve1=3_000_000)
twin = StateTwinBuilder().build(snapshot)
eth = twin.factory.token_from_exchange[twin.name]["ETH"]

# Ask a question. The twin doesn't change
quote = CalculateSlippage().apply(twin, eth, 10)
print(f"Quoted slippage on 10 ETH: {quote.slippage_pct:.2%}")

# Fork the twin, and make the trade on the fork
fork = copy.deepcopy(twin)
received = Swap().apply(fork, eth, "trader", 10)
print(f"Received on the fork: {received:,.2f} USDC")
print(f"Price: {twin.get_price(eth):,.2f} on the twin, {fork.get_price(eth):,.2f} on the fork")

# Try several futures from the same starting point
for move in (-0.30, 0.30):
    result = SimulatePriceMove().apply(twin, price_change_pct=move, position_size_lp=100)
    print(f"ETH {move:+.0%}: impermanent loss {result.il_at_new_price:.2%}")
```

```text
Quoted slippage on 10 ETH: 1.28%
Received on the fork: 29,614.74 USDC
Price: 3,000.00 on the twin, 2,940.98 on the fork
ETH -30%: impermanent loss -1.57%
ETH +30%: impermanent loss -0.85%
```

The original stays at 3,000 whatever happens on the fork, so an agent can weigh several actions from the same starting point before a person decides on one. The same steps work on a twin of a live pool, with its own token names and order.

## What the skill covers

| Topic | Examples | Reference |
|---|---|---|
| **State Twins** | Build a twin from a snapshot, a live pool or your own data; fork it; trade on the fork | [pools.md](skills/defipy/references/pools.md) |
| **Simulation** | Many futures from one pool, price paths with arbitrage, returns and APY | [simulation.md](skills/defipy/references/simulation.md) |
| **Position and pool analytics** | Impermanent loss, profit and loss, break-even, slippage, tick ranges, fee tiers, depegs, rug signals | [primitives.md](skills/defipy/references/primitives.md) |
| **Agents and MCP** | Tool schemas, MCP servers, an agent that proposes and a person who approves | [agents.md](skills/defipy/references/agents.md) |
| **Formulas** | Closed forms to check a result by a second route | [math.md](skills/defipy/references/math.md) |
| **Liquidity trees** | Index tokens, parent and child pools | [liquidity-trees.md](skills/defipy/references/liquidity-trees.md) |

[SKILL.md](skills/defipy/SKILL.md) holds the workflow, a table that matches questions to DeFiPy's 21 primitives, and the traps that give a wrong answer without an error. An agent reads it first, and opens a reference only when the task needs it.

Not every primitive supports every pool type. SKILL.md lists the pool types for each one, and an unsupported pair raises an error instead of returning a number.

## Run the scripts yourself

The two scripts also work without an agent.

**`lp_report.py`** shows what a price move did to a V2 or V3 position, and checks DeFiPy's result against the closed-form formula:

```bash
python skills/defipy/scripts/lp_report.py --entry 3000 --now 2400 --deposit 10000
```

```text
Deposited                  1.66667 first + 5,000.00 second token
Position holds now         1.86339 first + 4,472.14 second token
Position value             8,944.27
Value if held              9,000.00
Impermanent loss           -0.619%
Change since deposit       -10.56%
Fees needed to match holding 55.73
Money is in the second token. Fees earned and gas are not included.
```

For a V3 position, add the price range and fee tier: `--range 2700 3300 --fee-tier 500`. Add `--json` for output that a program can read.

**`describe.py`** lists the primitives, or shows the arguments and result fields of one, from the version you have installed:

```bash
python skills/defipy/scripts/describe.py CalculateSlippage
```

## Live pools

Twins of real pools need the `chain` extra and an RPC endpoint. The skill reads the endpoint's URL from an environment variable:

```bash
export DEFIPY_LIVE_RPC="https://your-rpc-endpoint"
```

RPC URLs often contain a key, so keep yours out of chats and commits. The agent also needs network access to the endpoint, which hosted agents may restrict.

## What it runs and connects to

- **Code on your machine.** The agent runs Python that it writes for your question, and the two scripts in this repository. There are no hooks, background processes or bundled servers.
- **Python packages.** The agent may install `defipy` and its dependencies from PyPI with `pip`.
- **Your RPC endpoint, for live pools only.** The agent reads the endpoint's URL from `DEFIPY_LIVE_RPC` and sends it read requests for pool addresses. Your RPC provider sees those requests. All other pool math runs offline.
- **No data collection.** The skill has no telemetry, collects no personal data and sends nothing to the DeFiPy project. Your agent and your RPC provider have their own privacy terms.
- **MCP servers are your call.** If you ask for an MCP server, the skill tells the agent to show you the code and the command, and to let you register it.

## Limits and safety

- **Read-only.** Nothing in the skill signs or sends a transaction. DeFiPy has one class that can, `ExecuteScript`, which runs your own Foundry scripts. The skill tells the agent to use it only against a local Anvil node, and to leave public chains to you.
- **No private keys.** The skill tells the agent never to ask for a private key or seed phrase.
- **A twin is a snapshot.** It goes stale as the real pool moves, so take a new one before acting on a result.
- **Gas is not included** in any result.
- **Large trades on live V3 pools** can come out wrong, because a live V3 twin carries only the liquidity at the current price.
- **Rug and health checks** look at pool state only. They don't review the contract's code, and can't show that a pool is safe.
- **Testing.** The offline examples were run with DeFiPy 2.4.0. The live-pool examples were checked for syntax only.

The results are measurements and scenarios, not financial advice.

## Repository layout

```text
defipy-skills/
├── .claude-plugin/
│   ├── icon.png
│   └── plugin.json            plugin name, version and description
├── README.md
├── LICENSE
└── skills/
    └── defipy/
        ├── SKILL.md               workflow, choice of primitive, traps
        ├── references/
        │   ├── agents.md
        │   ├── liquidity-trees.md
        │   ├── math.md
        │   ├── pools.md
        │   ├── primitives.md
        │   └── simulation.md
        └── scripts/
            ├── describe.py
            └── lp_report.py
```

## Contributing

Issues and pull requests are welcome, above all for a wrong number, a trap that the skill misses, or a question that should load it and doesn't. For a wrong number, include the prompt, the agent's code and the output of `pip show defipy`.

- Each skill has its own folder under `skills/`, with a `SKILL.md` whose `name` matches the folder.
- Run every code example that you change, and update `tested-with` in `SKILL.md` when you test against a newer DeFiPy.
- Raise `version` in both `.claude-plugin/plugin.json` and `SKILL.md` with every release.
- Report faults in the math itself at [defipy-devs/defipy](https://github.com/defipy-devs/defipy/issues).

## Learn more

- [defipy.org](https://defipy.org): documentation and tutorials, including [the idea behind State Twins](https://defipy.org/twin-concept/)
- [State Twins paper](https://arxiv.org/abs/2605.11522): *State Twins: An Off-Chain Substrate for Agentic Reasoning over Decentralized Finance Protocols*
- [defipy](https://github.com/defipy-devs/defipy): the Python package
- [defipy-book](https://github.com/defipy-devs/defipy-book): notebooks for the book *DeFiPy v2: Python SDK for Agentic DeFi* by Ian Moore

## License

[Apache-2.0](LICENSE)
