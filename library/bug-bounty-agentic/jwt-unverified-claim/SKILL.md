---
name: jwt-unverified-claim
description: 'JWT signature not verified + claim used as local username — decode-only token handling lets attacker forge claims; claim mapped to local admin identity; error-oracle grinding to learn expected claim shape. Covers signature/alg/expiry checks, claim-to-identity mapping, oracle differentials, own-account forge proof.'
---

# JWT UNVERIFIED CLAIM → LOCAL ADMIN

Source: https://blog.faav.net/how-i-couldve-accessed-17-trillion-microsoft-records
Paraphrased method below.

## Core idea

The service decodes the JWT and trusts claims without verifying the
signature (or verifies against the wrong key/issuer), then maps a claim
(email, upn, sub, name) to a **local** username — including admin. Forge
the claim, become that local user. Error messages act as an oracle to
grind the expected claim shape until the forged token is accepted.

## Checklist

1. **Signature test**: take your own token, flip payload claim (display
   name marker), keep original signature. Accepted = not verified.
   Also try `alg=none`, empty signature, self-signed with random key.
2. **Claim→identity mapping**: which claim becomes the local username?
   Email/upn/sub/name variants; case sensitivity; domain suffix
   handling; does an unknown claim auto-provision a local account?
3. **Error-oracle grinding**: differential errors (unknown user vs bad
   format vs missing claim) reveal expected shape — iterate claim
   format using your own second account as the target identity, never
   a real admin's.
4. **Issuer/audience/expiry**: token from another tenant/app accepted?
   Expired token accepted? Each is a separate claim.
5. **Proof**: forge token naming your own account B, act as B, negative
   control with malformed signature format rejected. Stop there;
   admin reach argued from mapping code/errors, not by logging in as
   a real admin.

## Severity / fix

Unverified signature + claim-as-username: Critical ATO. Fix: verify
signature with pinned issuer/audience/alg, map identity by immutable
subject ID not email/name, no auto-provisioning into privileged roles,
uniform errors.
