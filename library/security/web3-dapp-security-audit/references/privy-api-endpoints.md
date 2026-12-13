# Privy API Reference — Endpoint Map & Attack Patterns

## API Base: `https://auth.privy.io`

### App Configuration (UNAUTHENTICATED)
```
GET /api/v1/apps/{APP_ID}
Headers: privy-app-id: {APP_ID}
Response: Full app config (captcha, mfa, merge, domains, WC ID, verification key)
```

### User Management
```
GET  /api/v1/apps/{APP_ID}/users              → 401 (needs auth)
POST /api/v1/apps/{APP_ID}/users              → 405 (method not allowed)
GET  /api/v1/apps/{APP_ID}/users/search       → 405
POST /api/v1/apps/{APP_ID}/users/search       → 405
GET  /api/v1/apps/{APP_ID}/users/lookup       → 405
POST /api/v1/apps/{APP_ID}/users/lookup       → 405
GET  /api/v1/apps/{APP_ID}/users/wallets      → 405
POST /api/v1/apps/{APP_ID}/users/wallets      → 405
GET  /api/v1/apps/{APP_ID}/users/{ADDRESS}    → 405
POST /api/v1/apps/{APP_ID}/users/{ADDRESS}    → 405
```

### Wallet Operations
```
GET  /api/v1/apps/{APP_ID}/wallets             → 401 (needs auth)
GET  /api/v1/apps/{APP_ID}/wallets/export      → 401 (needs auth)
POST /api/v1/apps/{APP_ID}/wallets/export      → 401 (needs auth)
GET  /api/v1/apps/{APP_ID}/wallets/entropy     → 405 (method not allowed)
GET  /api/v1/apps/{APP_ID}/wallets/{ADDRESS}   → 405 (wallet exists)
POST /api/v1/apps/{APP_ID}/wallets/{ADDRESS}   → 405
```

### Auth Endpoints
```
GET  /api/v1/apps/{APP_ID}/auth                → HTML page
POST /api/v1/apps/{APP_ID}/auth                → HTML page
GET  /api/v1/apps/{APP_ID}/auth/twitter        → HTML page
POST /api/v1/apps/{APP_ID}/auth/twitter        → HTML page
GET  /api/v1/apps/{APP_ID}/auth/token          → 404
GET  /api/v1/apps/{APP_ID}/auth/session        → 404
```

### Embedded Wallet Config
```
GET  /api/v1/apps/{APP_ID}/embedded-wallets    → 404
```

## Response Code Meanings
- **200**: Endpoint accessible, data returned
- **400**: Endpoint exists, bad request params
- **401**: Endpoint exists, needs authentication
- **405**: Endpoint exists, HTTP method not allowed
- **404**: Endpoint DOES NOT exist

## Key Config Fields to Extract
```json
{
  "captcha_enabled": false,           // Bot protection
  "mfa_methods": [],                  // Multi-factor auth
  "merge_accounts_by_email": true,    // Account takeover vector
  "wallet_connect_cloud_project_id": "...",  // WC phishing vector
  "verification_key": "-----BEGIN PUBLIC KEY-----...",  // Crypto setup
  "allowed_domains": [...],           // Phishing targets
  "embedded_wallet_config": {
    "mode": "user-controlled-server-wallets-only",
    "create_on_login": "users-without-wallets"
  }
}
```

## Account Merge Attack Chain
1. `merge_accounts_by_email: true` confirmed via API
2. Get victim's email (OSINT, phishing, data breach)
3. Create new OAuth account with victim's email
4. Privy merges accounts automatically
5. Attacker gains access to victim's embedded wallet
6. Export private key via wallet proxy
7. Drain wallet

## WalletConnect Attack Chain
1. Extract WC Project ID from Privy config or JS
2. Create phishing dApp with identical UI
3. Use leaked WC Project ID for connection
4. Victim scans QR code
5. Request unlimited ERC-20 approval
6. Execute transferFrom to drain
