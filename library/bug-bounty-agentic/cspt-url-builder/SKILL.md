---
name: cspt-url-builder
description: 'Client-Side Path Traversal (CSPT): front-end builds API URLs by concatenating query-string values without validation, so ../ segments plus encoded ? and & collapse the request onto a different authenticated endpoint (arbitrary PUT/DELETE with the victim session), chained to email change + password reset. Includes the prototype-chain lookup gate: plain-object truthy checks (if (obj[key])) accept inherited keys like __proto__/toString as valid OTP/session codes. Own-account A/B proof, negative controls, severity framing.'
---

# CSPT — CLIENT-SIDE PATH TRAVERSAL + PROTOTYPE LOOKUP GATE

Source: https://whoareme.com/blog/cspt-account-takeover-2fa-bypass/
($15k chain; paraphrased).

## CSPT pattern
- Page reads params (`teamId`, `inviteId`, `method`) from the query string
  and concatenates them into an API path with no allowlist or separator
  check. Browser URL normalisation collapses `../` after concatenation.
- Encoded `%3f`/`%26` survive the first parse as literal text, then become
  `?`/`&` separators on the second parse when the request is issued.
  Trailing path fragments park in an ignored filler parameter.
- Method often comes from a front-end token (`method=1` PUT, `method=2`
  DELETE): one builder can yield arbitrary PUT and DELETE.
- Chain: PUT to profile endpoint rewrites email -> password reset -> ATO.
  Query-string params accepted as patch body widen the reachable endpoints.

## Checklist
1. In JS bundles, grep URL builders fed by `URLSearchParams`/location.
2. Own account: baseline request, then traversal variant aimed at a benign
   own-object endpoint; observe the collapsed path in the network tab.
3. Negative control: plain ID hits the intended endpoint; traversal with a
   nonexistent target 404s differently.
4. Proof ceiling: state change on your own account only (own email/profile).
   Never aim the builder at another user's object.

## Prototype-chain lookup gate (same writeup)
- `if (pendingCodes[code])` on a plain object walks the prototype chain:
  inherited keys (`__proto__`, `toString`, `constructor`) resolve truthy,
  so any of them passes an OTP/session/feature-flag gate. Not pollution —
  nothing is mutated; it is a read-side lookup flaw.
- `in`, `Reflect.has`, and `!== undefined` do not fix it. Fixes:
  `Object.hasOwn`, null-prototype object, or `Map`.
- Test on your own account's 2FA/session gate with inherited-key values;
  control: random wrong code still rejected.

Cross-reference: **hunt-prototype-pollution** (write-side, different bug),
**profile-update-idor**, **login-stage2-bypass**.
