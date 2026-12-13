---
name: blockchain-token-forensics
description: >
  Analyze any token on EVM chains — contract safety, dev wallet tracking,
  holder distribution, bot/wash trading detection, rug risk assessment.
  Works on Robinhood Chain (4663), Base, Arbitrum, Polygon, BSC, Ethereum.
  Triggers: analyze token, check coin, dev wallet, rug check, token forensics,
  contract audit, holder analysis, wash trading, bot detection
---

# Blockchain Token Forensics

Full-spectrum token analysis: contract safety, dev tracking, holder distribution,
bot detection, rug risk assessment.

## Workflow

### 1. Get Token Data (DexScreener API)

```bash
# Single token
curl -s "https://api.dexscreener.com/latest/dex/tokens/0xTOKEN_ADDRESS" | python3 -c "
import json, sys
d = json.load(sys.stdin)
pairs = d.get('pairs', [])
for p in pairs[:5]:
    base = p.get('baseToken', {})
    print(f\"{base.get('symbol')} ({base.get('name')})\")
    print(f\"  Chain: {p.get('chainId')}\")
    print(f\"  Price: \${p.get('priceUsd')}\")
    print(f\"  24h: {p.get('priceChange',{}).get('h24')}%\")
    print(f\"  Vol: \${p.get('volume',{}).get('h24',0):,.0f}\")
    print(f\"  Liq: \${p.get('liquidity',{}).get('usd',0):,.0f}\")
    print(f\"  MCap: \${p.get('marketCap',0):,.0f}\")
    print(f\"  Buys/Sells: {p.get('txns',{}).get('h24',{}).get('buys',0)}/{p.get('txns',{}).get('h24',{}).get('sells',0)}\")
    print(f\"  Created: {p.get('pairCreatedAt')}\")
    info = p.get('info', {})
    for s in info.get('socials', []):
        print(f\"  {s.get('type')}: {s.get('url')}\")
"
```

### 2. Check Contract (Blockscout API)

```bash
# Works on any chain with Blockscout explorer
# Robinhood: https://robinhoodchain.blockscout.com
# Base: https://base.blockscout.com
# Arbitrum: https://arbitrum.blockscout.com

curl -s "https://robinhoodchain.blockscout.com/api/v2/addresses/0xCONTRACT" | python3 -c "
import json, sys
d = json.load(sys.stdin)
print(f'Name: {d.get(\"name\")}')
print(f'Is Contract: {d.get(\"is_contract\")}')
print(f'Reputation: {d.get(\"reputation\")}')
print(f'Is Scam: {d.get(\"is_scam\")}')
token = d.get('token', {})
if token:
    print(f'Token: {token.get(\"name\")} ({token.get(\"symbol\")})')
    print(f'Supply: {token.get(\"total_supply\")}')
    print(f'Holders: {token.get(\"holders_count\")}')
"
```

### 3. Get Contract Source & Verify

```bash
curl -s "https://robinhoodchain.blockscout.com/api/v2/smart-contracts/0xCONTRACT" | python3 -c "
import json, sys
d = json.load(sys.stdin)
print(f'Verified: {d.get(\"is_verified\")}')
print(f'Language: {d.get(\"language\")}')
print(f'Compiler: {d.get(\"compiler_version\")}')
source = d.get('source_code', '')
for p in ['owner','mint','burn','pause','blacklist','tax','fee','honeypot']:
    if p.lower() in source.lower():
        print(f'  Contains: {p}')
"
```

### 4. Track Dev Wallet

```bash
# Find deployer from pair contract
curl -s "https://robinhoodchain.blockscout.com/api/v2/addresses/0xPAIR_ADDRESS" | python3 -c "
import json, sys
d = json.load(sys.stdin)
print(f'Creator: {d.get(\"creator_address_hash\")}')
print(f'Creation Tx: {d.get(\"creation_transaction_hash\")}')
"
```

### 5. Analyze Transfer Events (RPC)

```bash
RPC="https://rpc.mainnet.chain.robinhood.com"

# Get transfers FROM dev wallet
curl -s -X POST "$RPC" -H "Content-Type: application/json" \
  -d "{\"jsonrpc\":\"2.0\",\"method\":\"eth_getLogs\",\"params\":[{
    \"fromBlock\":\"0x0\",\"toBlock\":\"0xffffff\",
    \"address\":\"0xTOKEN\",
    \"topics\":[\"0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef\",
    \"0x000000000000000000000000DEV_WALLET\"]
  }],\"id\":1}"

# Transfer event topic: 0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef
# topics[1] = from (padded to 32 bytes)
# topics[2] = to (padded to 32 bytes)
# data = value
```

### 6. Bot / Wash Trading Detection

