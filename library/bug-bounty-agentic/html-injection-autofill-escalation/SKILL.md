---
name: html-injection-autofill-escalation
description: 'HTML injection severity escalation via password autofill: strict CSP kills XSS but not injected forms; password managers autofill email/password into any form on the matching origin, and an injected meta referrer unsafe-url plus meta refresh leaks the credential-bearing URL in the Referer header. Use on reflected/stored HTML injection near login pages.'
---

# HTML INJECTION AUTOFILL ESCALATION

Source: https://afine.com/blogs/stealing-passwords-via-html-injection-under-a-strict-csp
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. For every HTML injection near login, check CSP form-action and whether saved credentials would autofill an injected form.
2. Test meta referrer override + meta refresh navigation leaking query-string credentials to your collector.
3. Proof ceiling: your browser profile with dummy saved credentials, exfiltration only to your collector, redacted evidence.

## Fix direction
Encode injected HTML, set CSP form-action 'self', and a strict Referrer-Policy that meta tags cannot weaken.
