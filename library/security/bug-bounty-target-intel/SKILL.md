---
name: bug-bounty-target-intel
description: Use when seeking a web3 bug bounty target.
---

# Bug Bounty Target Intel & Methodology

How to choose a web3/smart-contract bug-bounty target that can actually pay, and what NOT to waste time on. Update when a program's status changes.

## Hard rule: never fabricate findings
An eligible report needs a real, non-known, unremediated bug with a runnable PoC. Submitting a fabricated "critical" = auto-reject + score stain. When a deep audit comes up clean, SAY clean and pivot. "No bug found" is a valid honest result.

## Target status (verified Nov 2026)
- **BitMEX (HackerOne)** — DEAD. Shut down 2026-09-23; bounty sunset, only withdrawal portal (~$300 avg, $0/90d). Do not recon.
- **Lido Lend (Immunefi, $2M)** — hardened Morpho-Blue fork; manual src + 288 unit + 19/19 invariant + slither → 0 eligible. Closed.
- **RedStone "Settle" (HackenProof)** — hardened; only 3 SC files in scope (RedeemingSnap, SettleNativeAtomicProvider, StorageV1); STAR/SnapSolver/sellReceived out; 3 batteries incl live fork → 0. Tiny TVL (~$20k).
- **RedStone Smart Contracts (HackenProof)** — separate program from Settle. Scope is the pull-model stack: `redstone-oracles-monorepo` `packages/evm-connector` plus the Sui, Stellar and Solana connectors and `rust-sdk`. Source-level audit across all four implementations of signature/threshold/timestamp/median/payload parsing found 0 eligible. Do not merge the two RedStone scopes, and do not treat the audit as proof of absence.
- **Metric (Immunefi, $500k)** — hardened DEX/bin-AMM+oracle+extensions. Zellic×2 + Sherlock×3 + big known-issues. Core money path read in full (SwapMath 821, FeeMath, LiquidityLib, pool swap+guard, factory access, oracle head, router Sequence) → clean. EXCLUDED fix-pending: SwapMath(reported), LiquidityAdder, ScheduledMultiplier, BNB multiplier pricing. Unread swing: CompressedOracle codebook math.
- **Live but bulletproof giants**: Ethena $3M (min $100k), Aave $1M (min $50k), Morpho $2.5M Cantina ($30 deposit) — years-audited, single-pass Critical odds very low.

## Methodology that pays
1. **Read known-issues/audits FIRST** — listed items (incl "fix pending") + same-root-cause are excluded. Skips biggest surfaces, avoids auto-reject.
2. **Highest EV = freshly-deployed, barely-audited protocols with real TVL.** A big bounty on an old protocol is big BECAUSE it's heavily audited. Fresh <1-audit code is where eligible bugs live. Secondary: live audit contests (Sherlock/Cantina/Code4rena).
3. **Confirm exact scope** (files vs deployed addresses vs Primacy of Impact). Runnable PoC usually required.
4. **When exhausted, pivot — don't loop.** Repeating "exploit deeper" on a hardened target yields fabrication or nothing. State the honest verdict.
5. **Resolve payout identity before deep work.** Free testing is not free payout: HackerOne and HackenProof typically require an account plus payout identity/tax verification. If the operator's filter is no-KYC, confirm the payout path before committing days to a target.
6. **Work one target at a time, in rotation.** Finish the current target to a stated verdict before opening the next; parallel hunts split attention and produce shallow passes.

## Scope links
- Metric: https://immunefi.com/bug-bounty/metric/ (resources → GitHub org Metricxyz: pool/oracle/periphery-contracts + Known_issues)
- Lido Lend: https://immunefi.com/bug-bounty/lido-lend/
- RedStone Settle: https://hackenproof.com/programs/redstone-settle-smart-contracts-api-webapp
- RedStone Smart Contracts: https://hackenproof.com/programs/redstone-smart-contracts

## Toolchain notes
- Foundry present; forge build OK (Metric solc 0.8.35, via_ir).
- `web_extract` works on Immunefi/HackenProof. HackerOne policy text is often readable through the Jina reader (`https://r.jina.ai/https://hackerone.com/<program>`); the scope-asset table may still be behind login. A 1.8 KB Cloudflare shell from `curl` is not "no scope". Full public-program workflow: `hackerone-program-recon`.
