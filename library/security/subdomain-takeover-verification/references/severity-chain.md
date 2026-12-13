# Severity chain for takeover candidates

| Signal | Result | Why |
|---|---|---|
| Dangling CNAME + provider error page, no trust link | High | Arbitrary content on a trusted hostname; phishing and brand damage only |
| + hostile origin gets ACAO with `Allow-Credentials: true` from the credentialed API | Critical | Cross-origin credentialed read of user data from the taken-over origin |
| + auth cookies scoped to parent domain (`Domain=.example.com`) | Critical | Any subdomain can read session material |
| + hostname registered as OAuth `redirect_uri` / SAML entity ID | Critical | Authorization code or assertion interception |
| + hostname in SPF/DKIM/DMARC includes | High/Critical | Mail-domain abuse from the trusted parent |
| Certificates renewed on a normal cadence, no claim attempt made | Candidate only | Owner likely still holds the provider account; fingerprint alone is a known false-positive source |

## Checks that settle each row

- `curl -sS -D - -o /dev/null -H 'Origin: https://HOST' https://api.example.com/me | grep -i 'access-control'`
- `curl -sS -D - -o /dev/null https://api.example.com/ | grep -i '^set-cookie'` — look for a `Domain=` attribute.
- Inspect the IdP / OpenID configuration and client metadata for redirect URIs.
- `dig +short example.com TXT` — SPF includes, site verification, DMARC records.
