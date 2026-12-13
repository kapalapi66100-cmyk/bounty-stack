# Asentum Airdrop — Full Recon & Automation Case Study

**Date:** 2026-09-21  
**Target:** https://airdrop.asentum.com  
**Chain:** Asentum (post-quantum JavaScript blockchain, chain ID 1423)  
**Auth:** Privy SIWE wallet login  

## Summary

Asentum is a post-quantum Layer 1 blockchain using ML-DSA-65 (Dilithium3) signatures. Their incentivized testnet airdrop uses Privy for SIWE wallet authentication. The challenge was a non-EVM chain with custom RPC and a referral system that applies AFTER login.

## Recon Methodology

### 1. JS Bundle Extraction

```bash
# Get all chunks from landing + dashboard pages
curl -sL "https://airdrop.asentum.com" | grep -oP '/_next/static/chunks/[^"]+\.js' | sort -u
curl -sL "https://airdrop.asentum.com/dashboard" | grep -oP '/_next/static/chunks/[^"]+\.js' | sort -u

# Multi-page chunk collection is CRITICAL — route-specific chunks (dashboard)
# contain different endpoint classes than the landing page chunk.
```

### 2. Privy App ID Discovery

Found in `app/layout-ba456790df94ac91.js`:
```javascript
var n = "cmq6jimt9001b0cjrwxo31on8";
```

Also revealed the full Privy config:
```javascript
loginMethods: ["wallet", "email", "google", "twitter"],
embeddedWallets: { createOnLogin: "off" },
walletList: ["metamask", "wallet_connect"],
```

### 3. API Endpoints Discovered

From dashboard JS bundle (`page-cdd188b9e865b7c2.js`):

| Endpoint | Method | Auth | Purpose |
|----------|--------|------|---------|
| `/api/me` | GET | Bearer token | User profile, XP, wallets, referrals |
| `/api/referral` | POST | Bearer token | Apply referral code `{"code":"TWxxx"}` |
| `/api/wallets` | POST | Bearer token | Link Asentum wallet `{address, source, botSessionId}` |
| `/api/eth-wallets` | POST | Bearer token | Link ETH wallet `{address, signature, issuedAt}` |
| `/api/faucet` | POST | Bearer token | Get 5 test ASE (6h cooldown) |
| `/api/quests` | GET | Bearer token | Daily quests |
| `/api/leaderboard?limit=N` | GET | Optional | XP leaderboard (WORKS WITHOUT AUTH) |
| `/api/leaderboard/ase` | GET | Optional | ASE holder leaderboard |
| `/api/launch` | GET | None | Season launch time |

### 4. Privy SIWE Wallet Auth Flow

**Endpoint:** `POST https://auth.privy.io/api/v1/siwe/init`  
**Headers required:** `privy-app-id`, `Content-Type`, `Origin`

```python
import requests
from eth_account import Account
from eth_account.messages import encode_defunct

PRIVY_APP_ID = "cmq6jimt9001b0cjrwxo31on8"

# Step 1: Get nonce
resp = requests.post("https://auth.privy.io/api/v1/siwe/init",
    headers={"privy-app-id": PRIVY_APP_ID, "Content-Type": "application/json"},
    json={"app_id": PRIVY_APP_ID})
nonce = resp.json()["nonce"]

# Step 2: Construct SIWE message
message = f"""airdrop.asentum.com wants you to sign in with your Ethereum account:
{account.address}

Sign in to Asentum

URI: https://airdrop.asentum.com
Version: 1
Chain ID: 1
Nonce: {nonce}
Issued At: {data["expires_at"]}"""

# Step 3: Sign with EIP-191
msg_encoded = encode_defunct(text=message)
signed = Account.sign_message(msg_encoded, account.key)
signature = signed.signature.hex()

# Step 4: Verify
verify_resp = requests.post("https://auth.privy.io/api/v1/siwe/verify",
    headers=headers,
    json={"message": message, "signature": f"0x{signature}", "address": account.address})
```

**Pitfall:** The SIWE verify endpoint returned 404 for the standard POST path. Privy's SIWE flow may use a different verification path than documented. Fall back to browser-based login + session cookie capture.

### 5. Referral System

**Key finding:** Referral is NOT applied during signup. It's a SEPARATE step after login:

1. URL param `?r=TWxxx` or `?ref=TWxxx` → saved to `localStorage.asentum_ref`
2. Login (no referral field anywhere in SIWE flow)
3. Dashboard page checks localStorage → `POST /api/referral` with `{"code": "TWxxx"}`
4. Server attaches referral

**Code format:** `/^[A-Z0-9]{6,12}$/` (uppercase alphanumeric, 6-12 chars)

