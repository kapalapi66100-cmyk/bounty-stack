# Reward, Claim and Points-Flow Testing

For prediction markets, perp DEXs and gamified dApps that pay USDC/tokens/credits for volume, leaderboards, streaks, spins or giveaway games. Most of the surface is correctly gated, so the job is to prove *which* gate holds and where the first unfunded step sits. Write DISPROVED entries — they are as valuable as findings here.

## 1. Enumerate the value paths from the bundle

Grep the main bundle for `claim`, `redeem`, `reward`, `bonus`, `prize`, `milestone`, `streak`, `promo`, `grant`, `volume-offer`. Classify each endpoint by the unit it pays in — the response fields tell you: `notional`/`entryPrice`/`shares` is points math, `payoutUsdc`/`payoutTxSignature` is real money. Then follow the conversion chain (points → threshold → redeem → promo credit → withdraw) and record the first step that requires a real deposit; that step is the honest ceiling of a zero-balance test, state it instead of probing variants.

## 2. Fabricated-score / replay test

Submit an absurd client score with an empty input log and read the *response*, not your payload:

```
POST /giveaway/runs/{runId}/submit
{"rawScore":9999,"inputLog":[],"tickCount":0,"reason":"timeout"}
→ 200 {"rawScore":0,"gpAwarded":0,"failReason":"duplicate_input_log"}
```

The server re-simulates the deterministic engine from `seed` + `inputLog`; the client score is cosmetic. Record DISPROVED. If the response echoes *your* score and awards points, that is a real finding. Start the run first (`POST /giveaway/runs {"slug":...}` returns `runId`, `seed`, `engineVersion`) — submitting to a bare uuid returns 404, which is not evidence of validation.

## 3. Claim race

Fire N parallel claims of the same one-shot reward, then re-read the balance:

```bash
seq 12 | xargs -P12 -I{} curl -sk -H "Authorization: Bearer $T" \
  -H 'Content-Type: application/json' -d '{}' \
  "$B/yp/tasks/follow_x/claim" -o /tmp/r_{}.json -w "%{http_code} "
```

Exactly one `200 credited` and 11 × 400 = atomic. More than one credit = double-claim finding. Several rewards also open a timed window (`open` → `claimUnlocksAt` +30s); claim once *after* the window, otherwise the 400 is about timing and proves nothing.

## 4. Prize claims

Claim endpoints that take an opaque `prizeId`/`milestoneId` answer "Prize not found" / "Unknown milestone" for a zero UUID — that is an existence check, not an eligibility check, so a random UUID proves nothing either way. The only source of real ids is an endpoint that lists prizes/rows or a `me` block; when that returns `me: null` until you qualify, the test is blocked on real volume, not on authorization. Say exactly that.

## 5. Soft-currency games and redemption thresholds

- Games with a budget (`budgetUsd`, `remainingUsd`) and a per-play cost (`playCostYp`) must answer `INSUFFICIENT_YP`/`INSUFFICIENT_*` when the balance is short. A prize returned anyway is a direct budget drain — the strongest finding class on these platforms.
- Redemption gates (`minYp`, `stepYp`, `redeemableYp`) are the real wall: below minimum, redeem/convert variants are inconclusive. Quote the numbers rather than fuzzing the endpoint.

## 6. Demo vs live ledger separation

Client-controlled mode headers (`X-...-Trading-Mode: demo|live`) deserve one comparison pass: call the same balance/volume/rewards GET with both values and diff the bodies, then confirm `/demo/*` trading never moves real aggregates (`volume-offer`, leaderboards). Isolated ledger = DISPROVED and a strong positive for the report; a demo trade that lands in real volume is a Critical.

## 7. Bundle-exposed RPC provider credentials

Regex must allow dots and dashes in the hostname label, otherwise it silently finds nothing:

```
https://[A-Za-z0-9.\-]+\.(quiknode\.pro|g\.alchemy\.com|infura\.io|helius[a-z.]*)[A-Za-z0-9/_\-]*
```

Prove three things in order: (1) a JSON-RPC call returns 200 from an unauthenticated third-party IP; (2) a premium method works — `debug_traceBlockByNumber` with `{"tracer":"callTracer"}` returns a large trace; (3) a burst of 20–30 sequential `eth_blockNumber` produces zero 429s. Confirm the key is the app's *own* production key by finding a second reference in the bundle (e.g. it is also assigned to a `...RpcUrl` config field), not just a demo constant.

Severity: **High** — third-party billing/cost abuse plus availability of the app's own RPC path (exhausted credits break price feeds, order broadcast, deposits) — but not Critical, no funds are movable. Remediation to state: rotate every endpoint, proxy all RPC through the authenticated backend with a method allowlist (reject `debug_*`/`trace_*`), and enable provider-side JWT/origin allowlisting so a leaked URL alone is useless.

## 8. Unhandled 500s are hardening notes, not findings

A 500 on `{}` before any validation error means the handler destructures first. Low severity. It also tells you the schema is only discoverable by adding one required field per attempt, reading the missing-field name from the Zod message (`instrumentId: Required` → `side: Required` → `orderType: Required` → `quantity: Invalid input` → `idempotencyKey: Required`).

## 9. Second test account may not exist on demand

Server-provisioned embedded wallets (Privy `createOnLogin`) can stay in `WALLET_NOT_READY` for minutes; if two fresh mailboxes are stuck >10 min, the platform's onboarding is degraded *now* — report it as an availability observation with exact status/body and move on with a single-account audit. Do not keep polling, and do not present the block as a security finding.

## 10. Reporting shape

Group output as CONFIRMED (with request + response evidence), DISPROVED (guard verified, one line each), and BLOCKED (the single missing step: funds, volume, or a real object id). Never promote a leaked third-party key, a 500, or a gated claim to Critical; the operator asked for a real critical, and an honest "money paths need a funded account" is the correct answer when that is true.
