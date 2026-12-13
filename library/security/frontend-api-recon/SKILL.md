---
name: frontend-api-recon
description: Reverse-engineer web app APIs from client-side bundles when browser automation fails, then build standalone Python tooling to interact with authenticated endpoints. Use when standard form submission returns 422/404, when Playwright/browser_navigate time out, or when JS bundle inspection is faster than UI automation.
---

# Frontend API Recon & Standalone Tooling

Class-level skill for reverse-engineering web app APIs from client-side code when browser automation fails, and building standalone CLI tooling to interact with them.

## When to Use

- Target app is a Next.js / React / Webflow SPA where standard form submission returns 422/404
- Browser automation tools (`browser_navigate`, Playwright) are broken or time out
- Need to extract authenticated API endpoints from JS bundles
- Need to build headless tooling without relying on the frontend UI

## Core Pattern

### 0. Classify the link and check documented APIs first

1. Resolve the supplied URL and inspect its title and visible text before selecting work; an invitation or referral page identifies an inviter, not a specific task or the account currently authenticated.
2. Check the site's published agent documentation, `llms.txt`, or OpenAPI document before downloading bundles. Use documented read-only endpoints for requirements, identity, and task discovery when available; reverse-engineer only the missing pieces.
3. Save large API responses locally and print selected fields. For task lists, extract identifiers, opening/closing times, prerequisites, fees, and rewards; printing full nested descriptions and check definitions obscures the decision in truncated output.
4. Before creating credentials or starting device authorization, inspect existing credential metadata without printing secrets and query the documented current-account endpoint. Compare the returned identity with the intended account; preserve a mismatched account and isolate any new pairing state instead of overwriting credentials or merging accounts.
5. Treat device authorization as pending until the token endpoint confirms approval, then verify the returned account identity. Report the approval link, code, expiration, and exact blocked action concisely; generating a link is not successful login or task submission.

For a worked API recipe covering make.fun invitations, bounty discovery, identity checks, and signed device authorization, read `references/makefun-device-authorization.md`. The recipe is verified through authorization-pending only; consult current documentation before implementing post-approval storage or submission.

### 1. Static JS Bundle Analysis

```bash
# Download main JS bundle
curl -skL "https://target.com/_next/static/chunks/main.js" > /tmp/app.js

# Extract API path fragments
grep -oP '/api/v1[^"\s]+' /tmp/app.js | sort -u
grep -oP 'localStorage\.setItem\("[^"]+"' /tmp/app.js
grep -oP 'localStorage\.getItem\("[^"]+"' /tmp/app.js
```

### 2. Identify Auth Mechanism

Common patterns in modern web apps:
- **localStorage token**: `localStorage.setItem('token', t)` → JWT in localStorage
- **Cookie session**: `document.cookie` inspection
- **Nonce-based wallet auth**: `/auth/nonce?address=0x...` → sign message → `/auth/login`

### 3. Reproduce Auth Flow via cURL/Python

```python
import json, urllib.request
from eth_account import Account
from eth_account.messages import encode_defunct

# Step 1: Get nonce
url = "https://target.com/api/v1/auth/nonce?address=0x..."
nonce_data = json.loads(urllib.request.urlopen(url).read())
message = nonce_data['data']['message']

# Step 2: Sign
acct = Account.create()
msg = encode_defunct(text=message)
signature = acct.sign_message(msg).signature.hex()

# Step 3: Login
payload = json.dumps({
    "address": address,
    "signature": signature,
    "inviteCode": "INVITE_CODE"  # if present in URL
}).encode()
req = urllib.request.Request(login_url, data=payload, 
    headers={"Content-Type": "application/json"}, method="POST")
token = json.loads(urllib.request.urlopen(req).read())['data']['token']
```

### 4. Build Standalone API Client

Create a Python script that:
- Accepts token as CLI arg or creates new wallet
- Enumerates endpoints with `Authorization: Bearer <token>`
- Handles both GET and POST with proper JSON bodies
- Saves results to JSON for further processing

### 5. Fallback When Browser Automation Fails

If `browser_navigate` or Playwright time out:
- Do NOT retry the same navigation
- Switch to static analysis + API reproduction
- Use Playwright only for network capture AFTER injecting auth token via `add_init_script`

```python
await context.add_init_script(f"localStorage.setItem('token', '{token}');")
```

### 5b. Rendered-state + request-log harvest (before assuming the page is empty)

A Next.js/Turbopack SPA can render into a client-only subtree, so a plain `curl` of the HTML shows only nav chrome and "Reading state…" placeholders. To get the real numbers — order book rows, prices, IDs — and the endpoints behind them, drive it with Playwright Python directly and capture both text and traffic:

```python
pg.on("request", lambda r: reqs.append((r.method, r.url)))
await pg.goto(url, wait_until="domcontentloaded", timeout=90000)
await pg.wait_for_timeout(15000)          # SPA poll loop — networkidle can fire too early
print(await pg.inner_text("body"))
```

