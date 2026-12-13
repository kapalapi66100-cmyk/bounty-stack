# TON / jetton preflight

Use this when a target is on TON (or a TON jetton is claimed to be a "chain").

## 1. Confirm asset type and scope

- A jetton is a token on TON, not a separate chain. A TON core bounty does not automatically
  cover an arbitrary jetton. Confirm a program scope or a direct security contact before
  spending audit time.
- Resolve the master address from the project's own docs, explorer, or the token metadata.
  Keep the label (minter, wallet, staking, distributor) attached to each address.

## 2. Prove the deployed code matches the repo

The deployed code is the source of truth. Fetch the account code, decode the BOC, and hash it
with `@ton/core`; compare against the repository's build artifact.

```bash
cd repo
npm install --no-audit --no-fund
node - <<'JS'
const { Cell } = require('@ton/core');
const https = require('https');
const fs = require('fs');
const addr = 'EQ...';
https.get('https://toncenter.com/api/v2/getAddressInformation?address=' + encodeURIComponent(addr), r => {
  let b = ''; r.on('data', d => b += d); r.on('end', () => {
    const j = JSON.parse(b);
    const onchain = Cell.fromBoc(Buffer.from(j.result.code, 'base64'))[0];
    const repo = Cell.fromBoc(Buffer.from(JSON.parse(fs.readFileSync('build/JettonMinter.compiled.json')).hex, 'hex'))[0];
    console.log(onchain.hash().toString('hex'), repo.hash().toString('hex'), onchain.equals(repo));
  });
});
JS
```

A mismatch means the repo is not what is running; stop and investigate the deployed code before
reading the repo as authoritative.

## 3. Read `get_jetton_data`

`toncenter` exposes a keyless `runGetMethod`; use POST, not a GET with an empty stack.

```bash
curl -sS https://toncenter.com/api/v2/runGetMethod \
  -H 'Content-Type: application/json' \
  -d '{"address":"EQ...","method":"get_jetton_data","stack":[]}'
```

The stack is `[total_supply, mintable, admin_address, content, wallet_code]`:

- `total_supply` is in jetton base units; apply the token's decimals.
- `mintable` is often hard-coded by the get-method. It is not proof that an admin exists.
- `admin_address` is a cell; decode it. `addr_none` has only the two bits `00`.
  With `tonsdk`, `cell.begin_parse().read_msg_addr()` returns `None`.
- `wallet_code` may be an exotic library cell. A direct cell hash will not equal the raw code
  hash; compare the library reference hash. Do not report a mismatch until you have decoded it.

If `admin_address` is `addr_none`, the mint, upgrade, change-admin, and metadata branches have
no caller under the deployed code. A token can still be burned by holders.

Python cell parsing, if `tonsdk` is easier than Node:

```bash
python3 -m venv venv && ./venv/bin/pip install -q tonsdk
./venv/bin/python - <<'PY'
from tonsdk.boc import Cell
import base64
c = Cell.one_from_boc(base64.b64decode('te6cc...'))
print(c.begin_parse().read_msg_addr())  # None for addr_none
PY
```

## 4. Run the repo tests

```bash
npx jest --runInBand
```

Inspect console output for code hashes and supply values; record pass/skip counts. Tests passing
is not a security verdict, but a failing test is a useful lead.

## 5. The sandbox-only forged-bounce trap

`@ton/sandbox` lets a test construct an internal message with `bounced: true` and a fake
`internal_transfer` body; a jetton wallet's `on_bounce` may then credit the balance. That is a
sandbox capability, not a production exploit.

TON normalizes messages sent by contracts: validators rewrite `src`, `bounced`, and the fee/time
fields. A contract cannot forge the bounced flag. Before reporting a bounce-authentication bug,
prove the protocol allows the flag to be set by an attacker, or reproduce it on a live network
with a real transaction. Do not report the sandbox result alone.

## 6. Verdict shape

State the asset type, deployed code hash, live admin state, supply, test result, and the exact
branches that are reachable. If no public program covers the deployment, say so and stop rather
than inventing a bounty target.
