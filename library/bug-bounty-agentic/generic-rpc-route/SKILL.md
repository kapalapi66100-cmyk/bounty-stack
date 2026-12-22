---
name: generic-rpc-route
description: 'Generic RPC route reachability — a /$rpc/-style dispatcher exposes methods that have no HTTP mapping, and path prefixes select storage backends/tenants. Covers method enumeration via error differentials, auth-per-method checks, backend-prefix confusion, and own-account proof.'
---

# GENERIC RPC ROUTE

Source: https://bughunters.google.com/blog/breaking-into-googles-gfile-for-100k
Paraphrased method below.

## Core idea

Some services expose a generic RPC dispatcher (e.g. `/$rpc/<Service>/<Method>`)
alongside curated HTTP routes. Methods never meant for HTTP — internal,
admin, cross-tenant, other-backend — may be reachable through the generic
route with weaker or missing per-method authorization. Path prefixes may
also select storage backends, so prefix confusion crosses data boundaries.

## Checklist

1. **Find the dispatcher**: JS bundles, mobile apps, error messages,
   `/$rpc/`, `/rpc/`, `/api/rpc`, gRPC-web/transcoding endpoints.
2. **Method enumeration**: service/method names from client code, protos,
   reflection endpoints, naming conventions. Error differential:
   unknown method vs validation error vs auth error = existence oracle.
   Short deliberate list, low volume.
3. **Per-method auth**: call read/write/admin-shaped methods with no auth,
   then own low-privilege auth. Compare with the curated HTTP route for
   the same operation — generic route weaker = finding.
4. **Prefix/backend confusion**: vary path prefix segments that select
   backend, bucket, tenant, or environment; own data in backend A must
   not be reachable via backend B prefix and vice versa.
5. **Proof**: own accounts/objects A/B, state delta + negative control
   (unknown method, wrong tenant denied on curated route).

## Severity / fix

Unauthenticated internal method or cross-backend data access:
High/Critical. Fix: allowlist methods on the generic route, per-method
authorization identical to curated routes, bind backend selection to
authenticated tenant, disable reflection in production.
