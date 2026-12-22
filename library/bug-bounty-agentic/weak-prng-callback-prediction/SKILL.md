---
name: weak-prng-callback-prediction
description: 'Weak PRNG callback prediction: security values (postMessage callback IDs, nonces, message tokens) generated from Math.random are predictable when the same PRNG output is observable elsewhere (iframe names, DOM IDs) and regeneration can be forced; reconstructed state forges trusted messages into unsanitized handlers. Use on SDKs, plugins, and postMessage bridges.'
---

# WEAK PRNG CALLBACK PREDICTION

Source: https://ysamm.com/uncategorized/2026/01/17/math-random-facebook-sdk.html
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Find security values born from non-crypto PRNGs (Math.random, seeded LCGs).
2. Find an observation channel for the same PRNG stream and a way to force regeneration.
3. Reconstruct state offline; predict the next callback and test against your own embed.
4. Proof ceiling: your page/account embedding the SDK; prove prediction and XSS in your test origin, stop before reading another account's session.

## Fix direction
Generate all security values with a CSPRNG, bind postMessage handlers to origin plus unguessable per-session tokens.
