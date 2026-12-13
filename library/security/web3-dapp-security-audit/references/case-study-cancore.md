# Case Study: Cancore.io (2026-07-25)

Target: `https://cancore.io/trade` · API `https://api.cancore.io`  
Stack: Vite SPA + Nest/Express + Keycloak (`auth.cancore.io/realms/AppUser`) + Canton + CF/Envoy  
Scope: unauth + freshly registered user JWT (no email verify, no partyId)

## Recon gold paths
- Frontend runtime env: `GET /config.js` → `window.__CANCORE_ENV__` (API base, WC id, PostHog, **BlockPi RPC URLs with live keys**, stage=prod)
- Main bundle: `/assets/index-*.js` — extract admin/bot-admin/htlc/order paths (OpenAPI incomplete)
- API map: `GET /api-json` full OpenAPI; `GET /api` Swagger UI
- Ops: `GET /health` (version **1.4.0-dev** on prod), `GET /info`, `GET /participants`, `GET /metrics`

## Verified findings (honest severity)

### HIGH+ — BOLA balance read (best “near-critical”)
```
GET /tokens/balance/{partyId}/{instrumentId}
Authorization: Bearer <any user JWT>
```
- Works with **unverified** email user (`emailVerified:false` in `/auth/me`)
- Unauth → 401; any logged-in user can read **any** Canton partyId
- Venue party from `/htlc/fee-config` (`executorParty` / `feeRecipient`) exposed live balances (e.g. hundreds CC, 10k+ HECTO, USDCx)
- Not fund drain; still real unauthorized financial data access → report **HIGH**, only escalate to CRITICAL if program treats treasury read as critical

### HIGH — Unlimited registration + immediate JWT
```
POST /auth/register {email,password} → 201 {user, token, refreshToken}
```
- No captcha / no effective rate limit (burst 5×201)
- JWT `email_verified:true` while API `emailVerified:false` (claim mismatch)
- Sensitive writes partially gated (`POST /orders` → 403 Email not verified; `/auth/activate` → 412)
- Enables mass BOLA scraping once partyIds known

### HIGH — Google OAuth misconfig + K8s leak
```
GET /auth/google/start → 302
Location: http://cancore-auth-mainnet-keycloak.cancore-mainnet.svc.cluster.local:8082/realms/AppUser/...
  &redirect_uri=http://localhost:3101/auth/google/callback
  &client_id=cancore-backend
```
- Prod Google login broken (cluster DNS + localhost callback)
- Leaks namespace `cancore-mainnet`, internal Keycloak host/port, Nest port 3101 pattern

### HIGH — Live RPC provider keys client-side
- `config.js` + hashed bundle embed BlockPi URLs; `eth_blockNumber` succeeds
- Amplify via unauth `GET /balances/evm?address=0x…` multi-network balance oracle

### MEDIUM–HIGH — Surface disclosure
- Public OpenAPI/Swagger, Prometheus `/metrics` (hot wallet gauge, process stats, BUG-56 notes)
- `/info` ledger JSON API host `ledger-api.validator.cancore.fivenorth.io`
- CORS reflects `http://localhost:3000` + `credentials:true` (evil origin not reflected)

### NOT vulnerabilities / failed critical paths
- Admin/bot-admin/LP vault/HTLC admin with user JWT → 403 (role or LP service token)
- Worker endpoints `/auth/internal/worker-*` → 403 Invalid LP service token (exposed but gated)
- OpenAPI `security:false` on some admin price routes → runtime still 401/403 (docs lie; trust runtime)
- No proven unauth RCE, SQLi, SSRF, or cross-party transfer/mint

