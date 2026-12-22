---
name: cache-poisoning-gadget
description: 'Unkeyed cookie reflection + anonymous cache poisoning + CSP strict-dynamic gadget hijack — input reflected into a cached response (cookie/param not in cache key) served to anonymous victims, then a gadget already trusted by strict-dynamic executes attacker content; polyglot image delegates (JXL/PS) as delivery. Covers cache-key auditing, poison proof on own paths, and gadget inventory.'
---

# CACHE POISONING + CSP GADGET HIJACK

Source: https://www.slcyber.io/research/a-jpeg-a-race-and-a-ghost-breaking-discourses-image-pipeline
Paraphrased method below.

## Core chain

1. **Unkeyed input reflection**: a cookie/header/parameter is reflected
   into the response but excluded from the cache key.
2. **Anonymous cache poisoning**: attacker primes the cache with the
   reflected payload; anonymous victims receive it from cache.
3. **CSP strict-dynamic gadget**: page CSP trusts scripts loaded by
   trusted scripts; a gadget/selector in an already-trusted bundle can
   be hijacked to load/execute attacker content, so the poisoned
   reflection does not need inline script.
4. **Polyglot delivery**: image pipeline delegates (JXL/PS/EPS) can turn
   an uploaded polyglot into the stored payload the gadget loads.

## Checklist

- Cache-key audit: vary one input at a time (cookies, headers, params),
  check reflection + `X-Cache`/Age behaviour on your own path/URL.
- Poison proof ceiling: your own unlisted path or cache-buster you
  control; verify second clean request serves poisoned response; let it
  expire/purge. Never poison a URL real users visit.
- Gadget inventory: trusted bundles under strict-dynamic — script
  loaders, selector-based injectors, JSONP-ish callbacks, template
  compilers. Which attacker-controlled string reaches them?
- Image pipeline: which delegates process uploads (see
  upload-interpreter-delegate); polyglot that is valid image + valid
  script/text for the gadget.

## Severity / fix

Anonymous stored XSS via cache: High/Critical by audience. Fix: include
reflected inputs in cache key or stop reflecting, `Vary` correctly,
no-store on personalized responses, audit strict-dynamic gadgets,
strip/re-encode uploads.
