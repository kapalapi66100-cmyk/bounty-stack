---
name: deployed-defi-bounty-verification
description: Use when bounty-hunting a live deployed DeFi protocol.
version: 1.0.0
author: curator
license: MIT
metadata:
  hermes:
    tags: [smart-contract, defi, bounty, foundry, mainnet-fork, immunefi]
    related_skills: [smart-contract-audit-foundry, immunefi-sc-bounty, lido-audit]
---

# Deployed DeFi bounty verification

## When to Use

Use for a bounty on code that is already **deployed on mainnet** and has a **public audit report**
(Immunefi-style "deployed only" scope), where the deliverable is a finding plus a mainnet-fork PoC.
Do not use it for pre-deployment code review (no live parameters to read, no fork to prove against) or for
CTF challenges.

For programs where the code is live on mainnet and an audit report is public (Immunefi-style "deployed only" scope).
The work is not "find a bug in the source" — it is "prove this live deployment can be made to misbehave".
Everything below is ordered because each step invalidates theories built before it.

## 0. Triage the audit report before reading code

1. Extract the report to text and build an index of every finding ID with status (**Resolved** vs **Acknowledged**).
2. Only **Resolved** items are attackable: on Immunefi a *bypass of a fix is a new issue and stays eligible*.
   **Acknowledged** = accepted risk = ineligible. Do not spend a fork PoC on an acknowledged item.
3. Read the program **scope page**, not the program summary. Exclusions live there and can kill a whole
   sub-repo (e.g. "findings in the <X> audit report" excludes anything inheriting that codebase).
4. For each Resolved item, note the fix commit and **grep the whole tree for the guard** before assuming where
   it lives. Advisories name one file; the guard often lands in a library or a different layer (a controller,
   a queue lib) than the file the advisory quoted.

## 1. Establish live truth, then theorise

Never reason from the docs' described parameters. Read the deployment:

```bash
cast call --rpc-url $RPC $CONTRACT 'lltv()(uint256)'
cast call --rpc-url $RPC $CONTROLLER 'settlementConfig()((uint16,uint96,uint96,uint16))'
cast call --rpc-url $RPC $CORE 'isInitialized()(bool)'
cast call --rpc-url $RPC $CONTROLLER 'hasRole(bytes32,address)(bool)' $ROLE $ADDR
```

Match each struct against its `types/*.sol` definition before calling it — a wrong tuple silently fails to
decode and looks like a missing function.

**Which oracle actually serves the market is a fact, not an assumption.** Call the selectors of every
candidate oracle implementation; the documented one may revert on all its own getters:

```bash
cast call $ORACLE 'price()(uint256)'
cast call $ORACLE 'anchorPrice()(uint256)'            # reverts => not the trailing-anchor oracle the docs describe
cast call $ORACLE 'getStETHByWstETH(uint256)(uint256)' 1e36   # equals price() => rate/accounting oracle
```

Write every number into your notes with the block number. Later claims must cite them (a wrong LLTV or a
wrong oracle identity invalidates the whole impact table).

## 2. Prove reachability before impact

A path you cannot enter has no severity, no matter how broken it is. Before writing "X is unreachable":

- **Check time-dependent drift.** State that only moves with time is still reachability: interest accrual
  grows a borrower's debt while a rate-based oracle leaves collateral value flat, so a max-LTV position
  drifts over the threshold and IS liquidatable. "Monotone oracle => liquidations impossible" is wrong
  whenever debt accrues. Warp and measure, don't argue.
- **Check the incentive/floor arithmetic.** Whether a dust or minimum-size position can do damage is a
  comparison, not a hunch: minimum position size is bounded below by the activation/deposit minimum, and the
  configured slice/rounding floor decides whether that minimum yields an empty or a full slice. Compute both
  before writing a PoC; if the floor exceeds the minimum, the hypothesis is closed on arithmetic and only a
  governance-parameter change reopens it (say so in the report).
- **Compare against the incentives.** Liquidation incentive vs safety buffer decides whether a threshold
  liquidation produces bad debt at all. Compute it from the live liquidation-cursor formula and validate it
  empirically in the PoC (`seized_value / repaid_debt`).

## 3. PoC in the repo's own fork harness

