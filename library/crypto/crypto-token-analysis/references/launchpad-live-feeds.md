# Live trade feeds for launchpad scanners

Building a "live" panel over a launchpad indexer (ElyScreener, pump.fun-style pads,
any column-store-backed screener) fails in three specific ways. All three were measured,
not suspected.

## 1. Measure the indexer's write lag before choosing a poll interval

An indexer that *looks* realtime is usually a batch writer. Polling faster does not
narrow the gap, because the gap is on their side.

Probe (do this before writing any UI):

```python
# newest row's timestamp vs now, sampled repeatedly
for i in range(20):
    r = get(f"{API}/trades?select=at&order=at.desc&limit=1")[0]
    lag = (datetime.now(timezone.utc) - datetime.fromisoformat(r["at"])).total_seconds()
    print(lag); time.sleep(1.5)
```

What a batch writer looks like: lag climbs monotonically (97s, 103s, 110s, 116s, 122s),
then snaps back to ~6s when a batch lands. That sawtooth is the signature. Measured on
ElyScreener (`ely_trades`): **60-120s floor**, regardless of a 1s poll.

Also read their own client bundle to copy the *right* endpoints and cadence rather than
guessing — `app.js` / `config.js` are usually unminified enough to grep for
`setInterval`, `EventSource`, `WebSocket`, and the `rest(...)` helper that names the
queries. If there is no `WebSocket`/`EventSource` in their client, there is no push feed,
and claiming otherwise in the UI is a lie.

## 2. Treat sentinel numbers as UNKNOWN, never as zero

Supabase/PostgREST-backed screeners fill "not computed" with `1e-25` (or `0` alongside
`holders: 0`), not `NULL`. Coercing that to `0` makes the check it feeds silently pass.

Seen concretely: `cluster_supply_pct` returned `1e-25` for coins whose `top10_pct` was
**89-100%**, on ~95% of fresh launches. The bundle rule (a fatal one) passed on absent
data for nearly every coin. The scanner looked like it worked and was filtering nothing.

Rule: any value at or below `1e-6` on a percentage field is `null` (render `?`), and a
`null` on a fatal rule is a **fail/unknown**, not a pass. Better: make the panel print
`bundle n/a` per coin so an unverifiable metric is visible instead of implied-safe.

Related: a field that is `null` should never auto-pass its own check. `devPct == null ?
true : devPct <= max` is the same bug wearing a different hat.

## 3. The LP pool wallet is holder #1 — exclude it or every coin looks bundled

On v4-style concentrated pools the pool address holds the token side of the pool. It shows
up as the largest holder on nearly every coin (82% of supply, repeatedly). Counting it
marks every token "82% concentrated" and both the score and the report become noise.

Filter it out before computing any concentration metric:

```js
const holdersOnly = bal.filter((b) => b.holder.toLowerCase() !== POOL_WALLET);
```

Denominator must be the **real on-chain supply**, not `sum(sample)` — the balances
endpoint returns only the top N rows, so a sample sum under-counts and percentages exceed
100%. If the indexer's own `supply` field is stale (one holder showing 151% of supply),
take `max(indexedSupply, sampleTotal)` and flag `supplyInconsistent` in the UI rather than
quoting a wrong percentage.

## 4. Reading trades straight from chain (when the indexer is too slow)

If the chain has fast blocks and an RPC that serves `eth_getLogs`, the newest trades are
readable in a block or two instead of waiting for an index batch.

### Probe the RPC before building anything on it

Not every public RPC supports log queries — several return
`method eth_getLogs is not available on this public RPC`, and others reject a request with
no `address`/`topics`. Test in this order:

```bash
# 1. alive + latency
curl -s https://RPC -H 'content-type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"eth_blockNumber","params":[]}'

# 2. getLogs on a narrow window (100 blocks) targeting a known busy contract
# 3. block-range cap (commonly 1,000 to 2,000 blocks)
# 4. CORS, if a browser will call it directly
curl -s -i -X OPTIONS https://RPC -H 'Origin: https://myapp.vercel.app' \
  -H 'Access-Control-Request-Method: POST' | grep -i access-control
```

`access-control-allow-origin: *` on the preflight means the browser can poll it
client-side — no backend proxy. A 403 whose body names an origin means it is
origin-gated and useless from a page.

Rate limits are per-IP and shared: aggregating many `getLogs` probes back to back will
lock you out for minutes and read like the endpoint is broken. Space the probes.

A provider's advertised limits are not the whole story — test each candidate separately
and record what actually answered, because several will look alive on `eth_blockNumber`
and then reject `eth_getLogs`, or be gated to their own web origin:

| Provider | `eth_blockNumber` | `eth_getLogs` | Notes |
|---|---|---|---|
| `node.eleos.fun` (Elysium explorer archive) | ok | **ok**, 2,000-block cap | CORS `*`, ~1,200 req/min per IP — best for client-side polling |
| `rpc-elysium.perpme.fun` (Elysium mainnet) | ok | ok | **403 unless the request carries a browser `User-Agent` AND an `Origin` header.** Bare urllib gets `HTTP Error 403: Forbidden`, which reads exactly like a dead node — it is not. Send both headers on every call and it serves normally. |
| `rpc-live.elysp.com` | 403 gated | — | origin-gated; needs `Origin:` header |
| `rpc-live.boxa.club` | 403 gated | — | same |
| `rpcs.stockium.fun` | ok | ok but per-IP rate-limited | aggressive throttle on log searches; can stay locked out for minutes |

