# Liquidity trees

An idea of Ian Moore's, presented at ETHDenver 2024. Most capital in a constant product pool sits idle: a 5% rise in price moves only about 2.4% of one reserve. A liquidity tree puts it to work a second time. LP tokens of a *parent* pool back an *index token*, and a *child* pool trades that index token against one of the parent's tokens. An investor in the tree earns fees in both.

- Parent `x*y = L^2`. Index token `ix` is a claim on parent LP tokens, valued in `x`.
- Simple tree: one child, `ix` against `x`.
- Other children: `ix-y`, `x-iy`, `iy-y` and the synthetic `ix-iy`. A full tree has all of them.
- It works only because an LP token can be priced exactly in one token, the indexing problem that `LPQuote` solves ([pools.md](pools.md#quotes-and-lp-token-value)).

## Build one and invest in it

```python
from defipy import (ERC20, IndexERC20, IndexVault, Join, JoinTree, LPQuote,
                    SwapDeposit, SwapIndexMint, UniswapExchangeData, UniswapFactory)

factory = UniswapFactory("factory", "0x2")

# Parent: USDC/DAI
usdc, dai = ERC20("USDC", "0x09"), ERC20("DAI", "0x111")
parent = factory.deploy(UniswapExchangeData(tkn0=usdc, tkn1=dai, symbol="LP", address="0x011"))
Join().apply(parent, "user", 100_000, 100_000)

# Child: USDC/iUSDC
vault = IndexVault("vault", "0x7")
iusdc = IndexERC20("iUSDC", "0x10", usdc, parent)       # "i" + the parent token's name
child_usdc = ERC20("USDC", "0x09")                      # a new object with its own balance
child = factory.deploy(UniswapExchangeData(tkn0=child_usdc, tkn1=iusdc, symbol="LP1", address="0x012"))
JoinTree().apply(child, "user", vault, 10_000)

# JoinTree deposits USDC alone, which tips the parent. Bring it back to 1:1
SwapDeposit().apply(parent, dai, "user", parent.get_reserve(usdc) - parent.get_reserve(dai))

# Invest 100 USDC: deposit in the parent, mint iUSDC, deposit that in the child
SwapIndexMint(vault, opposing=False).apply(parent, usdc, "investor", 100)
minted = child.convert_to_human(vault.index_tokens["iUSDC"]["last_lp_deposit"])
SwapDeposit().apply(child, iusdc, "investor", minted)

# Value it in USDC, through both pools
quote = LPQuote(False)
index = quote.get_amount_from_lp(child, iusdc, child.get_liquidity_from_provider("investor"))
print(f"{quote.get_amount_from_lp(parent, usdc, index):.2f} USDC")
```

It starts at about 99.40 USDC, against 99.70 in the parent alone, since entering costs the fees of two pools. The tree has to earn that back.

One `iUSDC` stands for one parent *LP token*, not one USDC, so always convert through the parent.

## Judging returns

Trees only out-earn the parent if the child trades. A run needs three things each step: trades in the parent, arbitrage that keeps the child in line with the parent (`Arbitrage` with a `MarkovState`), and the assumed trading of index tokens held outside the vault. The last one drives the result. In the book's 2,000-step example, 100 USDC became about 104 in the parent and 125 in the tree, and most of the gain came from assuming that 10% of the held index tokens trade every step.

So report what was assumed about trading in the child, show the result without it too, and mention that gas and smart contract risk are not modeled. The full simulation is in the chapter 7 notebook at github.com/defipy-devs/defipy-book.