## Probe checklist (reuse)
1. Fetch `/config.js` + main JS; grep admin/bot/htlc/worker paths  
2. Download `/api-json`; diff vs JS paths  
3. Register throwaway → decode JWT claims vs `/auth/me`  
4. With user JWT: probe `/tokens/balance/{feeParty}/{asset}`, admin/*, bot-admin/*, htlc/*  
5. Unauth: `/metrics` `/info` `/participants` `/balances/evm` `/trading-pairs/tokens` `/evm/htlc/addresses`  
6. `GET /auth/google/start` -I for Location  
7. Burst register for rate limit  
8. **Do not** claim CRITICAL without transferable funds / admin takeover PoC

## Related
- GreenTown case studies: unauth pagination dumps vs Cancore’s auth-gated BOLA pattern
- Severity honesty pitfalls already in main SKILL.md

---

# Deep Dive Round 2 (2026-09-04) — ATO chain, lockout DoS, on-chain HTLC audit

Scope: device auth, socket.io, chat, HTLC surface, lockout behavior, email pipeline, and the on-chain HTLC contracts. Verdict: **NO critical** — best finding is an interaction-dependent ATO chain.

## HIGH — Device-flow phishing → ATO (best attack path found)
1. `POST /auth/device/authorize` **unauthenticated** with attacker `appName` + `scopes:["wallet:sign","wallet:accounts","tokens:read"]` → deviceCode + userCode
2. Victim opens legit domain `https://cancore.io/wallet/authorize?code={userCode}` — approval page renders the ATTACKER's request (verified: `GET /auth/device/pending/{userCode}` → appName+scopes, no anti-phishing)
3. Victim approves → attacker (polling `/auth/device/token` since step 1) receives `cs_` session token **with wallet:sign scope** = can sign for the victim
4. Stored XSS combo: `appName:"<img src=x onerror=...>"` persisted verbatim (verified in `GET /auth/sessions`) and appName is documented as "name the owner will see when deciding what to revoke" → renders on victim decision surfaces → steal JWT/refresh = ATO even without approving

Requires victim interaction (classic Azure-CLI/GitHub device-flow phishing). Chain with the verify-bypass below for untraceable sender accounts. Was still live on 2026-09-04.

## HIGH — Email verification bypass (confirmed) + MEDIUM: dead email pipeline
- Register → `PENDING`/`emailVerified:false` → login issues JWT with `email_verified:true` claim mismatch; full read surface (order board, notifications, TG link-code, sessions), refresh works indefinitely
- `/auth/resend-verification` cooldown ~60–180s; 429 response **leaks internal countdown** (`"Please wait 172 seconds"`, `retryAfter`) — LOW
- NEW (2026-09-04): verification AND forgot-password emails **never delivered** to a readable Gmail (inbox/spam/all-mail empty after 10 min, multiple resends across 2 accounts). Production email pipeline dead → users who forget their password are permanently locked out (ops MEDIUM); also blocks attacker-side escalation to verified (write paths stay 403 for testing)

## MEDIUM — Account lockout DoS + brute-viable window
- **10 wrong passwords on ANY email (no auth needed) → account locked ~60s**; correct password returns 401 during lock (measured live)
- Window too short → brute force viable at 10/min = **14,400 guesses/day/account** (threshold fine, window design flaw)
- Targeted lockout timed to an HTLC refund window = financial timing DoS

## LOW-MED — Order existence oracle
- `GET /htlc/orphaned-locks/{orderId}`: valid-but-foreign order → `200 []`; nonexistent → `404 "Order not found"`. Enumerates live order IDs without participation rights.

## Locked / clean (verified, don't re-test)
- Chat: `403 "You are not a participant"` — proper participant check
- JWT tamper/alg:none, refresh rotation, reset tokens (UUID v4 + generic errors), signature login challenge, XFF — all locked
- `/dapp/rpc`: scope-gated + tiny method whitelist (`eth_sign`/`wallet_sendTransaction` → "Method not found")
- socket.io `/presence`: accepts anon handshake but emits nothing to unauth sockets
- HTLC read paths require verified account (`partyId` gate) — untestable without verified email

## On-chain HTLC contract audit (source VERIFIED)
- Arbitrum `0x1794fe17eB780619FAD46BAf80F7628F7495378b` (Blockscout verified, solc 0.8.33, name `HTLC`) — **identical 6997-byte bytecode** on BNB + Robinhood 4663 at `0xB3f8BD762fa2a895Ba8Cd35142b7b82b8b413F76` (same address reused on BNB & RH)
- `claim()`: CEI correct (delete before transfer), `msg.sender == receiverAddress` enforced, revert at `t >= unlockTime`; `retake()`: sender-only at `t >= unlockTime` — clean boundary, no race overlap
- `lockKey = keccak256(hashValue, senderAddress)` → no cross-lock preimage replay
- Fee math: `principal = amount*MAX_FEE_RATE/(MAX_FEE_RATE+feeRate)`; live feeRate=50bps, feeRecipient `0x73e9...`; MAX_FEE_RATE=10000 → **owner can insta-raise fee to 50%** (centralization, not a bug)
- Owner `0x6A8FAA37e4c7d8211032b4a76cD10DC3E2E26DD6` = EOA via **EIP-7702 delegation** (EIP7702StatelessDeleGator impl) — single key, no multisig/timelock = trust assumption worth flagging
- No drain/backdoor function. Live state: 58.84 USDC + 0.037 WETH + 762 ARB locked; 28 claims + 22 locks same day (active platform)
- Selector resolution: 4byte.directory + api.openchain.xyz/signature-database for the unknowns (`lockWithPermit2`, `getLock`, `retake`)

## Reusable techniques added this round
- **Device-flow auth surface**: any unauth `/auth/device/authorize` → userCode phishing; check where `appName` renders (stored XSS on decision pages)
- **Lockout measurement**: count threshold AND clock the window; short window = brute force stays viable, threshold = targeted DoS primitive
- **Existence oracle**: per-user sub-resource returning `200 []` for valid-foreign vs `404` for nonexistent IDs = free ID enumeration
- **Email deliverability test**: register with a readable inbox (gmail alias + himalaya), trigger resend/forgot, check inbox+spam+all-mail ~10 min before concluding anything about verification paths
- **Cross-chain same-bytecode check**: `eth_getCode` on all advertised deployments; identical bytecode = one audit covers all chains
- **Owner key type**: resolve EIP-7702 delegation (`implementations` in Blockscout address API) — EOA owner = single-key control of fee params across chains
