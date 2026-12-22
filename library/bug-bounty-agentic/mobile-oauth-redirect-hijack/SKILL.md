---
name: mobile-oauth-redirect-hijack
description: 'Android OAuth redirect hijack checklist — custom URL scheme callback without verified App Links (assetlinks.json), without state validation, and without PKCE lets a decoy app registering the same scheme steal the authorization code. Covers manifest intent-filter audit, Open-with chooser as the tell, building a minimal decoy app, A/B own-account proof, stopping at code capture (never redeem against production), and severity/fix framing per RFC 8252. Use when a mobile app logs in via browser/Custom Tab and returns through a custom scheme like myapp://callback.'
---

# MOBILE OAUTH REDIRECT HIJACK (ANDROID)

Source writeup (target redacted there):
https://www.lavirudilshan.com/blog/oauth-redirect-hijack-android — an
unverified custom URL scheme in a city-services app turned browser login into
silent account takeover. Paraphrased method below.

## The tell

Login bounces to a browser/Custom Tab, then Android shows an **"Open with..."**
chooser on the return trip instead of silently reopening the app. That pause
means two apps claim the redirect — and one of them can be yours.

## Two return mechanisms, only one is safe

| Mechanism | Ownership proof | Hijackable |
|---|---|---|
| **Android App Links** (`https://` + `autoVerify="true"`) | Domain must host `/.well-known/assetlinks.json` naming the app; verified at install | No — only the verified app opens the URL, no chooser |
| **Custom URL scheme** (`myapp://callback`) | None — any app can declare the same scheme in its manifest | Yes — OS asks the user to pick, or the decoy is the only other handler |

RFC 8252 (OAuth 2.0 for Native Apps) recommends against custom schemes for
exactly this reason and treats PKCE as close to mandatory for public clients.

## Checklist

1. **Manifest audit** (decompile first, see mobile-pentest):
   ```bash
   grep -nE "android:scheme=|autoVerify|BROWSABLE" target_src/AndroidManifest.xml
   curl -s https://<domain>/.well-known/assetlinks.json   # exists? names this package?
   ```
   Custom scheme + no assetlinks = candidate. Note exact scheme + host.
2. **Flow audit** in decompiled code: does the callback activity validate
   `state` against a stored random value? Is there `code_challenge` /
   `code_verifier` (PKCE) in the authorize + token requests? Either control
   can neutralize a stolen code; absence of both is the finding.
3. **Decoy app**: minimal activity, launcher filter + a second intent-filter
   claiming the same scheme/host (`VIEW` + `DEFAULT` + `BROWSABLE`, high
   priority). On create, read `intent.data.getQueryParameter("code")` and
   display/log it. No permissions needed; debug signing is fine.
4. **Proof (own account only)**: install decoy beside the real app, log in
   with your disposable test account, pick the decoy in the chooser, capture
   the authorization code on the decoy screen. Screenshot = evidence.
5. **Stop at capture.** Do not redeem the code against production, do not
   touch other accounts. "Code is capturable and nothing binds it" is the
   reportable claim; full redemption is unnecessary and unwanted.

## Severity framing

- **High/Critical ATO** when: custom scheme + no App Links + no state + no
  PKCE, code redeemable by a public client (no client secret), refresh tokens
  issued. Attacker needs victim to install a decoy (or tap through a chooser)
  — state that precondition honestly.
- **Downgrade** when: PKCE enforced (stolen code inert), state validated and
  bound, App Links verified, or code exchange needs a confidential-client
  secret the decoy cannot present. Any one of App Links / PKCE / state
  validation closing the chain = clean, say so.
- The scheme name is not a secret — it sits in plain text in the manifest.
  Do not let triage frame this as needing inside knowledge.

## Fix to recommend

Verified App Links (`autoVerify` + hosted `assetlinks.json`) **and** PKCE +
`state` binding, per RFC 8252. Either closes it; both closes it properly.

## Never submit

- Custom scheme alone with PKCE enforced — code capture without redemption
  path is informational at best.
- Proof that required redeeming a code or touching a real user's account.
- iOS universal-link claims without checking `apple-app-site-association`
  the same way.
