---
name: dustswap-security-audit-2026-09-26
description: "Dustswap dApp security audit — CORS localhost reflection, public RPC proxy, public quest endpoints, auth provider detection"
date: 2026-09-26
target: app.dustswap.wtf
tags: [cors, rpc-proxy, nextjs, dapp-audit]
---

# Dustswap dApp Security Audit — Case Study

## Target
`https://app.dustswap.wtf` — Next.js wallet-swap dApp

## Tech Stack
- Frontend: Next.js (React)
- Auth providers detected: Privy, Magic, WalletConnect, SIWE, Wagmi
- Backend: Next.js API routes (app router)
- Hosting: Cloudflare

## Key Findings

### 1. CORS localhost Reflection — MEDIUM-HIGH
```
access-control-allow-origin: http://localhost:3000
access-control-allow-credentials: false
```
- Verified across multiple API endpoints (`/api/config`, `/api/health`, `/api/user`)
- **Without credentials flag**: lower risk than wildcard+creds, but still misconfiguration
- Any local app on port 3000 can read API responses
- Remediation: remove `localhost:3000` from CORS whitelist in production

### 2. Public RPC Proxy — MEDIUM
- 37 RPC URLs exposed in client JS (Thirdweb, Avalanche, Filecoin)
- Tested 5 endpoints — all accept arbitrary `eth_call` (200 OK)
- Risks: cost-shifting, data harvesting, potential DoS
- Recommendation: restrict RPC proxy to authenticated users or add rate limits

### 3. Public Quest Endpoints — LOW-MEDIUM
```
GET /api/quests → 200 OK (public campaign data, no user-specific fields)
```
- No rate limiting detected
- No sensitive user data returned (linkedAccounts empty)
- Flag as LOW-MEDIUM: information disclosure + scraping risk

### 4. WalletConnect Project ID — INFORMATIONAL
- ID `34357d3c125c2bcf2ce2bc3309d98715` exposed in JS
- **Public by design** — not a vulnerability
- Needed for WalletConnect client initialization

### 5. Sensitive File Exposure — NONE
- `/.env`, `/.git/config`, `package.json` all return SPA HTML (Next.js fallback)
- Next.js properly protects static files from direct access

## Auth Flow Assessment
- No Privy App ID found in client code
- No Magic/WalletConnect secrets exposed
- Neynar API key server-side only (returns "not configured" error)
- No auth bypass possible on tested endpoints

## Recommendations for Developer
1. Remove `localhost:3000` from CORS whitelist in production
2. Add rate limiting to `/api/quests` and similar public endpoints
3. Consider restricting RPC proxy to authenticated users
4. Monitor RPC costs — public proxy may be abused

## User Safety Verdict
**Safe for wallet connection.** No phishing indicators, no auth flow vulnerabilities, no smart contract red flags from frontend analysis. Standard dApp risk profile.

## Lessons Captured (skill updates)
- CORS without credentials flag = MEDIUM (not HIGH/CRITICAL) — added to skill
- Public quest/reward endpoints pattern — added to skill under Points/Referral section
- Next.js sensitive file auto-protection via SPA fallback — common pattern to note
