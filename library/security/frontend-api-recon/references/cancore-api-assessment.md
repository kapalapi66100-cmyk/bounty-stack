# Cancore.io API Assessment

Target: https://cancore.io / https://api.cancore.io
Date: 2026-09-21

## Findings

### Confirmed Exploitable
- Zero-verification registration returns instant valid JWT with `emailVerified:false`.
- Device auth self-approve yields `cs_...` token with `wallet:sign` scope.
- Public `/config.js` leaks BlockPi RPC key, WalletConnect project ID, PostHog token, backend port.
- `/health` exposes Git SHA, DB latency, Keycloak/Canton URLs.
- Password reset endpoint accepts arbitrary emails and returns `success:true`.
- JWT `allowed-origins` is `["/*"]`, enabling CSRF amplification.

### Not Exploitable / Blocked
- IDOR on orders: cross-user access returns 401/404.
- SQLi via query params: strict integer validation.
- Path traversal: blocked.
- CORS misconfiguration: no `access-control-allow-origin` leakage.
- Admin privilege escalation: 403 on `/admin/*`.

## Key Lessons
- Device auth flows can grant broader scopes than the user's own JWT.
- Public client config is a reliable source of backend infrastructure intelligence.
- Business logic validation can be tested via boundary values even when schema validation is strict.
