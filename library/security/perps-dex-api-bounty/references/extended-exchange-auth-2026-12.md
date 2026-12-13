# Extended Exchange API — auth, shadow endpoints, private WS

Live hosts: `api.starknet.extended.exchange/api/v1` (mainnet), `api.starknet.sepolia.extended.exchange/api/v1` (testnet). Bounty via email `security@extended.exchange`; tiers: Critical $500k financial, High $50k liveness, Medium $5k API performance. SDK out of scope.

## Confirmed issues (reported)
1. **L1 signature replay + cross-environment reuse.** API-key creation signs plain EIP-191 string `"/api/v1/user/account/api-key@<ISO8601>"`; headers `L1_SIGNATURE`, `L1_MESSAGE_TIME`, `X-Active-Account`. No nonce/one-time use, no host/chain binding: same signature repeatedly mints keys (cap ~10/account) and works on testnet AND mainnet for the same L1 wallet. Keys are persistent.
2. **"Read-only" API key performs writes.** With only `X-Api-Key` (no Stark signature): `POST /user/order/massCancel` cancels live orders (verified NEW→CANCELLED), `DELETE /user/order/{id}` 200, `PATCH /user/leverage` 200 and persists (mainnet BTC-USD 5x), `POST /user/deadmanswitch?countdownTime=60000` 200. Contradicts docs (api.docs.extended.exchange: "API Key – Read-Only Access").
3. **HTTP 500** on `GET /info/candles/{mkt}/trades?interval=BAD` (code 1006) — invalid enum unhandled.
4. **debugInfo leak**: order with mangled body returns code 1101 + `debugInfo` exposing positionId/baseAssetId/baseAmount/quoteAmount.

## Web session — wallet-only login (no OTP)
- `GET /auth/signing-domain?l1WalletAddress=<addr>` → `{"data":"extended.exchange"}` on mainnet, `"starknet.sepolia.extended.exchange"` on testnet.
- EIP-712 document: domain `{name:<signing-domain>}` only (no chainId/verifyingContract); type `Login:[{name:"host",type:"string"},{name:"action",type:"string"},{name:"time",type:"string"}]`; message `{host, action:"LOGIN", time:<ISO8601Z>}`.
- `POST /auth/login?rememberMe=true&rememberPro=false` body `{l1Signature, login:{host,action,time}, walletType:"EVM", walletAddress}` → 200 `"Logged in"`; sets `x10_access_token` (~3h) and `x10_refresh_token` (~7d), `Domain=app.extended.exchange`, `HttpOnly`, with a non-standard `$x-enc=URI_ENCODING` attribute (breaks Python `SimpleCookie` — parse manually). The same response also emits `Max-Age=0` deletion cookies for other domains; keeping the last value zeroes your token.
- `host` is NOT server-validated on mainnet: `app.extended.exchange`, `api.starknet.extended.exchange` and bare `extended.exchange` all return 200 — cosmetic binding only. **Testnet is environment-bound:** login only succeeded with signing domain `starknet.sepolia.extended.exchange` AND message host `app.starknet.sepolia.extended.exchange`; using the mainnet host/domain on testnet returns 406 (and mainnet login with a testnet client 404). Fetch `/auth/signing-domain` per wallet, then pair it with that environment's *app* host, not the API host.
- Session unlocks: `GET /auth/info`, `GET /auth/wsToken` (JWT for WS), `GET /user/airdrop` (`{signed,hasAirdrop}`), `GET /compliance/terms/status`, `GET /portfolio/accounts/summary` (requires `interval` param). Without session these return 401.

