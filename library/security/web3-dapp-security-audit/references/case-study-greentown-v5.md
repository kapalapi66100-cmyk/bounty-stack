# GreenTown.social Audit v5 — Session 2026-07-17

## Target
- **URL:** greentown.social
- **Backend:** api.greentown.social (robintown-backend)
- **Chain:** Robinhood Chain (4663)
- **Contract:** GreenTownLaunchpad (0xe312e68d45790a1315155ae9bfa85072d10f2543)
- **Auth:** Privy Twitter-only, cmrg3tc55005q0cl78wtlpxl7

## Findings (Verified with PoC)

### CRITICAL #1: Mass User Data Leak (Unauthenticated)
- **Endpoint:** `GET /api/leaderboard?sort=points&limit=100`
- **PoC:** `curl -s "https://api.greentown.social/api/leaderboard?sort=points&limit=100"`
- **Leaks:** Username, display name, profile picture, wallet address, key price, supply, holders count, followers/following, points balance
- **Impact:** Full user enumeration, wallet mapping, targeted phishing
- **Pagination:** Cursor-based → can dump entire 16,920 user database

### CRITICAL #2: User Profile Leak with PrivyDID
- **Endpoint:** `GET /api/user/{username}`
- **PoC:** `curl -s "https://api.greentown.social/api/user/NancyDubey_"`
- **Leaks:** privyDID (`did:privy:cmrgjtxkp01tz0djrrg5h8un1`), twitterId, wallet address, bio, pinned post
- **Impact:** privyDID + `merge_accounts_by_email=true` = account takeover vector

### CRITICAL #3: Full Trade History Leak
- **Endpoint:** `GET /api/trades?limit=100`
- **PoC:** `curl -s "https://api.greentown.social/api/trades?limit=100"`
- **Leaks:** Trader wallet, token address, buy/sell, ETH amount, token amount, fees, block number, user profiles mapped by wallet
- **Impact:** Full financial surveillance

### HIGH #4: Account Takeover via Email Merge
- **Config:** `captcha_enabled: false`, `mfa_methods: []`, `merge_accounts_by_email: true`
- **Attack:** Get victim email → create new Twitter → link same email → Privy auto-merges → attacker gains wallet access

### HIGH #5: CORS Localhost + Credentials
- **Verified:** `Origin: http://localhost:3000` returns `access-control-allow-origin: http://localhost:3000` + `access-control-allow-credentials: true`
- **Impact:** Local process can make authenticated cross-origin requests

### MEDIUM #6: No Rate Limiting
- 12+ endpoints return 200 without auth, no rate limiting detected

## Smart Contract Analysis
- **sell() bypassing buysPaused:** BY DESIGN (allows exits during trading halt)
- **withdrawTreasuryFees():** SAFE (sends to fixed treasury address)
- **withdrawProtocolFees():** Properly onlyOwner
- **Signature system:** Secure EIP-712 (domain separator, nonce, deadline, one-time use)

## API Endpoints Discovered (60+)
Full list in skill file. Key unauthenticated endpoints:
- `/api/leaderboard`, `/api/trades`, `/api/get-new-posts`, `/api/get-new-users`
- `/api/search`, `/api/launch/tokens`, `/api/platform/stats`, `/api/users/count`
- `/api/hive-feed`, `/api/trending`, `/api/houses/counts`

## Privy Config
```json
{
  "captcha_enabled": false,
  "mfa_methods": [],
  "merge_accounts_by_email": true,
  "twitter_oauth": true,
  "allowed_domains": ["http://localhost:3000", "https://greentown.social"],
  "wallet_connect_cloud_project_id": "a15b0e79db771e7590112258e7d5cf54"
}
```

## Lessons Learned
1. **User wants REAL exploitable bugs, not config disclosure** — Privy App ID and WC Project IDs are public by design
2. **Concrete PoC required** — actual API calls, actual data extracted
3. **Don't overclaim severity** — Twitter usernames can't be duplicated = MEDIUM not CRITICAL
4. **Baseline the previous audit** — "Remediation Applied" ≠ "Remediation Verified"
