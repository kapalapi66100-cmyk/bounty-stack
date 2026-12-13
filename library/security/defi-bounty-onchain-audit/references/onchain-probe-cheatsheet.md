# On-chain probe cheatsheet

## Fetch verified source (Blockscout, keyless)
```python
import urllib.request, json
def j(u):
    return json.loads(urllib.request.urlopen(
        urllib.request.Request(u, headers={"User-Agent":"Mozilla/5.0","Accept":"application/json"}),
        timeout=40).read())
d = j("https://eth.blockscout.com/api/v2/smart-contracts/0xTARGET")
name, sc, addl = d["name"], d["source_code"], d.get("additional_sources") or []
# addl = [{"file_path": "src/...", "source_code": "..."}, ...]  <- full import tree
# also: /api/v2/addresses/{addr}/token-balances  and  /api/v2/addresses/{addr}/logs
```
Other EVM chains: `eth.blockscout.com` → `base.blockscout.com`, `optimism.blockscout.com`, etc.

## Auth matrix (RolesAuthority / Authority)
```bash
export PATH=$HOME/.foundry/bin:$PATH
RPC=https://ethereum-rpc.publicnode.com
AUTH=0xRolesAuthority   TGT=0xTarget   DEAD=0x000000000000000000000000000000000000dEaD
SEL=$(cast sig 'execute(bytes32[][],address[],address[],bytes[],uint256[])')
cast call $AUTH "canCall(address,address,bytes4)(bool)" $DEAD $TGT $SEL --rpc-url $RPC
# true => capability is PUBLIC; check whether it moves/redirects funds
```
Each selector: `cast sig '<sig with full tuple types>'`, e.g.
`cast sig 'submitOrder(((uint32,address,address),uint256,address,uint256,uint256,address,bytes32,uint256,bytes32),bytes)'`

## Mapping / allowlist brute
```bash
for junk in $JUNK; do for real in $STABLES; do
  r=$(cast call $TGT "approvedRoutes(uint32,address,address)(bool)" $EID $junk $real --rpc-url $RPC)
  [ "$r" = "true" ] && echo "route $junk->$real APPROVED"
done; done
```

## Live config reads
```bash
cast call $VAULT  "totalSupply()(uint256)"    --rpc-url $RPC
cast call $ACCT   "getRate()(uint256)"        --rpc-url $RPC   # stored vs spot?
cast call $TELLER "shareLockPeriod()(uint64)"  --rpc-url $RPC
cast call $ROLES  "authority()(address)"       --rpc-url $RPC
```

## Decoder-sanitizer gap scan (7Seas/BoringVault)
After saving `additional_sources` into a tree, for each `DecodersAndSanitizers/Protocols/*.sol` regex every
`function NAME(params) returns (bytes memory addressesFound){ body }` and flag functions where a redirect param
(`receiver|to|recipient|beneficiary|onBehalf|dstReceiver`) is ABSENT from the body's `addressesFound` expression.
Then open each flagged function and check the TARGET contract for a self-constraint (value invariant /
attestation / forced `== vault`) before treating it as a bug. A param that is unsanitized but self-constrained
by the target is NOT exploitable.
