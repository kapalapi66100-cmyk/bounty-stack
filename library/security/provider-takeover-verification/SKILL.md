---
name: provider-takeover-verification
description: Use when verifying subdomain takeover candidates.
version: 1.0.0
author: curator
license: MIT
metadata:
  tags: [security, recon, subdomain, takeover, verification]
  related_skills:
    - subdomain-takeover-hunt
    - triage-validation
---

# Provider Takeover Verification

Rules for deciding whether a provider fingerprint is a confirmed takeover or only a candidate.

## When to Use

- A scanner reports a takeover candidate but no claim has been attempted.
- The service is provider-controlled (Framer, GitHub Pages, Netlify, S3) and the error page alone cannot prove claimability.
- The operator asks whether a finding is real, confirmed, or critical.

## Procedure

1. Fingerprint: resolve the CNAME, read HTTP headers and body, and match the provider error with an automated takeover scanner plus one manual check.
2. Separate fingerprint from claim. A scanner `high` hit proves an unbound resource, NOT that an attacker can bind it. Keep status `candidate` until step 4.
3. Check blast radius before severity: test the parent's CORS allowlist, OAuth `redirect_uri` registrations, and cookie `Domain` scope for the subdomain.
4. Attempt an end-to-end claim only with an account the provider accepts. If signup is blocked, stop and request a real account — do not cycle disposable inboxes.
5. For the PoC, serve a benign static page with no form and no script, fetch the URL, then release the domain again. Report the exact response and the account role used.
6. Rate critical only when a trust chain exists (CORS/OAuth/cookie/credential). Without one, report high.

## Pitfalls

- A provider can deliver the activation email yet reject account creation at its signup API (Framer: `POST /auth/v3/signup` → 403 `Access denied by policy`). The UI text hides the API reason — intercept the response before diagnosing DNS.
- Renewed TLS certificates do not prove a site is bound to the provider; they can be issued automatically for a parked CNAME.
- Never register provider resources without explicit authorization; use the operator's own domain and account.
- Do not upgrade severity because a scanner label says `high` — confirm the trust chain first.

## References

- `references/framer.md` — Framer fingerprint, signup-policy block, and magic-link flow notes.
- `references/instapage.md` — Instapage `secure.pageserve.co` fingerprint, `Pageserver 404` limits, authenticated domain API, and claimability rules.
