# Pons V2 launch forensics (Robinhood Chain)

Answering "how many tokens did this dev deploy" and "is this launch clean" on the Pons V2
launchpad without the block explorer.

---

## 1. Do not fight the explorer

The Robinhood Chain front-end explorer (`robin.etherscan.io`) is Cloudflare-walled: the HTML
never clears a headless session, and `/api?...` returns 403 to plain urllib even with a browser
UA. `robinhoodchain.blockscout.com` answers **404** on `/api/v2/addresses/<addr>`. Same for
`robin.block…`, `robinhood.blockscout.com`, `robin.routescan.io` (403).

The factory is reachable over plain RPC and holds everything needed. Go there first, not last.

---

## 2. Deploy count — one filtered `eth_getLogs`

Factory: `0x7eD598BcEf8bd9Edd8C97A195C6d13f40801EC7e`

Every launch emits:

```
topic0 = 0x8d4aad4953d0ca700d468f3753aa14432d1b35b43ec6409f051fb6aa43a89607
topic1 = token address (indexed)
topic2 = bonding curve address (indexed)
topic3 = deployer address (indexed)
```

So filter **server-side** rather than pulling every launch and grepping:

```python
topics = [None, None, None, "0x" + DEV[2:].lower().rjust(64, "0")]
logs = rpc("eth_getLogs", [{"address": FACTORY, "fromBlock": hex(a),
                            "toBlock": hex(b), "topics": topics}])
```

### Range caps that cost turns

| Limit | Value | Symptom |
|---|---|---|
| block span per request | 10,000,000 | `query spans N blocks ... only 10000000 are allowed` |
| results per request | 10,000 | `logs matched by query exceeds limit of 10000` |

Chunk at 1M blocks and **bisect** on the result-count error — a dense region (recent blocks
have thousands of launches) blows the 10k cap even though its span is small.

```python
def scan(a, b):
    try:
        return rpc("eth_getLogs", [{"address": FACTORY, "fromBlock": hex(a),
                                     "toBlock": hex(b), "topics": topics}])
    except Exception as e:
        if "exceeds limit" in str(e) and b > a:
            mid = (a + b) // 2
            return scan(a, mid) + scan(mid + 1, b)
        raise
```

**First Pons V2 launch is block 27,027,321 — start every deploy scan there.** Genesis is
wasted work: blocks 0–27M legitimately return `0` logs for this factory, so a genesis scan
looks like a successful query and an empty answer at the same time. Pass the real start block
and the scan gets ~3x shorter with no loss of coverage.

---

## 3. A partial scan is not a partial answer — close the gap

If any chunk fails, the deploy count is **unknown**, not "one". Recount inside the failed
ranges at minimum (same filtering, 1M chunks), and say explicitly which block ranges were
covered. Quoting "deployed 1 token" off a scan that silently skipped 81M blocks is a wrong
answer presented confidently.

State the coverage in the reply (`0 → 110,122,551, gap re-scanned, 0 additional hits`) so the
number is auditable instead of trusted.

---

## 4. Struct read — what the factory will and will not tell you

`getLaunchedToken(address)` → selector `0x3cf28b5a`, 15 static words:

| # | Field |
|---|---|
| 0 | token |
| 1 | curve |
| 2 | deployer |
| 3 | creatorFeeRecipient |
| 4 | pairToken |
| 5 | graduationThreshold |
| 6 | poolFee |
| 7 | tickSpacing |
| 8 | creatorTaxBps |
| 9 | buybackEnabled |
| 10 | phase (0 = still on bonding curve) |
| 11 | sweptQuote |
| 12 | sweptTokens |
| 13 | sweptAt |
| 14 | exists |

Decode addresses as `"0x" + word[24:]` — printing the raw word as an int yields absurd
1e30-scale numbers that look like garbage.

**The struct contains no exempt-wallet list.** Concluding "no exempt wallets" from the struct
alone is unfounded — go to the launch transaction (next section).

---

## 5. Exempt wallets — decode the launch tx input

The exempt list only exists in the calldata of the launch transaction. Fetch it with
`eth_getTransactionByHash` on the tx that emitted the launch event and walk the ABI encoding:

- Word 0 is the **outer dynamic-array offset** (e.g. `0xe0`) → the arguments tuple starts there.
- The tuple's N-th word is an inner offset; follow it to the array.
- At that array's start: **length word**, then that many element words.
- Filter the elements to real addresses and **drop zero entries** — an "array of 28" whose
  indices 0 and 20 are zero means **zero exempt wallets**, not 28.

