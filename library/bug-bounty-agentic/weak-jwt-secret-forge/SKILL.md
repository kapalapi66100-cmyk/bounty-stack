---
name: weak-jwt-secret-forge
description: 'Weak JWT secret cracking + forge proof — HS256 tokens signed with a guessable secret (dictionary, app name, default) crack offline with hashcat/john, then forge a token with another own account''s UserId for A/B account-takeover proof. Covers alg confusion checks, claim mapping, negative controls, and stopping at own-account proof.'
---

# WEAK JWT SECRET — CRACK + FORGE

Source: https://medium.com/@yOnly_/my-first-bug-bounty-finding-was-critical-exploiting-a-weak-jwt-secret-for-account-takeover-dd56a07b5c92
Paraphrased method below.

## Checklist

1. **Collect your own token** (account A). Decode header/claims: `alg`
   HS256/HS384/HS512 = symmetric secret, crackable offline. Note claim
   names carrying identity (`UserId`, `sub`, `role`, `tenant`).
2. **Crack offline** — never online-guess against the server:
   ```bash
   hashcat -m 16500 token.txt rockyou.txt
   # plus targeted lists: app/company name, domain, "secret", defaults
   # from the framework/tutorial the app was built from
   ```
   Weak secrets are usually human-chosen: company name, product name,
   `your-256-bit-secret`, tutorial leftovers.
3. **Forge A/B proof**: create account B (own), mint a token signed with
   the cracked secret carrying B's UserId (and role escalation claim if
   present), call an authenticated endpoint, show B's data/action.
   Negative control: same forged token with a wrong secret = 401;
   A's original token still works.
4. **Scope the blast radius**: does the same secret sign refresh tokens,
   password-reset tokens, other services/environments? Test only with
   your own accounts/tokens.
5. Also check sibling JWT flaws while here: `alg=none`, RS256→HS256
   confusion with public key as HMAC secret, missing exp/aud validation,
   kid header injection. Each is a separate claim.

## Severity / safety

Cracked secret + forged identity accepted: Critical ATO. Report the
secret's weakness class, not the secret value itself in public channels;
share it only through the program's secure report. Rotate-advice: strong
random secret or asymmetric keys, invalidate all sessions on rotation.
Never forge tokens for real users.
