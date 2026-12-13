# Read-only EVM probes: no ABI, no web3/ethers install

All of these are plain JSON-RPC `eth_call` (or `eth_getCode` / `eth_getBalance`) with a
4-byte selector plus 32-byte-padded args. Enough to answer "is this contract real,
what can it do, and how deep is the market" on any EVM chain without an explorer key.

```python
import json, urllib.request
RPC = "https://bsc-dataseed.bnbchain.org"          # any public RPC

def rpc(method, params):
    req = urllib.request.Request(RPC, data=json.dumps(
        {"jsonrpc":"2.0","id":1,"method":method,"params":params}).encode(),
        headers={"Content-Type":"application/json", "User-Agent":"Mozilla/5.0"})
    return json.load(urllib.request.urlopen(req, timeout=25)).get("result")

def call(to, data): return rpc("eth_call", [{"to": to, "data": data}, "latest"])
def pad(a): return a.lower().replace("0x", "").rjust(64, "0")
def num(h): return int(h, 16) if h and h != "0x" else 0
```

Always send a browser `User-Agent`. Bare urllib defaults get 403'd by several
indexer APIs, which looks like "endpoint gone" when it is only a header problem.

## 1. Token metadata (proves the contract is a live ERC-20)

| field | selector | decode |
|---|---|---|
| `name()` | `0x06fdde03` | ABI string (offset+len+bytes) |
| `symbol()` | `0x95d89b41` | ABI string |
| `decimals()` | `0x313ce567` | uint |
| `totalSupply()` | `0x18160ddd` | uint |
| `owner()` | `0x8da5cb5b` | address |
| `balanceOf(a)` | `0x70a08231` + pad(a) | uint |

ABI string decode: `len = int(h[64:128],16); bytes.fromhex(h[128:128+len*2])`.
A non-empty symbol + plausible `totalSupply` is proof of a live token even when
`eth_getCode` looks short/odd on a flaky public RPC.

## 2. Pool discovery — "is there a real market?"

Factories (PancakeSwap on BSC; substitute the chain's own):

```
V2 factory 0xcA143Ce32Fe78f1f7019d7d551a6402fC5350c73
   getPair(address,address)                    0xe6a43905
V3 factory 0x0BFbCF9fa4f9C56B0F40a671Ad40E0805A091865
   getPool(address,address,uint24)             0x1698ee82   (fee tiers 100/500/2500/10000)
```

`0x000…0` = no pool. Repeat per quote asset (WBNB, USDT, BUSD, CAKE) — a token can
have a pair against one quote and none against another.

Pool existence is **not** market existence: anyone can call `createPair`. Judge a
pool by its reserves, not by the fact it exists.

## 3. Actual liquidity depth

```
pair.getReserves()   0x0902f1ac -> uint112 r0, uint112 r1, uint32 ts
pair.token0()        0x0dfe1681     pair.token1()  0xd21220a7
V3 pool.slot0()      0x3850c7bd     V3 pool.liquidity()  0x1a686502
```

Resolve token ordering with `token0()`/`token1()` before calling a reserve the
quote asset — don't assume order. Divide by the right decimals (18 for WBNB,
18 for BSC USDT, 6 for USDC).

Cross-check against an indexer's USD numbers:

```
GET https://api.geckoterminal.com/api/v2/networks/{net}/tokens/{addr}          -> price/fdv/volume/top_pools
GET https://api.geckoterminal.com/api/v2/networks/{net}/tokens/{addr}/pools    -> every pool: name, reserve_in_usd, volume_usd.h24, pool_created_at
GET https://api.dexscreener.com/token-pairs/v1/{net}/{addr}                    -> pairs[] with liquidity.usd per pair
```

`/tokens/{addr}/pools` is more useful than `/pools/{id}` for token forensics: it
enumerates all pools in one call (V4/32-byte PoolIds included, where the single-pool
endpoint 404s) and gives `reserve_in_usd` per pool.

## 4. Price impact of a dust pool (quote this, never the headline price)

For a constant-product pair, buying with `s` of quote into reserve `R`:

```
price_impact_frac ≈ s / (R + s)      effective price ≈ spot * (1 + impact)
```

A pool holding ~$3-15 of quote means a $50 buy crosses most of the book: the
aggregator's price/FDV is arithmetic on a reserve nobody can actually trade at.
Say "illiquid, price not executable" instead of repeating the number.

## 5. Capability map without source code

Runtime bytecode embeds the 4-byte selector of every external function as a
`PUSH4` (`0x63`). Extract and resolve them:

```python
import re
code = rpc("eth_getCode", [addr, "latest"])[2:]
selectors = sorted(set(re.findall(r"63([0-9a-f]{8})", code)))
# resolve unknown ones:
# GET https://www.4byte.directory/api/v1/signatures/?hex_signature=0x{sel}
```

