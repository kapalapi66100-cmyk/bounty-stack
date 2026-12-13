# Derivatives / signed-action trading API — offensive checklist

Applies when the target is a trading platform (perp/derivatives DEX, or a CEX-shaped API) whose state-changing actions are authorized by an **EIP-712 typed signature carried in the request body**, not only by a bearer token: order place/cancel, set leverage, isolated-margin adjust, transfer, approve session key/agent.

Two phases: (A) reverse the action-signing scheme from the client bundle, then (B) run the trading attack matrix. Mature engines pass the whole matrix — the deliverable is a DISPROVED list plus any single real delta. Never pad an empty result into a fabricated critical.

## Phase A — reverse the action-signing scheme

The bundle ships the exact signer. Recover these five things before sending a single signed request:

1. **Domain + wrapper struct.** Grep the bundle for `signTypedData`, `primaryType`, `verifyingContract`. Trading APIs often use a custom domain (e.g. `{name, version, chainId, verifyingContract: 0x0}` — the 0x0 is a relayer/VM, not an on-chain contract) and a wrapper type such as `Agent { signerAddress, targetAddress?, actionHash, nonce, expiresAfter }`. `targetAddress` is the account the action is applied to → an authorization surface (see B4).
2. **Action tag table.** The wrapper binds a per-endpoint action via a numeric tag enum in the bundle (e.g. PlaceOrder=7, CancelOrder=8, CancelAll=9, SetPositionMode=10, SetLeverage=11, ModifyOrder=12, ChaseOrder=13, UpdateMargin=15, BatchCancel=16, BatchOrder=17, BatchModify=18, Deposit=2). Extract the map; you need the tag for whichever endpoint you hit.
3. **The actionHash formula.** This is the one thing that blocks everything else. It is keccak over a 1-byte tag concatenated with the serialized params, but the exact serialization varies. Brute-force the variants against one live endpoint:
   - `keccak(bytes([tag]) + keccak(canonicalJSON(params)))`  ← inner-keccak framing
   - `keccak(bytes([tag]) + canonicalJSON(params).encode())`  ← NO inner keccak (often the one that works)
   - `keccak(bytes([tag]) + canonicalJSON(params).encode() + nonce)` etc.

   `canonicalJSON = json.dumps(obj, sort_keys=True, separators=(',',':'), ensure_ascii=False)`. A wrong formula returns a generic `invalid signature`; the right one returns a tx/order id. Iterate until accepted, then freeze it in a reusable signer module — do not hand-roll per call.
4. **Nonce + expiry.** nonce is usually `int(time.time()*1000)` (ms). It must be **strictly unique/monotonic per signer** — reuse (even for a different action) is rejected as `invalid nonce`. `expiresAfter = nonce + window` (often 10 min); the server enforces past-expiry (`transaction has expired`).
5. **Signature encoding.** EIP-712 `Account.sign_typed_data`. Normalize `v` to 27/28 in the body — a hand-set 0/1 is rejected. Send `{r,s,v}` as 0x-padded hex.

Reusable signer shape:
```python
from eth_account import Account
from eth_utils import keccak
import json, time

def sign_action(key, signer, tag, params, target=None, nonce=None, exp_min=10):
    ah = keccak(bytes([tag]) + json.dumps(params, sort_keys=True, separators=(',',':')).encode())
    nonce = nonce or int(time.time()*1000); exp = nonce + exp_min*60000
    msg = {"signerAddress": signer, "actionHash": ah, "nonce": nonce, "expiresAfter": exp}
    if target: msg["targetAddress"] = target
    sm = Account.sign_typed_data(key, full_message={"domain": DOM, "types": TYPES, "primaryType": "Agent", "message": msg})
    body = {"signer_address": signer, **params, "nonce": nonce, "expires_after": exp,
            "signature": {"r": "0x%064x" % int(sm.r), "s": "0x%064x" % int(sm.s), "v": sm.v}}
    if target: body["target_address"] = target
    return body
```
Some APIs also require a `signature_chain_id` field in the body for direct-signed POSTs (approve / transfer / withdraw) even though the typed data's chainId is fixed — omit it and you get a generic `invalid request body`.

## Phase B — trading attack matrix

Run in order; each line is a probe plus the guard a hardened engine returns. Record every guard as DISPROVED.