## Session privilege escalation chain (verified on own account)
- Same signed `Login` body submitted twice -> 200 both times (no nonce). Re-signing with a future `time` succeeds: now+1h -> 200, now+1y -> 200; past times (now-1h, now-30d, 2020) -> 406 `"time in signed data is too old"`. One phished future-dated Login signature mints sessions for up to a year; no revocation.
- With ONLY the session cookie + `X-X10-ACTIVE-ACCOUNT:<id>` (no `L1_SIGNATURE`/`L1_MESSAGE_TIME`, no API key):
  - `GET /api/v1/user/account/api-keys` -> 200 list (`key`,`description`,`createdAt`)
  - `POST /api/v1/user/account/api-key {"description":"..."}` -> 200 `{"data":{"key":"..."}}` (repeatable on one account; a second owned account returned 403 code `1009 Action is not allowed`, so key minting is account-gated/quota'd — probe both, and do NOT read a 403 as session expiry; use `PATCH /user/leverage` as the state-change probe)
  - `DELETE /api/v1/user/account/api-key/{key}` -> 200 (session can revoke keys)
  - `PATCH /api/v1/user/leverage {"market":"ETH-USD","leverage":3}` -> 200, value persists
- A session-minted key works without the session: `GET /user/account/info` 200, `GET /user/leverage` 200, `PATCH /user/leverage` 200 and the value changes.
- Report chain: phished login signature (future-dated, replayable) -> session -> unlimited long-lived API keys (survive logout/expiry) -> cancel/massCancel/leverage/deadman trading control. No fund withdrawal (Stark key still required).
- `L1_SIGNATURE` = personal_sign of `"<path>@<L1_MESSAGE_TIME>"`, header names literal (no `X-` prefix). The timestamp is never freshness-checked: API-key creation with `2020-01-01T00:00:00Z`, now-30d and now+1y all returned 200.

## Session revocation — logout does NOT revoke (verified)
- `POST /auth/logout` -> 200 `"Logged out"`, but the old `x10_access_token` still performs a STATE-CHANGING request: `PATCH /api/v1/user/leverage {"market":"ETH-USD","leverage":4}` -> 200 and persists; `GET /auth/info` -> 200 with `accessExpired=false, refreshExpired=false`.
- `POST /auth/refresh` with the PRE-logout `x10_refresh_token` -> 200 `"refreshed"`, sets new access+refresh cookies; the new cookies also `PATCH /user/leverage` -> 200.
- Refresh replay: the original token works repeatedly (r1..r5), tokens returned by each refresh work again, and the ORIGINAL stays valid after multiple refreshes — no family invalidation, no reuse detection, no absolute lifetime. JWT TTLs: access 1800s, refresh 604800s; every refresh issues a fresh 7-day refresh token => indefinite sliding session.
- **Post-logout credential minting (clean proof, testnet 8255):** after `POST /auth/logout` 200, the SAME cookie set minted a new API key (`POST /user/account/api-key {"description":"afterlogout-ok"}` -> 200) once the key-creation rate limiter cleared; the new key then returned 200 on `GET /user/account/info` and `PATCH /user/leverage` (value persisted), and the post-logout session still revoked another key (DELETE 200). An immediate 400/403 on the mint is rate limiting, not revocation — retry after a pause before concluding anything.
- No `/auth/sessions` list/revoke route exists (bundle exposes only `/auth/logout`). Report: logout is client-side only; a stolen access token survives its 30-min TTL and a stolen refresh token survives logout indefinitely, so the user cannot terminate attacker access. Chain with the future-dated Login replay (recreate sessions for ~1 year).

## Cross-client session checks (negative — do not report)
- A's session cookie + `X-X10-ACTIVE-ACCOUNT: <B account id>` -> 401 on info / leverage PATCH / massCancel / deadman / API-key mint; body `{"accountId": <B>}` on key mint -> 403 `1009 Action is not allowed`. Session JWT sent as `Authorization: Bearer` on `/api/v1` -> 401 (cookie-only auth). CORS preflight -> 405 with no ACAO. Session is client-bound.

## Shadow endpoints (in web bundle, absent from OpenAPI)
- `POST /user/account/{id}/key-rotation` — Stark-key rotation = account-takeover surface.
- `GET /user/account/{id}/key-rotation/{rotationId|latest}` → code `2116 Key rotation not found` when none; the bare `GET .../key-rotation` (no sub-path) 404s.
- `/user/airdrop`, `/user/airdrop/allocation`, `/vault`, `/portfolio/accounts/*`, `/compliance/terms*`.
- Discovery: grep all JS chunks for `/api/v1/...` literals and client method names; the API client lives in the chunk imported by the page that calls it (find via its `/api/v1/` strings, then follow imports).

## Key-rotation request (recovered from bundle + rust-crypto-lib-base)
- Payload: `{newPublicKey, newKeyBinding:{starkPublicKey, signature:{r,s}}, ownerSignature, expiration, keyRotation}`; `expiration` = unix seconds (~48h window); `keyRotation` = current+1.
- `newKeyBinding` is signed by the NEW Stark key over `Pedersen(wallet, newPublicKey)` (binds the new key to the EVM owner).
- `ownerSignature` is EVM EIP-712: domain `{name:"Perpetuals", version:"1", chainId:5042 (Arc), verifyingContract:<settlement contract>}`; type `RotatePositionKey {uint32 positionId, bytes32 oldPublicKey, bytes32 newPublicKey, uint64 expiration}`; `positionId` = the account's `l2Vault`.
- Exact schema lives in `x10xchange/stark-crypto-wrapper-js` → submodule `rust-crypto-lib-base` → `src/eip712.rs` (`sol!` structs + `eip712_domain!`), with a pinned hash test vector.
- Verify local signing before probing: `sig = encode_typed_data(full_message=td); digest = keccak256(b"\x19\x01" + sig.header + sig.body)` — `.body` alone is the struct hash, not the digest. Match the repo vector (e.g. `0x9fa3740d39c1daf2d0aa18e6d8cdc0ceb40cecefa8af1cda5773ad093c157da9`) first.
- Status on live API: POST returns `400` empty `text/plain` even with a correctly signed body, a valid web session, AND valid `L1_SIGNATURE`/`L1_MESSAGE_TIME` headers (both environments) — treat it as server-side feature gating; a dummy ownerSignature never reaches the handler. GET structured errors prove the route exists, but no rotation bypass is proven — do not report it as one.

## Wallet validation stub
- `POST /user/wallet/validation` returns SUCCESS even for `"0x123"` (mainnet and testnet).
- `PUT /user/client/info/walletChecked?passed=true|false` flips `walletCheckPassed` with an API key alone. Cosmetic (withdrawals still require the Stark signature) → low severity.

## Private WS — account stream
- URL from SDK config: `wss://api.starknet.extended.exchange/stream.extended.exchange/v2/rpc`.
- Frame: `{"jsonrpc":"2.0","id":1,"method":"subscribe","params":{"scope":"account","selector":{"account":"<id>"},"apiKey":"<key>"}}` — auth is in the params, no header/token needed.
- Self-subscribe yields snapshot frames `ACCOUNT.POSITION`, `ACCOUNT.ORDER`, `ACCOUNT.SPOT_BALANCE` (`isSnapshot:true`).
- Cross-account subscribe (key A, account B) returns a single error frame with no data — isolation OK, negative result; do not report.

## Hardened (negative results — do not re-test)
Order qty/price/side/settlement tamper → 1101; nonce/client-id replay rejected; cross-account order read/cancel → 404; cross-account key rejected; withdrawal tamper and api-key-only withdrawal rejected (needs attached Stark wallet + matching settlement); fee=0 → 1128; reduce-only over-close → 1136 and concurrent double reduce-only does not flip; scaled order unauth → 401/400; sub-account with another wallet's sig → explicit signer mismatch. Conditional/TP-SL over-close, leverage cap, cross-account `X-Active-Account` writes, signed-object cross-account submission, referral business-logic, and cross-environment onboarding replay were probed and rejected. JWT alg=none / HS256 confusion and access-token-as-refresh -> rejected (500 alg/aud errors; no JWKS route); cross-env refresh -> 500 invalid signature (separate signing keys per environment); duplicate / case-mixed `X-X10-ACTIVE-ACCOUNT` headers -> 401 (duplicate) or canonical-first 200 (case mix); comma/semicolon-joined ids -> 500. `/auth/info` accepts forged and other-environment tokens because it decodes without verifying — info-only, not a bypass (real endpoints 401). Sub-account onboarding rejects a stale L1 timestamp (401) even though API-key creation accepts it. Internal transfer: cross-client -> 422 "User does not have access to all accounts involved"; same-client main->sub with a valid signed settlement -> 500 engine error (do not plan replay/tamper tests around it).

## Test setup
SDK `x10xchange/python_sdk`: `StarkPerpetualAccount(vault, l2_private, l2_public, api_key)` + `create_order_object(...)`. Mainnet onboarding works with a fresh wallet (POST `/auth/onboard`, host `api.starknet.extended.exchange`, signing domain `extended.exchange`). ETH-USD limit price band is tight (~±0.5% of mark); IOC limit needs price near ask/bid. Testnet faucet: `POST /user/claim` (needs API key). Testnet web login works (accounts 8254/8255, $1000 test USD each) once host/domain match the environment. Order-placement caveat: SDK-built, correctly signed testnet orders submitted via API key, L1 headers, and session all returned bare `400` (empty body) across ENA/ETH/BTC — an engine-side gate or SDK/schema drift, not proof of an auth bypass; clear that before planning a trade-based PoC and demo impact via `PATCH /user/leverage` instead. Order body uses `qty`, not `size`; `NewOrderModel.to_api_request_json()` returns a dict (not a JSON string). `POST /user/claim` returns a claim id but `GET /user/claim/{id}` and `GET /user/nextclaim` return 500; `GET /user/claim` requires `startTime` (plus `limit`). Bounty email via himalaya (`himalaya message send -a personal < file`) needs `From:`, `To:`, `Subject:` headers in the raw file or it fails with `cannot send message without a sender`; a send can leave a DUPLICATE copy in `[Gmail]/Sent Mail` (seen twice), so list the newest IDs, compare bodies, and delete the extra so the report thread stays clean. Artifacts: `/home/ubuntu/extended-recon/` (REPORT-EXTENDED.md, REPORT-EXTENDED-V2.md, REPORT-EXTENDED-V3.md, evidence_summary*.json, round*.py incl. round32 login, round34_ws.py WS isolation, round41–45 session/order probes).
