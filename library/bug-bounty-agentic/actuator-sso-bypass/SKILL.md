---
name: actuator-sso-bypass
description: 'Public actuator/log endpoints leaking admin usernames plus SSO endpoint accepting username only. Covers actuator exposure audit, identity disclosure chaining, SSO assertion validation.'
---

# ACTUATOR LEAK + SSO BYPASS

Source: https://medium.com/@Tyrion404/from-zero-credentials-to-super-admin-an-sso-authentication-bypass-on-at-t-996fe9d0ec1e
Paraphrased defensive checklist; own accounts only.

## Core chain
Public actuator/log endpoints disclose admin usernames; an SSO/login
endpoint accepts a username without cryptographic verification and mints
a session. Together: zero credentials to super admin.

## Checklist
- Actuator surface: /actuator, /logfile, /env, /heapdump, /mappings,
  custom log/health routes unauthenticated? Identities/hosts/tokens
  present? Report presence, redact values.
- SSO: SAML/OIDC/custom assertion signature, issuer/audience pinned?
  Username-only parameter accepted on any legacy/debug login route?
- Chain proof with own test user; never log in as a real admin.
- Fix: actuator behind auth/management network, scrub logs, verify SSO
  assertions, remove username-only paths.
