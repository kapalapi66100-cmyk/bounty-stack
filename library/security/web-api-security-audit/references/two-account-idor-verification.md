# Two-Account IDOR Verification

A single account cannot prove BOLA. Use two throwaway user-role accounts (A = attacker, B = victim), and verify state deltas rather than trusting status codes.

## 1. Extract the session token from the browser

Tokens usually live in `localStorage`, not cookies. Read the app bundle/config to learn the exact keys (e.g. `cancore.authToken`, `cancore.refreshToken`) rather than guessing.

Desktop (F12 → Console):
```js
copy(JSON.stringify({
  token:   localStorage.getItem('<AUTH_KEY>'),
  refresh: localStorage.getItem('<REFRESH_KEY>'),
  userId:  localStorage.getItem('<USERID_KEY>'),
  email:   localStorage.getItem('<EMAIL_KEY>'),
  party:   localStorage.getItem('<PARTY_KEY>')
}))
```
Chrome sometimes requires typing `allow pasting` before the console accepts pasted JS.

Mobile (no devtools): save a bookmark whose URL is a one-line `javascript:` snippet that builds the same JSON and calls `navigator.clipboard.writeText(...)` with a `document.execCommand('copy')` textarea fallback. Open the site logged in, then type the bookmark name in the address bar and tap it. Chrome Android may strip the `javascript:` prefix on save — re-add it in the bookmark editor. Safari iOS does not support `javascript:` bookmarks; use a desktop browser or a mobile browser with devtools.

Save each blob to a local file (`chmod 600`), and emit `[REDACTED]` for every token value in reports and chat.

## 2. Cross-access matrix

With `TA` and `TB` as the two Bearer tokens, and an object created by A (`idA`, `partyA`):

```bash
# B reads/mutates A's object
for spec in \
  "GET    /resource/{idA}" \
  "POST   /resource/{idA}/read" \
  "DELETE /session/{sidA}"; do
  curl -s -X <verb> -H "Authorization: Bearer $TB" "https://api/<path>" \
    -o /tmp/x -w "HTTP:%{http_code} "
  head -c 160 /tmp/x; echo
done
```

Also decode A's JWT `sid` claim and use it as an object id — session ids are a common revoke-targeting oversight.

## 3. Separate real BOLA from no-ops (the control step)

A `200/201 {"success":true}` alone is NOT a finding. Many backends scope the write to the caller and silently no-op.

```bash
# Victim state BEFORE
count=$(curl -s -H "Authorization: Bearer $TA" https://api/unread-count)
# Attacker mutation
 curl -s -X POST -H "Authorization: Bearer $TB" /notifications/{idA}/read
# Victim state AFTER
count2=$(curl -s -H "Authorization: Bearer $TA" https://api/unread-count)
# OWNER CONTROL: owner performs the same action on their own object
 curl -s -X POST -H "Authorization: Bearer $TA" /notifications/{idA}/read
count3=$(curl -s -H "Authorization: Bearer $TA" https://api/unread-count)
```

Interpretation:
- `count2 != count` AND owner control also changes state → real cross-account write (finding).
- `count2 == count` but owner control changes it → backend filtered by caller; no-op (not a finding).
- Both sides deny identically → guard confirmed (not a finding).

## 4. Classify each candidate

- **Public by design** (e.g. an order book returned by `GET /orders`) — a cross-account read is not IDOR. Check whether a public list endpoint already exposes the same fields.
- **Guard confirmed** — write paths return 403 with an ownership/service-token message; record as a verified control.
- **Design, not bug** — OAuth device flow grants to the approver; a different account approving a user code is expected behavior. Check which identity the issued grant can actually access.
- **No-op** — success response without state delta; discard.

Write the audit with three sections: CONFIRMED (with exact request/response/state delta), DISPROVED (guards and no-ops verified), and unresolved blockers. Never fabricate severity to satisfy a push for "more critical bugs".
