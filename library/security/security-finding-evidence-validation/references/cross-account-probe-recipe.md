# Cross-Account Probe Recipe (two user sessions, same role tier)

Use for authorized audits where registration is CAPTCHA-gated and you already hold two user accounts.

## Acquire the bearer without bypassing the gate

On a mobile browser with no DevTools, inject an in-page bookmarklet that copies the app's own auth keys from `localStorage`. The keys are app-specific — discover them from the frontend bundle (`config.js`, JS chunks) rather than guessing. A generic shape:

```js
javascript:(()=>{const d={token:localStorage.getItem('<auth key>'),refresh:localStorage.getItem('<refresh key>'),userId:localStorage.getItem('<user key>')};const s=JSON.stringify(d);navigator.clipboard.writeText(s).then(()=>alert('COPIED')).catch(()=>{const t=document.createElement('textarea');t.value=s;document.body.appendChild(t);t.select();document.execCommand('copy');alert('COPIED')})})()
```

Chrome Android may strip the `javascript:` prefix on save — re-add it manually. Run once per account, label the blobs A and B, and store them in a scratch dir outside the repo.

## Probe sequence

1. Verify both tokens with an identity endpoint; record `userId`, `party`, and role claims.
2. Baseline: for each object class (`notifications`, `orders`, `balance`, `dapp/*/{id}`), read state with each principal's own token and save the response.
3. Cross-replay: A's token against B's object IDs, and B's token against A's IDs. Record status AND body.
4. Re-read with the owner's token. Compare to baseline. Require a concrete delta.
5. Positive control: owner performs the same mutating call and confirms the state moves. If the positive control moves but the attacker's call does not, the control is hardened — no finding.
6. Check the mutating siblings, not just the read: `cancel`, `accept`, `delete`, `mark-read`, `revoke`.

## OpenAPI-driven target selection

Fetch `/api-json`, then enumerate paths containing `{id}`, `{orderId}`, `{submissionKey}`, `{token}`, `{userCode}` to build the candidate list. Separately list non-GET operations declared with no `security` requirement — but confirm against runtime behavior, since a spec can omit a scheme the middleware still enforces.

## Classification shortcuts

- `403 {"Insufficient role"}` from a user token on `/admin/*` → function-level access control is working.
- `403 {"Invalid LP service token"}` on internal routes → internal auth gate is working.
- `200` on a public orderbook is by design; check `cancel`/`accept` before claiming IDOR.
- `201 {"success":true}` with no state delta → no-op handler, not IDOR.
