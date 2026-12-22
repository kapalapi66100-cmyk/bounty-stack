---
name: allowlisted-domain-claimable-path
description: 'Allowlisted domain, claimable path: redirect/token allowlists based on domain fail when the trusted domain hosts user-claimable surfaces (app namespaces, user subdomains, UGC paths, open redirects), so tokens land in attacker-controlled space on an 'allowed' domain. Use on OAuth/account-linking flows with domain allowlists.'
---

# ALLOWLISTED DOMAIN CLAIMABLE PATH

Source: https://ysamm.com/uncategorized/2026/01/16/leaking-fxauth-token.html
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Audit every allowlisted domain for user-claimable sub-surfaces.
2. Test whether token-bearing redirects can target your claimed namespace/path on that domain.
3. Proof ceiling: two of your own accounts; prove account B's token lands in account A's namespace and linking completes. Never touch a third party.

## Fix direction
Allowlist exact redirect URIs, not domains; exclude claimable surfaces from token delivery.
