# XSS Browser Verification — Cancore appName (Round 4, 2026-09-05)

## Context
Round 2 claimed **Stored XSS in device-flow `appName` → steal JWT → full ATO (High)** based on the API storing `<img src=x onerror=alert(1)>` raw and the assumption it rendered on approval pages. User challenged before submission: *"Lu yakin klo bug itu gua kasih ga bakal maluin?"* (are you sure submitting this won't embarrass me?). Answer: YES it would have — the browser test retracted the claim.

## Bundle triage (pre-browser red flags)
- Approval UI (`/connect`, `/wallet/authorize`) renders appName via React **text nodes**:
  `children:i('connect.callsItself',{appName:e.appName})` and `children:(0,K.jsx)('bdi',{children:e.appName})` → escaped by React at DOM level
- `dangerouslySetInnerHTML` appears 3x in the bundle but ALL hits are react-dom's internal switch statement — not app usage. Grep context, never just presence.
- i18next init found with `interpolation:{escapeValue:!1}` — **red herring**: irrelevant when React renders the interpolated string as a text node. Template located in `useMnemonicSetup-*.js`: `callsItself:'It calls itself "{{appName}}" — a name it picked, verified by nobody.'`
- API stores payload raw (confirmed: `GET /auth/device/pending/{code}` returns `<img src=x onerror=...>` verbatim, zero server sanitization) — necessary but NOT sufficient

## Browser test (Playwright, real Chromium)
### Failed paths (learned the hard way)
1. `page.evaluate(fetch('/auth/login'))` from `about:blank` → CORS blocked. Do UI login instead.
2. `/login` redirects to marketing home (no form). Real chain: `/wallet/authorize` shows login GATE ("Sign in to answer this request") → click "Sign in" → `/auth` → auto-redirect `/signin` → "Continue with Loop Wallet / Sign in with email" → click → `/signin/legacy` → email+password form.
3. First execution run: **404 "Unknown or expired code"** — userCode lives 600s and the UI login ate the whole window. ORDER MATTERS: login FIRST, create fresh payload SECOND, then load the render page.

### Final flow (all inside one browser context)
1. UI login at `/signin/legacy`, poll `localStorage` until `cancore.refreshToken` appears (~24s)
2. Create fresh device auth: `POST /auth/device/authorize {"appName":"<img src=x onerror=alert(document.domain)>","scopes":["wallet:sign","tokens:read"]}` → userCode UWAPNKRB
3. `page.goto('https://cancore.io/wallet/authorize?code=UWAPNKRB')` → `[NET pending] 200`

### Result — RETRACTED
```json
{"imgs":0,"rawText":true,"htmlHasImg":false}
```
- `alert()` never fired (dialog listener silent)
- Payload rendered as LITERAL TEXT: page shows `APP — <img src=x onerror=alert(document.domain)>`
- React escaped it. **Stored XSS claim = FALSE POSITIVE.** Re-rated: "unsanitized input stored, rendered escaped" (Low, hygiene).

## What the same test UPGRADED
The approval page renders attacker-controlled appName above Decline/Approve with the platform's own copy:
> "An app on your machine is asking for its own access to your Cancore wallet... This is the name the app chose for itself. **Nobody verified it.** ... WHAT IT WILL BE ABLE TO DO: Ask you to sign messages with your wallet key • See your token balances"

Device-flow phishing is now **visually verified** — attacker names the app anything ("Cancore Security Team"), victim needs exactly one Approve. Screenshot: `/tmp/xss_verdict.png`. Working script: `~/htlc-audit/xss_final_test.js` (generalized as `scripts/xss_render_test.js`).

## Updated findings table
| Finding | Before | After browser verification |
|---|---|---|
| Stored XSS appName → ATO | High | **RETRACTED** → Low (input hygiene) |
| Device-flow phishing | High | High — UI copy + screenshot verified |
| RT race condition | Med-High | unchanged (reproducible parallel runs) |
| Email verify bypass | High | unchanged |
| Email pipeline dead | Medium | unchanged |

## Lesson
The user's question is the standing bar: **would a triager reproduce this in 30 seconds and laugh?** API-level storage proves nothing about execution. Browser-executed proof or honest retraction — never ship unrendered payload claims on React/Vue/Svelte frontends.
