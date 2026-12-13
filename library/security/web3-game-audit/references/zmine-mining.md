# ZMINE — Zcash Stake-Weighted Mining (zmine.si)

**App:** https://zmine.si/app/mine — Next.js (/_next/static/chunks/*.js), gateway `https://zmine.si/api/v1`
**Chain:** Zcash-weighted; token `$MINE` (210M supply, 100% mined), boost with ZEC, trade MINE/ZEC.
**Auth:** Login Key `LK-XXXXX-XXXXX-XXXXX-XXXXX-XXXXX-XXXXX` (6 groups). No wallet connect.
**Observed:** 2026-10-13 — Hivera01 Z858WF5H, 1,423M MINE balance.

## Auth Flow (LK + optional TOTP)
```bash
POST /api/v1/auth/login  {"loginKey":"LK-..."} → Set-Cookie: zmine_session=xxx; OR {"requiresTotp":true,"challenge":"eyJ..."}
# if TOTP enabled:
POST /api/v1/auth/2fa     {"challenge":"eyJ...","code":"502582"} → Set-Cookie: zmine_session=xxx
# else: session cookie is immediate, no 2FA step
GET  /api/v1/mining/overview  -H "Cookie: zmine_session=xxx" → {session:{active, exp}, hashpower, balances}
```
- Session cookie is bearer — store in `~/zmine-bot/.session` (chmod 600) + `.env` `ZMINE_LK` (never log LK full, mask `LK-KQ3HT...`).
- TOTP challenge is JWT; 2FA codes are TOTP 30s window (tested 502582).
- JS discovery: `fetch(\`/api/v1${s}\`)` pattern in chunks `0dqy8-*.js`, `3sd1lg5*.js` — grep `fetch.*api/v1` + `auth/login` + `mining/`.

## Mining Model
- **Free session 24h** — `POST /api/v1/mining/activate` → `session active=true exp=+24h`. Must reactivate after expiry (`canActivate` flag).
- Epoch ~5-10 min → `GET /api/v1/mining/rewards?limit=30` returns per-epoch rewards (+42-45M MINE each), `GET /api/v1/mining/info` streak/act/total.
- Balances: `MINE available` (credited each epoch), `ZEC 0` unless deposited to reserve address for boost.
- Hashpower observed: 72,420 MH (base 1000 + MIND 60k + social 10k, multiplier 102%, share ~0.64-0.78%, proj ~6.1B/day).
- Growth: 197M → 1,423M in ~5h (≈42M/epoch).

## Automation Pattern (~/zmine-bot/)
```
~/zmine-bot/
  .env       # ZMINE_LK=LK-... (600), API_BASE
  .session   # zmine_session value (600)
  .state.json# {lastRewardAt, lastCheck, mineBal}
  bot.py --interval 300  # poll every 5 min: overview → info → rewards, auto-activate if expiring
```
- `bot.py --once` for manual check; PM2 `zmine` interval 300s, `pm2 save`.
- Notify: log `NEW REWARD at 2026-10-13T21:00:08.348Z +42,404,902`; optional Telegram `send_tg()` no-op by default.
- Pitfall: reserve address `target_zats 62M` can stay syncing/pending failed — does not block free mining.

## When Asked "Mining doang"
- Means free daily session mining only — no ZEC deposit, no trading. Answer: session status, hashpower, projected/day, next expiry, bot interval.
- If user provides LK, immediately test `POST /auth/login` and report `active/canActivate/exp` + balances; then offer `~/zmine-bot` auto-activate cron 16:18 WIB (5 min after expiry).
