---
name: immunefi-report-submission
description: Use when filing or drafting an Immunefi report.
---

# Immunefi report submission

Immunefi's app (`bugs.immunefi.com`) is Next.js + **Firebase** auth. There is no public API; drive it with
HTTP calls. A browser is optional — the whole flow works from a shell.

## 1. Auth (Firebase identity toolkit)

The web API key lives in the JS bundle:

```bash
grep -rhoE '"apiKey":"[^"]{30,60}"' /path/to/cached/js/*.js | head -1
```

- Sign in: `POST https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=<KEY>`
  body `{email,password,returnSecureToken:true}` → `idToken` (~1100 chars).
- `accounts:signUp` returning `EMAIL_EXISTS` means an Immunefi account already exists — do **not** register again.
- No known password: `accounts:sendOobCode` `{requestType:"PASSWORD_RESET",email}` → the mail arrives from
  `do-not-reply@auth.bugs.immunefi…` with `https://bugs.immunefi.com/auth-action?mode=resetPassword&oobCode=…`
  (NOT a `/__/auth/action` link — that regex fails). Then `accounts:resetPassword {oobCode,newPassword}`
  returns 200 **without** an idToken; follow with `accounts:signInWithPassword` to get one.
  Read the mail over IMAP; store the new password in a 0600 file, never in chat.

## 2. Site session (CSRF is the trap)

```
GET  /signup                                  -> cookies csrfsecret/csrfpreservesecret
                                              + <meta id="csrfToken" content="…">
POST /api/session-login  {"idToken": <id>}    header: csrftoken: <meta value>
     -> {"success":true,"requiresMFA":false} + cookie `session`
```

- The header is literally `csrftoken` (lowercase, no `X-`). `X-CSRF-Token`/`x-csrf-token` return 403.
- The token is bound to the **cookie jar**: fetch the page with the same opener you will POST with, and
  re-fetch it after any session reset. A stale token returns
  `403 {"error":"This resource is secured against CSRF"}`.
- NextAuth (`/api/auth/*`) only exposes Discord OAuth — it is not the login path for email accounts.
- Cookie `session` alone authenticates later GET/POST calls, but mutations still need the `csrftoken` header.

## 3. Useful reads

- `GET /api/me` → id, username, `identityVerifiedAt`, `requiresAccountVerification`, discord link state.
- `GET /api/projects` → every program with `{id, name, slug}` — this is where the numeric `projectId` comes
  from (e.g. `lido-lend` = 1008). `/api/public/programs` lists slugs but **no ids**.
- `GET /api/report-draft` → drafts; `GET /api/reports` → submitted reports.
- `GET /api/me/report-limit-status` → submission slots.

## 4. Submit flow

```
POST /api/report-draft {"projectId": <id>}     -> draft (requires projectId; 400 otherwise)
PATCH /api/report-draft/<id>                   -> fill fields
POST /api/report-draft/<id>/submit-precheck
POST /api/report-draft/<id>/submit
```

## 5. Hard gate: identity verification

Some programs (e.g. `lido-lend`) refuse draft creation with
`400 {"error":"This program requires account verification before you can submit."}`.

This is **KYC**, not email: Firebase `emailVerified:true` while `/api/me` shows `identityVerifiedAt:null` and
`requiresAccountVerification:true`. Only the account owner can clear it at
`https://bugs.immunefi.com/account-verification` (government ID + selfie).

When blocked: stop, save the paste-ready report + the blocker in the findings dir, and tell the user. Do not
invent a submission, and do not claim a report was filed.

## 6. Pitfalls

- Password reset changes the user's password — say so explicitly afterwards.
- Never print App Passwords / idTokens / the new password; write them to 0600 files and reference the path.
- IMAP body parse: `M.fetch(i,'(BODY.PEEK[])')` can return bytes at `dd[0]` *or* a tuple `(meta, bytes)` —
  pick the longest bytes element or you get `'int' object has no attribute 'decode'`.
- A program with a `Pay to Submit` feature needs credits; check `/api/me/credits` before drafting.
