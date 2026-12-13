---
name: crypto-token-analysis
description: On-chain token forensic analysis — holder distribution, dev wallet tracing, bot/wash trade detection, contract audit, rug risk scoring. Works on any EVM chain.
triggers:
  - analyze coin/token
  - check dev wallet
  - is this token safe
  - rug check
  - holder analysis
  - bot detection
  - wash trading
  - token audit
---

# Crypto Token Forensic Analysis

## Workflow

### 1. Token Discovery & Basic Info
```
DexScreener API → token metadata, price, volume, liquidity, socials
Blockscout API → contract verification, holders count, token type
```

**Chain identification when unknown:** If the user gives a bare address with no chain specified (or you're not sure it's on the chain you assumed), do NOT guess or default to whatever chain you were previously working on. Query DexScreener's chain-agnostic endpoint first — it searches all supported chains and returns `chainId` per pair:
```
GET https://api.dexscreener.com/latest/dex/tokens/{address}
```
This single call resolves "which chain is this on" immediately and returns all pairs across every DEX/chain where the token trades — use it before falling back to chain-specific explorers (Blockscout, Basescan, etc.).

**Address format sanity check — don't over-read "unusual" patterns:** A standard EVM address is 42 characters (`0x` + 40 hex digits) regardless of how many zeros or repeated digits appear inside it. Vanity-style addresses with long runs of zeros (e.g. `0xb20000000000000000000000c6f9024862c6fb01`) are **valid, normal 20-byte addresses** — many tokens are deployed via CREATE2 specifically to get a "clean-looking" vanity address (this is a marketing/branding choice, not a malformed or truncated ID). Verify with `len(addr) == 42` and go straight to the DexScreener/GeckoTerminal lookup rather than speculating about the address being a launchpad-specific non-standard ID — that speculation wastes turns that direct lookup resolves in one call.

### 2a. Read-only RPC probes (no explorer key, no web3 lib)

Every basic check — metadata, pool existence, reserves, function list — is a plain
`eth_call` with a 4-byte selector. Recipes for name/symbol/supply, PancakeSwap
V2/V3 factory `getPair`/`getPool`, `getReserves`, selector extraction from bytecode,
and `4byte.directory` resolution are in `references/evm-read-only-probes.md`. Also
always send a browser `User-Agent` on indexer API calls — bare urllib/requests
defaults get 403'd and it reads like the endpoint is dead.

### 2b. "Is this token/project real?" — three separate verdicts, never one

When the user sends a dexscreener/gmgn/flap link and asks *is this legit / asli /
scam*, they are usually conflating three different questions. Answer all three
separately and in this order; collapsing them produces either a false "safe" or a
false "scam":

1. **Contract identity (on-chain, 30s).** `name()`, `symbol()`, `decimals()`,
   `totalSupply()`, `owner()` via `eth_call`. A live ERC-20 returning the symbol the
   page claims = the token genuinely exists at that address. Not a scam finding by
   itself.
2. **Project provenance (off-chain + on-chain link).** Find the official site and
   read what it says the allocation/mechanics are. Then *verify the link on-chain*:
   if there is an offering/sale/vesting contract, call its `token()` getter — it
   should point back at the exact token address. Compare the contract's
   `balanceOf` and any allocation getters (`AIRDROP()`, `LIQUIDITY()`, `vault()`)
   against the published split. Matching numbers = genuine project deployment;
   mismatched or missing = an unrelated contract with a borrowed name.
3. **Market reality (this is where "real" dies).** Enumerate every pool
   (`/tokens/{addr}/pools`) and quote the **reserve_in_usd of the deepest one**, not
   the aggregator's price or FDV. Anyone can `createPair`; existence of a pool is
   marketing, depth is the market.

Then state the conclusion in that shape: *the token/project is real, but there is no
real market / the price you see is not executable*. Both halves are needed —
"asli" and "safe to buy" are different claims.

