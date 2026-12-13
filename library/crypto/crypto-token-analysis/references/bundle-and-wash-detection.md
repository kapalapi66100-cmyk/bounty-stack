# Bundle & Wash-Volume Detection

Deciding whether a new token's activity is real. Three independent questions; answer
them separately because each one fails independently.

---

## 1. Bundle = many wallets in the SAME BLOCK at launch

This is the entire test. Do not substitute holder concentration, "low holder count",
or a screener's `bots_pct` for it.

```python
trades = get(f".../trades?select=at,side,hype,trader,block&token=eq.{TOKEN}&order=at.asc&limit=120")
by_block = defaultdict(list)
for t in trades:
    by_block[t["block"]].append(t)

unique_blocks = len(by_block)
multi = {b: v for b, v in by_block.items() if len(v) > 1}
```

Interpretation:

| Result | Reading |
|---|---|
| ~1 trade per block (117 blocks / 120 trades) | no bundle |
| many wallets per block at launch (8 blocks / 120 trades) | bundle — enumerate the wallet set |
| a few 2-trade blocks, small size | snipers, not a bundle |

A handful of 2-trade blocks worth under a few units each is sniper noise. A bundle is
dozens of wallets landing in one or two blocks with meaningful size.

When the token is a clone/minimal-proxy, resolve the implementation before judging the
contract, but the bundle test itself is trade-log based and unaffected.

---

## 2. Volume-farm bot ring

Pull a recent window and count distinct wallets:

```python
trades = get(f".../trades?select=at,side,hype,trader&token=eq.{TOKEN}&order=at.desc&limit=300")
wallets = Counter(t["trader"] for t in trades)
```

Farm-ring fingerprint (all of these together):

- Very few unique wallets for the trade count — e.g. 13 wallets across 300 trades
- Top 2–3 wallets carry over half the trades (22% / 22% / 20%)
- Those wallets show `held = 0` — in and out, never accumulating
- Median trade size is dust and a large share of trades are sub-1-unit paint
  (0.485 median, 66% below 1 unit)
- The same wallets traded **dozens of other unrelated tokens** in the same window

That last point is what separates a farm bot from a genuine whale or team wallet.
Check it directly: pull trades filtered by `trader=eq.{wallet}` and count distinct
tokens.

Report the share of volume in farm wallets, not just "looks botted":

```
6 wallets with >=100 trades each = 79.6% of total volume
```

Also compare buy vs sell **notional**, not counts. A window can show 394 buys vs 206
sells while the bought notional is *lower* than sold (322 vs 411) — many dust buys
painting activity while real value exits. Quote the notional ratio.

---

## 3. Is holder #1 a whale or the pool?

Before writing "whale holds 26%, dump risk", settle what that address *is*. Do the cheap
definitive test first, behaviour second:

```python
code = eth_getCode(TOP1)      # len(code) - 2 in hex chars; 2 == "0x" == EOA
```

| `eth_getCode` result | Reading |
|---|---|
| 20-30 KB of runtime code | **pool / PoolManager / vault contract** — not a whale. 25% is the pool's token side, not dump pressure. |
| minimal proxy (~45 bytes) | token/curve clone — resolve the implementation before saying anything about it |
| `0x` (EOA) | a real wallet — now check behaviour |

A large contract balance that reappears as holder #1 on **every** coin from the same
launchpad is the pool, and it is the same address each time — recognising it once saves the
whole holder-concentration section on every later token.

For an EOA, fall back to behaviour:

```python
get(f".../trades?select=token,side,hype,at&trader=eq.{TOP1}&limit=50")
```

| Behaviour | Reading |
|---|---|
| only dust buys (0.01–2 units) across a few tokens, never sells | pool / LP / vault |
| sells present, meaningful size | real whale — genuine dump risk |

On a bonding-curve launchpad, most of supply legitimately sits in the curve
contract itself (e.g. 52.8% still on curve, token not graduated). Exclude the pool
and the curve from any "concentration" denominator, and use real on-chain supply
rather than `sum(top_n_balances)`.

**A wash wallet you have already identified stays identified.** Farm rings run one wallet
set across many launches, so a wallet seen painting volume on one coin will reappear on the
next one from the same pad. Pull `es_coin_pnl` and check the share, but check the *wallet
addresses* against your previous findings first — one recurring address turns "suspicious
volume" into "the same bot farm, so the volume number is fake" without re-deriving anything.

---

## 4. Price: recompute from the tape, never from the token row

Indexer summary rows (`price`, `change24`) lag badly. See the pitfall in SKILL.md.

```python
recent = get(f".../trades?select=at,price_hype&token=eq.{TOKEN}&order=at.desc&limit=400")
recent.reverse()
first, last = float(recent[0]["price_hype"]), float(recent[-1]["price_hype"])
move = (last / first - 1) * 100
```

Always state the peak-to-now and the window move separately. A token can be `+354%`
from launch, `-55%` from peak, and `-66%` in the last 36 minutes all at once — those
are three different facts and only the last one matters for a buy decision.

---

## Output shape

Give the three verdicts separately, then the answer the user actually wants:

```
Bundle:     NO   (117 unique blocks / 120 opening trades)
Rug/honey:  NO   (dev 0%, contract standard, holdings distributed)
Buy now:    NO   (volume is 80% farm bots; -66% in the last window)
```

"Not a scam" and "good entry right now" are different claims. Separating them is the
whole point — a clean bundle test does not rescue a coin in an active dump on fake
volume.
