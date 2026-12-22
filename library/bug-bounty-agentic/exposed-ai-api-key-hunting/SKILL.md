---
name: exposed-ai-api-key-hunting
description: 'Resource skill: hunting exposed AI provider API keys (Gemini-style) in JS bundles, source maps, Wayback snapshots, webpack chunks, and APK/XAPK, including obfuscated extraction (concatenation, arrays, template literals, reversed, hex escapes, Base64) and restriction-aware validation semantics (429 is not proof, referrer success does not prove unrestricted, generation success does not prove paid billing). Tool noted, not installed: geminiHunter. Credential found is reported, never used beyond authorized validation; reports contain full credentials, handle as secrets.'
---

# EXPOSED AI API KEY HUNTING (RESOURCE)

Source tool (noted, NOT installed — inspect code and get owner approval
before running any scanner): https://github.com/devploit/geminiHunter

## Where keys hide
- Web: HTML scripts, linked JS, JSON manifests, framework assets, source
  maps, webpack chunks, Wayback snapshots of all of the above.
- Android: jadx decompilation, ZIP/binary-string fallback, split APK/XAPK.
- Obfuscation: concatenated strings, arrays, template literals, reversed
  strings, hex escapes, Base64 — plain regex misses these.

## Validation semantics (avoid overclaiming)
- Statuses: valid / bypassed / rate_limited / forbidden / invalid / unknown.
- A 429 is rechecked before claiming bypass; rate-limited is not working
  generation. Referrer-restriction progress is not unrestricted access.
  Successful generation does not prove paid billing (free tiers exist).
- Validation contacts the provider and can consume quota: authorized scope
  only, minimal probes, stop at proof of exposure.

## Handling
- A found credential is reported, never used for the target's data or
  quota beyond the minimal authorized validation. Redact in reports;
  scanner output files contain complete credentials — treat as secrets,
  delete after reporting.

Cross-reference: **github-secret-hunting**, **third-party-domain-leak**,
**jsmax**.
