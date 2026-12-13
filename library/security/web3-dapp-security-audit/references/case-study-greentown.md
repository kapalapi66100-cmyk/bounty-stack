# Case Study: GreenTown.social Security Audit (v4 — 2026-07-16)

## Target Profile
- **Domain**: greentown.social
- **Backend**: api.greentown.social (robintown-backend, Railway Singapore)
- **Realtime**: realtime.greentown.social (Socket.IO)
- **Stack**: Next.js (App Router) + Railway + Cloudflare
- **Auth**: Privy (Twitter OAuth only, no email/sms/passkey)
- **Chain**: Robinhood Chain (4663) — Arbitrum Nitro
- **Users**: 16,842
- **Contracts**: V1 Launchpad (verified), Keys (unverified proxy), AirdropVault (unverified)

## Contract Map (v4 discovery)

| Contract | Address | Verified | Balance | Owner |
|----------|---------|----------|---------|-------|
| V1 Launchpad | 0xE312e68d... | ✅ Yes | 2.35 ETH | 0xd172b6ae (EOA) |
| Keys Proxy | 0x3Ec69457... | N/A (proxy) | 5.72 ETH | 0x86e1dccc (EOA) |
| Keys Impl | 0x14Cb89F3... | ❌ No | 0 | N/A |
| ProxyAdmin | 0x097201f9... | ✅ Yes (ProxyAdmin) | 0 | 0x86e1dccc (EOA) |
| AirdropVault | 0x5fd84259... | ❌ No | 0 | Unknown |

**Key finding**: Two different EOA owners. V1 Launchpad owner ≠ Keys owner. ProxyAdmin owner = Keys owner = same EOA.

## Methodology That Worked

### Phase 1-3: See v2/v3 case study (JS analysis, API probing, database enumeration)

### Phase 4: Deep Contract Source Code Audit (v4 — new)
1. Fetch verified source from Blockscout V2 API
2. Read ALL contract state via keccak256 selectors + eth_call (no web3.py needed)
3. Systematic comparison: buy vs sell, create vs modify, all withdraw variants
4. Check EVERY function's access control, reentrancy guard, and pause checks
5. Verify signature system (5 components: domain separator, nonce, deadline, one-time use, signer recovery)
6. Check curve math by computing marginal prices at different supply levels
7. Analyze proxy patterns: read ERC1967 storage slots directly

### Phase 5: Privy Config Deep Analysis (v4 — new)
1. Query `https://auth.privy.io/api/v1/apps/{APP_ID}` with `privy-app-id` header
2. Check ALL auth methods enabled/disabled
3. Check `allowed_domains` for dev-only entries
4. Cross-reference with actual CORS behavior from API

### Phase 6: Keys Contract Black-Box Analysis (v4 — new)
Since Keys implementation is UNVERIFIED:
1. Extract bytecode and identify all function selectors (JUMPI pattern)
2. Match selectors against known friend.tech function signatures
3. Test `getBuyPrice`, `getSellPrice`, `getBuyPriceAfterFee`, `getSellPriceAfterFee`
4. Compute marginal prices at different supply levels to derive curve formula
5. Check `sharesSupply`, `sharesBalance`, `owner`, `paused`, `feeRate`
6. Read ERC1967 proxy storage slots to find implementation + admin
7. Check if admin is EOA or contract

## Confirmed Vulnerabilities (v4 final)

### HIGH-1: Unverified Keys Implementation — 84 Unknown Functions
- **PoC**: Bytecode analysis shows 93 function selectors, only 9 identified
- **Identified**: `owner()`, `transferOwnership()`, `renounceOwnership()`, `paused()`, `sharesSupply()`, `sharesBalance()`, `getBuyPrice()`, `getSellPrice()`, `getBuyPriceAfterFee()`, `getSellPriceAfterFee()`, `protocolFeeDestination()`, `setFeeDestination()`
- **Unknown**: 84 functions — could include backdoor withdraw, hidden fee extraction, admin drains
- **Balance**: 5.72 ETH at risk, UNAUDITABLE without source
- **Blockscout**: `is_verified: false` for 0x14Cb89F3...

### HIGH-2: EOA-Controlled ProxyAdmin Can Drain Keys Contract
- **PoC**: `eth_getStorageAt(Keys, ERC1967_ADMIN_SLOT)` = `0x097201f9...` (ProxyAdmin contract)
- ProxyAdmin `owner()` = `0x86e1dccc...` (EOA)
- Admin can call `upgrade(proxy, maliciousImpl)` → drain 5.72 ETH
- Same EOA owns both Keys contract AND ProxyAdmin