**LocalStorage keys discovered:**
- `asentum_ref` → referral code from URL params
- `asentum:connect:address` → `{"address":"ase1...","method":"extension|bot","sessionId":"..."}`
- `privy:token` → Privy auth token object

### 6. Bot Session Wallet Pairing API

**Endpoint:** `POST https://wallet.asentum.com/api/sessions/create`

```python
# Create 6-digit pairing code
session = requests.post("https://wallet.asentum.com/api/sessions/create",
    json={"dappOrigin": "https://airdrop.asentum.com", "dappName": "Asentum"})
# Returns: {"sessionId": "uuid", "code": "QQQE4F", "expiresAt": "...", "botUsername": "AsentumBot"}
```

Flow: Create session → show 6-digit code → user enters in Telegram bot → poll `GET /api/sessions/{sessionId}` until `status == "connected"` with `address`.

### 7. Custom Blockchain RPC (Non-EVM)

Asentum is a JavaScript blockchain, NOT standard EVM. It has custom RPC:

**Standard JSON-RPC (limited):**
```
POST https://testnet.asentum.com
eth_chainId → "0x58f" (1423)
eth_blockNumber → "0x..."
eth_gasPrice → "0x1" (1 wei — essentially free)
```

**Custom REST endpoints:**
```
GET  /api          → {"name":"asentum-node","chainId":"1423","height":"...","faucetAddress":"ase1..."}
GET  /balance/:addr → {"balance": "..."}  (native ASE balance in wei)
POST /view         → Contract read method: {"contract": "...", "method": "...", "args": [...]}
GET  /receipts/:tx → Transaction receipt
```

**Address format:** `ase1...` (bech32-encoded Dilithium3 public key), NOT `0x...` hex.

Internally the chain uses `0x` hex addresses, but they're displayed as `ase1` bech32.

### 8. Wallet Architecture

- **Signature algorithm:** ML-DSA-65 (Dilithium3) — NIST FIPS 204 post-quantum
- **Extension:** Manifest V3 Chrome extension with `window.asentum` provider
- **Connect library:** `@asentum/connect` npm package (v0.1.4)
  - Provides: `AsentumClient`, `AsentumProvider`, `<ConnectButton />`
  - Reads via REST API (`/view`, `/balance`)
  - Writes go through extension (`window.asentum.callContract`, `.sendTransfer`, `.deployContract`)
  - Telegram bot mode: pairing via 6-digit code
- **No standard EVM keys** — Dilithium3 keys cannot be generated with `eth_account`

### 9. Stake/Multiplier Contracts (Ethereum mainnet)

```
Staking: 0x4a6B7aAd472Ed90e86553Bee73Fbd695C8B46798
ASE token: 0x041Ff0E49F6F774E7DC7bD10Ee4A14c00B1D80B2
RPC: https://ethereum-rpc.publicnode.com
```

### 10. XP System

| Action | XP | Notes |
|--------|-----|-------|
| Per tx | +1 | Daily capped |
| Self-transfer | +12 | Send to own wallet |
| Deploy contract | +500 | One-shot |
| Referral (L1) | 5% | Of referee's XP, forever |
| Referral (L2) | Decayed | 2 levels deep |
| Streak 7d | ×1.25 | Stackable |
| Streak 30d | ×2.0 | Stackable |
| Stake ×2 | ×2 | At 15K ASE |
| Stake ×10 | ×10 | At 1.5M ASE |
| Social linked | ×1.1 | X/Twitter |

## Key Takeaways for Similar Targets

1. **Next.js Privy apps:** App ID is always in the layout chunk — grep for `appId:` or `loginMethods`
2. **SIWE ≠ passwordless:** SIWE uses `/api/v1/siwe/init` (nonce-based), passwordless uses `/api/v1/passwordless/init` (email OTP). They have different auth flows.
3. **Referral after login pattern:** Common in airdrops — stages referral in localStorage, applies via separate API after auth. Always check dashboard JS for `localStorage.getItem('asentum_ref')` or similar patterns.
4. **Non-EVM chains may support partial JSON-RPC:** Try `eth_chainId`, `eth_blockNumber` first. If they work, the chain is RPC-compatible even if not EVM.
5. **Custom chain REST endpoints:** Always probe `GET /api`, `GET /info`, `GET /health` on the RPC URL for non-standard endpoints.
6. **Bot wallet pairing APIs:** Check `wallet.<domain>` subdomains for session/pairing endpoints. These bypass the need for browser extensions.
7. **Dilithium3/wasm crypto:** Non-Ethereum key types require browser extensions or specific libraries. Can't generate keys with `eth_account`. Plan for this in automation design.