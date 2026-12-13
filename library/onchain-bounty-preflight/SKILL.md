---
name: onchain-bounty-preflight
description: Preflight a deployed on-chain bounty target.
version: 1.0.0
author: hermes-curator
license: MIT
metadata:
  hermes:
    tags: [bug-bounty, smart-contract, recon, evm, clarity]
    related_skills: [bounty-program-vetting]
---

# On-chain bounty preflight

Everything that must happen before a single token is spent analysing an EVM or Clarity
bounty target: get the *deployed* source, resolve proxies, prove the product is live, and
only then hand code to a model. Skipping a step here wastes an entire audit pass.

## When to Use

- A bounty program's scope is a list of contract addresses rather than a GitHub repo.
- You are asked whether a target is worth auditing at all.
- A previous pass produced findings that must be confirmed or refuted against the code that
  is actually running.

## Asset type and scope gate

- Confirm what the asset actually is before auditing: a standalone chain, a protocol
deployment, or a token/jetton. A token is not its own chain, and a token contract is not
automatically covered by a chain-level bounty.
- Match the asset to the program payload. A chain's public bounty can list only its core
  and standard contracts; arbitrary jettons, games, and frontends need their own scope or
a direct security contact. If no program names the deployment, do not present the audit as
a bounty target.

## Procedure

1. **Enumerate the in-scope assets from the program payload**, not from memory of the
   project: scope pages list assets as explorer links in order. Keep the label
   (asBTC Token, USDF Minting, …) attached to each address — a bare address list loses
   which contract is which role.
2. **Pull verified source.** EVM: `scripts/evm_source_dump.py` (needs a free explorer key;
   recipe in the script header). Stacks:
   `GET https://api.hiro.so/v2/contracts/source/<ADDR>/<name>?proof=0`. If the chain has no
   keyless verified-source route, stop and ask the user for a free explorer key — two
   minutes for them, far cheaper than reconstructing bytecode.
3. **Resolve every proxy.** `getsourcecode` returns `Proxy: "1"` plus `Implementation`.
   Fetch the implementation's source and treat that as the audited contract. A 60-line
   ERC1967 shell has no logic to find bugs in; six of ten assets in one target were proxies.
4. **Prove liveness before spending budget** — see Liveness below. A headline max bounty can
   sit on a wound-down product.
5. Only then assemble a chunked handoff (the user's `quick-multiturn-code-handoff` skill
   covers chunk sizes, turn accounting and cost).

## Liveness

Read the deployed config and supply with `eth_call`; a disabled product is a dead lead
regardless of the advertised max.

```python
import json, urllib.request
from Crypto.Hash import keccak            # pip install pycryptodome
def sel(sig):
    h = keccak.new(digest_bits=256); h.update(sig.encode()); return "0x" + h.hexdigest()[:8]
def call(rpc, to, data):
    body = json.dumps({"jsonrpc":"2.0","id":1,"method":"eth_call",
                       "params":[{"to":to,"data":data},"latest"]}).encode()
    r = urllib.request.urlopen(urllib.request.Request(
        rpc, data=body, headers={"Content-Type":"application/json"}), timeout=25)
    return int(json.loads(r.read())["result"], 16)
```

Probe set that settles "is this live?" in one call each: `totalSupply()`, `decimals()`,
`paused()`, the product's own flags (`depositEnabled`, `withdrawEnabled`), its rate/price
expiry timestamp, and the vault's token balance. A public struct getter such as
`supportAssToken(address)` returns everything at once — decode it word by word against the
struct field order rather than guessing.

Dead-target signals: deposit flag false, expiry timestamp in the past, supply dust-scale
relative to the advertised max. Say so to the user instead of auditing it.

## TON / Jetton preflight

Use `references/ton-jetton.md` for the full command set. The essentials:

1. Resolve the jetton master and fetch `getAddressInformation`; hash the deployed code BOC
   and compare it with the repository build's `Cell.fromBoc(...).hash()`.
2. POST `runGetMethod` with `get_jetton_data`; decode the stack. An `admin_address` of
   `addr_none` makes mint, upgrade, change-admin, and metadata branches unreachable, even
   when the get-method hard-codes `mintable = true`. Treat that flag as UI state, not
   authority.