Zero exempt is the clean case, and it is verifiable from behaviour as well: with no exemptions
**every** early buyer emits a buy event and pays the snipe tax. Cross-check the first ~500
blocks of `Transfer` logs — a launch transaction that emits no `Transfer` from the curve to the
deployer is the signature of a genuine exemption, whereas buys at +2 and +8 blocks that pay the
tax confirm the empty list.

---

## 6. Will the price move? Compute distance-to-graduation

A clean token that nobody is buying is still a bad entry. On a bonding curve, the single most
useful forward signal is how far the curve is from graduating:

```python
eth_in_curve  = int(rpc("eth_getBalance", [CURVE, "latest"]), 16) / 1e18
threshold     = int(struct_word_5, 16) / 1e18
progress_pct  = eth_in_curve / threshold * 100
```

`quoteReserve()` and `realQuoteReserve()` on the curve confirm the reserve split (virtual vs
real). Report it as `1.524 / 4.2 ETH = 36.3% after 5 hours` — slow fill plus three snipers who
already exited is "no organic bid", which is a different verdict from "unsafe".

---

## 7. Output shape

```
Deploys:     1 token   (full-range factory scan, gap re-scanned)
Exempt:      0 wallets (launch calldata; early buyers all paid tax)
Bundle:      NO
Dev holding: 1 wei
Curve:       36.3% to graduation, 3 snipers in and out
Verdict:     clean, but no momentum — different claim from "safe"
```

Separate **clean** (no syndicate pattern) from **good entry** (someone is actually buying).
The Wazz playbook — serial deployer, 15-25 exempt wallets, 82-86% supply captured pre-public —
is what the exempt/wallet-count checks are screening for; a token failing none of them can
still be dead on arrival.

---

## 8. Deployed tooling — check these before writing another scanner

Projects already solve parts of this on chain 4663. Clone one before hand-rolling a log
scanner; the mechanics below are what they encode.

| Repo | What it gives you |
|---|---|
| `0xmfox/rabiq` | Deployer dossiers. `getLaunchedToken()` → deployer + **creator fee recipient**, then every `TokenLaunched` for that deployer from block 27,027,321, and cross-references any earlier dossier sharing that deployer *or* the fee recipient. |
| `gBlaku/Robinhood-Chain-Index` | Full genesis ERC-20 index keyed on the **human**, not the contract creator, checkpointed to SQLite and resumable. |
| `wock9000/robinhoodpools` | LP/pool observatory. |
| `Phosphenq/bodkin` | Local sniper terminal for Pons V2. |

**Why `tx.from` and not `creator`:** launchpads deploy via CREATE2, so the recorded contract
creator is the launchpad. Explorers report Pons as the creator of every token through it, and
"contracts created by this wallet" returns empty even for the busiest launcher. The human is
`tx.from`, which is also the deployer indexed topic in the launch event.

RABIQ CLI, run locally:

```bash
git clone --depth 1 https://github.com/0xmfox/rabiq && cd rabiq
npm install
node bin/rabiq.ts dig <TOKEN_CA>      # facts + deployer + launch list + prior dossiers
node bin/rabiq.ts recall <ADDRESS>    # dossiers where the address appears
```

It reads the launchpad plus DexScreener and writes a Markdown dossier under `burrow/`. Its
launchpad-aware read (`Pons V2 · graduated` vs `curve`, FDV, liquidity) is more current than a
struct word cached earlier in the session.

**Batch-cost calibration on the public RPC:** the limiter is a per-IP token bucket priced by
**method cost**, not request count — `eth_call` allows ~25 sub-requests per batch,
`eth_getBlockByNumber` ~10. An over-large batch is refused no matter how long you wait; the
fix is a smaller batch, not a longer sleep. `eth_getLogs` has no block-span cap of its own
here, it caps on results.

**Phase and curve progress are live state — re-read before restating.** A Pons V2 token can
graduate from the bonding curve to the Uniswap v4 pool between two calls in the same session.
A `phase 0` / "36% to graduation" verdict carries the block it was read at; quoting it again an
hour later is a stale answer. Re-read the struct (or let RABIQ resolve it) before repeating any
phase number, and when two sources disagree the later read wins — say which one you re-read.
