# Agents and MCP

Contents: [tools for a model](#give-a-model-exact-tools) · [ready-made MCP server](#the-ready-made-mcp-server) · [your own server](#a-server-for-your-own-pools) · [an agent](#an-agent-that-proposes-and-a-person-who-approves)

The division of labour throughout: the model picks the question and explains the answer, DeFiPy does the math, plain code applies the limits, and a person approves anything that spends money.

## Give a model exact tools

`defipy.tools` describes 10 of the 21 primitives: the three position analyses, the three price moves, `CheckPoolHealth`, `DetectRugSignals`, `CalculateSlippage` and `AssessDepegRisk`.

```python
import json
from dataclasses import asdict
from defipy.tools import TOOL_REGISTRY, get_schemas
from defipy.twin import MockProvider, StateTwinBuilder

# For the Claude API, rename one key. For OpenAI, put the schema under "parameters"
tools = [{"name": s["name"], "description": s["description"], "input_schema": s["inputSchema"]}
         for s in get_schemas("mcp")]           # "anthropic" and "openai" raise NotImplementedError

def run_tool(lp, name, arguments):
    result = TOOL_REGISTRY[name].primitive_cls().apply(lp, **arguments)
    return json.dumps(asdict(result))

lp = StateTwinBuilder().build(MockProvider().snapshot("eth_dai_v2"))
print(run_tool(lp, "SimulatePriceMove", {"price_change_pct": -0.3, "position_size_lp": 1000}))
```

The schemas leave out what your code must supply: `lp`, and `token_in` or `depeg_token` as token objects. Results carry no unit, so add one to what the model sees ("values in ETH"); otherwise it reports a crash as a gain.

## The ready-made MCP server

It serves those 10 tools for the four synthetic pools, not for live ones, so it suits learning and demos. It is a file in the DeFiPy repository, not in the package. Don't download or run it for the user. Point them to its [README](https://github.com/defipy-devs/defipy/tree/main/python/mcp), so that they can read the code and set it up themselves. For a server that you build together, use the next section.

## A server for your own pools

```python
# file: pool_server.py
import os
import re
from dataclasses import asdict
from mcp.server.fastmcp import FastMCP
from defipy import CalculateSlippage
from defipy.twin import MockProvider, StateTwinBuilder

if os.environ.get("DEFIPY_LIVE_RPC"):
    from defipy.twin import LiveProvider
    provider = LiveProvider(os.environ["DEFIPY_LIVE_RPC"])
    POOLS = {"usdc_weth": "uniswap_v2:0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc"}
else:
    provider, POOLS = MockProvider(), {"eth_dai": "eth_dai_v2"}

server = FastMCP("my-pools")

def check_names(*names):
    """Token names come from contracts that anyone can write. Accept plain symbols only."""
    if not all(re.fullmatch(r"[A-Za-z0-9.$₮+_-]{1,20}", name) for name in names):
        raise ValueError("Unexpected characters in a token name. Check the pool address.")

@server.tool()
def list_pools() -> list[str]:
    """Pools that the other tools accept."""
    return list(POOLS)

@server.tool()
def slippage(pool: str, token_in: str, amount_in: float) -> dict:
    """Cost of selling amount_in of token_in. Percentages are fractions: 0.05 is 5%.
    Slippage includes the pool fee. Prices are in the token received."""
    if pool not in POOLS:
        raise ValueError(f"Unknown pool. Choose from {list(POOLS)}")
    snapshot = provider.snapshot(POOLS[pool])
    check_names(snapshot.token0_name, snapshot.token1_name)
    lp = StateTwinBuilder().build(snapshot)
    tokens = lp.factory.token_from_exchange[lp.name]
    if token_in not in tokens:
        raise ValueError(f"Unknown token. Choose from {list(tokens)}")
    result = CalculateSlippage().apply(lp, tokens[token_in], amount_in)
    return {"block": snapshot.block_number, **asdict(result)}

if __name__ == "__main__":
    server.run()
```

- Allow a fixed list of pools. An address from a chat could be anyone's contract.
- Token names are text from outside. `check_names` keeps a name that hides instructions away from the model.
- Registering a server changes the user's Claude settings, and it then runs in later sessions. Show the user the server's code and the command, `claude mcp add my-pools -- /path/to/python /path/to/pool_server.py`, and let them run it. Don't edit `claude_desktop_config.json` for them.
- The docstring is all that the model knows about a tool: put the unit and "fractions" in it.
- Return the block number, so that an answer can be repeated and its age seen.
- Error messages should list the valid choices. The model then corrects itself.
- Log every call and result to stderr or a file. On stdio, stdout belongs to the protocol.
- With the `chain` or `agentic` extra, importing `defipy` can print "Package 'py-evm' not found." to stdout. It is harmless, but a strict MCP client may complain about it.
- A schema can't catch `30` meant as 30%. Reject implausible values in the function.

## An agent that proposes, and a person who approves

Four steps per block: observe (snapshot), evaluate (on the twin and forks), propose (compare with a policy), approve (a person). The first three can run unattended.

```python
from pydantic import BaseModel, ConfigDict, Field
from defipy import AnalyzePosition
from defipy.twin import StateTwinBuilder, V2PoolSnapshot

class Policy(BaseModel):                        # rules as data, checked and frozen
    model_config = ConfigDict(frozen=True, extra="forbid")
    max_shortfall: float = Field(gt=0, lt=1)    # how far behind holding
    max_share: float = Field(gt=0, le=1)        # our part of the pool
    max_drift: float = Field(gt=0, lt=1)        # price move between proposal and approval

class Proposal(BaseModel):
    model_config = ConfigDict(frozen=True)
    block: int
    price: float
    action: str
    reasons: list[str]

def propose(snapshot, position, policy):        # depends on its inputs and nothing else
    lp = StateTwinBuilder().build(snapshot)
    r = AnalyzePosition().apply(lp, position["lp"], position["x"], position["y"])
    behind = -r.net_pnl / r.hold_value          # a ratio, so no unit trouble
    share = position["lp"] / lp.get_liquidity()
    reasons = []
    if behind > policy.max_shortfall:
        reasons.append(f"behind holding by {behind:.2%}, limit {policy.max_shortfall:.2%}")
    if share > policy.max_share:
        reasons.append(f"we hold {share:.1%} of the pool, limit {policy.max_share:.1%}")
    return Proposal(block=snapshot.block_number, price=snapshot.reserve1 / snapshot.reserve0,
                    action=["HOLD", "REVIEW", "EXIT"][len(reasons)], reasons=reasons)

def approve(proposal, latest, policy, answer):
    drift = abs(latest.reserve1 / latest.reserve0 / proposal.price - 1)
    if proposal.action != "EXIT":
        return False, "nothing to approve"
    if drift > policy.max_drift:
        return False, f"out of date, price moved {drift:.2%}"
    return answer.strip().lower() == "yes", "answered"      # anything but a clear yes is a no

policy = Policy(max_shortfall=0.01, max_share=0.20, max_drift=0.02)
snapshot = V2PoolSnapshot(pool_id="p", token0_name="ETH", token1_name="DAI",
                          reserve0=1250, reserve1=80_000, total_supply=4000, block_number=1000)
proposal = propose(snapshot, {"lp": 1000, "x": 250, "y": 25_000}, policy)
print(proposal.action, proposal.reasons)
print(approve(proposal, snapshot, policy, "yes"))
```

What makes this trustworthy, and worth keeping when you adapt it:

- **Journal** the snapshot, position, policy, proposal and DeFiPy version of every step as JSON lines. Because `propose` depends only on its inputs, replaying the journal must give the same proposals, and a different policy can be tried on the same history.
- **Seed** random checks, such as the futures in [simulation.md](simulation.md), with the block number. Otherwise a replay differs.
- **Independent checks.** Two checks that react to the same price move are one vote, not two.
- **A model stays outside the limits.** It may suggest scenarios or explain a proposal. Validate its output with `extra="forbid"`, so that it can't slip in a looser limit.
- **Stay a few blocks behind** the newest (12 or so on Ethereum), because recent blocks can be replaced. Handle each block once. If a read fails, say so and stop: silence looks like "nothing to report".
- **Show what an exit returns** in both tokens, on a fork, before asking for approval. Signing happens in the person's wallet, outside this code.
- **V3**: pass the ticks and add uncollected fees to `net_pnl`, or the position looks worse than it is.
