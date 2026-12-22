---
name: header-reflection-type-confusion
description: 'Header reflection type confusion cache poisoning: the app reflects request headers into response headers; framework payloads meant to be a safe content type reflect query parameters unescaped, Content-Type set only if absent lets the attacker override it to text/html, and the CDN caches it ignoring Vary; a reflected Refresh header turns 1-click into 0-click stored XSS. Use on Next.js/RSC and CDN-fronted apps.'
---

# HEADER REFLECTION TYPE CONFUSION

Source: https://zhero-web-sec.github.io/research-and-things/re-cache-excessive-reflection-type-confusion-and-0-click-sxss-on-nextjs
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Find request-to-response header reflection behind a CDN.
2. Test overriding semantic headers (Content-Type, Refresh, Location) on framework responses whose safety relies on content type (RSC/flight, JSON, text).
3. Check whether the CDN honors Vary for the reflected headers.
4. Proof ceiling: only your own cache key (unique path/query, cache-buster); prove stored-ness from your second session. Never poison a key other users visit.

## Fix direction
Never reflect headers unescaped, always set Content-Type explicitly, and include reflected headers in cache keys/Vary.