```python
# Pattern: wallets that both buy AND sell
buyers = set(b['addr'] for b in buys)
sellers = set(s['addr'] for s in sells)
both = buyers & sellers
print(f'Round-trip wallets: {len(both)}')

# Pattern: rapid buy-sell (within 100 blocks = bot)
for addr in both:
    b_blocks = sorted([b['block'] for b in buys if b['addr'] == addr])
    s_blocks = sorted([s['block'] for s in sells if s['addr'] == addr])
    for bb in b_blocks:
        for sb in s_blocks:
            if 0 < sb - bb < 100:
                print(f'  BOT: {addr} buy→sell in {sb-bb} blocks')

# Pattern: sold more than bought (external token source)
for addr in both:
    b_total = sum(b['value'] for b in buys if b['addr'] == addr)
    s_total = sum(s['value'] for s in sells if s['addr'] == addr)
    if s_total > b_total * 1.5:
        print(f'  SUSPICIOUS: {addr} sold {s_total/b_total:.1f}x more than bought')
```

### 6b. One-Shot Flow Forensics (script)

Reconstructs the WHOLE flow from transfer logs alone — mint trace, top
senders/receivers, round-trip bot wallets, net positions (who still holds),
on-chain balance cross-check, block→UTC anchors. No explorer needed (works
when Blockscout is Cloudflare-blocked):

```bash
python3 /home/ubuntu/.hermes/skills/security/blockchain-token-forensics/scripts/token_flow_forensics.py \
  0xTOKEN [RPC_URL] [PAIR_ADDRESS]
```

Defaults to Robinhood Chain RPC; pass any EVM RPC as arg 2; pass the DEX pair
address as arg 3 to get it labeled `LP` in output. Bot threshold auto-scales
to 0.1% of supply.

### 6c. Bundle Test — Block-Level Clustering (authoritative)

A "bundle" means many wallets buying inside the SAME block, front-running the
public. It is NOT "many wallets bought early" and NOT "several wallets trade a
lot". Test it directly from the earliest trades:

```python
trades = get(trades_endpoint + f"&token=eq.{TOKEN}&order=at.asc&limit=120")
from collections import defaultdict
byblk = defaultdict(list)
for t in trades:
    byblk[t["block"]].append(t)
print(f"{len(byblk)} unique blocks / {len(trades)} early trades")
for b, v in sorted(byblk.items()):
    if len(v) > 1:
        print(b, len(v), "trades,", len(set(x["trader"] for x in v)), "wallets")
```

Verdict rule: near-1 unique-block ratio = **no bundle**. A handful of 2-trade
blocks worth dust is sniper overlap, not a bundle. Report the ratio, never a
bare "looks bundled".

### 6d. Wash Trading — Trader Concentration, not round-trips

Round-trip detection (6) misses volume farms that use fresh wallets per coin.
The sharper metric is how few distinct wallets produce the tape:

```python
from collections import Counter
tr = get(trades_endpoint + f"&token=eq.{TOKEN}&order=at.desc&limit=300")
c = Counter(t["trader"] for t in tr)
print(len(c), "unique traders / 300 trades")
print(c.most_common(5))
sizes = [float(t["hype"]) for t in tr]
print(sum(1 for s in sizes if s < 1) / len(sizes), "of trades under 1 unit")
```

Red flags stack, and each is worth quoting separately: under ~20 unique traders
in 300 trades; the top 3 wallets taking >50% of the tape; per-wallet buy counts
in the hundreds; `held == 0` for every high-frequency wallet (in-and-out, never
holds a position); >50% of trades below 1 native unit (dust to inflate counts).

Confirm farm-vs-organic by querying one suspect wallet's trades across ALL
tokens (`?trader=eq.<wallet>`): the same pattern across 40-50 different coins is
a volume farm, not an investor. Say "80% of volume from 6 wallets" — a number
beats an adjective.

### 7. Holder Distribution Analysis

```bash
curl -s "https://robinhoodchain.blockscout.com/api/v2/tokens/0xTOKEN/holders" | python3 -c "
import json, sys
d = json.load(sys.stdin)
for i, h in enumerate(d.get('items', [])[:15]):
    addr = h.get('address', {})
    val = int(h.get('value', '0'))
    print(f'#{i+1}: {addr.get(\"hash\")} | {val/10**18:,.0f}')
"
```

## Chain-Specific Blockscout URLs

| Chain | Blockscout URL |
|-------|---------------|
| Robinhood (4663) | `https://robinhoodchain.blockscout.com` |
| Base | `https://base.blockscout.com` |
| Arbitrum | `https://arbitrum.blockscout.com` |
| Optimism | `https://optimism.blockscout.com` |
| Polygon | `https://polygon.blockscout.com` |