**Dust-pool rule: if the deepest pool holds under ~$1k of quote asset, the price and
FDV every aggregator shows are arithmetic on a reserve nobody can trade at.**
Compute the impact before repeating any number — buying `s` into reserve `R` moves
price by roughly `s / (R + s)`. Report the pool depth and the slippage of a normal-size
order alongside the price; recommend the free/legitimate entry path (airdrop claim for
gas) over buying the dust pool. Also check LP custody: LP tokens sitting in a random
EOA rather than `0x…dEaD` / the deployer means the shallow pool can be pulled at will.

### 2c. Contract Analysis
- Check if verified on Blockscout
- Read source code for: mint, burn, pause, blacklist, tax, fee, owner functions
- Check if proxy contract (upgradeable = higher risk)
- Identify deployer (EOA vs factory contract)
- If runtime bytecode matches the **EIP-1167 minimal proxy** pattern exactly — 45 bytes starting `0x363d3d373d3d3d363d73`, then 20 bytes of implementation address, then `0x5af43d82803e903d91602b57fd5bf3` — the implementation IS directly extractable: slice bytes 10..30 hex chars. Do that and analyze the implementation contract. Only fall back to explorer/factory lookup when the runtime does not match that fixed pattern; don't hand-wave "it's a proxy, can't tell" when the address is sitting in the bytes.
- If `transfer()` returns a custom error like `0xf4d678b8` instead of standard success `0x` or `0x08c379a0`, the token has non-standard transfer logic. Possible causes include honeypot, blacklist, fee-on-transfer, or whitelist-only transfers. Without source/ABI, the exact rule cannot be determined from RPC alone.
- If the token owner is a contract rather than an EOA, test common selectors first: Safe (`0x28d6ff57`), timelock (`0x5f490822`), factory (`0x7b24e7c7`). If all revert, treat it as a custom governance/multisig contract and do not guess its capabilities without source. Size > 10KB with nonce 1 often indicates a newly deployed owner contract.

### 2d. Honeypot verdict by fork simulation — simulate a buy AND a sell

Tax getters and GoPlus do not settle the case that matters: a token you can buy but
never sell. Answer it with `eth_simulateV1` against the live node — no broadcast, no gas,
no wallet, nothing signed. `blockStateCalls[].calls` executes sequentially, so a batch can
pre-fund a throwaway address instead of needing state overrides; `value` and `gas` must be
hex. Make the router's `deadline` `now + 600`, otherwise every swap reverts `EXPIRED` and
looks like a dead pool.

1. **Measure the transfer tax straight off the logs.** Simulate a plain `transfer` from a
   large holder (deployer or the pair) and read the `Transfer` events: one event means no
   tax; two events splitting the amount into `received + diverted` means tax =
   `diverted / amount`, and the diverted event's recipient is the tax wallet. This works
   with no resolvable `taxRate()` getter and on unverified bytecode, and it is the number
   the user actually loses.
2. **Confirm on the buy path.** `swapExactETHForTokens` through the real router, then
   compare the `Transfer` to the buyer against the `Transfer` to the tax wallet. A 90/10
   split is a 90% buy tax — quote it as a rate, not as an amount.
3. **Simulate the sell in the same batch**: call 1 transfers tokens from a whale to the
   test address, call 2 approves the router, call 3 swaps. Success means sellable, so quote
   the real output. A revert on the router's invariant check (`Pancake: K` on Pancake V2) is
   a **honeypot**: the pair only ever receives the post-tax fraction, so `x*y=k` fails for
   every sell at every size. Report it as "can buy, cannot sell — not a slippage or size
   problem".
4. **Do not rest the verdict on one sell size.** The invariant revert reproducing across
   several sizes (1k / 11k / 50k) *and* two quote assets is what makes it a contract
   property rather than a thin-pool artifact.

Compare the buy path and the sell path explicitly in the answer: "buy: 90% tax; sell:
reverts" is the finding, and either half alone is misleading. A token that reverts only at
large size is an exit-liquidity problem, not a honeypot — say which one you proved.

### 2b. GoPlus Security API (preferred cross-check for tax/LP/holders)

Before or alongside Blockscout, hit GoPlus — it aggregates tax, LP-lock, and
top-holder data in one call and is often more current than a chain explorer's
token summary endpoint:

```
GET https://api.gopluslabs.io/api/v1/token_security/{chain_id}?contract_addresses={address}
```

