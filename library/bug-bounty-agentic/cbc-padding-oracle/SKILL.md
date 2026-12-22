---
name: cbc-padding-oracle
description: 'CBC without MAC and distinguishable padding errors — padding oracle decryption/forgery chain. Covers oracle detection, error/timing differentials, own-ciphertext proof, encrypt-then-MAC fix.'
---

# CBC PADDING ORACLE

Source: https://tantosec.com/blog/2026/09/telerik-padding-oracle-to-shell/
Paraphrased defensive checklist; own ciphertext only.

## Core idea
CBC without a MAC plus distinguishable padding errors is a decryption
oracle: byte-by-byte plaintext recovery and ciphertext forgery.

## Checklist
- CBC tokens/cookies/fields present? HMAC/AEAD present?
- Oracle test on own ciphertext: flip last-block bytes, compare error/
  status/timing padding-valid vs invalid, repeated.
- Reachable plaintexts: session, config, serialized objects feeding
  deserialization = shell chain.
- Proof ceiling: decrypt own marker block / forge own token field.
- Fix: AEAD or encrypt-then-MAC, uniform errors, rotate keys,
  invalidate old ciphertexts.