### MEDIUM-1: Mass User Data Extraction (No Auth, No Rate Limit)
- **PoC**: 10,000 trades + 128 wallets + 30 Twitter handles in 31 seconds
- API rate limit: 300 req/min (allows full enumeration in ~56 min)
- Leaderboard returns: `username`, `displayName`, `address`, `priceEth`, `supply`, `holdersCount`, `followersCount`, `pointsBalance`

### MEDIUM-2: localhost:3000 in Privy allowed_domains AND API CORS
- **PoC (v4 corrected)**: API DOES return `access-control-allow-origin: http://localhost:3000` + `access-control-allow-credentials: true` when Origin is localhost:3000
- **v3 incorrectly said CORS was properly configured** — v4 re-test proved it IS reflected
- Attack chain: malware/browser extension on dev machine → JS on localhost:3000 → Privy auth → full API access
- **Risk**: LOW in production, HIGH for developer machines

### MEDIUM-3: Creator Insider Advantage (No Lock Period)
- **PoC**: V1 source `_launchToken`: `if (buyValue != 0) { _buy(token, msg.sender, msg.sender, msg.sender, buyValue, minTokensOut); }`
- Creator buys in same tx at curve floor, can sell immediately
- No vesting, no lock period, no cooldown

### MEDIUM-4: Two EOA Owners, 8.07 ETH Total
- V1 owner: `0xd172b6ae` (2.35 ETH)
- Keys owner: `0x86e1dccc` (5.72 ETH via ProxyAdmin)
- Single key compromise = total loss for that contract

### LOW-1: AirdropVault Unverifiable
- 0 ETH currently, but unauditable

### LOW-2: Token Name Impersonation
- Users can create tokens named "GreenTown", "Robinhood"

## What Was NOT a Bug (v4 — comprehensive honest assessment)

| Claim | Why NOT a Bug |
|-------|---------------|
| sell() bypass buysPaused | **BY DESIGN** — V1 & V3 consistent. Trading halt = stop new buys, allow exits |
| Privy App ID / WC Project ID | **Public by design** — client-side JS |
| Launch fee bypassable | **NOT bypassable** — `require(msg.value >= launchFee)` on all paths |
| Signature replay | **Protected** — EIP-712 + nonce + deadline + chainId + one-time use |
| Self-referral | **Blocked** — `referrer != user` check |
| withdrawTreasuryFees no onlyOwner | **SAFE** — sends to fixed `treasury` address, not msg.sender |
| Sell price = 0 at supply = 0 | **Correct** — can't sell what doesn't exist yet |
| authorizedSigner = 0 | **FALSE** — signer is `0xa4cc9064...` (active) |
| Keys contract 5.72 ETH with 0 txs | **Direct ETH deposit** — not stolen funds |
| Curve math precision loss | **No division-before-multiplication found** in V1 source |

## Contract State (v4 — verified with correct selectors)

```
V1 Launchpad (0xE312...):
  owner:           0xd172b6aea910bad0c35fdb3495dd0650f9f8017c
  authorizedSigner: 0xa4cc90640699ea314d80fc540f47d6b3b32fd5f8
  treasury:        0xd172b6aea910bad0c35fdb3495dd0650f9f8017c
  launchFee:       0.002674 ETH
  virtualEthSeed:  2.910000 ETH
  tradeFeeBps:     100 (1.00%)
  buysPaused:      false
  balance:         2.346416 ETH

Keys Proxy (0x3Ec6...):
  owner:           0x86e1dccc1187766b964e76891aab0ab68f972c77
  protocolFeeDest: 0x86e1dccc1187766b964e76891aab0ab68f972c77
  paused:          false
  balance:         5.721543 ETH
  impl (slot):     0x14cb89f3c6951b53b55a75db951300cfb056d62a
  admin (slot):    0x097201f93b9505e7e621848af8b8bc3dbc682836

ProxyAdmin (0x0972...):
  owner:           0x86e1dccc1187766b964e76891aab0ab68f972c77 (EOA)
  verified:        true (standard OZ ProxyAdmin)
```

## Privy Config (v4 — verified)

