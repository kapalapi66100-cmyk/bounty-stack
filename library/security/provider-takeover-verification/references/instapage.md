# Instapage takeover verification

## Fingerprint

- Custom-domain CNAME target: `secure.pageserve.co`.
- A dead/parked custom host returns a `404` with title `Pageserver 404` and the body text `Pageserver 404`.
- The same `404` can mean **unclaimed host** or **claimed host with no published page**; it is not proof of takeover.

## Ownership checks

- There is no public domain-availability endpoint. An authenticated Instapage API key is required to inspect a workspace's domains:

```
GET https://api.instapage.com/v1/workspaces/{workspaceId}/domains
Authorization: Bearer API_KEY
```

The response includes `connection` (`connected`, `accessRequested`, `accessProvided`, `accessRequestDenied`) and `ssl` (`pending`, `applied`). `accessProvided` means the domain is owned by another account; `connected` means the authenticated workspace has connected it.

- Instapage custom domains are exclusive to one account at a time. If the host is not attached to any account, another account can add it by creating the same CNAME. If it is still attached, adding it to a different account fails.
- Certificate renewal alone does not prove ownership; parked CNAMEs can receive automatically managed certificates.
- Do not create Instapage accounts with disposable identities. Use an authorized test/operator account and only attempt a claim when the engagement permits it.

## Proof and severity

- If authorization allows a claim: add the host to a test workspace, publish a benign static page with no forms or scripts, fetch it over HTTPS, record the exact response, then remove the domain.
- If claim is not authorized or no account is available, report `candidate` and name the missing step: “confirm the host is absent from Instapage's domain API / claim it in an authorized workspace”. Do not call a 404 a confirmed takeover.
