# Measuring buy tax and proving a sell is blocked

Purpose: answer "can I buy and can I actually sell" with numbers, for free, without
sending a transaction. Uses `eth_simulateV1` (a node-side fork of head state) on any
public RPC. Nothing is broadcast, nothing persists, no wallet is needed.

Two independent methods are listed. Method A works even when no router path exists.

## Method A — call the token *as the pool* and read the Transfer split

Cheapest check, no router involved. Simulate a transfer whose `from` is the LP pair.

```python
amt = 10000 * 10**18
data = "0xa9059cbb" + recipient[2:].rjust(64, "0") + hex(amt)[2:].rjust(64, "0")
payload = {"jsonrpc": "2.0", "id": 1, "method": "eth_simulateV1",
           "params": [{"blockStateCalls": [{"calls": [
               {"from": pair, "to": token, "data": data, "gas": "0x186a0"}]}]}, "latest"]}
```

Read `result[0].calls[0].logs`, keep `topics[0] == 0xddf252ad…` (Transfer), and sum
the `data` value per `topics[2]` (recipient). Transfers that redirect part of the
amount to a third address are the tax. If 10,000 in produces one 9,000 log to the tax
wallet and one 1,000 log to the recipient, the transfer tax is 90%.

Why this matters: it proves the tax **without** depending on a router, a WBNB pair, or
any liquidity at all. Do this before anything heavier.

`sender == pair` is a legitimate state override in a simulation — no ownership or
approval is checked on the fork, so this works on locked/renounced tokens too.

## Method B — full router swap simulation (buy tax end to end)

`swapExactETHForTokens` selector `0x7ff36ab5`. Encode words in this order, each 32 bytes:
`amountOutMin=0`, `offset=0x80`, `to`, `deadline`, `pathLen`, then each path address.

- `deadline` **must be a future timestamp**. Passing `0` reverts with
  `PancakeRouter: EXPIRED` — that is a padding bug, not a dead pool.
- Send it with `value` = the BNB amount, `from` = any throwaway address.
  State overrides are unnecessary; the fork gives the sender the `value`.
- PancakeSwap V2 router on BSC: `0x10ed43c718714eb63d5aa57b78b54704e256024e`.

Then classify the logs of that single call: the token Transfer landing on the buyer is
what the buyer receives; the Transfer to the collector address is the tax.
`tax = fee / (fee + received)`. A steady 90% across 0.001 / 0.01 / 0.04 BNB means a
flat rate, not slippage.

## Proving the sell side is blocked (the honeypot proof)

Seed a zero-balance address inside one simulated block, then sell:

1. call 1: `transfer(seller, amount)` from a whale (any address holding enough)
2. call 2: `approve(router, amount)` from seller
3. call 3: `swapExactTokensForETH(amountIn, 0, path, to, deadline)` from seller
   selector `0x18cbafe5`; the ERC-20→ERC-20 variant `swapExactTokensForTokens` is `0x38ed1739`

All three go in the same `blockStateCalls[0].calls` array so call 3 sees call 1's state.

Result to interpret:

- `execution reverted: Pancake: K` on the sell, at **every** size tried, is the
  honeypot signature: the pair receives only the post-tax fraction, so `x*y >= k`
  fails. Buying works, selling cannot ever succeed. Report "can buy, cannot sell",
  not "bad liquidity".
- Repeat at several sizes (1k, 11k, 50k tokens) before concluding — a genuine
  liquidity shortfall fails only large sells.

## Quote-only fallback (no simulation at all)

`eth_call` `getAmountsOut(amountIn, path)` on the router (`0xd06ca61f`) gives prices
from live reserves. It will happily quote a sell that later reverts under transfer
tax, so it is a price source, never a sellability proof. Use it to size pool depth:
quote both directions and report the maximum extractable BNB.

**Parsing pitfall:** the return is ABI-encoded `uint256[]`, so `words[0]` is the
*offset to the array*, `words[1]` is the length, and the amounts start at
`words[1+offset]`. Reading `words[0]` as the length yields nonsense or silently zero.
Decode `off = words[0] // 32; n = words[off]; amounts = words[off+1 : off+1+n]`.

## Pool depth sanity anchor

A quote implying `0.01 BNB → ~24,845 tokens` from an `$1.70`-deep pool is arithmetically
correct (constant product) and still means the position is unsellable. Deep-but-quoted
and tradeable are different questions; always pair the quote with the simulation above.

## Cleanup

`eth_simulateV1` results are per-call and node-local. There is no allowance, no
balance change and no nonce consumed. Say so explicitly when the user asks whether
their wallet was touched: the simulated addresses are chosen by you, not theirs.
