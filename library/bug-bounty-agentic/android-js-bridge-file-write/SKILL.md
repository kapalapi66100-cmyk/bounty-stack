---
name: android-js-bridge-file-write
description: 'Android WebView JS bridge audit: enumerate every addJavascriptInterface registration — the main bridge may check domains while a secondary bridge (blob/download) has no origin check; filename from URL fragment regex without sanitization gives path traversal file write, MIME check on caller-controlled string, deep-link + open-redirect delivery into the WebView, native library cache loaded on existence without hash/signature. Own device/app proof, marker files only.'
---

# ANDROID JS BRIDGE — UNPROTECTED SECOND BRIDGE + FILE WRITE

Source: https://itis911.github.io/writeups/RCE-Mexc-Andriod-App.html
(MEXC Android RCE chain; paraphrased).

## Pattern
- Two bridges: primary gates every call on a domain whitelist; a secondary
  download/blob bridge registered unconditionally with no origin check.
  Any page reaching the WebView can call it.
- Delivery: deep link opens WebView URL; open redirect on a whitelisted
  host (parser differential, e.g. backslash normalization) lands attacker
  page inside the trust boundary.
- Bridge writes files: MIME check is `.contains()` on caller input, bytes
  unvalidated, filename from `#filename=` regex unsanitized -> traversal
  out of Downloads into app-private storage.
- Escalation target: native library cache extracted to code_cache and
  loaded if the file merely exists — no hash, signature, or size check.

## Checklist
1. Grep decompiled code for every `addJavascriptInterface`; table each
   bridge's origin/domain checks separately. The unchecked sibling is key.
2. For file-writing methods: filename source, canonicalization, extension
   and content validation, destination directory.
3. Map deep-link URL parameters and redirect surfaces on whitelisted hosts.
4. Audit native-code loading from writable dirs: integrity check or
   existence-only?
5. Proof ceiling: own device, marker file write to a path you control.
   Do not overwrite real libraries or persist payloads on a target device.

Cross-reference: **mobile-pentest**, **mobile-oauth-redirect-hijack**,
**header-smuggling-differential** (parser differentials).