3. Deployed jetton-wallet code can be an exotic library cell. Compare its library hash with
   the raw wallet-code hash; a direct cell hash will not match.
4. Run the repository tests. A sandbox can construct `bounced: true`, but production
   validators rewrite `src` and `bounced` on messages sent by contracts. A forged-bounce
   credit observed only in a sandbox is not a production finding.

## Refute before reporting

- **Deployed source is the source of truth; diff it against the public repo.** A repo whose
  last commit is an audited snapshot can describe intended behavior, but it can also be ahead
  of production. If the current repo contains a security fix (a `FIX-*` comment, a V2
  implementation, a stored-request mapping) that is absent from the verified deployed source,
  treat the live address as the vulnerable build. Quote the source hash and the exact missing
  check; a fix that exists only in the repo is not protection.
- **Config-gated paths are out of scope.** Any finding that needs `onlyRole`/`onlyOwner`/
  `onlyMinter` to trigger is a deployment footgun, not a vulnerability — state that and drop it.
- **Derive accounting invariants algebraically.** Write the share price, substitute the
  operation, solve. Claims of "yield theft" or "dilution" usually collapse to `p' = p`
  exactly; the residual defect (a checked-math underflow) is often only reachable by owning
  nearly the whole supply and is not submittable.
- **Re-read the deployed math in the token's own decimals.** A helper that looks wrong at 18
  decimals is often correct once the source token's `decimals()` (8 for BTC-style, 6 for
  USDT-style) is folded into the `mulDiv` denominator.
- Dust-scale bugs are real bugs with zero reward: `< 1` unit of the source token stuck is a
  curiosity, not a report.

## Reproduce against the deployed build

A source-level finding is stronger when it survives the exact deployed build. Do not stop at
"the code looks wrong".

1. Compile the verified source with `solc --standard-json` (or Forge) and deploy to an isolated
   EVM (`eth_tester`/Anvil). Keep the deployed source untouched; if the constructor hardcodes a
   token address, make a test copy and replace **only that address** with a mock token you
   deployed. State that one substitution in the report.
2. Give the mock real balances and a `transferFrom` that debits `from` and credits `to`. A mock
   that only credits `to` hides the vault drain; a mock with no balance causes `Panic(0x11)` or
   `SafeERC20FailedOperation`.
3. Pass arrays with the ABI's exact shape (`bytes[]` means `[signature]`, not `signature`); read
   the ABI before calling.
4. Assert the security property, not just the happy path: attacker balance increases, vault
   balance decreases to zero, victim's recorded balance is unchanged, and the processed flag is
   true. Save the output as evidence.
5. Do not attempt destructive calls on the live deployment. A bug that needs a queued withdrawal
   or an admin signature is latent; quote current TVL, whether the trigger exists, and what a
   legitimate user action would create it.

## Pitfalls

- `SourceCode` comes in three shapes: `{{…}}`-wrapped JSON with a `sources{}` map, plain JSON,
  or one flattened file. Handle all three or you silently write 1 file and think it is 2.500
  lines. The script handles them.
- Deduplicate by content hash when the same libraries appear in every dump, and drop vendored
  `@openzeppelin/`, `forge-std`, `solmate` before handing code to a model — they eat the byte
  budget and the model spends turns on out-of-scope library code.
- Free explorer tiers are uneven: on the multichain v2 endpoint `getsourcecode` works for side
  chains while `logs` and `proxy` return "Free API access is not supported for this chain".
  Use a public JSON-RPC for state and time-series, not the explorer.
- Explorer HTML sits behind a bot wall and reader proxies inherit the challenge page, so do
  not spend turns scraping the explorer UI; the API or an RPC is the only reliable route.
- Keep the API key in `~/.config/etherscan/api-key` with mode 600, read it into a variable,
  and never echo it into chat, a log line, or a committed file.

## Support files

- `references/ton-jetton.md` — TON jetton code-hash, `get_jetton_data`, admin-state decoding,
  test commands, and the sandbox-only forged-bounce trap.
- `references/evm-local-poc.md` — exact-deployed-source harness: compile, parameterize a
  hardcoded token, mock ERC-20 behavior, signature shape, time travel, and assertions.
