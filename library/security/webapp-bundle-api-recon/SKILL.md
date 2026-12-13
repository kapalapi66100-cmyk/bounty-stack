---
name: webapp-bundle-api-recon
description: Use when reverse-engineering a SPA API from JS bundles.
---

# Web App Bundle API Recon

Black-box recon of a minified SPA (React/Vite/Next) when you have an auth token but no API docs. Goal: full endpoint list, exact request-body schemas, and an understanding of money/scoring flows — read from the client code, not by brute-forcing the server.

## Procedure

0. **Mine the docs first — they name the flows.** Most programs publish docs on GitBook/Mintlify: `curl -s https://docs.TARGET/sitemap.xml` (often a sitemap *index* → fetch the referenced `sitemap-pages.xml` for the real page list). Every doc page has a clean **`.md` twin** (append `.md`) and the site exposes **`llms.txt`** — fetch those two instead of parsing noisy HTML. Architecture notes (funding/liquidation formulas, oracle composition, session-key flow) tell you which client flows are worth reversing before you touch the bundle.

1. **Get the CURRENT build, don't trust a cached bundle.**
   ```bash
   curl -s https://TARGET/ -H 'User-Agent: Mozilla/5.0' | grep -oE '/assets/[A-Za-z0-9_-]+\.js' | sort -u
   ```
   Download the main `index-<hash>.js` fresh. The hash rotates on every deploy; an index you cached earlier references chunk hashes that no longer exist.

2. **Find lazy route chunks inside the index.**
   ```python
   re.findall(r'import\("\./([A-Za-z0-9_-]+\.js)"\)', txt)   # route components
   re.findall(r'assets/([A-Za-z0-9_-]+\.js)', txt)           # mapDeps
   ```
   Resolve under the same `/assets/` base.

3. **Verify a chunk is real JS before parsing — S3/SPA fallback trap.**
   ```bash
   curl -s -o /dev/null -w '%{http_code} %{content_type} %{size_download}\n' https://TARGET/assets/Chunk-XXXX.js
   ```
   `content-type: text/javascript` = real chunk. `text/html` (~30KB `<!doctype html>`) = the file is **missing from the origin and you got the SPA fallback**, not the chunk. Cause is almost always a stale bundle hash — go back to step 1 and resolve from the current `index-<hash>.js`. Do not waste turns grepping an HTML page for JS symbols.

