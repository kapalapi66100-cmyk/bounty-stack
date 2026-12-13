---
name: smart-contract-audit-foundry
description: Use when auditing a smart-contract protocol for a bounty.
version: 1.2.0
author: hermes-curator
license: MIT
metadata:
  hermes:
    tags: [smart-contract, solidity, foundry, bug-bounty, immunefi, audit]
    related_skills: [bug-bounty-bountyforge, web3-ultimate-hacking]
---

# Smart-contract audit with Foundry (bug-bounty)

Playbook for auditing a DEPLOYED protocol on a bug-bounty program (Immunefi-style): you work from its own repos + Foundry, a PoC on a mainnet fork is usually mandatory, and already-documented issues are unpaid.

## When to Use
- Task: "audit this protocol / find a bug / hunt this bug bounty" on a deployed DeFi or Solidity target that ships a repo and builds with Foundry.
- You have an Immunefi/Code4rena-style program URL and need to go rules → code → tests → verdict.
- A fork of an audited upstream (Morpho, Aave, Compound) where the novel modules are the real attack surface.
- NOT for black-box web/API testing or pure CTF (different skill classes).

## Workflow (order matters)
1. **Read the program rules first.** Scope = which repos and which tags (usually release/tag, NOT develop/main). Read the impact table (what counts as Critical/High), the known-issues list (audit reports + whitepaper = unpaid; bypasses of a fix ARE eligible), and PoC requirements. Everything downstream is filtered by what actually pays.
2. **Clone every in-scope repo at the release tag and `forge build` each.** If a module's `test/**` fails because a nested submodule is empty: `git submodule update --init --recursive`. If nested submodules use `git@github.com:` and you have no SSH key, `git config --global url."https://github.com/".insteadOf "git@github.com:"`, then rebuild. To keep auditing while the test tree is broken, build src-only: `forge build --skip 'test/**' --skip 'script/**'`.
2b. **Turn the prior audits into a status index before reading code.** For each finding in every report, pull its status line (`Fixed` / `Resolved` / `Acknowledged` / `Won't fix`) and keep two lists. Only fixed/resolved items are attackable — a bypass of a fix is a new issue and stays eligible — while acknowledged items are disclosed and unpaid, *including* acknowledgements that are conditional on a feature staying disabled. The hunt surface is the fixed list and the code it changed; everything else is time you cannot bill. The same ledger applies to the repo's own `SECURITY-REVIEW.md`/`SECURITY.md`: map each ID to its fix test (`test_R0x_*`) and to the exact out-of-scope clause — the huntable surface is code paths with no named regression test.
2c. **Bind the PoC to the deployed instance, not the test defaults.** Read the live caps and risk parameters with `cast call` (`supplyCap`, `collateralCapUsd`, `params(marketId)`) and compare them to the review. If the fixture's parameters differ from the deployed values, set the deployed values in the test via the governor/guard setter before acting; otherwise the PoC proves a different contract. A live/review caps mismatch is a configuration note (INFO), not a code bug, unless a setter is supposed to clamp it.
3. **Differential review.** Diff each forked contract against its pinned upstream commit. Libraries byte-identical to a heavily-audited upstream (e.g. Morpho Blue core libs) drop out of your attention — focus on the DELTA: new functions, new modules, new periphery. On a fork, the novel modules are where the bugs are; the inherited core is already picked over.
4. **Grep danger sinks across `src`:** `delegatecall|tx.origin|selfdestruct|sstore|assembly|\.call\{value\}|call\(`. Each hit either has a clear justification or is a lead.
5. **Static + spec cross-check.** Run `slither` on every buildable module. Then for each trust assumption, grep BOTH the spec sentence and the implementation to confirm they agree. Example: a "bad debt" gate the spec says compares debt to 100% collateral value — verify the code uses collateral value, not the LLTV/maxBorrow threshold; a threshold mismatch there is a griefing DoS (a merely-liquidatable position blocks exits).
6. **Run the repo's OWN test suites before writing new harnesses** — cheapest, highest-signal, and usually already fuzz edge cases: targeted unit tests and invariant campaigns (commands + the env-var gotcha in `references/foundry-audit-execution.md`).
7. **Read every `*AuditFixes*.t.sol` / `*Fix*.t.sol`.** The name means a real bug was found and fixed. Learn the bug CLASS from the fix, then hunt SIBLING paths for the same class — fixes routinely patch one instance and miss a near-duplicate. This is one of the highest-yield moves on a hardened target. When the repo ships no fix-named tests, recover the fix from history instead of reading only the final code: `git fetch --unshallow`, then `git log --follow -- src/<file>.sol` and `git show <commit> -- src/<file>.sol`. Review what the fix changed *and* what it left untouched — a redesign that lands after the audit (e.g. share-based → asset-based accounting) is the freshest, least-reviewed code in the tree.
7b. **Test the boundary the fix left open.** A fix that rejects only an exact pathological value (`chunkUsd == 0`, `price == 0`, `length == 0`, `amount == 0`) is not a class fix: test the smallest non-zero neighbor. A tiny non-zero depth still collapses the risk engine's liquidation threshold to zero and passes a `== 0` guard; the per-call chunk cap does not prevent repeated calls from closing a position that is healthy by price.
8. **Deliver an honest verdict.** Hardened targets (upstream-audited fork + multiple pro audits + a comprehensive invariant suite) frequently yield 0 valid undisclosed findings. Say so plainly and submit nothing rather than fabricate a Critical.

## Pitfalls (each cost real time)
- **`forge` (1.10.x) rejects `--invariant-runs` / `--invariant-depth` as CLI flags** — they are not real flags; the run silently uses defaults and a grep for a summary finds nothing. Use env vars instead: `FOUNDRY_INVARIANT_RUNS`, `FOUNDRY_INVARIANT_DEPTH`, `FOUNDRY_INVARIANT_FAIL_ON_REVERT`.
- **A heavy test-tree compile in the foreground gets SIGTERM'd on timeout.** Run build/test in the background with notify-on-complete. The FIRST compile is the expensive part; once warm, reruns are fast (hundreds of unit tests in ~10s). Don't recompile the world per test file.
- **Invariant campaigns run for minutes to ~15 min.** Background + notify; never foreground them expecting a quick return. Pipe `forge test` through `tail` so the pass/fail summary and the handler call-table stay in view — but add `set -o pipefail` when the exit code is the gate, since a plain pipe returns `tail`'s status.
- **If `slither` errors on Solidity 0.8.36 custom storage (`layout at erc7210(...)`) with `find_variable -> NoneType`**, that is a parser limitation — skip that module and note it; do NOT treat the crash as a finding or chase it.
- **Documented known-issues are UNPAID.** Grep specs/docs/audit-reports for an issue before spending hours on it — a clever-sounding bug already named in the whitepaper or an audit report is out of scope.
- **Fixture parameters drift from deployed parameters.** Set the live values in the test before the PoC; a result that only holds under the fixture's simplified numbers is not evidence against the deployed contract.
- **Liquidation health recovers as debt is repaid.** A loop stops at `Healthy()` unless `ltBps` is zero for the whole path; decide full-vs-partial before asserting `debt == 0` (math and call-count in the reference).
- **Foundry gas is test gas, not a single-transaction budget.** A 4,500-call loop can pass at ~872M gas, but a block is ~30M; on-chain it needs many blocks, during which the borrower can repay. Report the demonstrated sequence/race, never "one transaction", and compare total gas against the 5% bonus before claiming profitability.
- **Bad debt is invisible before the write-off.** `totalAssets = cash + totalDebt` values an underwater position at face until `liquidate` writes it off; a lender can exit at par and leave the loss to a new supplier. Test the pre-liquidation exit, not only the post-liquidation share price.
- **Ownership setters may keep old allow-list entries.** When a setter transfers `owner`, check that the old owner loses guarded-mode supply/deposit/borrow rights; otherwise a key rotation leaves the old key privileged.
- **"Drop when zero" (`sync`) and sub-unit rounding are usually accepted risk** — verify against docs before calling them novel. Rounding is typically protocol-favorable (burn rounds up, seize rounds down); confirm the direction before claiming an extraction.
- **A "gap" you think you found in the invariant coverage may already be tested** — grep the test tree for the exact call (e.g. a core `supply(onBehalf=vault)` donation) before writing a PoC for it.
- **Fork suites whose fixtures deploy dependency artifacts with `vm.deployCode` fail in `setUp()` with `no matching artifact found`** until those artifacts exist. Build the repo's anchor scripts first (`forge build script/*Anchor.sol`): it takes seconds, whereas a full `forge build` can hit the foreground timeout before it ever reaches them, leaving the fork suite permanently red for a non-bug.
- **A delegated parallel pass that reports "delegation owner exited" produced nothing.** Never count delegated coverage as done: list the directory each pass was told to write into (`search_files` target='files') and check `git status`; any pass with no file on disk is uncovered work, redo it inline.
- **`eth_getLogs` beyond the newest blocks needs an archive/personal token on shared public RPCs** (`Archive requests require a personal token`). Do not conclude the logs are unavailable — read live config through `eth_call` getters instead (role members, `paused()`/`isPaused()`/`isFrozen()`, and `cast codesize` to prove a holder is a contract rather than an EOA).

- **PoC-mandatory programs need a working Foundry before the deep pass.** Check `forge --version` up front; when it is missing, installing is consent-gated — ask the operator once and keep auditing read-only (or pick another target) rather than spending the depth budget on a PoC you cannot run.

## Verdict discipline
- "No finding" is a valid, honest deliverable. A report that gets auto-rejected dents reputation worse than submitting nothing.
- State the concrete hypotheses you tested and the code line that disproved each — a calibrated negative ("tested X at line N, it uses Y so it holds") is far more credible than "looks fine".
- Escalate from cheap to expensive: manual read → repo's unit tests → invariant campaign → bespoke harness / symbolic. Stop when the marginal signal is gone; report the evidence gathered.
- Report the impact the PoC actually demonstrates: a partial liquidation that stops at `Healthy()` is not a full liquidation; a stale share price is not theft unless a new lender is shown bearing the loss.
- Classify on both axes: impact (what the victim loses) and likelihood (what precondition must hold). A critical-impact bug gated on an improbable keeper report is Medium — do not sell it as Critical.
- Each finding gets `engagement/findings/<id>-<slug>.md`: severity, impact, reproduction, exact `forge test --match-test ...` command and its `[PASS]` line, root cause, suggested fix, relation to prior review.
- **Never submit without explicit operator approval.** Prepare the private advisory, show the passing PoC, and ask; a duplicate or overclaimed report costs more reputation than it earns. Package it as `engagement/reports/advisory-<id>.md`, `payload-<id>.json`, a PoC copy, and a README with the submission link and API fallback — recipe in `references/private-advisory-submission.md`.
- **Operator hand-off is one short block:** test counts, each finding as `ID — severity — one-clause impact`, PoC path, submission status, one next-step question. No mode dumps or play-by-play.
- **Timebox by max payout.** A micro-bounty (a few hundred USDC, internal review, anonymous advisory) gets one pass — known-issues ledger → invariant read → one hypothesis. Reserve the full escalation for programs whose max justifies it.

Concrete build / test / invariant / diff commands plus the fixture-inheritance and liquidation-PoC recipes: `references/foundry-audit-execution.md`.
