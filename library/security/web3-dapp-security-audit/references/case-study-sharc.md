# Sharc.fun Case Study (Arc Memecoin Launchpad)

**Date:** 2026-08-31  
**Target:** https://sharc.fun  
**Chain:** Arc (Circle-built L1, chain ID 5042)  
**Token:** SHARC (`0xed7e7925D6d1694085fbB2cEA02AE5918960d347`)

## Summary

No critical smart contract vulnerabilities. SHARC token is clean ERC-20 (no mint/owner/pause/setFee/blacklist in bytecode).

Main findings: backend API info disclosure + IDOR+CORS enabling cross-site data theft.

## Findings

### 1. CORS Wildcard + IDOR (HIGH)
- **Endpoint:** `/api/profile/:address`
- **CORS header:** `access-control-allow-origin: *`
- **Impact:** Malicious site can scrape user holdings, trade history, created tokens via browser fetch()
- **Verified:** Profile `0x7c02be...` returns 100 trades, holdings, created tokens without auth

### 2. Trade History Enumeration (MEDIUM-HIGH)
- **Endpoint:** `/api/tokens/{token}/trades?offset=0&limit=100`
- **Impact:** 1829 SHARC trades exposed with trader addresses, USDC amounts, timestamps
- **No pagination limit enforcement**

### 3. Points Leaderboard Full Dump (MEDIUM)
- **Endpoint:** `/api/points`
- **Impact:** 96 wallets with points breakdown, trade counts, rankings — all without auth

### 4. Unauthenticated Points Code Generation (LOW-MEDIUM)
- **Endpoint:** `POST /api/points/code`
- **Issue:** Generates referral code for ANY address without proof of ownership

### 5. Unauthenticated RPC Proxy (LOW-MEDIUM)
- **Endpoint:** `/rpc`
- **Issue:** Proxies arbitrary JSON-RPC to Arc mainnet without auth or rate limiting

### 6. Platform Config Exposure (MEDIUM)
- **Endpoint:** `/api/config`
- **Impact:** Exposes all internal contract addresses (factory, router, feeRouter, burnVault, etc.)

## Smart Contract Analysis

**SHARC Token (`0xed7e...`):**
- Standard ERC-20, all selectors present
- NO mint/owner/pause/blacklist/setFee functions in bytecode
- Total supply: 982M tokens (18 decimals)
- Market cap: ~$4.03M (ATH: $55.48M)

## Remediation

1. Remove CORS wildcard — restrict to `https://sharc.fun`
2. Add auth to `/api/profile/:address`, `/api/points`, `/api/trades`
3. Rate limit `/rpc`
4. Validate address ownership before generating referral codes
5. Remove `/api/config` from public or restrict to admin
