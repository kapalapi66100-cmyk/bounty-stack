---
name: session-cookie-secret-pickle
description: 'Session cookie decode — signing secret stored inside the signed object itself, plus pickle/deserialization sink behind it. Covers decoding Flask-style signed cookies, secret-in-payload checks, timing/oracle proof, and safe own-session demonstration without forging real users.'
---

# SESSION COOKIE — SECRET INSIDE THE SIGNED OBJECT

Source: https://simonkoeck.com/writeups/google-devsite-flask-session-pickle-rce
Paraphrased method below.

## Core idea

Signed session cookies (Flask/itsdangerous style) are readable by anyone;
the signature only proves integrity **if the secret stays secret**. If the
application stores the signing secret (or a key that derives it) inside
the session object itself, anyone can decode their own cookie, extract
the secret, and forge arbitrary sessions. If session data is then
unpickled server-side, forgery becomes RCE.

## Checklist

1. **Decode your own cookie**: base64/zlib layers, JSON or pickle payload.
   Inventory every field — look for secret/key/token/config objects
   riding inside the session.
2. **Verify the secret signs**: re-sign your own modified-but-benign
   session (e.g. a display name marker) with the extracted secret;
   server acceptance = proof. Negative control: wrong secret rejected.
3. **Timing/oracle proof** where direct acceptance is ambiguous:
   valid-signature vs invalid-signature response timing/behaviour
   differential, repeated, on your own session only.
4. **Sink audit**: how is session data deserialized server-side?
   Pickle/marshal/YAML-load on cookie-controlled bytes = code-exec class.
   Prove with benign marker object on own session/replica; never drop a
   shell on production.
5. **Blast radius**: same secret across services/environments? Session
   forgery for admin role claims? Test role claims only on own accounts.

## Severity / fix

Secret-in-cookie + pickle sink: Critical RCE. Secret alone: Critical
session forgery. Fix: secret only server-side, rotate immediately,
JSON-only session serialization, sign-then-encrypt where confidentiality
matters, invalidate all sessions on rotation.
