# Loaf Markets Beta Audit (2026-08-02)

## Target
- Frontend: `https://beta.loafmarkets.com`
- API: `https://api.loafmarkets.com/api`
- Docs: `https://docs.loafmarkets.com/en/guides/building-a-trading-bot/`

## Auth Flow
1. Init OTP: `POST https://auth.privy.io/api/v1/passwordless/init`
   - Headers: `privy-app-id: cmpule8em00ql0cl8wfbj7pl3`, `Origin: https://beta.loafmarkets.com`, `Content-Type: application/json`
   - Body: `{"email":"kapalapi66100@gmail.com"}`
   - Returns: `{"success":true}`
2. Read OTP from IMAP (inbox or spam) — sender `no-reply@privy.io`, subject contains "Loaf Testnet Beta"
3. Verify: `POST https://auth.privy.io/api/v1/passwordless/authenticate`
   - Same headers + body: `{"email":"...", "code":"123456"}`
   - Returns: `{"user":{...},"token":"...","privy_access_token":"...","refresh_token":"...","identity_token":"..."}`

## API Key vs Privy Token
- **Privy token** = for Privy auth only, NOT for trading API
- **API key** = created via UI at `https://api.loafmarkets.com/` → API settings
- Trading endpoints use `Authorization: Bearer <LOAF_API_KEY>`

## Working Endpoints (authenticated)
- `GET /api/competition` → `{"rounds":[],"featuredRound":null,"makerFeeBps":40,"takerFeeBps":70,"queueCount":0}`
- `GET /api/competition/queue-position` → `{"position":16550,"queueCount":16550,"finalPlacement":null,"referralCount":0,"priorityBoostPlaces":100,"maxBoostsPerUser":5}`
- `GET /api/competition/queue-position/card` → image/jpeg queue card
- `POST /api/competition/payout-details` → 400 without body object

## Frontend-Only / 404 Endpoints
- `GET /api/users/me` → 404
- `POST /api/auth/referral/validate` → 404
- `GET /api/leaderboard` → 404 ("No active competition round")
- `GET /api/leaderboard/card` → 404
- `POST /api/v1/users/me/accept_terms` → 404

## Account State
- Email: `kapalapi66100@gmail.com`
- Privy DID: `did:privy:cmsbjsybf00580cl8wnsyeh51`
- Queue position: 16550
- Referrals: 0
- Boost places available: 100 (max 5 per user)
- Terms accepted: false
- Referral code: `B1j3j5s3` (not yet submitted)

## JS Bundle Recon
- App ID in env: `VITE_PRIVY_APP_ID=cmpule8em00ql0cl8wfbj7pl3`
- API base: `https://api.loafmarkets.com/api`
- Session signer policy/quorum IDs present
- MoonPay keys: `pk_live_hirbpu0cVcLHrjktC9l7fbc9ctjv0SL` / `pk_test_fqWjXZMSFwloh7orvJsRfjiUHXJqFzI`
- RPC endpoints: Privy-routed Arbitrum, Base, Polygon, Ethereum, Optimism, etc.

## Blocker
- Browser automation fails on VPS (Chromium timeout 120s despite binary installed)
- Final UI actions (referral submit, terms accept, API key creation) require manual browser or fixed browser automation

## Next Steps
1. Manual: operator completes referral + terms in local browser
2. API key creation via UI → use for trading endpoints
3. When competition round goes live: monitor `/api/competition` for active rounds