Common chain_ids: `1`=Ethereum, `8453`=Base, `56`=BSC, `137`=Polygon, `42161`=Arbitrum.

Returns (when populated): `buy_tax`, `sell_tax`, `transfer_tax`, `holder_count`,
`holders` (top 10 with `percent`), `lp_holder_count`, `lp_holders` (each with
`is_locked`), `is_open_source`, `owner_address`, `is_in_dex`, `dex` (per-pool
liquidity breakdown). **Data completeness varies by token** — fields like
`is_mintable`, `is_honeypot`, `is_proxy`, `hidden_owner` are sometimes simply
absent from the response. Treat an absent field as "unverified", never as an
implicit "safe" verdict — say so explicitly rather than letting the omission
read as a clean bill of health.

### 3. Dev Wallet Tracing
```
Deployer chain: Token → Factory → EOA Wallet
Check deployer:
  - ETH balance
  - TX count
  - Token holdings (especially the analyzed token)
  - Other contracts deployed
  - Transfer history
```
**Robinhood Chain shortcut:** use `GET https://robinscan.io/api/addresses/<addr>` and
inspect `contractCreationTx`, `contractCreator`, and `isContract`. An address with
`contractCreationTx: null` and `contractCreator: null` did not deploy any contract,
even if it is an active EOA. See `references/robinhood-chain.md`.

**"How many tokens did this dev deploy?" — count from the launchpad factory, not the
explorer.** Launchpad front-ends are Cloudflare-walled and their REST APIs 403 or 404; the
factory contract emits indexed `(token, curve, deployer)` launch events, so one filtered
`eth_getLogs` answers it exactly. Chunk under the 10M-block span cap, bisect on the 10k-result
cap, and **re-scan any failed range before answering** — a partial scan means the count is
unknown, not small. State the covered block range so the number is auditable. Full recipe for
Pons V2 incl. exempt-wallet decoding and distance-to-graduation: `references/pons-v2-launch-forensics.md`.

**"Does this coin bundle?" on Elysium/Montra — the launchpad's own indexer is faster than chain work.** The
screener exposes per-token forensics as plain PostgREST/RPC calls; use them instead of
reconstructing from logs: `/ely_tokens?address=eq.{t}` (row), `/rpc/es_safety?token=eq.{t}`
(score + `dev_pct` + `bots_pct`), `/rpc/ely_clusters?p_coin={t}`, `/rpc/es_dev_of?p_coin={t}`,
`/rpc/es_coin_pnl?p_coin={t}` (every wallet's bought/sold/buys/sells/held — the wash-detection
workhorse), `/ely_balances?...&order=amount.desc`, and `/ely_trades?token=eq.{t}&order=at.asc`
for the opening trades the bundle test needs. Known-headers rule: an Elysium RPC returns
**403 without a browser `User-Agent` and an `Origin` header** — that is a header gate, not a
dead node. Endpoint table and the sentinel-`1e-25` traps: `references/launchpad-live-feeds.md`.

### 4. Holder Distribution Analysis
- Top 15 holders from Blockscout
- Check dead address (0x...dEaD) for burned tokens
- Check pair contract holdings
- Flag if any single wallet > 5% supply
- Flag if dev holds 0 tokens (dumped)
- **Cross-verify holder count against GoPlus before reporting it.** Blockscout's
  `/tokens/{address}` summary endpoint has returned a stale/wrong `holders_count`
  (e.g. reported `2` on a token where GoPlus's `token_security` endpoint and the
  actual holder list showed `113`, evenly distributed, no wallet >2%). A
  suspiciously low holder count (1-5) on a token with real trading volume is
  more likely a data bug than a real finding — confirm with a second source
  before flagging it as a red flag in the writeup.
- **Community size vs. volume mismatch is a useful bot/wash-trade heuristic.**
  Check the token's Telegram member count / Twitter followers (from the
  DexScreener `info.socials` links) against 24h volume. A token with $500K+
  daily volume but only ~100 TG members suggests the volume is bot/arb-driven
  rather than organic community activity — worth calling out explicitly even
  when tax/contract checks come back clean.