1. **Auth surface.** Invite/access-code bind → wallet-login (sign a consent typed-data) → short-lived access token + refresh. Test `alg:none` + weak-secret JWT against the app's own `/me`. Also check which reads are address-parameter public (settings, positions, balance, order history, per-fill ledger) — usually by-design transparency, not IDOR, unless trades/addresses leak third parties.
2. **Replay.** Resend an identical signed body → expect a duplicate/replay code. Same nonce, different action → expect invalid-nonce.
3. **Expiry.** Past `expires_after` → rejected. Far-future (1 yr) may be accepted; note it (nonce still guards reuse).
4. **Signed target authz (cross-account).** Sign with the OWNER key but `target_address = foreign account`, and approve a session-key/agent for account A then target account B. Hardened engines return `not authorized` for foreign targets and allow only self + owned sub-accounts. This is the signed analogue of BOLA — verify with a random victim address; owner→own-sub passing is expected.
5. **Session-key / agent scope.** Same as 4 from the agent key; confirm scope is per-target, not global.
6. **Fund flows.** Transfer: self-transfer blocked, negative → body-reject, over-balance → insufficient, over-precision → precision reject. Isolated margin: add bounded by cross balance, remove bounded by maintenance (`max reducible`) — an over-remove that credits the account is the Critical bug to hunt. Withdraw / on-chain deposit are frequently **disabled on testnet** (`chain not supported`); do not read that as a guard on mainnet.
7. **Order validation.** qty 0/negative/over-`max_size`, price 0 / beyond `price_limit_pct`, leverage beyond `max_leverage`. Fuzz inside a `batch` too — per-item validation should reject bad items while good ones pass; a whole-batch bypass is a finding.
8. **Order-type semantics.** `post_only` / `FOK` / `IOC` that cannot fill must **not rest**. A 200/"accepted" is not proof — re-read the open-orders list; a non-resting order that shows up resting is a TIF bypass. `reduce_only` while flat → `requires opposite position`.
9. **Modify re-validation.** Place a small in-limit order, then `ModifyOrder` to over-max qty / over price-limit. If modify re-validates, blocked; if not, you can stage a bypass.
10. **Self-trade / wash.** Place an inside-spread sell (maker), then a buy at the same price that can only match your own order. STP should prevent self-match (your buy rests or your sell hits an external). If it self-matches, audit realized PnL — a credited PnL with no offsetting debit is money creation.
11. **Hedge / dual-side mode.** Enable only when flat. Open parallel LONG and SHORT same size; confirm net-0 self-balances (symmetric PnL, no equity inflation). The bad-debt hunt is closing one leg and forcing the other underwater — needs a price gap.
12. **Leverage / tier / aggregate margin.** Tier caps position VALUE per symbol (`position and order value exceeds tier limit`); the margin check must be AGGREGATE across symbols — open max across every symbol and confirm the later ones get `insufficient margin`. Per-symbol-only checks that let total required margin exceed equity = over-leverage. **Test atomicity with N parallel max-size orders (threads):** max_size + per-signer nonce uniqueness + the aggregate margin check should leave exactly one fill and reject the rest (`exceeds tier` / `invalid nonce`) — no double-fill, no over-leverage. A duplicate fill is a Critical.
13. **Mark / oracle anchoring (test before claiming oracle manipulation).** Record `mark_price` and `oracle_price`; sweep the book with a max-size order; re-sample over a few seconds. If mark holds a **constant offset** from oracle (e.g. always oracle−0.70) while the book clearly moved, mark is oracle-derived → NOT manipulable, DISPROVE it. Only a mark that tracks the book is a lead. Also confirm price-limit ±% and slippage caps. **Check the symbol's price source first — it is per-symbol.** A crypto perpetual usually publishes the *external* index (sweep-proof), but a tokenized-equity / real-world-asset symbol whose trading calendar is `Closed` (or `Extended`) publishes an *internal* price DERIVED FROM THE ORDER BOOK — that one IS book-manipulable and worth a real probe. Read the symbol's `asset_category` / `trading_mode` / calendar state; on a closed-calendar symbol sweep the book and confirm the oracle itself moves (mark is clamped to a discovery band of `1/max_leverage`, so higher leverage = tighter clamp).
14. **Ledger reconciliation.** Find the per-fill ledger (`trading-flow` / `fills` / `history`). For recent fills assert `balance_change == fee + closed_pnl` exactly; a mismatch is a real accounting bug worth a report.

## Reading error codes as schema

You rarely get docs; the error vocabulary IS the schema:
- **"Invalid request body"** = the wrapper/format is wrong — usually a missing envelope field (e.g. `signature_chain_id`) or wrong top-level shape, not the field values.
- **"Invalid parameter" / per-field reject** = the wrapper parsed, a specific field is wrong/absent.
- **"Endpoint is not supported" (404-class)** = wrong path; **"does not exist"** = right path, missing/foreign object.
- To get exact field names, grep the bundle for the endpoint's `actionParams:{...}` builder rather than guessing snake_case.
- **Use the error LAYER to isolate the bad field.** A schema-layer error (`invalid request body`) means a field's type or name is wrong; a business-layer error on the same request (`<value> invalid for current <mode>`) means the schema parsed and a rule rejected — so change ONE field at a time and note which layer fires. Worked example: an order `price` sent as a JSON number kept returning `invalid request body`; the same value as a STRING advanced to a business rule, proving numeric price/quantity must be stringified (keep exact precision, never a float) in the signed body.
- **Order-body value quirks to try before calling a body unparseable:** `time_in_force` is a lowercase enum (`gtc`/`ioc`/`fok`, not `GTC`); `position_side` follows the account's position mode — hedge accounts take `long`/`short`, one-way accounts take `both`, and the wrong one returns a `... invalid for current position mode` business error; reduce-only is often a `flags:["reduce_only"]` array, not a boolean field.

## Severity & honesty

A mature perp/CEX-shaped engine typically passes this whole matrix. When it does, the deliverable is a **DISPROVED list naming each guard** plus an explicit statement of what a real Critical would require: the core matching/VM source for white-box review, a live multi-actor market with real oracle volatility for the bad-debt gap, or a second independent funded account for cross-account signed-action IDOR. **Getting that second account when registration is invite/access-code gated** (a code you cannot self-serve): a funded **sub-account of the primary account** is a valid second *trading* account when the program permits 'both accounts owned by the tester' — create it with a signed `CreateSubAccount`, fund it with a signed internal `Transfer` (owner→sub). It is NOT independent for authz/IDOR (same owner key) but IS valid for two-party matching, liquidation, funding and race probes. Reporting a clean guard as a finding, or manufacturing one to fill the silence, is worse than an honest empty result.
