---
name: client-side-auth-forge
description: 'Client-side authentication bypass: authorization enforced only by SPA guards and browser storage while the API behind it checks nothing; forge the storage/response shape (token presence, loggedIn flag, is_active) so the UI opens every module and calls the API for you. Report as one systemic finding, not per-endpoint duplicates. Use on SPAs with localStorage/sessionStorage auth state.'
---

# CLIENT SIDE AUTH FORGE

Source: https://kuldeep.io/posts/client-side-authentication-bypass/
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Extract endpoints from JS bundles; call them with no token at all first.
2. Read the guard function: what exactly does it check (token presence, expiry, flag, response field)?
3. Forge that storage/response shape in your own browser; see which modules and API calls unlock.
4. Proof ceiling: CRUD only on canary objects in your own tenant; compare unauthenticated vs forged vs legitimate account as controls.
5. Frame the report systemically: auth only in client, full CRUD impact, one finding.

## Fix direction
Enforce authentication and authorization server-side on every API route; client guards are UX, not security.
