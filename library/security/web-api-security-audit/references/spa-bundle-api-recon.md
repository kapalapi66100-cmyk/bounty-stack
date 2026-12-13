# SPA bundle + authenticated API recon

When the target is a single-page app with no published spec, the frontend is the API documentation. Do this before probing so endpoint guesses do not waste requests.

## 1. Resolve the API host from runtime config

The web host is frequently not the API host. Fetch the index HTML, find the synchronous config script, and read the `API_BASE_URL`-style key from the env object:

```bash
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
curl -sS -A "$UA" https://target.example/ -o index.html
curl -sS -A "$UA" https://target.example/config.js     # window.__ENV__ / VITE_*_API_BASE_URL
```

Runtime config is served `no-store` specifically so values are not baked into hashed bundles — always fetch it fresh rather than guessing a base URL.

A Cloudflare `1010 browser_signature_banned` on a Python user agent is a signal to use a browser UA, not to conclude the endpoint is down. Read response headers for the real upstream reason: `WWW-Authenticate: ... insufficient_scope` is an identity-provider answer, not a network block.

## 2. Harvest the endpoint inventory from the bundle

```bash
# take the src="/assets/index-*.js" name from index.html
curl -sS -A "$UA" https://target.example/assets/index-XXXX.js -o app.js
```

Then extract quoted path literals, filter to the interesting namespaces, dedupe and save to a file:

```python
import re
raw = set(re.findall(r'`((?:/[A-Za-z0-9_\-{}]+)+)`', open('app.js', encoding='utf-8', errors='ignore').read()))
keys = ('admin','auth','account','balance','transfer','order','user','session','token','withdraw','deposit','notification','wallet','intent','faucet')
paths = sorted(p for p in raw if any(k in p.lower() for k in keys))
open('endpoints.txt','w').write('\n'.join(paths))
```

Read the code around each endpoint literal (a few hundred chars each side) to recover the HTTP method, body shape, and any client-side scope/role check. A scope map in the bundle is a good checklist for later vertical tests.

Distinguish SPA routes from API paths: paths that appear only in `<Route path=...>` definitions return `Cannot GET` at the API and are not hidden endpoints.

## 3. Bootstrap one authenticated client

Store the operator-supplied token pair once at 0600 and never print it. A helper that refreshes on expiry keeps every later probe usable:

```python
import base64, json, os, time, urllib.request
SESSION = os.path.expanduser('~/.target/session.json')
BASE = 'https://api.target.example'   # from runtime config

def _exp(t):
    return json.loads(base64.urlsafe_b64decode(t.split('.')[1] + '=='))['exp']

def load():
    d = json.load(open(SESSION))
    if _exp(d['token']) - time.time() < 120:
        req = urllib.request.Request(BASE + '/auth/refresh',
            data=json.dumps({'refreshToken': d['refresh']}).encode(), method='POST',
            headers={'Content-Type':'application/json','Origin':'https://target.example'})
        out = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
        d['token'] = out['token']
        d['refresh'] = out.get('refreshToken', d['refresh'])
        tmp = SESSION + '.tmp'
        json.dump(d, open(tmp,'w'), separators=(',',':'))
        os.chmod(tmp, 0o600); os.replace(tmp, SESSION)
    return d['token']

def call(method, path, payload=None, extra=None):
    h = {'Authorization':'Bearer ' + load(), 'Accept':'application/json',
         'Origin':'https://target.example'}
    h.update(extra or {})
    data = json.dumps(payload).encode() if payload is not None else None
    if data: h['Content-Type'] = 'application/json'
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=h)
    try:
        r = urllib.request.urlopen(req, timeout=45)
        return r.status, json.loads(r.read().decode() or 'null')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:1000]
```

Confirm the session with the app's own identity route (`GET /auth/me` or equivalent). Provider userinfo may answer `insufficient_scope: Missing openid scope` for a valid app token whose scopes lack `openid` — that is not a failed login.

## 4. Triage the harvested surface

Run these in order, a few batches at a time, with a brief status line to the operator between batches:

1. Admin/internal namespaces with a normal user token — expect `403 Insufficient role`.
2. Mass assignment — add `role`/`isAdmin`/`userId` to a PATCH/POST body; strict DTOs answer `whitelistValidation: property X should not exist`.
3. Scoped/session tokens (e.g. `cs_...` app sessions) against routes that declare no scope — expect an explicit "closed to app sessions" denial.
4. JWT forgery — `alg=none`, empty signature, tampered payload, dropped `kid`, HS256 signed with the RSA public key — all should return 401.
5. Cross-user object IDs — owner check and not-found response, with attention to error ordering (a business-precondition error before the ownership check needs a foreign-object proof, not just a status code).

Caps: ~5-6 parallel workers; `429` is inconclusive, retry after the window. End with CONFIRMED / CANDIDATE / DISPROVED, not a capability inventory.