4. **Enumerate the API surface in one pass.** Regex the API-client module for its request calls — path, method, body, idempotency key:
   ```python
   re.findall(r'\.request\((`[^`]+`|"[^"]+")\s*,?\s*\{([^}]*)\}', client_txt)
   ```
   Look for `async NAME(args){return this.request("PATH",{method:"POST",body:JSON.stringify(t),idempotencyKey:...})}`. This yields the complete endpoint map instead of guessing. Also collect the base URL and the auth header shape.

5. **Recover request-body schemas from the CALLER, not by fuzzing.** Server-side zod/validation returns generic `"Required"` / `"Invalid submit request"` that hides which field is missing — do NOT brute 20 payload variations. Grep the client for the call site (e.g. `submitGiveawayRun(runId, f)`) and read the object literal built into `f` (`{rawScore, inputLog, tickCount, reason}`). That literal IS the schema.

6. **Map money / scoring / game flows explicitly.** For each flow that moves value or awards prizes, read both client validation and the submit caller to see what the server recomputes vs what it takes from the client.

## Typed-data / signature structs (on-chain / session-key flows)

When the app signs EIP-712 payloads (orders, withdraw/transfer, session/agent, spend-permission), recover the EXACT structs from the bundle — the client must build them in order to sign:
```bash
grep -oE '(Agent|Withdraw|Transfer|Order|SpendPermission|ApproveAgent|CreateSubAccount):\[\{[^]]{0,600}\}\]' all.js | sort -u
grep -oE 'primaryType:`[^`]+`' all.js | sort -u   # full set of signable types
```
This yields the field list, e.g. `Withdraw:[{name:`signerAddress`,type:`address`},{name:`nonce`,type:`uint64`},{name:`expiresAfter`,type:`uint64`},…]`. That list is everything needed to test replay (`nonce`/`expiresAfter` must be enforced server-side) and scope bypass (a session `Agent` bound to an `actionHash` must not be reusable for a different action/endpoint). The **login** flow is its own reversing target too — when login is the app's own `/v1/auth/challenge` → `/v1/auth/wallet-login` gateway, see `web3-auth-automation` → `references/self-hosted-eip712-challenge-auth.md` for the sign-and-token drill.

### Per-action hash schemes (generic `Agent` envelope + `actionHash`)

Many perps/DEX clients do NOT sign the params directly. They sign a generic envelope — `{signerAddress, targetAddress?, actionHash, nonce, expiresAfter}` — where `actionHash` commits to BOTH the action type and the params, via a small tag enum plus a canonical-JSON hash. Recover three things from the bundle: the `Agent` type list, the tag enum (e.g. `{PlaceOrder:7, CancelOrder:8, SetLeverage:11, …}`), and the hash-function body (`_e`/`hash`).

- **The hash is almost always `keccak256( bytes1(actionTag) ++ utf8(canonicalJSON(params)) )` — NO inner hash on the JSON.** The code reads `a(n([new Uint8Array([tag]), c(json)]))`: `new Uint8Array([tag])` is the tag as ONE raw byte, concatenated with the raw UTF-8 bytes of the canonical JSON, then a single keccak over the whole. `keccak(tag ++ keccak(json))` (inner hash) is the trap — it silently produces `Invalid signature`.
- **canonicalJSON = `JSON.stringify` of the object with keys sorted recursively**, compact separators (no spaces). Python: `json.dumps(obj, sort_keys=True, separators=(',',':'), ensure_ascii=False)`. Keep fields the client sends as strings (prices/quantities) as strings; ints stay ints; bools `true/false`.
- **nonce / expiresAfter are MILLISECONDS**: `nonce = int(Date.now())`, `expiresAfter = nonce + minutes*60000`. A seconds-based value fails.
- **domain** = base `{name, version, verifyingContract}` + the per-network `chainId` map from the bundle (`{mainnet:N, testnet:N}`); pick the env you're on.
- Sign in Python: `Account.sign_typed_data(key, full_message={"domain":…,"types":{"Agent":[…]}…,"primaryType":"Agent","message":…})`; emit `{"r":"0x%064x"%sm.r,"s":"0x%064x"%sm.s,"v":sm.v}`. **v must be 27/28** (viem/ethers give this); `v=0/1` is rejected at the body layer.
- The direct-typed-data POSTs (approve-agent / transfer / create-sub / withdraw) also carry a `signature_chain_id` field in the BODY that is NOT part of the signed struct — omit it and the server answers `Invalid request body`.

### Debug with the error-code oracle, not by guessing

The server's error code tells you WHICH layer is wrong — use it as the oracle instead of re-reading minified code:
1. `Invalid request body` / `Invalid parameter` (e.g. 10006) → body schema wrong; the signature isn't even parsed. Fix field names (usually snake_case) and add `signature_chain_id`.
2. `Invalid signature` (e.g. 10001) → schema is RIGHT, only the signed payload differs → mismatch is domain / types / actionHash. **A bad signature has zero server side-effect**, so brute a small battery of hash variants (inner-hash vs raw JSON, spaced vs compact, tag-byte vs 32-byte-padded, keccak vs sha256), submitting each until the code flips to success. Fastest path, no risk.
3. `code 0` → action live.

**Honest-verdict note (perps action schemes):** these envelopes typically DO enforce nonce dedup (`duplicate transaction`), per-target agent authorization (`not authorized for this operation`), and they validate qty/price/leverage bounds and reduce-only / transfer-amount edges (self, negative, over-balance, precision). Don't spend hours re-testing replay + agent-scope + input validation and don't report them as bugs — the real money bugs live in matching / liquidation / funding / isolated-margin accounting / mark-price(oracle) logic, which need real market simulation (open positions, price moves, multi-actor book), not single API probes.

## Pitfalls

- **Stale hash → HTML fallback.** A chunk fetch that returns HTML is a missing file, not a parsing problem. Always re-resolve from a fresh `/` load. This trap cost a full detour before it was spotted.
- **Validation errors: a named field is a green light, a generic one is a dead end.** When the validator answers `Parameter <name> is required`, iterate cheaply — send that field, read the next named miss, repeat; this also reveals nested shapes (whether a key belongs inside a `context`/`data` object, top-level vs nested). When the response is only `Invalid request body` / `Invalid parameter` with NO field named, that IS the dead end — stop fuzzing and read the client call-site literal, which is the schema.
- **Test a Bearer JWT against a GATED endpoint.** Address-param account GETs are frequently public by design (on-chain transparency), and a fresh/unknown address returns `Account does not exist` (e.g. code 20001) for every call — both mask whether the token is actually verified. To prove or disprove `alg:none` / weak-HS256 forgery, attach or create an account first, then diff responses on an endpoint that truly requires the token (account settings, personal preferences) across real token vs forged token vs no token.
- **"Public by design" ≠ IDOR.** Leaderboards, referral boards, and public trader profiles legitimately expose `userId`/`displayName`/`earnedUsd`/stats. Verify the fields actually leak sensitive data (email, keys, payment PII, private trades) before calling it a finding. A param accepted-but-ignored (e.g. `?userId=` returns your own wallet regardless) is NOT IDOR.
- **Enumerate method-appropriate endpoints.** `GET /x` 404 while `POST /x` works, and vice versa — test the method the client uses, not the one you assume. Read the gateway body: Kong's `{"message":"no Route matched with those values"}` means the route is absent, while a structured `401`/`{"code":...}` on the same path means the route exists and auth or validation rejected you. An upload endpoint may return `404` on GET and accept `POST` only.
- **Find upload field names in the bundle, not by guessing.** Grep for `FormData`, `append(`, and the upload API module. A server `NO_FILE_UPLOADED` error means the multipart field name is wrong, not that the endpoint is closed; the client module names the exact field.
- **Multiple API hosts; not every `/v1/*` is the target.** The SPA host serves only static JS; the real API sits on `api[-env].<domain>` (testnet build → `api.testnet.<domain>`). Bundles vendored from third-party SDKs (Privy auth, Coinbase Smart Wallet) inject their OWN `/v1/siwe`, `/v1/passkeys`, `/v1/apps/*`, `/v1/oauth/*` paths — those hit a different backend and return `endpoint is not supported` if sent to the target base. Split the endpoint list by host first; a 404 there is not a missing feature.
- **Bulk-harvest chunks, then grep the concatenation.** Download every chunk once and `cat chunks/*.js > all.js` — grep endpoints, type structs, error-code constants and feature flags against `all.js` instead of re-fetching per query.

## Deterministic client-side scoring (game / prediction flows)

When a game start returns `{seed, engineVersion}` and submit expects `{rawScore, inputLog, tickCount, reason}`:

- The server normally **replays** a seeded PRNG against `inputLog`/`tickCount` and IGNORES the client's `rawScore`. Confirm: submitting `rawScore:999` with an empty `inputLog` came back as server-computed `rawScore:0`.
- The common RNG is the Numerical-Recipes LCG: `s = (s*1664525 + 1013904223) >>> 0; return s/4294967296` — find with `re.search(r'1664525', js)`.
- `duplicate_input_log` on repeat means the server dedupes identical traces per run.
- **Exploit shape:** disclosed `seed` + unlimited runs (`maxRunsPerDay: null`) means optimal play is computable offline from the client engine → guaranteed top score without skill. Distinguish this (legit skill-bypass, score is achievable) from a server that trusts the client `rawScore` (trivial tamper). Report the former as game-integrity / prize-manipulation, not fund theft.