### 5. Bot & Wash Trade Detection
Parse ALL Transfer events via RPC `eth_getLogs`:
```
For each wallet that both bought AND sold:
  - Calculate buy/sell ratio
  - Check block gap between buy and sell
  - Flag if gap < 100 blocks (rapid flip)
  - Flag if sold > bought (suspicious source)
```

**Key metrics:**
- Total wallets that both bought AND sold (high = wash trade)
- Rapid buy-sell pairs (gap < 100 blocks)
- Wallets with sold >> bought (external token source)
- Buy/sell volume ratio

### 5a. Bundle, wash-volume, and holder-#1 tests

Three separate checks, each fails independently — full recipes and worked numbers in
`references/bundle-and-wash-detection.md`.

- **Bundle = many distinct wallets buying in the SAME BLOCK at launch.** Group the
  earliest trades by block; ~1 trade per block is clean, dozens of wallets in one block
  is a bundle. Do not substitute holder concentration or a screener `bots_pct` for this
  — and a `null` `bots_pct` means NOT COMPUTED, never "clean".
- **Volume farm ring:** few unique wallets, top 2–3 carrying most trades, all with
  `held = 0`, dust-sized trades, and the same wallets hammering dozens of unrelated
  tokens. Compare buy-vs-sell **notional**, not counts.
- **Holder #1 at 25%+ is usually the pool/curve, not a whale.** Check what it does: a
  pool only dust-buys and never sells. Writing "whale dump risk" off a pool balance
  inverts the finding.
- **Recompute price from the latest trades**, never from the token summary row — that
  field lags and can report `+827%` on a coin that is down 66% in the current window.

### 6. Risk Scoring

| Indicator | Safe | Warning | Danger |
|-----------|------|---------|--------|
| Contract verified | ✅ | | ❌ |
| LP burned | ✅ | | ❌ |
| Tax | 0/0 | <5% | >5% |
| Top holder | <5% | 5-10% | >10% |
| Dev holdings | 0% (burned) | Small | Large |
| Holders | >10K | 1K-10K | <1K |
| Liquidity | >$1M | $100K-$1M | <$100K |
| Bot activity | Low | Medium | Heavy |
| Wash trading | None | Some | Massive |
| Website/Socials | Full | Partial | None |

### 7. Market Cap / Price Projection Requests

When asked "will this hit X mcap in N days/weeks" or similar forecasts, never fabricate a single point-estimate number — there is no reliable model for that on a 1-7 day horizon for a speculative token. Instead:

