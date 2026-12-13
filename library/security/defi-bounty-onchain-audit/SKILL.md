---
name: defi-bounty-onchain-audit
description: Use when auditing a deployed DeFi protocol for a bounty.
version: 1.0.0
author: hermes-curator
license: MIT
metadata:
  hermes:
    tags: [security, defi, bug-bounty, on-chain, audit]
    related_skills: [web3-bug-classes, web3-poc-foundry, web3-audit]
---

# DeFi Bounty On-Chain Audit

Class of work: prove — or honestly rule out — an exploitable bug in a DEPLOYED DeFi protocol for a bounty program (Immunefi, HackenProof, etc.), using verified bytecode + live on-chain state. Covers BoringVault/7Seas, ERC4626, AMM/RFQ, lending.

## When to Use
- A bounty program (Immunefi / HackenProof / etc.) lists a deployed contract/address in-scope and you must find — or honestly rule out — a profitable bug.
- You have verified source + an RPC and want the on-chain probe order that finds the real attack door before reading every file.
- You are auditing a BoringVault/7Seas merkle-managed vault and need to check decoder-sanitizer gaps.

## Ground rules (always on)
- **Only report what you can run end-to-end.** A finding needs a PoC against deployed code. Never manufacture a Critical to look productive — it is auto-rejected and burns standing. When the surface is clean, say "no eligible bug" plainly.
- **Selection bias is real.** A large bounty usually means the code was audited several times (Zellic, Sherlock, Cantina, internal). A single-session manual review of a mature target typically finds NOTHING eligible. Say so early and pivot to the higher-EV path (fresh pre-deploy code / audit competitions entered on day 1) rather than grinding hardened code for hours.
- **Skip known/acknowledged issues.** Anything the program lists as Known_issues, or the code/doc marks "fix pending" / "do not share" / "operator due diligence", is NOT eligible. Read the known-issues list BEFORE hunting; re-stating a documented limitation is a miss, not a find.
- **Verify against live state, not source alone.** Compute impact from actual on-chain values (balances, totalSupply, getRate, allowances) and verified bytecode — never assume from source text.

## 1. Get verified source (keyless)
`GET https://eth.blockscout.com/api/v2/smart-contracts/{address}` → `.name .is_verified .compiler_version .source_code .additional_sources[] .implementations[]`. `additional_sources` is the FULL import tree (all libs/decoders in one call). Per-chain Blockscout instances are hit-or-miss (some Cloudflare-challenge or 404); when one fails, `GET https://sourcify.dev/server/files/any/{chain}/{addr}` returns every file even on a partial match. Etherscan is not a keyless fallback (v1 deprecated, v2 needs a key). Save each `file_path:source_code` into a temp tree, then read/grep locally. If the asset is a proxy/delegator, pull the implementation from `.implementations[]` (do not trust a guessed EIP-1967 slot — it can read 0 on code-replacement proxies) and repeat on the implementation: the fork-specific logic lives there, not in the forwarder shell.

## 2. On-chain exploit probes (do these before deep source reading)
- **Auth matrix** (Solmate/OZ `Auth` + `Authority`/`RolesAuthority`): for every fund-moving selector (execute/manage/enter/deposit/withdraw/setX), `cast call <authority> "canCall(address,address,bytes4)(bool)" <0x…dEaD> <target> <selector>`. `true` for a random address = PUBLIC capability → assess if it can move/redirect funds. Selectors from `cast sig '<full sig incl. tuple types>'`.
- **Config/mapping probes:** read allowlists directly (e.g. `approvedRoutes(eid, offer, want)` scanned as a junk→real matrix; `isCapabilityPublic`), enumerate holdings via `/api/v2/addresses/{addr}/token-balances`, read vault `totalSupply` / Accountant `getRate` / `shareLockPeriod` / `isFrozen` / `kytEnabled`.
- **Decimal/rounding:** derive cross-token payouts by normalizing to 18 dec; confirm truncation favors the protocol; equal-decimal $1 stables → no rounding arb.

## 3. Merkle-managed vault (BoringVault/7Seas) decoder-sanitizer gap
The `ManagerWithMerkleVerification` verifies each call against a leaf built from the decoder's returned `addressesFound` (the sanitized address args). A GAP = a fund-redirecting arg (`receiver`/`to`/`recipient`/`beneficiary`/`onBehalf`/`dstReceiver`) the decoder does NOT return → a strategist can change it outside the merkle allowance.
- Pull all `Protocol/*DecoderAndSanitizer.sol` from `additional_sources`; for each function confirm every redirect arg appears in `addressesFound` (or is hard-forced `== vault`).
- **Confirm any "unsanitized" param against the target contract before claiming a bug** — most are SELF-CONSTRAINED: EquivalentExchange `execute` keeps an invariant `totalOut>=totalIn` and sweeps all listed tokens back to the caller (arbitrary `targets[]` cannot net-extract); `deleverage`'s trailing address is a decoder, all ops target the vault; CCTP `receiveMessage` needs a valid attestation (mint not forgeable); `Eigenpie`/`NativeWrapper`/`unwrap` send to `msg.sender`. Self-constrained ⇒ NOT a bug — do not report it.

## 4. Economic checks
- **ERC4626 inflation/donation attack** only applies when share price = totalAssets/totalSupply. If it comes from a STORED accountant rate (role-updated, not read live from a pool), direct token donations do NOT move it → attack inapplicable. Check `getRate()` source before claiming it.
- **Dual-use address:** one contract can be both `offerReceiver` and `wantAssetSource` (the vault). If amountDue is derived 1:1 from net-after-fees and the backend signs only fee+route (not the rate), price is not manipulable.

## 5. Report & pivot
Keep a `FINDINGS.md` per target: scope, live config pulled, each probe and its result (closed/opened), final honest verdict. If every door is closed, state it plainly and offer to set up a monitor for fresh audit competitions (Immunefi Audit Comp / Code4rena / Sherlock / Cantina) to enter on day 1 — the realistic path to a paid Critical.

See `references/onchain-probe-cheatsheet.md` for copy-paste commands.
