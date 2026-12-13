---
name: subdomain-takeover-verification
description: Use for subdomain takeover verification and severity.
version: 1.0.0
author: hermes-curator
license: MIT
metadata:
  hermes:
    tags: [subdomain, takeover, recon, severity, cors, oauth]
    related_skills: [subdomain-takeover-hunt, web2-recon, security-arsenal]
---

# Subdomain takeover verification

## When to Use

A subdomain points at a third-party provider and returns a provider-specific
"not found" page, or a scanner flagged a takeover. Use this before writing the
report or assigning severity.

## Procedure

1. **Resolve the record.** `dig +short HOST CNAME`, then `A`/`AAAA`. A CNAME to a
   third-party shared namespace is the candidate; a Cloudflare/CloudFront A record
   is not. Check wildcard DNS by resolving two random labels first — wildcard
   answers make every name look alive.
2. **Fingerprint the provider.** Run Nuclei takeover templates against every live
   host: `nuclei -l live.txt -t http/takeovers/ -rate-limit 10 -silent`. Also read
   the raw body and the provider links in it: many scanners key on one exact string
   that can change. "Site Not Found" is NOT unique to Cloudflare Pages — Firebase
   Hosting serves the same title and links to `firebase.google.com/docs/hosting`;
   a similarly named `<name>.pages.dev` project is unrelated unless the DNS path
   actually points at it. Identify the provider first, then match the DNS path to
   that provider. Instapage serves `Pageserver 404`; that identifies the provider
   but still does not prove the domain is unbound.
3. **Test claimability, not just the page.** Check certificate transparency for
   recurring renewals (an actively renewed cert means the owner still holds the
   domain), and look for TXT/CAA verification records. A matching error page alone
   is a candidate, not a finding.
4. **Build the impact chain before rating severity.** Check four places: API CORS
   allowlist (does the hostile origin get `ACAO` + `ACAC: true`?), cookie `Domain`
   scope (host-only vs parent), OAuth/SAML `redirect_uri` or entity-ID allowlists,
   and email SPF/DKIM/DMARC includes. Without at least one trust link, the impact
   is phishing/brand only.
5. **Confirm with authorization.** Only attempt an actual claim when the engagement
   explicitly allows it. If allowed, serve a benign static proof page (no forms, no
   scripts), re-fetch over HTTPS, screenshot, then release the resource.
6. **Report with exact evidence and fix.** Include the DNS path, the fingerprint,
   the scanner line, the chain (or its absence), and remediation: remove the
   dangling record or re-bind a real site, and never add the hostname to CORS,
   OAuth or cookie scope while unmanaged.

## Pitfalls

- A matching provider error page is a candidate, not a finding — active certificate renewals or an existing provider account usually mean the resource is still claimed.
- A provider 404 can mean an unclaimed resource OR a claimed-but-unpublished site. Keep both as `candidate` until the provider account/TXT/certificate state proves the resource is unbound; do not use the 404 title alone.
- `Site Not Found` is a shared title (Cloudflare Pages and Firebase Hosting both use it). Check the provider documentation link in the body and the application's own config (for example a Firebase `authDomain` in the site bundle) before calling a takeover; the wrong-provider fingerprint is a known false positive.
- Rate the chain, not the hostname — without CORS/cookie/OAuth/email trust, call it high at most, never critical.
- Do not report a readable cross-account object as BOLA when the collection endpoint is explicitly public — read the endpoint description before calling it a bug.
- Do not stop at the first fingerprint hit; enumerate a large wordlist and diff against wildcard responses before concluding the host set is complete.

## Support files

- `references/severity-chain.md` — decision table for high vs critical.
- `scripts/takeover_triage.sh` — deterministic DNS/fingerprint/chain probe for one host.
