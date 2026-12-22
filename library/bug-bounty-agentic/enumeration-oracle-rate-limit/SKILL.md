---
name: enumeration-oracle-rate-limit
description: 'Enumeration oracle rate-limit bypass: recovery/lookup endpoints answer 'does this identifier plus hint belong to one account', rate limits are per-IP and fall to IPv6 /64 rotation, anti-abuse tokens from one form replay on another, and partial hints from sibling flows shrink the search space. Use on recovery, availability-check, and lookup oracles.'
---

# ENUMERATION ORACLE RATE LIMIT

Source: https://brutecat.com/articles/leaking-google-phones
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Test whether rate limiting is only per-IP (IPv6 rotation) on oracle endpoints.
2. Test anti-abuse token reuse across forms/surfaces.
3. Measure remaining entropy after partial hints leaked by sibling flows.
4. Proof ceiling: your own number/account only; prove the oracle distinguishes right from wrong and the token replays a handful of times. Never brute-force identifier space or enumerate other people.

## Fix direction
Rate-limit per account and per identifier, bind anti-abuse tokens to form and session, remove partial hints.