- `wait_until="networkidle"` may resolve before a polling UI populates; `domcontentloaded` + a fixed wait is more reliable for tabular data.
- `inner_text("body")` returns the live table text; slice it in batches because one long page can exceed a single print budget.
- The request log reveals whether data comes from REST (`/v1/market/bids`) or straight from an RPC — that decides whether you continue with API recon or switch to on-chain reads (`eth_call`).
- If the captured traffic shows only `_next/static` chunks and no data endpoint, the app is reading the chain directly: stop hunting for an API and read contract state instead.

## Pitfalls

- **Next.js router masking**: `/api/v1` routes may be defined in server-side code, not visible in client JS. Only client-accessible routes appear in bundles.
- **Double /api/v1 prefix**: Some apps mount at `/api/v1` AND use internal routes like `/api/v1/api/v1/...`. Test both.
- **Token scope**: A token valid for `/leaderboard` may return 401 for `/points/history`. Test each endpoint independently.
- **Invite codes**: Often required at login but not documented in API specs. Extract from URL params or HTML forms.
- **Webflow form submission**: Webflow forms often submit via `formdata.webflow.com` and require `siteId`, `pageId`, and form element IDs found in `data-wf-*` attributes. Missing any of these causes `Invalid site id` or `Route not found`.
- **Browser automation timeouts**: If `browser_navigate` or Playwright times out on Cloudflare/Webflow sites, switch to static JS bundle analysis instead of retrying navigation.
- **Docs subdomains leak the map**: Check `docs.<target>.com/llms.txt` and `/api-reference/openapi.json` (Mintlify sites expose both as plain text) — sometimes full endpoint specs. Beware stub specs (e.g. cade.market's openapi.json was a Mintlify sample "plants" API, not real).
- **Bulk chunk download + narrow grep**: `grep -oE 'src="[^"]*chunks/[^"]*\.js"' index.html | sort -u > urls.txt && xargs -P 10 curl -Os < urls.txt`, then `grep -hoE '"[^"]{0,60}(keyword)[^"]{0,60}"' *.js | sort -u`. Broad-context greps on multi-MB minified bundles produce MB-scale truncated output — always bound the quoted-string window.
- **Collect chunk URLs from EVERY fetched page, not just index**: route-specific chunks (where the interesting endpoint classes live) often never appear in the homepage HTML. Parse all downloaded HTML variants (cup/leaderboard/rules/sport pages) for asset URLs, diff against local files, download the missing set.
- **Previously-downloaded chunks may be a STALE release**: versioned asset hosts (`/releases/<hash>/...`, hashed `_next/static/chunks/*`) change per deploy. Locally cached JS from an earlier session can miss whole endpoint classes (cade.market: old chunks had zero `/api/transactions/submit`, current release did). Re-extract asset URLs from freshly-fetched HTML (`curl -sL target | grep -oE 'https?://[^"]*\.js'`) before concluding an endpoint doesn't exist.
- **Schema discovery via error messages**: Go/strict JSON backends echo exact struct-field errors — POST `{}` then mutate one field at a time: unknown field → name revealed, type mismatch → "cannot unmarshal number into ... of type string", missing required → "X is required". 400s never execute, so this is zero-risk and far faster than de-minifying. Pair with method probes: 405 = route exists wrong-method; bare Go "404 page not found" vs JSON 404 = different router mount.
- **Next.js Turbopack chunks miss plain `/api` grep**: endpoint definitions are minified class methods using template literals (`x(e){return\`/api/v1/...\${e}\`}`), so `grep '"/api'` only surfaces third-party libs (e.g. Privy). Also grep backtick paths and identifiers: `grep -hoE 'meme-madness[a-z0-9/_${}.-]*' *.js`, `grep -l GoApiEndpoint *.js`.
- **ABIs ship inside bundles as human-readable strings — read those before touching bytecode**: modern dApps embed the whole contract interface as an array of signature strings, e.g. `"function fill(uint256 id, uint256[] tokenIds)"`, `"event BidFilled(...)"`, `"error QuotaExceeded(bytes32 handleHash, uint8 minted, uint8 requested)"`. `grep -lE '"function ' *.js` then print the surrounding array and you get every selector, argument order, struct layout, and **custom error name** at once. Do this FIRST; 4byte.directory is a fallback, not the primary.
- **4byte.directory silently misses project-specific selectors**: unknown custom functions return `?` there. Recover them by scanning the deployed bytecode for PUSH4 immediates — `re.findall(r'63([0-9a-f]{8})', code[2:])` over `eth_getCode` — then diff against the known-ERC selectors. Cross-check candidates against the bundle-derived ABI before trusting any match.
- **Order/tx flows in trading apps**: envelope pattern is quote → build (POST returns base64 unsigned tx + `idempotency_key` + `expires_at`) → wallet signs → POST submit with `signed_transaction_base64` → poll status by idempotency key. Extract the exact guard fields (`min_net_guard_raw`, `max_fee_guard_raw`, `outcome_index`, `gross_raw`) from the bundle before writing a client.
- **Campaign/referral params are client-side first**: `?ref=X&campaign=Y` handlers usually just write localStorage candidates (`campaign-action-intent`, `referralCandidate`) replayed on the next page; the server-side credit happens at registration. Grep bundles for `campaign`, `referral`, storage keys before assuming an API exists.

## Privy SIWE Wallet Auth (Nonce-Based)

Covers the **wallet (SIWE)** flow, distinct from the email-passwordless flow already documented in `web3-dapp-security-audit`.

### SIWE Init Endpoint

```python
import requests, json
from eth_account import Account
from eth_account.messages import encode_defunct

PRIVY_APP_ID = "extracted_from_js_bundle"

# Step 1: Get nonce
resp = requests.post("https://auth.privy.io/api/v1/siwe/init",
    headers={"privy-app-id": PRIVY_APP_ID, "Content-Type": "application/json",
             "Origin": "https://target.com"},
    json={"app_id": PRIVY_APP_ID})
data = resp.json()  # {"nonce":"...", "address":"", "expires_at":"..."}
nonce = data["nonce"]

# Step 2: Construct SIWE message
# The exact format varies per app. Extract domain, URI, statement from frontend.
message = f"""{domain} wants you to sign in with your Ethereum account:
{account.address}

{statement}

URI: {uri}
Version: 1
Chain ID: {chain_id}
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

**Pitfalls:**
- SIWE verify endpoint may return 404 on direct API calls — Privy's SIWE flow might require browser-based auth + postMessage. Fall back to cookie/session capture.
- The SIWE message format differs per app — grep the JS bundle for the exact `domain`, `statement`, `URI` strings being constructed.
- `Origin` header is REQUIRED on all Privy API calls — without it you get 403 `missing_origin`.

### Key Difference: SIWE vs Passwordless

| Auth Type | Endpoint | Returns | Use Case |
|-----------|----------|---------|----------|
| SIWE (wallet) | `/api/v1/siwe/init` | `{nonce, address, expires_at}` | Wallet login (MetaMask, WC) |
| Passwordless | `/api/v1/passwordless/init` | `{email, verification_token}` | Email OTP login |
| OAuth | `/api/v1/oauth/init` | `{oauth_url, state}` | Google/Twitter login |

Always check which flow the target uses. SIWE = wallet users. Passwordless = email users.

## Bot Session Wallet Pairing APIs

Some dApps use a **bot session pairing** flow (Telegram wallet bridge) to create/link wallets without a browser extension:

```python
import requests

# Step 1: Create pairing session
session = requests.post("https://wallet.target.com/api/sessions/create",
    json={"dappOrigin": "https://app.target.com", "dappName": "TargetApp"})
# Returns: {"sessionId": "uuid", "code": "QQQE4F", "expiresAt": "...", "botUsername": "BotName"}

# Step 2: Show 6-digit code to user (or automate via Telegram)
code = session["code"]  # User enters this in their TG wallet

# Step 3: Poll for pair completion
import time
for _ in range(150):  # 5 min timeout
    status = requests.get(f"https://wallet.target.com/api/sessions/{session['sessionId']}")
    data = status.json()
    if data.get("status") == "connected":
        wallet_address = data["address"]  # ase1... format
        break
    elif data.get("status") in ("rejected", "expired"):
        break
    time.sleep(2)
```

**Identifying this pattern:**
- Grep JS bundles for `botApi`, `wallet.asentum.com`, `createBotSession`, `getBotSessionStatus`
- Found in `@asentum/connect` npm package source code
- The bot API subdomain is often `wallet.<domain>.com` or `bot.<domain>.com`

## Custom / Non-EVM Chain RPC Discovery

When a target uses a custom blockchain (not standard EVM/MetaMask compatible), probe these endpoints:

```bash
# 1. Standard JSON-RPC (may work partially)
curl -s -X POST "https://custom-rpc.com" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","method":"eth_chainId","params":[],"id":1}'
# Returns chain ID even for non-EVM chains that implement limited JSON-RPC compatibility

# 2. REST API on RPC endpoint (non-standard but common)
curl -s "https://custom-rpc.com/api"
# Returns: {"name":"chain-name","version":"...","chainId":"...","height":"...","faucetAddress":"..."}

# 3. Custom balance endpoint
curl -s "https://custom-rpc.com/balance/{address}"

# 4. Custom contract view endpoint
curl -s -X POST "https://custom-rpc.com/view" \
  -H "Content-Type: application/json" \
  -d '{"contract":"0x...","method":"name","args":[]}'

# 5. Custom receipt endpoint
curl -s "https://custom-rpc.com/receipts/{tx_hash}"
```

**Key insight:** Custom JavaScript/TypeScript blockchains (like Asentum, which uses Dilithium3 post-quantum signatures) often implement JSON-RPC partially for `eth_` methods while using custom REST endpoints for everything else. Always probe the RPC URL with both `POST` (JSON-RPC) and `GET` (REST).

## Referral localStorage Staging Pattern

Common in airdrop/referral dApps — the referral code is NOT submitted during signup. Instead:

```
1. User arrives with ?ref=CODE or ?r=CODE in URL
2. Frontend saves to localStorage (e.g. localStorage.setItem('asentum_ref', code))
3. User logs in (no referral field anywhere in auth)
4. Dashboard JS checks localStorage after login
5. If referral exists → POST /api/referral (or similar) with {code: "CODE"}
6. localStorage is cleared after successful POST
```

**How to find this in JS:**
```bash
grep -oiP 'localStorage\.(getItem|setItem)\([^)]*(ref|referral|campaign)[^)]*\)' *.js
```

**Exploitation:**
- Set localStorage before page loads: `localStorage.setItem('asentum_ref', 'YOURCODE')`
- Or trigger the POST directly after getting auth token: `POST /api/referral {"code": "YOURCODE"}`
- The POST endpoint usually just checks code validity (not who set it) — accept/reject logic varies per backend

## Output Files

- `auth_and_tasks.py` — reusable login + task enumeration
- `api_explorer.py` — brute-force endpoint map with/without token
- `references/<target>-case-study.md` — specific findings per target
- `references/asentum-airdrop-case-study.md` — Privy SIWE + Dilithium3 chain + referral staging

---

## Authenticated API Deep-Dive Patterns (JWT + Device Flow)

Use these when the app uses modern JWT auth, device authorization, and a SPA frontend.

### SPA bundle endpoint discovery
- Read `index.html` first: it reveals exact `script.src` paths for JS chunks, modulepreload hints, and boot scripts.
- Fetch each chunk even if it looks small or returns a stub; assets may be gated by cache/CDN state.
- Grep fetched JS for `"/api/"`, `"/auth/"`, `"/admin/"`, `"/internal/"`, `"/health"`, `"/config"` to reconstruct server surface.
- Also inspect `window.__APP_ENV__` / `config.js` for `VITE_*` variables that leak RPC keys, analytics tokens, and backend URLs.

### Device auth flow exploitation
- `POST /auth/device/authorize` with `{"appName":"...","scopes":["wallet:sign"]}` returns `deviceCode` + `userCode`.
- Approval endpoint often accepts minimal payload: `{"userCode":"<code>"}` is enough; extra fields cause 400.
- Token polling `POST /auth/device/token` with `deviceCode` returns a client token (`cs_...`) once approved.
- Key finding: some systems grant `cs_...` tokens with sensitive scopes even when the approver session is low-privilege or the approval was self-service.
- Compare scope/claim differences between user JWT and client `cs_...` token — they often expose different route guards.

### JWT trust model pitfalls
- Check whether `email_verified: true` is set without email verification.
- Check `allowed-origins`, `aud`, `iss`, and custom claims for over-permissive values (`["/*"]`, wildcard audiences).
- Reuse the same bearer token from different origins/user-agents to test CORS/CSRF amplification.

### IDOR testing on UUID-owned resources
- Create two accounts (A and B). Have B create a resource (order, profile, wallet linkage).
- As A, request `/orders/{B_UUID}`, `/users/{B_UUID}`, `/orders/history/{B_UUID}`.
- Also test state-changing methods: `PATCH`, `PUT`, `DELETE` on guessed UUID paths.
- 401/404 on cross-user access is expected; 200 with B's data is IDOR.

### Business logic on writable endpoints
- Even when schema rejects normal payloads, probe boundary values:
  - Negative amounts, zero amounts, extremely large amounts
  - Negative or zero prices in swap/bridge/order endpoints
  - Mismatched token addresses vs token names
- A 201 on an absurd amount indicates missing business validation, not just schema success.

### Infrastructure leak triage
- `/health` often exposes Git SHA, DB latency, upstream service names.
- `/config.js` / `/assets/*.js` frequently contain public API keys, RPC URLs, WalletConnect project IDs, analytics tokens.
- Log all leaked values, but distinguish public-client config from truly secret server-side keys.

---

## Supabase-Backed App Reconnaissance

Many Next.js/React SPAs use Supabase as their backend. Supabase exposes its project URL and API keys in client-side JS bundles, and the **publishable key** (`sb_publishable_*`) can access the REST API for tables with public RLS policies. This section covers the full recon sequence for Supabase-backed apps.

### 1. Extract Supabase Project URL + Key from JS Bundles

```python
import re, requests

html = requests.get("https://target.com/?ref=CODE").text
all_js = set(re.findall(r'/[^"\']+\.js[^"\']*', html))

combined = ""
for path in all_js:
    url = f"https://target.com{path}" if path.startswith('/') else path
    combined += requests.get(url, timeout=8).text

# Find Supabase URL
supa_urls = set(re.findall(r'["\'`](https?://[^"\'`]*supabase[^"\'`]*)["\'`]', combined))
# supa_urls → {'https://<project_ref>.supabase.co'}

# Find key — two possible formats:
#   sb_publishable_*  (new format, v2025+)
#   eyJ...            (legacy anon key, JWT-format)
sb_keys = set(re.findall(r'["\'`](sb_publishable_[A-Za-z0-9_]+)["\'`]', combined))
legacy_keys = set(re.findall(r'["\'`](eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+)["\'`]', combined))
# Decode legacy keys to find the anon key
for key in legacy_keys:
    try:
        payload = base64.urlsafe_b64decode(key.split('.')[1] + '==')
        if json.loads(payload).get('role') == 'anon':
            print(f"ANON KEY: {key}")
    except: pass

# Also find via createClient calls anywhere in the JS
key_context = re.findall(r'createClient\s*\([^)]{10,200}\)', combined, re.DOTALL)
for ctx in key_context[:5]:
    print(f"createClient({ctx[:200]})")

**Critical — Supabase project reference from URL:** The Supabase URL format is `https://<project_ref>.supabase.co`. The `project_ref` is a unique identifier (e.g. `puvmgctzzvbxmvnoiahm`). You can test ALL subdomains: `api.<project_ref>.supabase.co`, `auth.<project_ref>.supabase.co`, `storage.<project_ref>.supabase.co`, etc.

**Pitfall — sb_publishable_ key does NOT work for auth admin endpoints (returns 401 "Secret API key required" for auth schema ops), but DOES work for REST queries on tables with public RLS policies.**

**Pitfall — sb_publishable_ key is NOT a JWT:** Unlike the legacy `eyJ...` anon key (which is a base64url-encoded JWT with `role: anon`), the `sb_publishable_*` format is a new opaque key format. You cannot decode it to inspect claims — test it directly against the REST API.

### 2. Probe Supabase Endpoint Scope

After finding `SUPABASE_URL` and `KEY`, probe in this order to map the attack surface:

```python
KEY = "sb_publishable_..."  # or "eyJ..."
SUPABASE_URL = "https://<project_ref>.supabase.co"
headers = {"apikey": KEY, "Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}
```

**Step 1 — Auth settings (PUBLIC, no auth needed):**
```
GET  {SUPABASE_URL}/auth/v1/settings
→ 200. Returns: {external.{google, twitter, email, apple, ...}, disable_signup,
                 mailer_autoconfirm, phone_autoconfirm, saml_enabled, ...}
```
- `mailer_autoconfirm: false` = email confirmation required on signup
- `external.email: true` / `external.google: true` = which providers are configured
- If `mailer_autoconfirm: false`, every email signup sends a confirmation email — you WILL hit rate limits on mass signup

**Pitfall — Supabase email rate limit is PROJECT-LEVEL, not per-email or per-IP.**
- Once `over_email_send_rate_limit` fires, ALL email-based auth flows (signup, OTP, magic link) fail regardless of email domain, IP rotation, or spoofed headers.
- Headers like `X-Forwarded-For`, `X-Real-IP`, `CF-Connecting-IP` are rejected at Cloudflare edge (403) before reaching Supabase.
- Rate limit does NOT reset after seconds or a few minutes — expect 30+ min to hours, possibly daily cap.
- **No bypass via domain rotation** — mailinator.com, yopmail.com, outlook.com all use the SAME project-level bucket.
- If `mailer_autoconfirm: false`, every signup sends a confirmation email. Mass signup WILL hit this limit quickly (first few succeed, then 429 for everything).
- Strategy: create ONE confirmed account (wait for rate limit to cool, use mailinator to read confirmation email, verify), then use THAT account's session token for authenticated API calls. Do NOT try to mass-signup via email.

**Step 2 — JWT public keys (PUBLIC):**
```
GET  {SUPABASE_URL}/auth/v1/.well-known/jwks.json
→ 200. Returns JWKS key set (can verify but not sign tokens)

GET  {SUPABASE_URL}/auth/v1/.well-known/openid-configuration
→ 200. Returns OpenID Connect discovery document
```

**Step 3 — REST API table probe (uses publishable key):**
```python
# Probe for readable tables
tables = ["profiles", "tasks", "users", "referrals", "entries", "campaign_settings",
          "leaderboard", "settings", "rewards", "wallets"]
for table in tables:
    r = requests.get(f"{SUPABASE_URL}/rest/v1/{table}?limit=5", headers=headers)
    # 200 = readable (even if empty array []), 404 = table doesn't exist,
    # 401 = needs service_role key or RLS blocks it
```

Response patterns:
- `200 []` → table exists, readable, empty. Check `Prefer: count=exact` header for total count.
- `200 [{...}]` → table exists, readable, has data
- `404 PGRST205` → table doesn't exist. Check `hint` field — it may suggest similar table names.
- `401` → publishable key insufficient (needs service_role or anon role blocked by RLS)

**Step 4 — Storage buckets (PUBLIC):**
```
GET  {SUPABASE_URL}/storage/v1/bucket
→ 200 []. Empty array = no buckets. If non-empty, list objects:
POST {SUPABASE_URL}/storage/v1/object/list/{bucket}
     {"prefix": "", "limit": 100, "sortBy": {"column": "name", "order": "asc"}}
→ 200 = objects listed; 400 requires proper prefix param; 404 = bucket doesn't exist
```
Pitfall: storage list needs `prefix` field in body, not just empty body.

**Step 5 — GraphQL (may not be enabled):**
```
POST {SUPABASE_URL}/graphql/v1
Body: {"query": "{ __schema { types { name } } }"}
→ 200 with `pg_graphql extension is not enabled` if disabled (no attack surface)
→ 200 with schema if enabled (read all tables and columns)
```

**Step 6 — RPC function discovery (brute-force common names):**
```python
rpc_names = ["generate_referral_code", "get_leaderboard", "create_profile",
             "complete_task", "verify_task", "process_referral"]
for name in rpc_names:
    r = requests.post(f"{SUPABASE_URL}/rest/v1/rpc/{name}", headers=headers, json={})
    # 404 → function doesn't exist; 401/42501 → exists but blocked by RLS
    # 200 with data → callable with anon key!
```

### 3. Signup & Auth Flow

```
POST {SUPABASE_URL}/auth/v1/signup
Body: {"email": "user@domain.com", "password": "Str0ng!", "data": {"ref_code": "CODE"}}
→ 200: user created, response includes "id" (UUID)
   Also includes "confirmation_sent_at" if mailer_autoconfirm is false
→ 429: over_email_send_rate_limit — PROJECT-level rate limit, not per-email
```

**Rate limit behavior (critical):**
- `over_email_send_rate_limit` is a **project-level** Supabase limit (typically ~2/sec or daily cap)
- Once hit, ALL signup/OTP/magic-link attempts fail regardless of email domain
- Rate limit does NOT reset after seconds or a few minutes — expect 30+ min to hours
- Different email domains (mailinator.com vs yopmail.com) use the SAME rate limit bucket
- Headers like `X-Forwarded-For`, `X-Real-IP`, `CF-Connecting-IP` are rejected at Cloudflare edge (403)

**Google OAuth URL generation (bypasses email confirmation):**
```
GET {SUPABASE_URL}/auth/v1/authorize?provider=google&redirect_to=https://app.com/auth/callback
→ 302 Location: https://accounts.google.com/o/oauth2/v2/auth?client_id=...&state=...
```
Extract the Google OAuth client_id from the redirect URL — it reveals the Supabase project's Google OAuth configuration.

**Login after confirmation:**
```
POST {SUPABASE_URL}/auth/v1/token?grant_type=password
Body: {"email": "user@domain.com", "password": "Str0ng!"}
→ 200: {access_token, refresh_token, user{...}} if confirmed
→ 400 invalid_credentials if not confirmed yet
```

### 4. Next.js API Route Discovery (Vercel Deployed)

Supabase-backed sites often have Next.js API routes on the same domain or a subdomain:

```python
# OPTIONS 204 = route EXISTS (defined in Next.js) but needs auth
# GET/POST 404 = route doesn't exist or wrong method
for route in ["/api/user", "/api/entries", "/api/referral", "/api/tasks",
              "/api/leaderboard", "/api/claim", "/api/invite", "/api/profile"]:
    r = requests.options(f"https://app.com{route}")
    # 204 → route exists, needs session token
    # 404 → route not defined
```

Key distinction: OPTIONS 204 on a Next.js/Vercel route means the file exists at that path but returns 405 (method not allowed) or requires auth. GET 404 on the same path means the file genuinely doesn't exist. Always probe both OPTIONS and GET.

### 5. Campaign & Referral Intel from Public Data

When `campaign_settings` or similar tables are publicly readable, extract everything:
```python
r = requests.get(f"{SUPABASE_URL}/rest/v1/campaign_settings", headers=headers)
campaign = r.json()[0]  # Single-row config
# Fields to look for:
#   referral_reward → entries per referral (e.g. 100)
#   prize_amount → total prize pool (e.g. "$150,000")
#   is_live, referrals_enabled, leaderboard_visible
#   starts_at, ends_at → campaign timing
#   referral_code, ref_code_pattern
```

### 6. Google OAuth URL Extraction (Bypass Email Confirmation)

When a Supabase project has Google OAuth enabled (`external.google: true`) but signup is email-rate-limited, generate the OAuth URL to identify the Google client_id and verify the provider is configured:

```python
# GET request — no auth needed
SUPABASE_URL = "https://<project_ref>.supabase.co"
r = requests.get(f"{SUPABASE_URL}/auth/v1/authorize",
    params={"provider": "google", "redirect_to": "https://app.com/auth/callback"},
    allow_redirects=False)
# → 302 Location: https://accounts.google.com/o/oauth2/v2/auth?client_id=...&state=...
```

The Google `client_id` in the redirect URL confirms the provider is configured. This is useful for verifying recon results — you cannot fully automate Google OAuth signup without a browser, but the URL proves the provider is active.

## Next.js / Vercel API Route Discovery

Next.js App Router sites deploy API routes as serverless functions alongside the frontend. Unlike traditional REST APIs, these routes don't follow a predictable URL pattern — you must discover them via client-side JS analysis OR the OPTIONS probe technique.

### OPTIONS Probe Technique

A Next.js route handler that EXISTS but requires auth returns OPTIONS 204. A route that does NOT exist returns 404. This is the single most reliable technique for mapping Next.js API surfaces:

```python
# OPTIONS 204 = route EXISTS (defined in Next.js) but needs auth
# GET/POST 404 = route doesn't exist
# GET/POST 405 = route exists with different method
# GET/POST 200 = route exists AND is unprotected (rare)

routes_to_test = [
    "/api/user", "/api/entries", "/api/referral", "/api/tasks",
    "/api/leaderboard", "/api/claim", "/api/invite", "/api/profile",
    "/api/auth/logout", "/api/auth/session", "/api/auth/callback",
    "/api/wallet", "/api/wallet/challenge", "/api/wallet/verify",
    "/api/campaign", "/api/stats", "/api/config", "/api/health",
    "/auth/callback", "/auth/login", "/auth/register",
]

for route in routes_to_test:
    for method in ["GET", "POST", "OPTIONS"]:
        r = requests.request(method, f"https://app.com{route}", timeout=8)
        if r.status_code not in [404]:
            print(f"  {method} {route}: {r.status_code} | {r.text[:80]}")
```

**Response signal table:**

| Method | Status | Meaning |
|--------|--------|---------|
| OPTIONS | 204 | Route EXISTS. Needs auth or specific method. **Map it.** |
| GET | 200 with HTML | Route is a page (not API) — returns full HTML. |
| GET/POST | 405 | Route exists but uses a different HTTP method. |
| GET/POST | 503 | Route exists but is disabled/"coming soon". |
| ANY | 404 (Next.js HTML page) | Route does NOT exist in this deployment. |
| ANY | 404 (JSON "Not found") | Different router mount — route exists but path is wrong. |

**Distinguish Next.js 404 from API 404:** Next.js always returns a full HTML error page (`<!DOCTYPE html>`) for unknown pages. An API handler returning JSON `{"error":"Not found"}` with 404 means the router IS mounted but the specific resource wasn't found.

### Key Distinction: Same-Domain vs Subdomain APIs

- If `api.<domain>.com` returns Vercel "DEPLOYMENT_NOT_FOUND", the API is NOT a separate Vercel project — it's colocated with the frontend on the same domain. Probe routes directly on the main domain.
- If `api.<domain>.com` returns 404 but the main domain has Next.js pages, the API may be on a different path prefix (e.g. `domain.com/api/*`, not `api.domain.com`).
- Check for Vercel's `dpl-` header in responses — `dpl=dpl_NFQwf9h...` confirms Vercel deployment.

## X (Twitter) OAuth 2.0 PKCE Flow Analysis

Many Web3 waitlists use X (Twitter) OAuth 2.0 with PKCE as the sole signup method. Unlike email or wallet auth, this is a **hard gate** — no email form, no wallet login, no bypass. Recon confirms the auth surface.

### Flow Reconstruction from Next.js Route Handlers

```
1. GET  /api/auth/x/start
   → 307 redirect to: https://x.com/i/oauth2/authorize?response_type=code
     &client_id=<X_CLIENT_ID>&redirect_uri=https://app.com/api/auth/x/callback
     &scope=tweet.read+users.read&state=<RANDOM>&code_challenge=<PKCE_CHALLENGE>
     &code_challenge_method=S256
   → Sets HttpOnly cookies: jumper_x_oauth_state, jumper_x_oauth_verifier

2. User authorizes on X.com → X redirects back to:
   GET /api/auth/x/callback?code=<AUTH_CODE>&state=<STATE>
   → Backend validates state cookie, exchanges code+verifier with X for tokens
   → Creates session, sets session cookie, redirects to dashboard

3. Errors:
   ?connection=expired  → state mismatch or old code
   ?connection=unavailable  → X server error or code already used
```

### VISUAL: Playwright detects these by clicking the X button and watching navigation AND API responses

```python
async with async_playwright() as p:
    browser = await p.chromium.launch(headless=True, args=['--no-sandbox'])
    page = await browser.new_page()
    
    # Intercept API responses
    api_responses = []
    async def on_response(resp):
        if '/api/' in resp.url:
            api_responses.append((resp.status, resp.url[:100]))
    page.on('response', on_response)
    
    await page.goto('https://waitlist.domain.com/r/REFERRAL', wait_until='networkidle')
    
    # Find and click X auth link
    x_link = await page.query_selector('a[href*="x/start"]')
    if x_link:
        async with page.expect_navigation(timeout=10000):
            await x_link.click()
        
        # Now on X.com — get cookies set by the app
        cookies = await context.cookies()
        app_cookies = {c['name']: c['value'] for c in cookies if 'domain' in c['domain']}
        # Look for: *_oauth_state, *_oauth_verifier
        
        # Parse OAuth params from redirect URL
        from urllib.parse import urlparse, parse_qs
        params = parse_qs(urlparse(page.url).query)
        # params = {
        #   'client_id': ['LURfdUxzdHhoRGpxRFlQNllhWUQ6MTpjaQ'],
        #   'code_challenge': ['7BAenAFHovDX3KNmwNvoFrLeFmDdxOudVZKnZ0MMLgU'],
        #   'state': ['ULyTMXPKgJFIvh_YPND6RcrgGQQCcmaKAMr8OBRAL_g'],
        #   'redirect_uri': ['https://app.com/api/auth/x/callback'],
        # }
```

**Key observations from X.com page:** X.com renders as a SPA — initial page load may return only ~39 bytes. The authorize form loads dynamically. If Sign In fields are not immediately visible, the page is still loading JS.

### Dead-End Verification (for automation)

X OAuth 2.0 PKCE is a **hard gate** for farming:
- Each account needs a unique X (Twitter) account (email + phone verification, captcha)
- X OAuth code exchange happens server-side — you cannot forge codes
- State is tracked via HttpOnly cookie — cannot be stolen via XSS
- PKCE code_verifier is stored server-side in HttpOnly cookie — cannot be pre-computed
- X redirects only to registered OAuth `redirect_uri` — cannot redirect to attacker-controlled URL

```python
# Verify the dead-end: try callback with fake code + valid state
r = requests.get(f"https://app.com/api/auth/x/callback?code=FAKE&state={state_from_cookie}",
    allow_redirects=False)
# → 307 with ?connection=expired or ?connection=unavailable
# State IS validated (different error messages for missing vs invalid params)
```

**Signs that OAuth PKCE is the PROPER gate (no bypass):**
- State parameter validated server-side via HttpOnly cookie
- PKCE code_challenge_method=S256 with verifier in HttpOnly cookie
- Different error messages for missing vs invalid state
- `redirect_uri` locked to a specific path (cannot be manipulated via query params)

## Referral Cookie Analysis

Many Web3 waitlist platforms track referrals via a cookie set on first visit with `?ref=CODE`. The cookie structure often reveals the tracking mechanism:

```python
# Typical referral cookie patterns:
# Base64-encoded JSON (common):
import base64, json
raw = "eyJjb2..."  # from browser cookies
padding = 4 - len(raw) % 4
if padding != 4:
    raw += '=' * padding
decoded = json.loads(base64.b64decode(raw))
# → {"code": "REFERRAL_CODE", "touchId": "uuid", "expiresAt": 1792997528956}

# Fields to document:
#   code: the actual referral code
#   touchId: unique visit ID (anti-sybil — each visit generates a new UUID)
#   expiresAt: epoch ms timestamp when cookie expires
```

**Cookie-based referral tracking flow:**
```
1. User visits ?ref=CODE
2. Frontend sets cookie: referral={code, touchId, expiresAt}
3. User completes signup (X OAuth, wallet, etc.)
4. Backend reads cookie, attributes referral to {code} with {touchId}
5. Cookie is either cleared server-side or used once
6. Same touchId cannot double-count — server tracks used touchIds
```

**Testing referral attribution:**
1. Visit `?ref=YOURCODE` → capture the cookie
2. Try setting the same cookie for a NEW signup → if backend accepts same touchId, you can double-count
3. Try modifying the cookie code to YOURCODE while keeping the same touchId → if backend only validates code, you can redirect attribution
4. Check if referral reflects immediately in prototype/me endpoint: `GET /api/prototype` → `me.referralCode`

## Passwordless OTP Init Rate-Limit Bypass

Some platforms (Privy-backed) rate-limit `/passwordless/init` per IP. Detection:
```python
# First 3-4 calls succeed, then ALL calls return 429 "too_many_requests"
# This includes requests WITH different emails, bodies, user-agents
```

Recovery:
- Retry with exponential backoff (60s × attempt number)
- Space accounts 60-90 seconds apart
- A batch that "failed" with 429 on indices 4-N is usually recoverable — re-run AFTER a 5-minute cooldown, not immediately
- The 429 is per-IP, not per-project. A fresh VPS (different ASN) gets a clean slate.

### Key Pitfalls

- **sb_publishable_ vs eyJ anon key**: The `sb_publishable_*` format is the new Supabase publishable key. It works for REST API reads AND auth/v1/signup. It does NOT work for auth admin endpoints, storage admin, or schema introspection. The old `eyJ...` format (`role: anon`) has the same capabilities but decodes as a JWT.
- **Email rate limit is PROJECT-LEVEL, not per-email**: Once `over_email_send_rate_limit` fires, ALL email-based auth flows (signup, OTP, magic link) fail regardless of domain, IP rotation, or headers. Only waiting resets it.
- **Service_role key NOT in client JS**: The `sb_secret_*` or `eyJ...` service_role key is server-side only and never appears in frontend bundles. Do not waste time searching for it in JS.
- **Empty profiles table ≠ no users**: The Supabase `auth.users` table stores auth identities separately. The `public.profiles` table only exists if the app creates one. An empty profiles table means nobody has triggered the `CREATE PROFILE` flow yet — not that the app has no users.
- **Next.js API routes on same domain**: Supabase-backed Next.js apps often colocate API routes with the frontend (same Vercel deployment). `api.` subdomain returning "DEPLOYMENT_NOT_FOUND" means the API is not a separate Vercel project — probe routes directly on the main domain instead.
- **OPTIONS 204 ≠ the route works with your token**: OPTIONS 204 confirms the file exists at that path. It does NOT mean your session token will work there. Auth middleware may still reject the request.
- **X OAuth PKCE is a hard gate**: If the ONLY signup method is X (Twitter) via OAuth 2.0 PKCE, mass account creation is infeasible without real X accounts. The state/verifier/proof_key are all validated server-side. Document as dead-end, do not waste time trying to bypass.
