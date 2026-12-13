# GreenTown.social Audit v5 — Session 2026-07-16

## Target Profile
- **Platform:** GreenTown.social (Next.js + Cloudflare + Railway)
- **Backend:** api.greentown.social (robintown-backend)
- **Chain:** Robinhood Chain (4663)
- **Auth:** Privy Twitter-only, no captcha/MFA
- **Privy App ID:** cmrg3tc55005q0cl78wtlpxl7
- **Users:** 16,920
- **Admins:** NancyDubey_, robintown_xyz

## Critical Findings (PoC Required)

### CRITICAL #1: Mass User Data Leak (Unauthenticated)
**Endpoint:** `GET /api/leaderboard?sort=points&limit=100`
**Leaks:** Username, display name, wallet address, points balance, followers/following
**Pagination:** Cursor-based → can dump entire 16,920 user database

### CRITICAL #2: User Profile + PrivyDID Leak
**Endpoint:** `GET /api/user/{username}`
**Leaks:** privyDID (`did:privy:cmrgjtxkp01tz0djrrg5h8un1`), twitterId, wallet address, bio
**Impact:** PrivyDID + `merge_accounts_by_email=true` = account takeover vector

### CRITICAL #3: Full Trade History Leak
**Endpoint:** `GET /api/trades?limit=100`
**Leaks:** Trader wallet, token address, buy/sell, ETH amount, platform fee, referral fee, block number, timestamp, user profiles mapped by wallet

### HIGH #4: Account Takeover via Email Merge
**Privy Config:** `captcha_enabled:false`, `mfa_methods:[]`, `merge_accounts_by_email:true`
**Attack Chain:** Get victim email → create new Twitter → link same email → Privy auto-merges → access embedded wallet

### HIGH #5: CORS Localhost + Credentials
**Verified:** `Origin: http://localhost:3000` returns `access-control-allow-credentials: true`
**Impact:** Any local process can make authenticated cross-origin requests

## Unauthenticated Endpoints (All Return 200)
```
api/platform/stats     (512B)   — TVL, volume, citizens count
api/users/count        (15B)    — Total user count
api/leaderboard?sort=  (20KB+)  — Full user database with pagination
api/trades?limit=      (4.5KB)  — Full trade history
api/get-new-posts      (10KB)   — Post feed
api/get-new-users      (3KB)    — New users list
api/search?q=          (2KB)    — User search
api/launch/tokens      (6.6KB)  — Token listings
api/hive-feed          (10KB)   — Activity feed
api/houses/counts      (40B)    — House member counts
api/external/tokens    (2.6KB)  — External token data
```

## Smart Contract Analysis
- **sell() bypassing buysPaused:** BY DESIGN (allows exits during trading halt)
- **withdrawTreasuryFees():** SAFE (sends to fixed treasury address)
- **withdrawProtocolFees():** Properly onlyOwner
- **Signature system:** Secure EIP-712 (domain separator + nonce + deadline + one-time use)

## NOT Vulnerabilities (Do NOT Report)
- Privy App ID in JS — public by design
- WalletConnect Project ID — public by design
- Contract address exposure — public by design
- Launch fee readable from contract — public by design

## Key Lesson
Previous audit was rejected because findings were "config disclosure" not "real bugs." User wants:
1. Actual API calls as PoC
2. Actual data extracted
3. Actual smart contract code analyzed
4. Don't overclaim severity
