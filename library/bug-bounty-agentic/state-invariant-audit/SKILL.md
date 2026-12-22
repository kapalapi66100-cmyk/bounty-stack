---
name: state-invariant-audit
description: 'State-invariant audit — credentials/state that survive redirect, connection reuse, retry, and context change (curl-class bugs: auth headers leaking cross-host on redirect, state bleeding between requests). Covers invariant listing per state carrier, transition testing, and differential proof.'
---

# STATE-INVARIANT AUDIT

Source: https://aisle.com/blog/one-aisle-curl-audit-produced-24-cves-18-ship-today
(one audit, 24 CVEs from broken state invariants). Paraphrased method.

## Core idea

Most auth/state bugs are invariant violations: a credential, flag, or
context that should die at a boundary survives it — redirect to another
host, connection reuse, retry, protocol downgrade, tenant/context switch,
logout, token refresh.

## Checklist

1. **Inventory state carriers**: Authorization headers, cookies, API keys,
   session objects, cached connections, "trusted/internal" flags, tenant
   context, feature-flag context, agent memory.
2. **List invariants per carrier**: where must it stop? Cross-host
   redirect, cross-origin fetch, connection pool reuse by another tenant,
   retry after failure, downgrade https→http, logout/password change,
   account switch.
3. **Transition tests**: own listener + own accounts. Redirect chain
   A→B: which headers arrive at B? Reused connection: does request 2
   inherit request 1's auth/context? Retry: does a failed-auth request
   retry with credentials attached elsewhere?
4. **Differential proof**: same request with/without the transition;
   marker header/token of your own; negative control where the boundary
   is respected (same-host redirect keeps auth, cross-host must strip).
5. **Sibling sweep**: one broken invariant usually has siblings — same
   code path for cookies, custom headers, proxy auth, client certs.

## Severity / fix

Credential leak cross-host: High. Context bleed cross-tenant: Critical.
Fix: strip sensitive state at every trust-boundary transition by default,
allowlist what survives, test transitions in CI.
