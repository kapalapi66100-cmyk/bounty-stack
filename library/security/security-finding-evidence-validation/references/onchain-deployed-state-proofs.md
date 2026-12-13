# On-chain (Clarity / Stacks) claim proofs

Recipes for turning a claimed smart-contract finding into something provable from chain state, plus the traps
that produce fake findings. Everything here is read-only.

## 1. Deployed source is the only source of truth

```
GET https://api.hiro.so/v2/contracts/source/<ADDR>/<contract-name>?proof=0
```

Returns `{source, publish_height}`. Diff it against the repo copy:

```bash
curl -s "https://api.hiro.so/v2/contracts/source/$A/$N?proof=0" \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["source"])' > /tmp/deployed.clar
diff -u repo/contract.clar /tmp/deployed.clar
```

Name-suffix differences (`.hq` → `.hq-v1`, `.minting-state` → `.minting-state-v1`) are normal and do not
invalidate the repo. Logic differences do — analysing code that is not deployed is worth nothing.

## 2. Read the callee, not the interface stub

Any claim of the form "funds leave twice", "no access check on the transfer", "the callee validates X" must be
resolved against the external contract's deployed body. Repo interface files keep the signature and drop the
body, which is exactly where the deciding guard lives.

Worked example (sBTC on Stacks): a vault looked like it paid twice — `redeem()` transferred sBTC to the user,
then `initiate-withdrawal-request` was called from the vault. Fetching
`SM3VDXK3WZZSA84XXFKAFAF15NNZX32CTSG82JFQ4.sbtc-withdrawal` showed the first statement is
`(contract-call? .sbtc-token protocol-lock (+ amount max-fee) tx-sender withdraw-role)` — it locks
`amount + max_fee` from the **caller**, confirming a real double outflow. Without that fetch the claim would
have stayed a guess.

## 3. Config decides whether a branch is live

A path that looks exploitable can be unreachable because an on-chain map/var never matches. Read state before
rating it. Read-only call:

```js
// npm i @stacks/transactions  (the repo's own `npm install` usually already provides it)
const { principalCV, cvToHex, hexToCV } = require('@stacks/transactions');
const body = { sender: DEPLOYER, arguments: [cvToHex(principalCV('SP....asset'))], simulate: true };
const r = await fetch(`https://api.hiro.so/v2/contracts/call-read/${DEPLOYER}/${STATE}/get-supported-asset`,
  { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
const j = await r.json();
if (!j.okay) return;                                 // key not in map / fn error
const cv = hexToCV(j.result);                        // tuple-ish: cv.value.value = {field: cv}
for (const [k, v] of Object.entries(cv.value.value)) console.log(k, v.type, v.value);
```

`simulate: true` means no broadcast.

**Buffer trap:** `hexToCV` returns Clarity `buff` values as hex *strings*. `Buffer.from(v.value).toString('hex')`
double-encodes and turns a 1-byte `0x00` into `0x3030` (ASCII "00"), silently flipping conclusions about whether
a sentinel matches. Print `'0x' + v.value` and its byte length (`v.value.length / 2`) instead, and sanity-check
any buffer finding against the raw result hex, where encoding is `02 <4-byte length> <bytes>`.

## 4. Find the deployer and its contract list

`/extended/v1/search/<name>` does **not** index contract names. Paginate the address and keep
`tx_type == "smart_contract"`:

```python
d = get(f"https://api.hiro.so/extended/v1/address/{addr}/transactions?limit=50&offset={off}")
names |= {t["smart_contract"]["contract_id"].split(".")[-1]
           for t in d["results"] if t.get("tx_type") == "smart_contract"}
```

That lists every contract a principal deployed (~35 for a mid-size protocol) and immediately shows whether a
product family is live under that address at all. App JS bundles usually carry only token/oracle ids — protocol
addresses are fetched at runtime — so bundle grepping is low yield; stop after two routes and report the
deployment blocker instead of inventing an address.

## 5. Empirical disproof beats reading

Before reporting a path as broken or exploitable, find a **successful transaction that exercises it**:

```
GET /extended/v1/address/<contract>/transactions?limit=50&offset=N
# contract_call.function_name, function_args[].repr, tx_status
```

A `success` tx whose `function_args` show `none` for a supposedly-blocked branch proves the branch is live and
intentional; an all-revert history proves a DoS. Setter-call history also reveals which assets/params exist.