```
App ID:           cmrg3tc55005q0cl78wtlpxl7
Name:             Robintown
twitter_oauth:    true (ONLY auth method)
email_auth:       false
sms_auth:         false
guest_auth:       false
wallet_auth:      false
captcha:          NOT CONFIGURED
merge_accounts:   true (but email_auth=false, so not directly exploitable)
allowed_domains:  localhost:3000, greentown.social, robintown.xyz
WC Project ID:    a15b0e79db771e7590112258e7d5cf54
```

## Keys Contract Curve Math (v4 — derived from on-chain reads)

```
Marginal prices at different supply levels (1 key):
  supply=0:  0.000079 ETH (buy) / 0.000000 ETH (sell - no supply)
  supply=1:  0.000177 ETH
  supply=2:  0.000315 ETH
  supply=3:  0.000492 ETH
  supply=4:  0.000709 ETH

Ratios: 1.00, 2.25, 4.00, 6.25, 9.00 = (i+1)² pattern
Formula: price_at_supply(i) = C × (i+1)² where C = 78771654512446 wei

Total cost for N keys: sum from i=0 to N-1 of C×(i+1)²
  1 key:  0.000087 ETH (after fee)
  10 keys: 0.010939 ETH (after fee)
  50 keys: 0.986172 ETH (after fee)
  100 keys: 7.550362 ETH (after fee)
```

## Key Lessons (v4 additions)

### Lesson 5: Read ERC1967 Storage Slots Directly
Proxy contracts store implementation + admin in well-known ERC1967 slots:
- `IMPLEMENTATION_SLOT = 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc`
- `ADMIN_SLOT = 0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103`

Use `eth_getStorageAt(proxy, slot, "latest")` — more reliable than calling `implementation()` or `admin()` functions (which may not exist or be routed differently via delegatecall).

### Lesson 6: Verify CORS Claims With Actual Requests
v3 said CORS was properly configured (localhost NOT reflected). v4 re-test proved it IS reflected:
```
curl -sk "https://api.greentown.social/api/trades?limit=1" \
  -H "Origin: http://localhost:3000"
→ access-control-allow-origin: http://localhost:3000
→ access-control-allow-credentials: true
```
**Takeaway:** CORS behavior can change between sessions (backend redeploy, middleware update). Always re-verify, never trust prior session's findings.

### Lesson 7: Black-Box Proxy Analysis Works
When implementation is unverified:
1. Extract bytecode → find JUMPI patterns → enumerate all function selectors
2. Match against known function signatures (friend.tv, OpenZeppelin, ERC20)
3. Test each known selector with `eth_call` — non-zero response = function exists
4. Read proxy storage slots directly for impl + admin addresses
5. Check if admin is EOA or contract → determines upgrade risk
6. 93 selectors with only 9 identified = massive unauditable surface

### Lesson 8: Check ProxyAdmin Owner Separately
The proxy admin is often a SEPARATE contract with its OWN owner:
- Keys `owner()` = `0x86e1dccc...` (contract-level owner)
- ProxyAdmin `owner()` = `0x86e1dccc...` (upgrade authority)
- These CAN be different addresses — always check both
- If ProxyAdmin owner is EOA → can upgrade + drain all proxy funds

### Lesson 9: Curve Math Derivation From On-Chain Reads
You can derive bonding curve formulas without source code:
1. Call `getBuyPrice(subject, 1)` through `getBuyPrice(subject, 100)` 
2. Compute marginal prices: `total(N) - total(N-1)`
3. Check ratios: if 1.00, 2.25, 4.00, 6.25, 9.00 → quadratic (i+1)² pattern
4. Verify formula by computing expected values and comparing to actual
5. Use formula to check for edge cases (supply=0 sell, precision loss at low values)

### Lesson 10: 0 Transactions ≠ 0 Risk
Keys contract has 5.72 ETH but 0 transactions, 0 events, 0 token transfers:
- ETH likely sent directly (plain transfer or selfdestruct)
- The funds are REAL and at risk via proxy upgrade
- Lack of activity doesn't mean the contract is unused — it means the feature hasn't launched yet but already holds funds

### Lesson 11: Multiple Contract Owners = Multiple Attack Surfaces
Two different EOAs control different contracts:
- V1 Launchpad: 0xd172b6ae (2.35 ETH)
- Keys + ProxyAdmin: 0x86e1dccc (5.72 ETH)
- Compromise of EITHER key loses that contract's funds
- Both need to migrate to multisig independently
