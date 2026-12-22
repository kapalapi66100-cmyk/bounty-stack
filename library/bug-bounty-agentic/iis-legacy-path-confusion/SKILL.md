---
name: iis-legacy-path-confusion
description: 'IIS legacy path confusion: Windows/IIS legacy behavior (8.3 short names, NTFS normalization, cookieless session segments, case-insensitivity, duplicate-parameter concatenation) diverges from proxy/WAF/filter assumptions, enabling shortname enumeration, bin assembly download, and auth bypass. Use on IIS/ASP.NET targets.'
---

# IIS LEGACY PATH CONFUSION

Source: https://mll.sh/humiliating-iis-servers-for-fun-and-jail-time/
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Fingerprint IIS including HTTPAPI hosts needing the correct Host header from certificate SANs.
2. Enumerate tilde shortnames; resolve fragments via code search/wordlists from target context.
3. Fuzz IIS paths (web.config, trace.axd, elmah.axd, per-environment appsettings) and cookieless-segment bin downloads.
4. Test NTFS alternate-stream auth bypass, upload extensions rendered as HTML, trailing-dot and duplicate-parameter WAF evasion.
5. Proof ceiling: in-scope host, shortname enumeration of a known/canary file, redacted web.config snippet. Never forge ViewState from a stolen machineKey outside your lab.

## Fix direction
Disable shortname generation, block sensitive paths at the edge with IIS-aware normalization, keep assemblies out of web-accessible paths.
