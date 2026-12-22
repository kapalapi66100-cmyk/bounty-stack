---
name: header-smuggling-differential
description: 'Header smuggling via parser differentials — front-end and back-end disagree on CR/LF handling, dot-peeling, whitespace, or duplicate headers, letting attacker headers/identities be spoofed past the edge. Covers differential probing with own accounts, identity header trust, and safe proof without impersonating real users.'
---

# HEADER SMUGGLING — PARSER DIFFERENTIALS

Source: https://sec-consult.com/blog/detail/from-anyoneicloudcom-spoofing-arbitrary-apple-icloud-identities/
Paraphrased method below.

## Core idea

Two parsers in series (CDN/WAF → origin, proxy → app, gateway → service)
disagree on what a header is: bare CR treated as line ending by one and
data by the other, dots peeled/normalized in host or header names,
whitespace trimming, duplicate-header merge order. The attacker writes
one request; each layer reads a different one — smuggled headers,
spoofed identity headers, or split requests result.

## Checklist

1. **Map the layers**: CDN, WAF, load balancer, reverse proxy, app
   framework — response headers, error pages, timing.
2. **Differential probes** (own account, benign markers): CR-only line
   endings, LF in values, leading/trailing spaces/tabs, duplicate
   headers with different values, dot/underscore variants of identity
   headers (`X-User-Id`, `X-Forwarded-User`, internal auth headers),
   header name case/underscore normalization.
3. **Identity trust test**: does the origin trust an identity header the
   edge was supposed to strip/set? Spoof your own second account's ID
   as the marker; never a real user.
4. **Split/smuggle ceiling**: prove parser disagreement with marker
   headers reaching the app (echo/debug endpoint or observable
   behaviour). No request-splitting against shared production queues.
5. **Sibling sweep**: same differential in cookies, host routing,
   method override headers, content-length/transfer-encoding pairs
   (see infra-misconfig-weaponization for Wasabi-style overrides).

## Severity / fix

Identity spoofing past the edge: High/Critical. Fix: single strict
parser, strip identity/internal headers at the edge unconditionally,
reject bare CR and ambiguous duplicates, normalize once and forward
only the normalized form.
