---
name: infra-misconfig-weaponization
description: 'Weaponizing documented infrastructure features ("pwned as intended") — S3 GetObject response-content-type/disposition override XSS via signing proxies, Wasabi response-* arbitrary header override (redirect, smuggling), Envoy X-Envoy-* internal headers honored from external clients (retry DoS, service enumeration, admin blind XSS), Akamai Pragma debug variable disclosure (origin, secrets, EdgeWorkers), plus Param Miner header mining and a worker/validator agent loop methodology. Use when the target sits behind CDN/proxy/object-storage layers and app-layer hunting dries up.'
---

# INFRA MISCONFIG — PWNED AS INTENDED

Source research: https://portswigger.net/research/pwned-as-intended
(PortSwigger, Zakhar Fedotkin). Core idea: documented infrastructure
features become vulnerabilities when a proxy/CDN/storage layer applies them
to attacker-controlled input. Paraphrased checks below.

## 1. S3 GetObject response overrides

AWS lets signed GetObject requests override response headers via query
parameters (`response-content-type`, `response-content-disposition`,
`response-cache-control`, ...). Unsigned requests cannot use them — but a
proxy in front of S3 that **signs arbitrary requests with its own
credentials** re-enables them for everyone.

```
GET /vendor.js?response-content-type=text/html
```

- JS bundle rendered as HTML → XSS if the bundle (or any stored file)
  contains an HTML gadget / user-controlled content.
- Uploads: `response-content-disposition=inline` +
  `response-content-type=text/html` turns a download into rendered HTML.
- **Cache poisoning multiplier**: if the CDN/Varnish cache key excludes the
  override parameters, the modified response is cached and served to
  visitors of the clean URL. Prove with your own uploaded file + a second
  clean request showing the poisoned headers; purge/expire after.
- Check: does the override work unsigned through the target host? Which
  stored objects are user-controlled? Is the response cached?

**Wasabi** goes further: any request header starting `response-` is echoed
as a response header minus the prefix. That enables open redirect
(`response-refresh=0; url=https://attacker/`) and potentially response
smuggling via `response-content-length` / `response-transfer-encoding`.
Test redirect first; smuggling only with explicit permission.

## 2. Envoy internal headers from external clients

Envoy honors `X-Envoy-*` headers for **internal** requests. Behind another
reverse proxy, Envoy may classify by the proxy's private IP instead of the
original client IP — so every internet request looks internal and internal
headers stop being sanitized.

Tell: `X-Envoy-Force-Trace: 1` causes a `Request-Id` response header.

Then, in escalating order (stop at the lowest proof that lands):

- **Service enumeration**: short `X-Envoy-Upstream-Rq-Per-Try-Timeout-Ms`
  + path variation → status/timing differentials fingerprint backends.
- **Retry amplification**: `X-Envoy-Max-Retries` + `X-Envoy-Retry-On` +
  tiny per-try timeout makes Envoy hammer the backend from one request.
  **DoS class — do not actually amplify against production**; prove header
  acceptance with tiny values (retries=2) and report the mechanism.
- **Admin blind XSS**: `X-Envoy-Upstream-Alt-Stat-Name` reflected unescaped
  into the admin `/stats` page. Note: Envoy maintainers excluded the admin
  interface from their threat model — frame as target misconfiguration
  (external header reach), not an Envoy CVE.

## 3. Akamai Pragma debug disclosure

If the edge honors `Pragma` debug directives from the internet, internal
variables leak:

```
GET / HTTP/1.1
Pragma: akamai-x-get-extracted-values
```

- Tell first: any `Pragma` value returning `Akamai-X-True-Ttl` means debug
  is exposed.
- `akamai-x-get-extracted-values` returns one header per non-hidden
  variable in `X-Akamai-Session-Info` — origin hostname, feature flags,
  and sometimes secret tokens (test-env access tokens, EdgeWorkers debug
  keys). **Report presence and variable names; never use or keep leaked
  secrets** beyond the minimum proof the program allows.
- Follow the documentation of whatever the leaked variable belongs to
  (EdgeWorkers `Akamai-Ew-Trace` debugging, NetStorage, failover) — the
  variable's purpose is where impact lives, and it usually needs human
  reading, not just agent scanning.

## 4. Methodology — header mining + worker/validator loop

How these were found at scale, reusable on one target:

1. **Header corpus**: collect real-world header names (code search over
   public repos, frequency-sorted; ~10k headers in the research).
2. **Param Miner** (Burp) against in-scope hosts: which headers change
   behaviour? Save hits as work items with full request/response evidence.
3. **Worker agent**: per item, form hypotheses (normal behaviour vs real
   vuln), test variations, write a report with evidence.
4. **Validator agent**: distrusts the worker, **repeats the requests**,
   confirms or rejects back for more work. Only validated items become
   findings. This separation is what keeps agent-found infra bugs honest.
5. Human reads the documentation of the implicated component before
   claiming impact — documented feature + wrong trust boundary is the
   finding; the feature alone is not.

## Safety / never submit

- No retry-amplification DoS, no smuggling, no cache poisoning of URLs
  other users actually visit — own objects/paths, tiny values, clean up.
- Leaked secrets: name the variable, prove reachability, stop. Never log
  in with them unless the program explicitly allows and it is your own
  test environment.
- Debug header present but variables empty/non-sensitive = informational.
- Header reflected only to yourself with no cache/admin/other-user path
  = self-XSS, kill it.
