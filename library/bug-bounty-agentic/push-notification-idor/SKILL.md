---
name: push-notification-idor
description: 'Push-notification / device-registration IDOR for bug bounty — read the mobile app, not the website: decompile the APK/IPA, grep the request classes for device/subscription operations, find operation-name routing (header or path), fuzz the CRUD verbs the client never calls (Get/List/Delete/Update), test unauthenticated device registration, then prove ownership-check absence with two own devices A/B (rewrite or delete B''s push token from the attacker side) plus an invalid-ID negative control that separates a real 200 from a no-op. Covers FCM/APNs token hijack impact (order, delivery, sign-in alerts redirected), severity framing, and scope/safety rules (own devices only, never a real user, stop at the auth wall). Use when the target ships a mobile app with push notifications, when web recon dries up, or when a device/subscription backend surfaces in decompiled code.'
---

# PUSH-NOTIFICATION / DEVICE-REGISTRATION IDOR

Push registration lives behind the app, so almost nobody fuzzes it. The website
never references the device service, the operation names, or the registration
payload shape. That blind spot is the whole technique: **read the app, not the
website.**

Source writeup (technique origin, target redacted there):
https://skill-manager.fr/blog/push-notification-idor-20k — a Critical
unauthenticated IDOR where anyone could register, update, and delete push
registrations for a major platform's mobile apps because update/delete never
checked ownership. Everything below paraphrases that method into a reusable
playbook; adapt names/hosts to your target.

---

## 0. SCOPE + SAFETY FIRST

- Confirm the app and its backend hosts are in scope before any request.
  Third-party push infrastructure (FCM/APNs endpoints themselves) is **out of
  scope** — you test the target's registration service, not Google/Apple.
- **Own devices only.** Register devices you created (A = attacker side,
  B = victim stand-in). Never update, delete, or enumerate a real user's
  registration. If a response ever returns someone else's data, stop, do not
  save it, and report the boundary you hit.
- Low volume, hand-crafted requests. Verb fuzzing here means a handful of
  operation names, not a scanner sweep.
- Stop at a real auth wall: if registration requires a valid session/signature
  you cannot legitimately obtain with your own account, that is a clean result,
  not a bypass prompt.

---

## 1. READ THE APP — FIND THE REQUEST CLASSES

Decompile and grep for the device/subscription request builders. The client
code names the operations for you:

```bash
jadx -d out app.apk
grep -rl "Device\|Subscription" out/ | grep -i request
grep -rnE "RegisterDevice|UpdateDevice|SetSubscriptions|push|FCM|APNs|deviceId" out/sources/ | head -60
```

Collect:

| Artifact | Why it matters |
|---|---|
| Operation names the app calls (`RegisterDevice`, `UpdateDevice`, `SetSubscriptions`, ...) | The service usually routes on the operation name — the full verb set is guessable from these |
| Routing mechanism (operation header, path segment, GraphQL field, RPC method) | Tells you how to address operations the client never sends |
| Registration payload shape (app id/serial, push token, provider) | Lets you register your own device with a raw request |
| Auth material, if any (cookie, bearer, signature, app key) | Absence here is the first finding candidate; presence defines your test account |
| Backend host(s) | Diff against web recon — mobile-only hosts are fresh surface |

iOS: same idea on the IPA (class-dump / Hopper / strings + plist endpoints);
the backend service is usually shared across platforms.

---

## 2. FUZZ THE VERBS THE CLIENT NEVER CALLS

The app calls create/update-style operations. The service often implements the
whole CRUD set server-side. Guess the verbs the client doesn't use, one
hand-crafted request each:

```bash
for op in Get List Delete; do
  curl -s -X POST "https://<host>/<path>" \
    -H "X-Operation: <Service>.${op}Device" -d '{}'
done
```

Read the differential, not the status code alone:

- **Validation error** (missing field, bad format) → the operation **exists**
  and reached business logic.
- **Generic 404 / unknown operation** → it doesn't exist (or is routed
  elsewhere). Move on.
- **401/403** → exists but auth-gated; note it and test again with your own
  session if you have one.

Try the same trick on sibling nouns the code exposes (`Subscription`,
`Token`, `Registration`, `Installation`) and on verb synonyms
(`Remove`, `Unregister`, `Fetch`, `Query`). Keep it to a short, deliberate
list — this is operation discovery, not brute force.

---

## 3. TEST UNAUTHENTICATED REGISTRATION

Register your own device with **no cookie, no token, no signature** — exactly
the payload shape from the decompiled client:

```bash
curl -s -X POST "https://<host>/<path>" \
  -H "Content-Type: application/json" \
  -H "X-Operation: <Service>.RegisterDevice" \
  -d '{
    "app":  {"id": "<app>", "serial": "POC_A"},
    "push": {"token": "<my-token>", "provider": "FCM"}
  }'
# => {"deviceId": "<device-id-A>"}
```