## Chain-Specific RPCs

| Chain | RPC |
|-------|-----|
| Robinhood | `https://rpc.mainnet.chain.robinhood.com` |
| Base | `https://mainnet.base.org` |
| Arbitrum | `https://arb1.arbitrum.io/rpc` |
| Polygon | `https://polygon-rpc.com` |
| BSC | `https://bsc-rpc.publicnode.com` |

**BSC `eth_getLogs` gotcha:** `bsc-dataseed.bnbchain.org` / `bsc-dataseed.binance.org` answer `eth_call` fine but reject log queries with `-32005 limit exceeded`, which reads like "zero events" if the error is swallowed. Use `https://bsc-rpc.publicnode.com` and chunk the range to ≤500 blocks per call, retrying each chunk — a 24h scan is then ~200 sequential calls and still completes in well under a minute.

## Elysium (chain 99901)

The public RPC gates on headers, and its indexer is PostgREST — read both.

- **RPC**: `https://rpc-elysium.perpme.fun` — chainId `0x1863d` (99901).
- **403 fix**: a bare `urllib`/`curl` POST returns 403. Send a browser
  `User-Agent` plus `Origin`/`Referer` of any app origin on the chain and it
  answers. Same lesson as Robinhood: spoof headers before declaring RPC dead.
- **`eth_getLogs` is NOT available** on this public RPC (`-32601 method not
  available`). Do not build a log scan; use the indexer below.
- **Indexer**: `https://elyscreener.com/api` — PostgREST, plain GET + JSON.

| Endpoint | Returns |
|---|---|
| `/ely_tokens?select=<cols>&address=eq.<token>` | token row: `launchpad`, `pool`, `price_hype`, `mcap_usd`, `vol24_hype`, `holders`, `top10_pct`, `created_at`, `creator`, `buys24`, `sells24`, `change24`, `supply` |
| `/ely_balances?select=holder,amount&token=eq.<token>&order=amount.desc` | holder table |
| `/ely_trades?select=at,side,hype,amount,price_hype,trader,tx,block&token=eq.<token>&order=at.asc\|desc&limit=N` | trade tape — the source for bundle and wash tests |
| `/rpc/es_safety?token=eq.<token>` | `score`, `why[]`, `dev_pct`, `bots_pct`, `dev_sold` |
| `/rpc/ely_clusters?p_coin=<token>` | `holders`, `cluster_wallets`, `clusters`, `top10_pct` |
| `/rpc/es_dev_of?p_coin=<token>` | `creator`, `holding_pct`, `sold_hype`, `sells` |
| `/rpc/es_coin_pnl?p_coin=<token>` | per-wallet `bought`/`sold`/`buys`/`sells`/`held` |

`es_safety` scores and its `ely_clusters` percentages can come back null or
absurd (`3e-25`) — treat a 100/100 as one input only and compute bundle/wash
from the trade tape yourself (`6c`, `6d`). Never report the site's score as
"safe" on its own.

Prices here are quoted in native HYPE; `price_hype` moves ~5-7x within hours on
a fresh launchpad coin, so always print the price series with timestamps before
advising entry.

## Tax / Sellability Proof (fork simulation)

When the question is "is this a honeypot" or "what tax do I actually pay", do not stop at
`pair`/`liquidity` numbers and do not trust a site's TAX INFO panel. Fork-simulate the
buy and the sell with `eth_simulateV1` on any public RPC: nothing is broadcast, no wallet
is needed, and the Transfer logs give the exact tax split.

Full recipes — including the `from = pair` trick that measures transfer tax with no
router at all, the three-call batch that proves a sell reverts, and the
`getAmountsOut` offset-decoding gotcha — are in
`references/tax-and-honeypot-simulation.md`.

Decision rule to report: buy succeeds + sell reverts `Pancake: K` at every size =
honeypot, say "can buy, cannot sell", never "low liquidity".

## Native-token USD price without an API

Do not guess a Chainlink feed address to price the native token — a wrong feed decodes to
garbage while still looking plausible. Read a deep V2 pair and divide by `token0`:

```python
pair = "0x16b9a82891338f9bA80E2D6970FddA79D1eb0daE"   # PCS V2 WBNB/USDT on BSC
t0 = "0x" + rpc("eth_call", [{"to": pair, "data": "0x0dfe1681"}, "latest"])[-40:]
r  = rpc("eth_call", [{"to": pair, "data": "0x0902f1ac"}, "latest"])[2:]
a, b = int(r[0:64], 16) / 1e18, int(r[64:128], 16) / 1e18
price = b / a if t0.lower() == WBNB else a / b
```

