---
name: defi-fork-bounty-audit
description: Audit a forked DeFi protocol for a bug bounty.
version: 1.0.0
author: hermes-curator
license: MIT
metadata:
  hermes:
    tags: [security, solidity, bug-bounty, audit, foundry]
    related_skills: [smart-contract-audit, web3-poc-foundry, omega-asset-exit-paths]
---

# DeFi fork bounty audit

## When to use
A bug-bounty target whose code is a **fork of an already-audited base** (e.g. Morpho Blue -> Lido Lend), and the program requires a **PoC running against deployed contracts on a mainnet fork**. Goal: find one real, reportable bug fast without re-reporting known issues.

## 1. Read the program before touching code
- Scope = **deployed contracts only** (bytecode at listed addresses), release/tag versions; develop/feature branches and testnet are out of scope.
- Pull the program JSON without auth: `curl -s https://immunefi.com/public-api/bounty/<slug>.json` -> `kyc`, max reward, `assets`, `impacts`, `outOfScope`, `knownIssues`. Read the impact ladder and the KYC/fee gates before cloning anything.
- **Deployment-state gate:** on the listed addresses run `cast call <addr> "isInitialized()(bool)"` (plus `totalSupply()` / market count). No initialized markets or zero TVL = pre-launch: a funds-at-risk PoC cannot be built and core paths may not be live. Cap the time spent and rotate unless the fork delta itself is brand new.
- Capture the **in-scope impact ladder** (severity -> reward) and the **PoC requirements**: funds-at-risk calculation, real txs on a fork, no direct writes to storage, attacker/ordinary-user txs only (an already-published governance motion is allowed).
- Immediately catalog **known issues** = the project's audit reports + the upstream base's audit reports + whitepaper + docs + repo tests + open AND closed GitHub issues. A bypass of a fix is still eligible. Anything the spec explicitly documents (rounding directions, revive-after-expiry, griefing, root-check gaps) is a known issue — do not report it.

## 1b — Commit-parity gate (kill a hardened fork before deep work)
Before reading code, pull the audited commit(s) from the project's audits page and compare to your clone HEAD (`git rev-parse HEAD`, or the tag the program pins). Decide fast:
- **HEAD == an audited commit, that audit reported 0 Critical / 0 High, AND the program's Known-Issues list includes "behaviour a test in these repos shows as expected"** → the surface is closed: anything you would report is an audit finding or demonstrated-expected by the passing suite. **Rotate now.** A fully-green suite on such a target is the graveyard, not a green light.
- **HEAD newer than the audit, the audit left untouched Criticals, OR out-of-scope lists only trusted-roles/config (not test-shown behaviour)** → keep hunting; a green suite does not disqualify.
Then enumerate what each fork-only primitive *drops*: a new function that reuses base accounting but removes a safety gate the base's equivalent enforced (a health check, a liquidation incentive/LIF, a price-target check) is a top Critical candidate — verify every omitted check against the spec before writing it up.

## 2. Clone everything
Target repos (core + modules), the project **audits** repo (known issues), the **upstream base at the fork-point commit** (for the diff), plus `immunefi-team/forge-poc-templates` and `immunefi-team/bugfix-reviews-pocs` (PoC format + examples of accepted reports).

## 3. Toolchain
- Foundry: `curl -L https://foundry.paradigm.xyz | bash && foundryup`.
- Python venv: `python3 -m venv .venv && . .venv/bin/activate && pip install slither-analyzer halmos`.
- Medusa: prebuilt from `crytic/medusa` releases, asset `medusa-linux-x64.tar.gz` -> extract `medusa` binary to `~/.local/bin`.
- **aderyn upstream retired its CLI** (the installer refuses and installs nothing); don't block on it — forge + slither + halmos + medusa cover build, static, symbolic and fuzz.
- **Submodule gotcha (very common on these repos):** submodules often pin **SSH** URLs (`git@github.com:...`) which fail without a key. Rewrite once, then sync:
  ```
  git config --global url."https://github.com/".insteadOf "git@github.com:"
  git submodule sync --recursive
  git submodule update --init --recursive --depth 1
  ```
  Nested submodules (a vendored dep that itself vendors the core) sometimes need the update re-run inside its own `lib/<dep>/` directory.

