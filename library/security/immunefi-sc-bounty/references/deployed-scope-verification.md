# Deployed-scope verification recipes

Concrete commands behind Steps 0, 1b, 1c and 1d of the parent skill. All are copy-paste safe on a fresh box.

## Pull verified source across chains (and through proxies)

Blockscout v2 is cheapest when that chain's instance is up — it returns the whole import tree in one call:

```bash
curl -sS -L "https://eth.blockscout.com/api/v2/smart-contracts/$ADDR" -o /tmp/ctr.json
python3 - <<'PY'
import json, os
j = json.load(open('/tmp/ctr.json'))
print(j['name'], j.get('is_verified'), j.get('compiler_version'), j.get('implementations'))
open('/tmp/ctr.sol', 'w').write(j.get('source_code') or '')
os.makedirs('/tmp/ctr-src', exist_ok=True)
for s in j.get('additional_sources') or []:
    open('/tmp/ctr-src/' + s['file_path'].replace('/', '__'), 'w').write(s['source_code'])
PY
```

Per-chain Blockscout hosts are unreliable (Cloudflare challenge HTML, 404). When one fails, the Sourcify server API still returns every file, even on a `partial` match:

```bash
curl -sS -L "https://sourcify.dev/server/files/any/<chainId>/$ADDR" -o /tmp/sourcify.json
python3 - <<'PY'
import json, os
j = json.load(open('/tmp/sourcify.json'))
print(j['status'], len(j['files']))
os.makedirs('/tmp/ctr-src', exist_ok=True)
for f in j['files']:
    open('/tmp/ctr-src/' + f['path'].replace('/', '__'), 'w').write(f['content'])
PY
```

Etherscan `getsourcecode` is not a keyless fallback: v1 returns `NOTOK` ("deprecated V1 endpoint"), v2 returns `API_KEY_MISSING`.

**Proxy → implementation.** The in-scope address is often a delegator (Unitroller, `CErc20DelegatorKYC`, `L1ChugSplashProxy`). Take the implementation from the explorer's `implementations[]`; do not rely on reading `0x360894…` with `cast storage` — code-replacement proxies can hold `0` there while a real implementation is wired. Repeat the source pull on the implementation address: a shell delegator's source is only forwarders, and the KYC/accounting logic lives in files reachable only through the implementation's `additional_sources` (e.g. a 50-line `CCashDelegate` whose `CTokenCash.sol` import tree carries the actual checks). Grep the implementation tree, not the delegator.

## Find a live mainnet RPC (no API key)

Public endpoints rotate; probe in one loop and keep the first that answers. Do not hardcode the winner into a runbook.

```bash
RPCS="
https://ethereum-rpc.publicnode.com
https://eth.drpc.org
https://1rpc.io/eth
https://eth-mainnet.public.blastapi.io
https://rpc.flashbots.net
https://eth.llamarpc.com
https://rpc.ankr.com/eth
"
for r in $RPCS; do
  out=$(curl -s -m 8 -X POST -H 'content-type: application/json' \
    --data '{"jsonrpc":"2.0","id":1,"method":"eth_blockNumber","params":[]}' "$r")
  echo "$r => $(echo "$out" | head -c 120)"
done
export RPC_URL=https://ethereum-rpc.publicnode.com   # first one that returned a hex block number
export PATH=$HOME/.foundry/bin:$PATH
cast block-number --rpc-url $RPC_URL
```

Repeat for the chain the program actually deploys to (Arbitrum, Base, BSC …): swap the host, keep the probe loop.

## Extract audit PDFs into greppable text

```bash
cd <repo> && source .venv/bin/activate && pip install -q pymupdf
python3 - <<'PY'
import pymupdf, glob, os
os.makedirs("audits/extracted", exist_ok=True)
for p in glob.glob("audits/**/*.pdf", recursive=True):
    d = pymupdf.open(p)
    txt = "\n".join(pg.get_text() for pg in d)
    out = "audits/extracted/" + os.path.basename(p).replace(".pdf", ".txt")
    open(out, "w").write(txt)
    print(out, len(txt), "chars", d.page_count, "pages")
PY
```

Then build the known-issue index and keep it in the repo root so every later grep hits one file:

```bash
cd audits/extracted && grep -hE '^\[(M|L|I)-[0-9]+\]' *.txt | sort -u > ../../findings_known_index.md
```

## Reconcile deployed commit vs repo HEAD

The deployment-verification report names the deployed commit per repo. Check whether the code you are about to read is even in scope:

```bash
git -C <repo> cat-file -t <deployed-sha>              # present locally? often NOT (deploy monorepo commit)
git -C <repo> log --oneline <audited-sha>..HEAD -- src # commits after the audited release
git -C <repo> diff --stat <audited-sha>..HEAD -- src   # empty => local src == what was audited
```

A deployment commit that does not exist locally is normal: the deployment repo names its own commit and pins dependency gitlinks. Fall back to the audited public commit for the same repo and confirm `src` is unchanged.

## Read live state before hunting

```bash
cast call $CORE   'idToMarketParams(bytes32)(address,address,address,address,uint256)' $MARKET_ID --rpc-url $RPC_URL
cast call $CORE   'market(bytes32)(uint128,uint128,uint128,uint128,uint128,uint128)'      $MARKET_ID --rpc-url $RPC_URL
cast call $VAULT  'totalAssets()(uint256)'      --rpc-url $RPC_URL
cast call $VAULT  'totalSupply()(uint256)'      --rpc-url $RPC_URL
cast call $ORACLE 'price()(uint256)'            --rpc-url $RPC_URL
cast storage $PROXY 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc --rpc-url $RPC_URL
```

Interpretation that decides strategy: dust `totalAssets` with a large supply cap still means a large award under "empty market counts at its full supply cap"; zero `borrowShares` means the fast path is "can an attacker open the first position and break the accounting on a fresh market", not "drain existing TVL".

## PoC layout

```
<repo>/test/fork/PoC_<axis>_<name>.t.sol
RPC_URL=<working endpoint> forge test --match-path 'test/fork/PoC_<axis>_*' -vvv
```

Prefer the repo's own fork fixture (`test/setup/ForkFixture.sol`, `test/deployment/*`) and its recorded deployment data (`deployed/<network>/`) over hand-deploying the system — a hand-rolled deployment is the most common reason a PoC "proves" something the live system would refuse. Call the deployed addresses directly for anything the program requires be attacked on the real contracts.