Cross-check against a second pair (PCS V2 WBNB/BUSD `0x58F876857a02D6762E0101bb5C46A8c1ED44Dc16`);
two pools within ~0.2% is a trustworthy number to quote.

## Risk Assessment Matrix

| Indicator | Green | Yellow | Red |
|-----------|-------|--------|-----|
| Contract Verified | ✅ | - | ❌ |
| LP Burned | ✅ | Partial | ❌ |
| Tax | 0/0 | <5% | >5% |
| Top Holder | <5% | 5-10% | >10% |
| Holders | >10K | 1K-10K | <1K |
| Liquidity | >$100K | $10K-100K | <$10K |
| Dev Wallet Balance | 0 | Small | Large |
| Bot Activity | None | Some | Heavy |
| Wash Trading | None | - | Detected |
| Website/Social | Active | Minimal | None |

## Pitfalls

- **A huge top holder is not automatically a dump risk — verify it first.** 25%+
  in one address usually means the pool/LP/vault, not a whale. Resolve it by
  pulling that wallet's own trade history: buys only, dust-sized, spread across a
  few tokens, never a sell = infrastructure. Only call it a dump risk when the
  history shows accumulation or any sell. Getting this wrong inverts the verdict
  on an otherwise clean token.
- **A fresh launchpad coin at −70% from peak is not a dip, it is the wash machine
  unwinding.** Compare peak price/time against the last trades with timestamps,
  and compare sell volume against buy volume over the recent window (>1x sells =
  distribution). "Up 800% in 24h" from a token whose volume is 80% six wallets is
  a manufactured number; say so instead of quoting it.
- **A 46-byte contract is an EIP-1167 minimal proxy, not an empty contract.**
  Prefix `363d3d373d3d3d363d73` + 20 bytes = the clone; read the implementation
  at bytes 20-40 and analyse that. Not a red flag on its own, but all real logic
  (and any tax/honeypot check) lives in the implementation.
- **Proxy timeout ≠ server crash** — Always verify with 2+ RPCs before claiming target down.
- **Robinhood Chain Blockscout 403 is usually a header gate, not a hard block.** A bare
  `urllib` GET to `robinhoodchain.blockscout.com/api/v2/...` returns 403, but the same URL
  succeeds with a browser `User-Agent`, `Accept: application/json` and `Referer:
  https://robinhoodchain.blockscout.com/`. Set those three headers and retry before
  falling back to RPC; only then treat it as Cloudflare-walled. The RPC
  `https://rpc.mainnet.chain.robinhood.com` remains the fallback for `eth_getLogs`/`eth_call`.
- **Some RPCs return HTTP 403 to python urllib's default User-Agent** (Robinhood RPC does; curl passes). Spoof `User-Agent: curl/8.5.0` and retry with backoff.
## Robinhood Chain (4663) Specifics

- **Blockscout behind Cloudflare**: `robinhoodchain.blockscout.com/api/v2/...` often returns 403/Cloudflare challenge. Do NOT rely on it.
- **Use RPC directly**: `https://rpc.mainnet.chain.robinhood.com` — works for `eth_call`, `eth_getLogs`, `eth_blockNumber`.
- **getLogs Transfer**: topic0 = `0xddf252ad...`. Filter by `topics[1]` (from) or `topics[2]` (to). Padded: `0x` + 24 zeros + address lower (no 0x prefix).
- **Pair is V3-style**: `slot0` returns sqrtPriceX96 + fee + tick + unlocked. fee `0x2710` = 1%. Use `getReserves` V2-style on pair to read token0/token1.
- **WETH address** on Robinhood: `0x0bd7d308f8e1639fab988df18a8011f41eacad73` (from pair token0).

## Testnet Reference: Kryvora (chain 73829164)

Contracts extracted from `dapps.kryvora.network/config.js`:

| Role | Address |
|------|---------|
| Bridge | `0x803bc3291b79c118eb6a8431a42b9946bbc4ee36` |
| Router (AMM) | `0x40E74982f63406e920d3384c4b9295085f72fE1C` |
| Factory | `0x8E9828F8843B24180Eb74e5475394a46822978fC` |
| WETH | `0x44f12d0487Cd2efE2C572347578fc253e9B52E62` |
| KALPHA | `0x8956e3f2663E033EdbC9656b7509D2657e34db00` |
| KBETA | `0x60624B57cabD13d719f3A1bac038D43336eb9d4d` |

Bridge route: `legacy-bridge-v2` from Sepolia (11155111). Deposit selector: `0xb1a1a882`. Min gas limit: `200000`. Confirmations: `6`.

Pool fee: 0.30% (30 bps) for ETH/KALPHA and ETH/KBETA.

Note: swap/bridge scripts in user repo are stubs — these addresses fill the missing pieces.
