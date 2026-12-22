---
name: xs-leaks-identity-oracle
description: 'XS-Leaks identity oracle: authenticated endpoints whose cross-origin-observable behavior (status, content-type, framing, load/error, timing) differs by an identity parameter de-anonymize users despite intact SOP; script manipulation before load can leak exact IDs. Use on large consumer platforms with embeddable plugins and identity parameters.'
---

# XS LEAKS IDENTITY ORACLE

Source: https://ysamm.com/uncategorized/2026/01/16/cross-site-leaks.html
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Find authenticated endpoints taking an identity parameter; compare cross-origin observables for matching vs non-matching values.
2. Check plugin/embed load behavior and framing headers as oracles.
3. Test script-prototype manipulation before loading identity-bearing scripts.
4. Proof ceiling: your browser and account as the 'victim'; prove the oracle separates your ID from a random ID (negative control). Never enumerate other users.

## Fix direction
Make responses indistinguishable cross-origin, require unguessable tokens instead of identity parameters, set framing/CORB headers consistently.
