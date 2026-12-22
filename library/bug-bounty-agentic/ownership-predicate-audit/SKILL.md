---
name: ownership-predicate-audit
description: 'Ownership predicate missing on domain+alias lookup, mass assignment from types not validating at runtime, preview-feature SSRF, domain verification scoped tenant vs project. Defensive audit checklist for AI-reviewed code.'
---

# OWNERSHIP PREDICATE AUDIT

Source: https://zeroquarry.com/research/security-vulnerabilities-in-ai-reviewed-code/
Paraphrased defensive checklist; own tenants/accounts only.

## Checklist
- **Ownership predicate**: every lookup by domain/alias/slug must also
  predicate on owner/tenant. Natural-key-only lookup = cross-tenant
  read/write. Test A/B own tenants on alias-addressed endpoints.
- **Mass assignment**: static types do not validate runtime JSON. Extra
  fields (role, owner_id, verified, plan) must be stripped server-side;
  test on own account create/update.
- **Preview SSRF**: link/URL preview fetches attacker URLs server-side;
  block private ranges, redirects to private, non-http schemes; own
  listener proof.
- **Verification scope**: domain verified for a tenant must not silently
  authorize every project under it (or vice versa); own tenant/project
  pair boundary test.
- Fix: ownership predicate in the query, runtime schema allowlists,
  SSRF egress controls, verification bound to exact scope granted.
