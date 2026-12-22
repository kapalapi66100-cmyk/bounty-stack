---
name: request-line-absolute-url-ssrf
description: 'Request-line absolute-URL SSRF: a reverse proxy accepts an absolute URL in the request line and treats it as the backend target, becoming a pre-auth full-read forward proxy to localhost-only services; default credentials and traversal in the internal service chain to RCE. Use on appliance/enterprise portals behind reverse proxies.'
---

# REQUEST LINE ABSOLUTE URL SSRF

Source: https://www.rcesecurity.com/2026/02/when-audits-fail-from-pre-auth-ssrf-to-rce-in-trufusion-enterprise/
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Test absolute-form request lines, not only URL parameters, as the SSRF vector.
2. Map internal services that are 'safe because localhost' and check default credentials/traversal there.
3. Proof ceiling: your lab instance; on a program target, prove full-read SSRF to your own benign endpoint and stop before shell upload.

## Fix direction
Reject absolute-form requests at the proxy unless explicitly required, authenticate internal services, remove default credentials.