## 4. Differential audit — the core method
Bugs live in the **delta**, not the audited base.
1. `diff upstream/src/Base.sol target/src/Fork.sol`, plus a per-library diff. **Libraries that diff to zero mean the base accounting is unchanged** -> deprioritize the base entirely.
2. Extract the added core functions: `grep '^+' core.diff | grep -oE 'function [A-Za-z0-9_]+' | sort -u`. That set IS the new core attack surface — read every one in full.
3. Then audit the **project-authored modules** that have no upstream counterpart (controllers, vaults, oracles, queue/heap libs, exit mechanisms, ERC4626 wrappers). Highest novelty = highest bug probability.
4. For each candidate, re-read the spec: if the docs describe the exact behavior, it is a known issue — drop it or show the code DEVIATES from the doc. Rounding the docs state is out of scope; rounding used to actually take/freeze funds is not.
5. Morpho-Blue-derived forks (settle / settlement-queue / collateral-activation modules): run the invariant checklist in `references/morpho-fork-settlement-review.md` before claiming an accounting bug — the par-conversion and activation-state math usually disproves the hypothesis in one pass.

## 5. Checkpoint, don't monologue
This user interrupts long autonomous runs. After the environment is up, and after finishing each module, STOP and present status + the concrete next step, then continue. Do not run ten silent steps and dump a wall of text.
If the operator overrides a rotate verdict ("go deeper"), run ONE bounded pass over the fork-only primitives and return a hypothesis -> disproof list; do not re-audit the audited base or repeat ground already covered.

## Pitfalls
- **A `src`-only build error that names `test/...` imports is a missing nested submodule, not broken src.** Confirm src compiles with `forge build --skip 'test/**' --skip 'script/**'`; you audit src, not the test suite.
- **Don't drown in the audited base.** If the libraries diff to zero, that contract is battle-tested — spend time on added functions and project-authored modules.
- **`initialize` front-run is moot on a live deployed target** — the deployed contract is already initialized; only relevant to future deployments. Don't burn a finding on it.
- **Per-call `DOMAIN_SEPARATOR()` built from `chainid` + `address(this)` is fine** (more correct across chain splits); not a replay bug.
- **Fee/rounding asymmetries that favor the protocol** (debt rounds up, collateral seized rounds down) are bounded to ~1 share-unit and are usually documented — not exploitable by an attacker who is the one losing the dust.
- **`forge build`/`forge lint` warnings are noise, not errors.** `unsafe-typecast`, `uninitialized-local`, `calls-loop` are lint hints; the build succeeds. Don't chase them — audit the code, not the linter.
- **Run the repo's own suite as a baseline and read its invariant tests.** `forge test` (and `--match-path 'test/.../<Module>*' --no-match-path '<slow invariant>'` for subsets) shows which invariants the team already asserts — do not re-find those; the gap between what they assert and what matters is where a bug hides. On a kill-parity target you rotate anyway.
- **Read test NAMES before probing accounting.** `grep -h "function test" test/scenario/*.t.sol` — names encode the team's accepted trade-offs (`...lenderBearsRounding`, `badDebt_blocksRootSettlement`, `pendingInterest_*QuoteExecutes`, reentrancy-in-callback). A thick fuzz suite around the exact math you are probing means those behaviours are documented-expected: do not report them, pivot to fork-only primitives or rotate.
- **Slither parser crash on a newer solc yields zero output, not zero findings.** A crash such as `AttributeError: 'NoneType' object has no attribute 'to_detailed_str'` during AST parsing means no detector ran; check the solc version against slither support, stop retrying, fall back to manual review, and report "static analyzer produced no output" — never "clean".
- **`forge: command not found`** — invoke the full path (`~/.foundry/bin/forge`) until PATH is fixed; don't conclude the toolchain is missing.
- **Long tool output gets compacted mid-session.** Tee long greps, builds and call logs to `/tmp/<topic>.txt` and page them with `read_file` (<=200 lines per call); never rely on one giant inline dump surviving summary compression.
- **Verdict first, disproof per hypothesis.** When a deep pass finds nothing, return each attacked hypothesis with the exact code line / rounding direction that kills it (and point at the test that already covers it). Never inflate a dead hypothesis into a "possible issue" — this user re-verifies and will catch it.
