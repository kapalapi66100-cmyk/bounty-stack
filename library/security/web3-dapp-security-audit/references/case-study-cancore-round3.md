# Cancore Round 3 — Fund-Layer Matrix Test (2026-09-05)

User push: "cari yang critical, yang berbahaya" → interpret as money-path/ATO-class hunting.
Plan: use the PENDING (unverified) account from the C1 email-verify bypass as an INSIDER
and attack every money endpoint to find where the real gate lives.

## Fund-Layer Matrix (PENDING account, fresh JWT)

| Money surface | Result | Gate |
|---|---|---|
| `/htlc`, `/htlc/swaps`, all loop-command/* | 400 | `User partyId not found in token` |
| `/canton-wallet/prepare-command` + submit-signed | 403 | `Email not verified` |
| `/canton-wallet/bridge/*` (mint/burn/onboard/limits/history) | 403 | `Email not verified` |
| `/cbtc/*` (deposit/withdraw accounts) | 403 | `Insufficient role` |
| `/tokens/external-party/setup/prepare` | 400 | `partyId not found in JWT` |
| `/wallet/operations/prepare` | 400 | accepts request (NOT email-gated!) but then `partyId not found in JWT` |
| `/auth/me/repair-party` | 400 | `User has no partyId, cannot repair` (no self-service party creation) |
| `/auth/link-eth-wallet` | 400 | nonce (UUID, per-challenge) + 130-hex signature required |
| `/htlc/dvp/*` | 403 | `staff-only until the user journey` (feature flag) |
| `/tokens/lp/deposit-transfer/prepare` | 400 | `partyId not found in JWT` |

**Key architectural finding:** `partyId` (Canton chain identity) is only minted after
email-verify + onboarding. It acts as the REAL second-layer gate for all fund ops.
Even the one endpoint that forgot the email gate (`/wallet/operations/prepare`) still
dies on partyId. Defense in depth works → no critical.

## Error-Message Oracle Technique (reusable)

1. **Operation whitelist leak**: `POST /wallet/operations/prepare {"type":"zzz"}` →
   error echoes the FULL supported operation list (`bridge.interactive, fee-debt.repay,
   htlc.accept-counter, ..., tokens.send, tokens.withdraw, wallet.topology`). Free map
   of the money-op surface without OpenAPI.
2. **Param enumeration step-by-step**: send `{}` → validation error lists required params
   (`receiverPartyId`, `amount`); fill them → next error (`partyId not found in JWT`).
   Each round reveals the next required field. 3-4 iterations fully map an endpoint.
3. **Gate classification vocabulary** — what each error MEANS for escalation:
   - `Email not verified` → blocked by verify gate (C1 bypass should defeat; if it
     doesn't, backend checks DB flag, not JWT claim — important!)
   - `partyId not found in JWT` → blocked by onboarding gate (hard blocker, no bypass found)
   - `Insufficient role` → role gate at backend, solid
   - `Invalid LP service token` → separate service-token authz, not user JWT

## Verified-solid (skip on re-audit)

- `/auth/internal/worker-*` + `/admin/lp/*`: need separate LP service token; user JWT → 403.
- All `/admin/*` with user JWT: `Insufficient role` (backend role check correct).
- JWT `jku`/`kid` injection: 401 (Keycloak ignores attacker JWKS hints).
- CORS: no ACAO reflection on evil/null origins.
- TG link-code: 22-char base64url, binding ONLY via bot flow; no API confirm endpoint.
- `tokens.send` prepare works without email gate but dies on partyId.

## Honest-verdict framing (user preference)

User repeat pattern: "ga ada yang critical nih?" → wants the DEFINITIVE verdict on the
dangerous class, then "cari yang seperti itu" = go hunt money/ATO paths directly, not
re-enumerate Low/Medium. Response shape that worked: lead with verdict, fund-layer
matrix as proof, then the two High findings that remain (device-flow phishing chain,
RT race) framed as "highest attainable from outside". Stop hunting when the second
layer (partyId) proves solid — say so and offer report instead.