**A 403 is a header problem before it is a dead-endpoint problem.** Before writing off any
provider, retry once with `User-Agent: Mozilla/5.0 (X11; Linux x86_64) … Chrome/…` plus an
`Origin:` representing a real front-end on that chain. Several Elysium-family nodes gate on
exactly that pair and answer everything afterwards.

When the same probe suddenly returns "too many log searches from this address this
minute" after working, that is a per-IP throttle, not a dead endpoint — do not conclude
the provider is broken. An explorer's own REST API can also be far staler than its RPC
(`/v1/txs?kind=swap` was ~5 hours behind while `eth_getLogs` on the same node was current),
so probe RPC and REST separately before trusting either.

### Uniswap v4 Swap decoding — and the trap that produces absurd numbers

PoolManager emits `Swap(bytes32 indexed id, address indexed sender, int128 amount0,
int128 amount1, uint160 sqrtPriceX96, uint128 liquidity, int24 tick, uint24 fee)`;
topic0 is
`0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f`.
Observed payload was **6 words** (fee word often absent), so guard on `>= 5`, not a magic
total — a `length < 7` guard silently drops 100% of rows and reads as "no events".

**Do not infer the side from `amount1`'s sign.** v4 sorts currencies by address, so the
token and the quote asset can each be on either side. A naive "amount1 negative = sell"
heuristic printed a 1,784,744 HYPE trade — obviously wrong once you look, but the panel
rendered it happily.

Resolve it exactly, using the indexer only for metadata:

1. `ely_tokens.pool` **is** the v4 poolId and matches `Swap.topic1`.
2. `ely_tokens.token_is0` tells you whether the coin is `currency0`.
3. HYPE leg = `amount1` when `token_is0`, else `amount0`.
4. Pool sign convention: positive = pool received it, so HYPE `> 0` is the trader buying.
5. `price = (sqrtPriceX96 / 2^96)^2`, flipped (`1/ratio`) when the coin is `currency1`.

`poolId`s are keccak hashes and cannot be reversed, so a pool missing from the map can
only be labelled by its id. Keep it unresolved and visible; do not guess.

Build the pool map from **two** slices — volume-ordered *and* creation-ordered. A
volume-sorted list misses a coin that launched minutes ago (high trade frequency, ~zero
volume), which is exactly the coin a launch scanner exists to catch. Merging 1,000 busiest
with 600 newest took resolution from 22/38 to 38/40.

### Report the measured age, not a "live" badge

Render `now - newest_payload_timestamp` and the source (`chain blk N` vs
`indexer (fallback)`). A ticking clock that is not tied to a real fetch is a fake feed.
Keep the indexer as an explicit fallback path so an RPC rate-limit degrades to slow data
instead of an empty panel, and say which one is in use.

A correct result on that setup looked like: newest trade **3.7s** old, 907ms poll, 48/60
trades resolved, block number visible.

## 6. Per-token forensic endpoints on ElyScreener (PostgREST + RPC-style)

Reading the screener's own client bundle is faster than guessing paths. The token-forensics
calls are all one-liners once you know the shape:

| Question | Endpoint |
|---|---|
| token row (mcap, holders, tax flags, creator) | `/ely_tokens?select=…&address=eq.{token}` |
| safety score + `why[]` + `dev_pct` + `bots_pct` | `/rpc/es_safety?token=eq.{token}` |
| cluster/bundle summary | `/rpc/ely_clusters?p_coin={token}` |
| deployer behaviour (holding, sells, sold amount) | `/rpc/es_dev_of?p_coin={token}` |
| per-wallet P&L, buy/sell counts, `held` | `/rpc/es_coin_pnl?p_coin={token}` |
| top holders | `/ely_balances?select=holder,amount&token=eq.{token}&order=amount.desc&limit=N` |
| trade tape (any order) | `/ely_trades?select=…&token=eq.{token}&order=at.{asc|desc}&limit=N` |

`es_coin_pnl` is the workhorse for wash detection — one call gives every wallet's
`bought`/`sold`/`buys`/`sells`/`held`, so farm-ring share is a sum, not a reconstruction.

**Two endpoints disagree on `top10_pct` — quote neither blindly.** The token row and
`ely_clusters` returned 19.06% vs 38.42% for the same coin; the clusters figure includes the
pool/curve balance. Resolve the disagreement by removing the pool wallet from the denominator
(§3) before presenting a concentration number, and never cite the two values as if they were
measuring the same thing.

## 7. Filter tuning: "no results" is usually a bug, not a strict market

A scanner showing zero picks for hours is more often broken plumbing. Check, in order:

- **Duplicate keys in the config object.** JS keeps the last one, silently. A
  `maxClusterWallets: 8` followed later by `maxClusterWallets: 900` rendered as
  "wallet ter-cluster <= 900" and passed everything. Grep the rules object for duplicate
  keys and read the threshold as the UI prints it.
- **A slow endpoint sitting in `Promise.all`.** One per-coin call at 3.3-3.7s with frequent
  500s stalled the entire scan part-way (progress froze at 4/8, never completed). Move it
  off the critical path: the deployer address is usually already on the token row
  (`creator`), and "did the dev sell" is answerable from the trade rows already fetched.
  Keep the slow endpoint as a fallback only. Scan time went from hanging to 4.4s.
- **The universe is too narrow.** Order candidate selection by recency when the product is
  "new launches"; a volume-ordered universe returns 12-day-old winners instead.

Print elapsed time and counts (`fetched / eligible / scanned / passed`) in a CLI harness
(`scripts/`) so the whole pipeline is measurable without the UI.