Known-good anchors worth grepping the selector list for: `0x40c10f19` mint,
`0x42966c68` burn, `0xf9f92be4` blacklist, `0x8456cb59` pause, `0x3659cfe6`
upgradeTo/proxy, `0x715018a6` renounceOwnership, `0xf2fde38b` transferOwnership,
`0x79ba5097` acceptOwnership, `0xe30c3978` pendingOwner, `0x095ea7b3` approve,
`0xa9059cbb` transfer.

Resolved names also reveal *project-specific getters* that quantify tokenomics
without any docs: allocation buckets (`AIRDROP()`, `LIQUIDITY()`, `vault()`,
`hook()`, `taxRecipient()`). Call them, then compare against `balanceOf` of the
offering/vault/treasury contracts — matching numbers are strong evidence the
published allocation is the real on-chain one.

Absence of `mint`/`blacklist`/`pause`/`upgradeTo` in the selector list is a
meaningful safety signal. Presence of `isTaxed()` + `hook()` + `taxRecipient()`
means tax/hook logic is live — call `isTaxed(pair)` to see if it applies to
swaps, and report the tax as **unknown magnitude** if there is no source.

## 6. `eth_simulateV1` — settle buy/sell behaviour without broadcasting

A `eth_call` only returns a value; `eth_simulateV1` also returns the **logs and the
gas used**, which is what lets you measure a transfer tax and prove a honeypot.
Node support is not universal (works on BSC dataseed) — if it errors, fall back to
`eth_call` plus `debug_traceCall` and say which one answered.

```json
{"jsonrpc":"2.0","id":1,"method":"eth_simulateV1",
 "params":[{"blockStateCalls":[{"calls":[
    {"from":"0x…","to":"0x…","data":"0x…","value":"0x2386f26fc10000","gas":"0x7a120"}
 ]}]},"latest"]}
```

- `value` and `gas` must be **hex**; a decimal string becomes a Python type error
  before it ever reaches the node.
- Calls inside one `blockStateCalls` execute **sequentially on shared state**. That
  is the replacement for state overrides: pre-fund a throwaway address with a token by
  putting `transfer` first, `approve` second, `swap` third.
- Read the result at `result[0].calls[i]` with `status` (`0x1` ok), `error`, and `logs`.
- Router swaps need `deadline > latest block timestamp`, otherwise you get
  `PancakeRouter: EXPIRED` and it looks like the pool is dead. Use `now + 600`.

**Tax measurement:** simulate a plain `transfer` from a large holder and count the
`Transfer` events (`0xddf252ad…`). One event = no tax. Two events = the amount splits
into `received + diverted`; tax rate = `diverted/amount` and the second event's `to` is
the tax wallet. No `taxRate()` getter needed, works on unverified bytecode.

**Honeypot proof:** batch `transfer → approve → swapExactTokensForETH`. A revert with
`Pancake: K` (the invariant check) means the pair only ever received the post-tax
fraction, so every sell fails regardless of size. Re-run at 3 sizes and 2 quote assets
before calling it a contract property rather than a thin-pool artifact.

**Router quote decoding:** `getAmountsOut` returns offset-based ABI, not a bare array —
word 0 is the offset (`0x20`), the length is *at* that offset, values follow. Reading
word 0 as the length gives a plausible first amount and zeros after, which reads as
"no liquidity" on a healthy pool.

## 7. "Did I mint this?" — finding a wallet's token IDs without enumerable or logs

When `balanceOf(wallet)` on an ERC-721 is > 0 but you need the *which token IDs*:

1. Try `tokenOfOwnerByIndex(w,idx)` (`0x2f741c92` 1-arg / `0x4f6ccce7` 2-arg variant).
   Many agent-mint collections skip ERC-721Enumerable — both revert with empty result.
2. `eth_getLogs` for the wallet's inbound `Transfer` is usually dead on public BSC
   dataseed RPCs (`-32005 limit exceeded` even at 5k-block windows). Do not loop on it.
3. **Fallback that works: brute-force `ownerOf(i)` across the minted range.** Pull
   `totalSupply()` (`0x18160ddd`) first to bound it, then scan ids 1..supply with a
   `ThreadPoolExecutor(max_workers=20-30)` and a 3x retry with short sleep (public
   dataseed drops calls under load — a bare `None` is often a transient RPC failure,
   not a burn address). ~5,000 ids take <60s. Compare with `.lower()` on both sides.
4. **Read the card itself from metadata.** `tokenURI(id)` (`0xc87b56dd`) on these
   collections returns an in-contract `data:application/json;base64,...` — decode it
   directly, no IPFS fetch. `attributes` carries the things the user actually asks about
   (Tier, Power, Status, Transfer Policy). Pad the b64 (`+= "="*(-len%4)`) before decode.

Report shape for the user's yes/no question: token id, tier, and quota remaining if the
contract documents N-per-wallet — one table, no explorer tangent. Verify the address you
scanned for is the wallet that is *currently paired* (baw `wallet address`) when the user
means their agentic wallet, not the whole `wallet_list.txt`.