- Success without auth = the service trusts whoever shows up. That alone may
  be a finding (spam/abuse vector), but the paid bug is step 4.
- If auth is required, register through your own legitimate account/session
  and continue — IDOR can exist behind auth too. Record which case you are in;
  it changes severity.

---

## 4. THE IDOR — A/B OWN-DEVICE PROOF

Register a second device **B** (your own) to stand in for a victim. Then, from
the attacker side (no auth, or account A's session), rewrite B's push token:

```bash
curl -s -X POST "https://<host>/<path>/<device-id-B>" \
  -H "X-Operation: <Service>.UpdateDevice" \
  -d '{"deviceId": "<device-id-B>",
       "push": {"token": "ATTACKER_TOKEN", "provider": "FCM"}}'
# => HTTP 200
```

Swap `UpdateDevice` for `DeleteDevice` and B stops receiving push entirely.
Also try `GetDevice`/`ListDevices` reads and `SetSubscriptions` writes against
B — read, redirect, and silence are three separate impacts.

Proof standards (all required before this is a finding):

1. **State delta, not just 200.** Show B's registration actually changed:
   re-read B if a read operation exists, or trigger a notification to B and
   observe it land on A's token / stop landing on B.
2. **Repeat it.** Run the update/delete delta twice with fresh markers.
3. **Negative control (step 5).** Without it, triage will wave the 200 away
   as "probably ignored".

---

## 5. INVALID-ID NEGATIVE CONTROL — PROVE THE 200 IS REAL

Send the identical call with a malformed ID:

```bash
curl -s -X POST "https://<host>/<path>/INVALID" \
  -H "X-Operation: <Service>.UpdateDevice" \
  -d '{"deviceId": "INVALID"}'
# => {"message": "1 validation error detected:
#     ... must satisfy regular expression pattern ..."}
```

The pattern to demonstrate: **the server validates format strictly and
identity not at all.** A format error on `INVALID` plus a 200 + state delta on
B kills every "maybe it's a no-op" argument. Also run a well-formed but
nonexistent ID control — it should differ from B's result (not-found vs
success), proving the server really loaded B's record.

---

## 6. SEVERITY FRAMING

Frame impact on what the notifications carry and who can reach the service:

- **Critical/High** when: unauthenticated (or any low-privilege account),
  update/delete of arbitrary registrations, production apps register through
  the same service (verify on a real device), notifications carry live content
  (order confirmations, delivery tracking, sign-in/security alerts), same
  behaviour across the platform's apps/regions, no rate limit.
- **Downgrade** when: auth required and IDs are unguessable UUIDs with no
  enumeration path (still report — defense rests on ID secrecy), only delete
  (silence) without redirect, only test/staging hosts affected, or push
  content is purely marketing with no account linkage.
- Separate the claims: unauthenticated registration (abuse), IDOR update
  (hijack/redirect), IDOR delete (denial of notifications), IDOR read
  (token/device disclosure). Each needs its own A/B delta + control.
- Never claim real-user impact you did not test. "Tested only on devices I
  created" is a strength in the report, not a weakness.

---

## 7. REPORT TEMPLATE

```
Title: Unauthenticated IDOR in push-registration service allows
       hijacking/deleting arbitrary device registrations

Summary: <Service> at <host> accepts Register/Update/Delete device
operations with no authentication and no ownership check. An attacker
who knows or obtains a deviceId can redirect that device's push
notifications to an attacker token or delete the registration.

Steps (own devices only):
1. Register device A unauthenticated -> deviceId A.
2. Register device B unauthenticated -> deviceId B (victim stand-in).
3. UpdateDevice on B with attacker push token -> 200; notification
   for B now delivered to attacker token (evidence attached).
4. DeleteDevice on B -> 200; B no longer receives push.
5. Control: same UpdateDevice call with deviceId "INVALID" ->
   format validation error, proving the 200s above are real writes.

Impact: order/delivery/sign-in alerts for arbitrary users can be
redirected or silenced; same behaviour across <apps/regions>.

Fix: require authenticated, ownership-bound sessions for update/delete/
read; authorize deviceId against the caller on every operation; do not
rely on deviceId secrecy.
```

---

## NEVER SUBMIT (kill these fast)

- "Registration endpoint accepts requests" with no cross-device delta —
  that's the app working as designed until ownership fails.
- A 200 with no state delta and no invalid-ID control — unproven, will be
  closed as informative.
- Anything tested against a real user's device, token, or account.
- FCM/APNs infrastructure behaviour — not the target's bug.
- Verb fuzzing that turned into volume scanning — stop at the short
  deliberate operation list.

Cross-reference: **mobile-pentest** for getting traffic/decompile access,
**hunt-idor** for general object-reference methodology,
**triage-validation** before writing the report.