Use the project's existing fork tests and helpers instead of inventing a standalone script — the recorded
mainnet block, bound market and token approvals are already solved. Concrete recipes (RPC env var, anchor
artifact builds, mocking the rate function the oracle actually reads, queue-root preconditions) are in
`references/fork-poc-harness.md`.

## 4. When a PoC reverts, suspect your harness first

Two revert classes that are almost always the test's fault, not a finding:

- **Arithmetic underflow on a balance delta** — you captured `balanceOf` before minting/depositing. Take the
  "before" snapshot immediately before the measured call.
- **"position is healthy" on a second liquidation** — near max LTV the health headroom is ~0.1%, so any
  partial liquidation larger than that restores solvency. Sequential-liquidation tests must repay dust-sized
  amounts, or re-warp time to re-cross the threshold.

Only after both are excluded is a revert evidence about the protocol.

## 5. Severity and report discipline

- Self-assess against the NatSpec/spec, not against your model of fair pricing. **If the assumption you
  exploit is documented in the spec, it is Informational/Low and say so** — then state exactly what would
  upgrade it (a price band, an oracle swap, a parameter change).
- Every claim cites `file:line` or real `forge test` output. No inferred numbers.
- Keep a `findings/STATUS.md` rolling log by round (what was tested, what was measured, what was closed and
  why) plus one report file per lead; a verified negative with a reusable harness is a deliverable, not a
  failure.
- Never report "target down/unreachable" from proxy or RPC timeouts alone — verify through a second endpoint
  or a second source before publishing a liveness claim.

## 6. Re-verification after the target ships a new version

A deployed program can ship a new market/contract version while a draft advisory is still waiting. Never update or submit the advisory against the old commit — re-verify first, with the identical PoC and the identical test conditions.

1. Pull the latest code and read the project's own security review/changelog **before** coding. Build the finding-ID index (`B-*`, `R-*`, `F-*`) with status and root cause. That is the dupe-check.
2. Re-run the existing PoC unchanged against the new commit. Do not adapt assertions, parameters, or setup to make it pass — a test you tuned is not evidence.
3. Classify each finding honestly:
   - **STILL VALID** — PoC passes on the new code; update the advisory's affected address, commit hash, and rerun output.
   - **FIXED** — PoC no longer reproduces; record which version fixed it and the failing evidence. Do not resubmit.
   - **DUPLICATE** — same root cause as a documented review item; name the ID and the mechanism. A residual of a documented fix (e.g. the pre-liquidation half of a post-liquidation write-off fix) is a duplicate, not a new finding.
4. An **incomplete-fix bypass** is the one case that stays eligible: the prior fix rejects only the exact degenerate input, leaving the general case reachable. Re-run and label it as a bypass with duplicate risk, not as a fresh bug.
5. Evidence: keep a run log with commit hash, market address, engine/oracle addresses, full command, and gas per test. Update the advisory, the engagement state, and rebuild the submission package.
6. Submission windows: GitHub private advisories are rate-limited per repo. When the cap is hit, stop retrying and queue drafts — wait for the reset and explicit operator approval. Never submit while the window is closed.

Full recipe and decision table: `references/version-reverification.md`.

## Pitfalls

- Re-running a PoC against a new version is not copy-paste: the repo adds tests for its own fixes and the fixture changes. Run the full suite once before the targeted PoCs — a green full-suite baseline proves your PoC still compiles against the new interfaces.
- A guard can be complete for the reported input and incomplete for the class: "rejects exactly zero" does not reject "non-zero but below the minimum". Read the boundary the fix actually enforces before calling the issue closed.
- Do not leave a stale address or commit in a draft advisory after a version bump — triage reads it as an unverified claim.
- A fix can be complete while the *impact* survives in a degraded form (revert -> partial exit). Re-describing
  the acknowledged residual is a duplicate, not a bypass; a bypass must make the original revert/impact
  reachable again.
- Fork tests need the `RPC_URL` env var exported in the same shell as `forge test`; a bare run fails in
  `setUp()` with `vm.envString: environment variable "RPC_URL" not found`.
- Helper functions (`_mintWETH`, `_mintWstETH`, `_maxBorrow`) may live in a sibling test file rather than the
  shared stack base — grep `test/` for the symbol before adding a differently-shaped copy.
