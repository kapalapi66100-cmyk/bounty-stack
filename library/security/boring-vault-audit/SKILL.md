---
name: boring-vault-audit
description: "Use when auditing BoringVault/7Seas merkle decoders."
version: 1.0.0
author: hermes-curator
license: MIT
metadata:
  hermes:
    tags: [smart-contract, audit, bug-bounty, foundry, boringvault, merkle]
    related_skills: []
---

# BoringVault / 7Seas merkle + decoder audit

## When to Use
- Auditing a Paxos Labs / EtherFi-style "Tactics" BoringVault or 7Seas framework vault for a bounty.
- You need to check whether a `Protocol/*DecoderAndSanitizer.sol` lets a strategist exceed the merkle bound.
- Building a Foundry PoC for a merkle-gated `manage` / decoder sanitizer gap.

Used by Paxos Labs, EtherFi and other "Tactics" vaults. The custom attack surface is (a) the RFQ / withdraw-queue layer and (b) the decoder sanitizers that gate what a strategist may call. The framework base is heavily audited — hunt the custom decoders and the merkle gate, not the vault/manager core.

## How the gate works (the thing to break)
- `ManagerWithMerkleVerification.manageVaultWithMerkleVerification` builds one leaf per call:
  `leaf = keccak256(abi.encodePacked(decoderAndSanitizer, target, valueNonZero(bool), selector, packedArgumentAddresses))`, checked against `manageRoot[msg.sender]`.
- `packedArgumentAddresses` = the bytes the decoder returns when called with the same calldata. So the leaf only pins the addresses the DECODER chooses to expose.
- **Gap rule:** if a decoder omits a fund-redirecting argument (`receiver`/`to`/`recipient`/`beneficiary`/`dst`/`onBehalf`, or a nested struct field like 1inch `SwapDescription.dstReceiver`, Pendle `SwapData.receiver`, LayerZero `_sendParam.to`), a strategist can vary that argument inside an otherwise-valid leaf. That is the whole decoder-sanitizer bug class.

## Procedure
1. Get the verified decoder bundle. Sourcify often 403s and Etherscan needs an API key — use Blockscout: `https://eth.blockscout.com/api/v2/smart-contracts/<decoder-addr>` (header `User-Agent: Mozilla/5.0`). Pull `additional_sources` and extract every `DecodersAndSanitizers/Protocols/*.sol`.
2. Scan each function: does every value-moving address param appear inside the `addressesFound = abi.encodePacked(...)` expression (including struct fields)? "Referenced in the body" is NOT enough — a pure decoder's only real use of a param is that return; a param used only in a comment does not count. Flag candidates.
3. For each candidate, fetch the TARGET contract source and check whether the unsanitized param is SELF-CONSTRAINED — most are: a value invariant, a forced `==vault`, or an on-chain attestation. Only escalate the ones that genuinely redirect value elsewhere.
4. Prove exploitation in an ISOLATED Foundry harness; never report "possible" without a runnable PoC.

## Isolated Foundry harness (avoid the whole-repo build trap)
- `forge build` over a full framework repo auto-clones EVERY submodule in `.gitmodules` (e.g. ion-protocol → chainlink, ~680k objects) and stalls. Do NOT run it to audit one helper contract.
- Instead: `mkdir -p harness/{src,test,lib}`, symlink ONLY the libs the target needs (`ln -s <repo>/lib/solmate harness/lib/solmate`, same for `openzeppelin-contracts`, `forge-std`), write `foundry.toml` pinning `solc_version` + `evm_version` and remappings `@solmate/=lib/solmate/src/`, `@openzeppelin/=lib/openzeppelin-contracts/`, `forge-std/=lib/forge-std/src/`; copy the target `.sol` into `src/`; write focused fuzz/PoC tests; `forge test -vv`.
- `forge` may not be on PATH in a fresh shell: `export PATH="$HOME/.foundry/bin:$PATH"`.
- Do NOT `pkill -f "git.*submodule"` to stop a stuck clone — it can SIGTERM your own shell. Kill by specific PID, or let it finish.

## Worked example — EquivalentExchange `targets[]` gap (Medium)
- `EquivalentExchange.execute(tokens[], amountsIn[], address[] targets, bytes[] targetData, subsidyProvider, subsidyToken)` runs `targets[i].functionCall(targetData[i])` with `msg.sender = EE`. The decoder (`PxlDecoderAndSanitizer.execute`) returns only `tokens ++ subsidyPayer ++ subsidyToken` — **`targets[]` is not in the leaf**.
- Attack: use a legit leaf (`tokens=[X]`, subsidyPayer, subsidyToken) but inject `targets=[address(X)]`, `targetData=[X.transfer(attacker, N)]`. EE pulls N from the vault, then EE itself transfers N to the attacker; `_sweep` sees 0, `_coverShortfall` pulls N from `subsidyProvider` back to the vault → `assert(totalOut>=totalIn)` passes. Vault principal stays whole; the **subsidy/provisioning reserve is drained**.
- Honest severity: **Medium** — privileged strategist exceeds the merkle bound, conditional on a funded subsidyProvider + the leaf existing. The vault's OWN principal is never drainable: the value invariant + revert-on-uncovered-shortfall is proven by control + fuzz tests. Do not pitch this as Critical.

## Reporting discipline (this user)
- State severity honestly; a fabricated "Critical" gets auto-rejected and burns trust. If it is Medium and conditional, say exactly that.
- Show the raw `forge test` output as the PoC; write the mechanism as numbered steps a reviewer can follow.
