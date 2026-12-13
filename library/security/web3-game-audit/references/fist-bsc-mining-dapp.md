# FIST — BSC Mining Clicker dApp Pattern

**Platform:** fist.cx  
**Chain:** BSC (chainId 0x38)  
**Token contract:** 0xc9882def23bc42d53895b8361d0b1edc7570bc6a  
**Decimals:** 6  
**Observed:** 2026-09-09  

## Auth Flow

1. User opens dApp in TokenPocket/Web3 browser.
2. App checks `localStorage.pos_token`. If empty → shows auth shell.
3. Wallet switch to BSC via `wallet_switchEthereumChain` / `wallet_addEthereumChain`.
4. `eth_requestAccounts` → gets address.
5. Backend call `/Login/register_state` with address → returns `register_state` (1 = registered).
6. Backend call `/Put/get_data` → returns server nonce (`data.sign`).
7. Wallet `personal_sign(nonce, address)` → signature.
8. Post to `/Login/doLogin` (registered) or `/Login/register` (new, with `tjr_address` from `localStorage.pending_referrer`).
9. Response stores `pos_token` in localStorage + `wallet_address`.
10. All subsequent API calls send `Authorization: Bearer <pos_token>`.

**Key insight:** Token is a simple bearer token in localStorage. No expiry visible in client code. Account-change detection resets session.

## Mining / Claim Flow

1. User clicks "Start Mining" → app calls `/Game/my_mine` to load mine state.
2. Claim flow triggers `FistClaimGas.claim()`:
   - POST `/Game/mine_claim_quote` with `device_fp` → returns `grade`, `fee` (BNB), `receiver`, `confirmations`.
   - Shows confirm modal: "本次领取需额外支付 X BNB 领取手续费".
   - Wallet `eth_sendTransaction` pays `fee` BNB to `receiver`.
   - Polls receipt until `confirmations` reached.
   - POST `/Game/mine_income` with `{hash, device_fp}` → credits mining output.
3. Pending claim hash persisted in `localStorage.fist_pending_claim_fee` for replay if page closes.

## Withdraw Flow

- POST `/Withdrawal/withdrawal` with `{num: amount}` → requires authenticated token.
- Pre-check: GET `/Index/index` → validates withdrawable balance against `user.price` and `user.points`.

## Key API Endpoints

```
POST /Login/register_state      — check if address registered
POST /Login/doLogin             — login with signature
POST /Login/register            — register new user + ref
POST /Put/get_data              — get server nonce for sign
GET  /Index/index               — user balance, config
GET  /Index/config_set          — token contract, receiver, decimals
POST /Game/my_mine              — mine state
POST /Game/mine_claim_quote     — claim fee config
POST /Game/mine_income          — submit paid claim
POST /Withdrawal/withdrawal     — withdraw FIST
POST /Recharge/recharge         — deposit FIST (transfer to contract)
POST /Index/tj_income_list      — promotion income list
POST /Index/ss_income_list      — burn income list
```

## Critical Constraints for Automation

- **Cannot execute from terminal alone.** All mining/withdraw actions require:
  - Valid `pos_token` (from prior login)
  - Live wallet provider with `eth_requestAccounts`
  - `personal_sign` for auth
  - `eth_sendTransaction` for claim fee
- **Terminal can only read public endpoints** that do not require token. Authenticated endpoints return `{"code":1003,"msg":"Token cannot be empty"}`.

## Automation Paths

### Option A: Playwright Browser Bot (H8)
- Inject wallet extension / use TokenPocket WebView
- Navigate to `fist.cx`
- Click connect, approve wallet actions
- Click Start Mining
- Handle claim flow: approve BNB fee in wallet popup
- Wait for confirmations
- Withdraw when >= 20 FIST

### Option B: Session Replay with Saved Token
- If operator has valid `pos_token` + saved wallet:
  - Direct POST to authenticated endpoints with `Authorization` header
  - Still need wallet for claim fee tx
  - Device fingerprint (`device_fp`) must match stored seed or be freshly generated

### Option C: Smart Contract Direct
- Token is a standard BEP-20 (`a9059cbb` transfer, `70a08231` balanceOf)
- Recharge is just token transfer to `tokenContract` with receiver in data
- Withdraw is backend-only; no on-chain withdraw endpoint visible in client

## Pitfalls

- **Mandatory BNB claim fee:** Every claim requires on-chain BNB payment. Not optional. Bot must handle wallet confirmation.
- **Device fingerprint:** `device_fp` is SHA-256 of seed+UA+platform+language+TZ+screen+DPR+cores+touchPoints. Stored in `localStorage.fist_claim_device_seed_v1`. Must persist per-wallet.
- **Pending claim replay:** If page closes mid-claim, hash is saved. Next launch replays same hash if receiver+fee unchanged.
- **LocalStorage schema versioning:** `fist_auth_schema` = `20260817-core-v5`. Mismatch clears `pos_token`, `pos_user`, `wallet_address`.
- **Free SOCKS5 proxies die fast:** If automating from VPS, rotate proxies. Use 3+ backups.