1. Pull recent OHLCV history for trend context: `GET https://api.geckoterminal.com/api/v2/networks/{network}/pools/{pool_address}/ohlcv/{hour|day}?aggregate=N&limit=M` (use the highest-liquidity pool from the token's `top_pools` relationship). This shows the actual pump/dump shape (e.g. "pumped 700% at launch, then crashed 90% within 24h") which is the real evidence base for a forecast.
2. Give 2-3 named scenarios (bear/base/bull) with rough probabilities and mcap ranges, grounded in: current mcap, age, volume/liquidity ratio, and the observed price pattern — not a single confident number.
3. Explicitly state which data points you could NOT verify (e.g. holder distribution blocked by a flaky API, contract source unverified) rather than omitting them silently or guessing. Flag the whole output as speculative/not financial advice for anything under ~2 weeks old.

### 8. Small-capital scalping: compute the cost floor BEFORE promising profit

When asked to "scalp for profit" on a small balance or on sub-$10k-MC tokens,
compute the round-trip fee drag and state it first. Otherwise the plan is a
coin-flip the operator thinks is a strategy.

Fixed cost per buy+sell round trip (pump.fun-style bonding curve, EVM or SVM):

```
platform fee        : 1% per side            -> 2% of size
priority/tip        : 2 tx                   -> flat, so % rises as size falls
ATA / account rent  : ~0.00204 SOL per new token account (refundable on close)
slippage            : 3-6% per side on a $6-10k MC book, because there is no depth
```

Breakeven formula to quote:

```
breakeven_move_pct = (2 * platform_fee_pct) + (flat_fees / size * 100) + 2 * slippage_pct
```

Worked example that matters: 0.03 SOL (~$3) on a thin memecoin book =
5.3% fixed + ~6% slippage = **~11% move just to break even**. At that size a
winning trade nets cents and one bad exit loses a third of the bankroll.

Rules:
- Quote the breakeven move and the realistic per-trade P&L range up front, then
  let the operator choose. Do not silently take a structurally negative-EV trade.
- A target like "turn $3 into $100" is a 27x, not a scalp. Say the arithmetic out
  loud: at scalping margins the balance barely moves; that outcome needs a token
  that re-rates several times, which is a different (lottery-shaped) bet.
- Below roughly $50 of size the fee floor dominates the edge, so say the sizing is
  the problem rather than pretending a tighter stop fixes it.
- Never present a hopeful P&L. If the trade is negative-EV at the given size, that
  is the finding.

## Read-only means read-only — say it in three facts

Analysis work never touches funds, and the user will ask exactly that after a scary
finding ("saldo gua ga lu apa-apain kan?"). Answer with the three facts and stop:

1. **Nothing signed, nothing broadcast.** `eth_call` and `eth_simulateV1` change no
   state and are never relayed to the network; a simulation evaporates when the call
   returns.
2. **No wallet is attached.** Say what you checked (`window.ethereum` undefined, no
   key/mnemonic in the environment, empty credential vault) rather than asking the user
   to trust an assurance — the absence of a signer is the proof.
3. **The probe addresses were fabricated.** Name them (`0x1234…7890`, `0x9999…9999`) so
   the user can see their own address never appears in the calls.

Then offer the one useful follow-up: a read-only approval scan on their address
(`allowance(owner, spender)` across the spenders you touched, plus recent outbound
`Transfer` logs from that address). Do not ask for a private key or seed phrase to
"prove" anything.

**A repeated cancel/confirm question means the previous confirmation was too long.**
When the user aborts a task ("gajadi") and then asks again whether it really stopped, do
not re-explain the whole session — one line: no wallet connected, no transaction sent,
no gas spent. Answering a second time with a new longer recap reads as evasion.

## Pitfalls
- **Never publish a cross-machine performance claim from one contaminated measurement.** Two separate errors produce confident wrong verdicts: running a benchmark while another heavy job is on the same 2 cores, and comparing a warm-cache run against a cold-cache run. Both make a faster machine look slower and can ban it for months. Before telling the user "X is slower": run phases serially, `rm -rf` the build cache on both sides, copy the identical script (verify md5), run 2-3 rounds, report the median with min/max, and state cold-vs-warm. If a micro-benchmark and a real workload disagree, re-measure both — do not rationalize the contradiction. Runnable suite: `scripts/bench_heavy.py`.
- **DEX front-ends (gmgn.ai, dexscreener UI, flap.sh) are Cloudflare-walled and JS-rendered — do not spend turns fighting them for a "is this real" answer.** Cloudflare's interstitial gives you an `Attention Required! | Cloudflare` title and no data. The same facts are in chain RPC + the public indexer APIs, which never ask for a browser. Use the UI only to read what a *user* would see, never as the evidence source.
- **A token being "real" (deployed, named, sourced to a genuine project) says nothing about whether you can exit.** Always separate contract-identity, project-provenance, and liquidity-depth verdicts — see 2b.
- **`eth_getCode` returning a suspiciously short result (e.g. `0xef`, 1 byte) does NOT mean "no contract deployed."** Some public RPC nodes (seen on Base's `mainnet.base.org`) truncate or misreport `eth_getCode` for certain contracts while `eth_call` against the same address works fine. Never conclude "invalid/empty address" from `eth_getCode` alone — confirm by calling a real function (e.g. `symbol()` selector `0x95d89b41`, `totalSupply()` selector `0x18160ddd`) via `eth_call`. If that returns valid ABI-encoded data, the contract is live regardless of what `eth_getCode` reported.
- **Don't over-read zero-padded addresses as "corrupt."** An address like `0xb20000000000000000000000c6f9024862c6fb01` is a normal 20-byte/40-hex-char vanity address (CREATE2 branding), not evidence of a malformed or truncated ID — see the address-format sanity check above.
- **Uniswap V4 pool identifiers are 32 bytes (64 hex chars), not 20-byte pair addresses.** DexScreener's `pairAddress` field for a V4 pool is actually a PoolId. Feeding a truncated/40-char version into GeckoTerminal's `/pools/{address}/ohlcv/...` endpoint 404s. Always use the full 64-char PoolId as returned (or resolve via `GET /api/v2/search/pools?query={token}&network={chain}` to get the correct pool `id`/`address` field before requesting OHLCV).
- **Binary-searching a deploy/mint block via timestamp math + windowed `eth_getLogs` is unreliable on public Base RPC** — even small (~2000 block) windows near a busy contract's launch throw `backend response too large`, and empty results in a window don't confirm the launch wasn't there (block-time estimates drift). If a Blockscout/Etherscan-style explorer's address endpoint exposes `creator_address_hash` / `creation_transaction_hash` directly, prefer that over log-scanning for deployer discovery. If the explorer endpoint 500s repeatedly and log-scanning also fails, report the deployer as unverified rather than spending many turns on block-range guessing.
- **Basescan's V1 API (`api.basescan.org`) is fully deprecated** — `getsourcecode`, `tokentx`, etc. all return a "deprecated V1 endpoint" error with no data, regardless of query params. Etherscan V2 (`api.etherscan.io/v2/api?chainid=...`) is the replacement, but its free tier does not cover every chain (confirmed unsupported for Base/8453 as of this session — "Free API access is not supported for this chain"). Default to GoPlus + Blockscout + DexScreener + GeckoTerminal as the primary source stack; only reach for Etherscan V2 when a paid key is available.
- **Sentinel `1e-25` / `0` from a Supabase-backed screener means NOT COMPUTED, not zero.** Coercing it to `0` makes the check it feeds pass silently — `cluster_supply_pct` was `1e-25` on coins whose top10 was 89-100%, so a fatal bundle rule passed on absent data for ~95% of fresh launches. Treat any percentage ≤ `1e-6` as `null`, and a `null` on a fatal rule as unknown/fail, never a pass. Same for `devPct == null ? true : ...`. Full build-out in `references/launchpad-live-feeds.md`.
- **The LP pool wallet is holder #1 on v4-style pools — exclude it or every coin looks bundled.** It holds the token side of the pool (49-82% of supply, repeatedly) and would mark every token "bundled". Decide it with one call, not by reading behaviour: `eth_getCode(holder1)` returning 20-30 KB of runtime code means it is a PoolManager/vault contract, i.e. the pool. Denominator must be real on-chain supply, not `sum(sample)` (the balances endpoint returns only top N, so percentages exceed 100%); when the indexer's `supply` is stale, take `max(indexedSupply, sampleTotal)` and flag the inconsistency. The same pool address recurs as holder #1 on every coin from that launchpad — recognise it once.
- **A wash-trading wallet recurs across a launchpad's coins — check the address set before re-deriving anything.** Farm rings run one wallet set over many launches (the same address carried ~80% of volume on one coin and ~71% on the next from the same pad, `held = 0` on both). When a volume number looks fake, cross-check the wallet list against your previous findings on that pad; one recurring address converts "suspicious volume" into "the volume is manufactured" in a single step.
- **Scanner returning zero picks for hours is usually broken plumbing, not a strict market.** Check duplicate keys in the rules object first (JS keeps the last one — `maxClusterWallets: 8` then `900` silently rendered as 900 and passed everything), then look for a slow endpoint inside `Promise.all` (one 3.3-3.7s per-coin call with frequent 500s froze the scan at 4/8 forever), then whether the candidate universe is ordered by volume when the product needs recency.
- **Test RPC providers individually and record what actually answered** — an endpoint that returns `eth_blockNumber` is not one that serves `eth_getLogs`, and several are origin-gated (403 unless the request carries the provider's own `Origin`). A sudden "too many log searches from this address this minute" after a working probe is a per-IP throttle, not a dead node; space the probes. Explorer REST APIs can lag hours behind the same provider's RPC, so probe both. Measured provider matrix in `references/launchpad-live-feeds.md`.
- **Recompute price from the most recent trades; do not quote the token row's price field.** Indexer `price_hype`-style columns and `change24` lag the trade tape badly: on one token the row said `9.6e-7` / `+827%` while the last actual trade was `6.3e-7` and the most recent window was **-66%**. A stale percentage turns a collapsing coin into a "buy" recommendation. Pull `order=at.desc&limit=N`, take the last price, and compare first-vs-last inside that window before saying anything about trend.
- **A screener's `null` safety field means NOT COMPUTED.** `bots_pct: null` with `score: 100` is not a clean bill of health — the bundle check never ran. State it as unverified and run the same-block test yourself (5a).
- **A clean security verdict is not a buy recommendation — always price the momentum separately.** No bundle, no exempt wallets, dev holding 0 is the *absence of an attack*, not the *presence of demand*. Compute the actual forward signal instead: on a bonding-curve launchpad, distance-to-graduation (curve ETH / threshold) plus whether early snipers already exited. A coin at 36% of graduation after hours with every early buyer gone has no organic bid — say that, do not let a clean rug-check read as "safe to buy". Re-read the phase and curve numbers before repeating the verdict later in the session: graduation is live state, so a percentage quoted from an earlier read can already be wrong. Conversely, do not escalate a clean coin to "scam" just because it is illiquid.
- **Blockscout API limits** — some endpoints return empty on new chains, try alternative approaches
- **Blockscout intermittent 500s on valid requests** — e.g. `/tokens/{address}` or `/tokens/{address}/holders` can 500 on one call and 200 a few seconds later with identical params. Retry 2-3 times with a few seconds' delay before concluding the endpoint is broken or the data doesn't exist.
- **Transfer event range** — must search correct block range, chain tip can be far from 0
- **Factory-deployed tokens** — deployer is a contract, need to trace back to EOA
- **Multiple pairs same token** — aggregate all pairs for accurate volume/liquidity. A 1-2 day old token can already have 20-30 fragmented pools (bots creating their own pairs) — don't treat pool count as itself meaningful, sum liquidity/volume across all pairs for the real picture.
- **"Free" API providers** — always test with actual call, many return "insufficient credit"
- **Don't assume chain from context/history** — if a prior session was fixated on one chain (e.g. Robinhood Chain), a new bare address from the user is NOT necessarily on that same chain. Always re-resolve via the chain-agnostic DexScreener lookup rather than carrying forward the previous chain assumption.

## Reference Files
- `references/evm-read-only-probes.md` — selectors, ABI-string decoding, V2/V3 factory pool discovery, reserve reads, bytecode selector extraction + 4byte resolution
- `references/robinhood-chain.md` — Robinhood Chain (4663) specific endpoints and quirks
- **`references/bundle-and-wash-detection.md` — bundle test (same-block launch buys), volume-farm bot fingerprint, whale-vs-pool disambiguation, recomputing price from the trade tape
- `references/pons-v2-launch-forensics.md` — Pons V2 (Robinhood Chain): factory event scan for deploy counts, `getLaunchedToken()` struct decode, exempt-wallet extraction from launch calldata, distance-to-graduation, explorer-blocked fallbacks, the first-launch block to scan from, and the deployed tooling that already solves this (`rabiq` deployer dossiers, genesis ERC-20 index)
- `scripts/pons_deploy_count.py` — deployer launch count with mandatory coverage verification: bisects on the 10k-result cap, retries throttles, and exits non-zero instead of printing a count from a scan with a hole
- `references/launchpad-live-feeds.md` — building live trade feeds over a launchpad indexer: measuring the indexer's batch-lag floor, reading trades straight from chain via `eth_getLogs` (RPC probing, CORS, range caps, per-IP throttles), Uniswap-v4 `Swap` decoding with exact side resolution, and the sentinel/pool-wallet/filter bugs that make a scanner silently filter nothing
- `scripts/bench_heavy.py` — serial N-round heavy-task benchmark (cpu1/cpuN/mem/disk/many-files) printing median+min+max JSON. Copy the identical file to any host (verify md5) before comparing two machines; never run two benchmarks at once on a 2-core box, and match cache state on both sides
