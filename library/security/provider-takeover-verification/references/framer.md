# Framer takeover candidate

## Fingerprint

- `dig www.<target> CNAME +short` → `sites.framer.app.`
- `curl -I https://www.<target>/` → HTTP 404, `server: Framer/...`
- Body title: `Site Not Found | Framer`
- Nuclei `http/takeovers/framer-takeover.yaml` matches headers, body, and `Host != ip`

## Confirmation

- Confirm only by adding the domain from a real Framer account, publishing a benign static page, fetching it, and releasing the domain.
- Disposable mail domains (mail.tm's domain, tempmail.ai's domain, mailinator.com) receive the activation link, but `POST https://api.framer.com/auth/v3/signup` returns 403 `Access denied by policy`; the browser shows `Cannot log you in`.
- Magic-link format: `https://framer.com/login#token=<uuid>`. The first click creates login state at `/login/complete-sign-up/<uuid>`; the next step posts `{token, firstName, lastName, subscribe, origin:"web", castleToken}`.
- Intercept the signup fetch response to get the real rejection reason before blaming the email provider or DNS.
- Do not retry a different disposable provider expecting a different policy outcome — request a real account once and stop.
