---
name: immunefi-sc-bounty
description: Use when hunting an Immunefi smart-contract bounty.
version: 1.5.0
author: hermes-curator
license: MIT
metadata:
  hermes:
    tags: [smart-contract, bug-bounty, immunefi, solidity, foundry, defi]
    related_skills: [solidity-auditor, x-ray, web3-poc-foundry, web3-triage-report, web3-bug-classes]
---

# Immunefi Smart-Contract Bounty Hunting

Workflow for a smart-contract bug-bounty engagement on Immunefi (also HackenProof / Code4rena / Sherlock), optimized for fork-heavy DeFi/lending protocols that require a Foundry PoC against deployed code.

## When to Use
Run this when the task is a smart-contract bug bounty (Immunefi or similar) on a Solidity/DeFi protocol — especially a fork of an audited base (e.g. a lending protocol forked from Morpho Blue) where the payout requires a Foundry PoC against deployed code.

## Step 0 — State required inputs up front
Multi-step hunts need a mainnet RPC (archive preferred) to run fork PoCs. Name the one external dependency (RPC URL) at the start, and obtain one by probing instead of trusting a vendor name: loop a handful of keyless endpoints with a single `eth_blockNumber` POST and keep the first that answers, then export it as `RPC_URL` for every `cast`/`forge test --fork-url` call (recipe: `references/deployed-scope-verification.md`). Public RPC availability rotates — a host that worked last month returns 401/402 today — so never bake one endpoint into the runbook. Do NOT stall asking for private keys or accounts — SC audit needs no signing, only the deployed fork + PoC.

## Step 0b — Filter by payout constraints first
When the user constrains payout (for example "no KYC" or "pays USDC"), read the program `information` page and apply the constraint before cloning anything:
- Treat a program as no-KYC only when the page does **not** show a "KYC required" tag; a program with that tag is out regardless of its headline maximum.
- Prefer programs that state the payout asset and `PoC required`. A no-KYC program that pays USDC and accepts a fork PoC is actionable; a no-KYC program with no stated payout path is not.
- Do not rank by headline max bounty alone. Weigh **newly authored surface × number of independent audits**: a lightly audited $50k target with a small fork-only delta is often better EV than a $500k flagship with 3–5 audits and a `Known_issues` list.
- Check whether the program is humans-only or bans automation before investing — those require a different collaboration model.
Details and a candidate comparison table: `references/no-kyc-program-selection.md`.

## Step 1 — Read the program before touching code
Pull all tabs plus the audit repo:
- `.../bug-bounty/<slug>/information/` — rewards, primacy of rules, attack-window policy, PoC requirements, prohibited activities.
- `.../bug-bounty/<slug>/scope/` — in-scope assets, the listed impacts (Critical/High/Medium/Low), out-of-scope list, and the definition of known issues.
- `.../bug-bounty/<slug>/resources/` — repos, specs, FORK_NOTES, whitepaper, audit-report links.
Record: max bounty, which code is "deployed" (bytecode at the address page), the release-tag rule, and the exact in-scope impact list.
- The scope table **truncates addresses** (e.g. `0x49AA…7d28`). Fetch the scope page's raw HTML and regex `0x[0-9a-fA-F]{40}` to recover the full addresses.
- While on `information`, **count the program's audits** and open `Known_issues` — this drives the EV triage in the Pitfalls.
- **Read the target repo's own `AGENTS.md` / `SECURITY.md` / `Known_issues` before auditing code, and turn them into a do-not-report filter.** Mature repos put explicit non-issues, out-of-scope clauses, integration dependencies, and PoC prerequisites there. Copy every non-issue/out-of-scope line into `AUDIT-NOTES.md`, then grep each candidate hypothesis against that list before writing a PoC — a match is a disqualifier, not a lead (a repo may explicitly list "external liquidation leaving the position unhealthy" and "deleverage lacks slippage because maxDebt is the guard" as non-issues). Follow the stated PoC rules too: some repos require a fork test with no mocking, so a mocked reproduction is not acceptable evidence.

## Step 1b — Pull verified source when only addresses are given
Many programs list **verified addresses with no repo link** (BoringVault-style deployments often list a dozen). Get source per-address, cheapest first:
- **Source fallback ladder (try in this order):** (1) **Blockscout v2** `GET https://eth.blockscout.com/api/v2/smart-contracts/<addr>` → `name`, `is_verified`, `compiler_version`, `source_code`, `additional_sources[]`, `abi`, `implementations[]`. Per-chain instances are hit-or-miss: some answer, some return a Cloudflare `Just a moment...` HTML challenge, some 404. (2) **Sourcify server API** `GET https://sourcify.dev/server/files/any/<chain>/<addr>` → `{status, files:[{path, content}]}`; a `partial` match is still a complete, greppable source tree (its `metadata.json` entry embeds every file under `sources`). Do not use `repo.sourcify.dev/contracts/full_match/...` for partial matches — it 404s. (3) **Etherscan v2 with a free key** — v1 now answers `NOTOK: deprecated V1 endpoint`, so keyless `getsourcecode` is not a fallback at all.
- **When a public repo exists, prefer raw GitHub + the tree API over a giant explorer JSON.** Fetch the exact file from `raw.githubusercontent.com/<org>/<repo>/<branch>/<path>` (Python `urllib` works) and list the repo with `api.github.com/repos/<org>/<repo>/git/trees/<branch>?recursive=1` to find audit PDFs and chain-specific variants. An explorer response can be 100k+ and too large to read inline; the raw repo file is complete and greppable.
- **The listed asset is often a proxy or delegator.** Pull the implementation too (`implementations[]` in the Blockscout JSON; trust that field over a guessed EIP-1967 slot, which can read `0` on code-replacement proxies like `L1ChugSplashProxy`). Shell contracts are 50-line forwarders — the fork-specific logic lives in the implementation's own `additional_sources`. Recipe: `references/deployed-scope-verification.md`.
- **Etherscan API v2 with a free key, for chains without Blockscout:**
  `GET https://api.etherscan.io/v2/api?chainid=<id>&module=contract&action=getsourcecode&address=<addr>&apikey=<key>`
  — one key (free, no KYC, etherscan.io/register) covers every Etherscan-family chain incl. BSC 56, and the response carries `SourceCode`, `ABI`, `ContractName`, `CompilerVersion`. Put that signup in the needs-list up front instead of probing mirrors one by one: Routescan answers `chain not supported` for 56, and reader proxies (r.jina.ai) land on the explorer CAPTCHA.
- The scope payload already carries the explorer links: regex `"url":"(https?://[^"]+)"` in the `/scope/` HTML to get address→asset-name order in one pass, then fetch source per address.
- Save each `source_code`, then read the money-path contracts first (entrypoint/station, vault manager, fee module, decoder last = inherited base).

## Step 1c — Pin the deployed tree from the deployment-verification audit
A shipped-to-mainnet program almost always attaches a **deployment / bytecode-verification** report (Cyfrin, MixBytes, Statemind) next to the code audit. It is the best source for: every deployed address and proxy, which address is an implementation vs a live proxy, the **deployed commit**, the exact compiler settings (version, EVM target, optimizer, viaIR, bytecodeHash), the EIP-1967 implementation slots at a pinned block, and the live wiring (which controller / guardian / oracle / vault a market id resolves to, plus caps, LLTV, delays).
Extract it before writing code, then reconcile with the repo: `git log --oneline <deployed-sha>..HEAD -- src` and `git diff --stat <deployed-sha>..HEAD -- src`. Analyze the **deployed tree** — if `src` moved past the deployed commit, that newer code is out of scope and a bug there pays nothing, no matter how good it is. Many repos also record the live deployment under `deployed/<network>/` and ship a fork fixture under `test/deployment/`; reuse those instead of re-deploying by hand.
Then read live state with `cast` (market params + `market(id)` state, `totalAssets`, oracle `price()`, pause/freeze flags, proxy implementation slot) so you know what is actually at risk before hunting.

## Step 1d — Compute the funds-at-risk basis, not the TVL
Read the *rewards body*, not only the impacts table. Payout is computed from a stated basis: commonly 10% of funds directly affected, capped, with "funds at risk" defined per asset — and frequently **an empty market counts at its full supply cap** (award capped at 10% of the affected market's supply cap). A market holding dust TVL can therefore still carry a large award, so a PoC that only works on a fresh market is worth building. Conversely, lent-out tokens count only if the attack makes lenders lose them. Put the calculation in the finding from the start: affected asset, one listed impact, funds at risk, arithmetic.

## Step 2 — Scope discipline
- Only **deployed** code counts: bytecode at the addresses on the deployed-contracts page. Repo HEAD / develop / feature branches are NOT in scope; only release/tag versions.
- Testnet-labeled assets are out of scope.
- Every finding maps to ONE listed impact (primacy of rules). Severity is set by the program's impact list, not by how dramatic it sounds.

## Step 3 — PoC requirements (Immunefi SC, standard)
- PoC runs against the **deployed contracts on a fork** (Foundry) and sends **real transactions** — never direct writes to storage/balances.
- Include affected asset + one impact + **funds at risk with the calculation**.
- Only attacker / ordinary-user txs (an already-published governance action with its published params is allowed).
- Start from `immunefi-team/forge-poc-templates`.

## Step 4 — Known issues disqualify — clear them first
A finding matching ANY of these is rejected as known:
- anything in the program's **audit reports** (protocol's own + the upstream fork's audits, e.g. Morpho Blue / IRM / Bundler3);
- behavior the **whitepaper / design specs / README** describes as intended or accepted-risk;
- cases a **test** shows as expected; open/closed GitHub issues with the same root cause.
A **bypass of a published fix** is a new issue and stays eligible. Read specs + audits BEFORE hunting; note which edges are already documented so you don't re-find them. Read the exclusion list literally: some programs exclude **only** trusted-roles/config (a fresh DEX may not exclude test-shown behaviour at all) — on those a green suite is NOT a disqualifier; keep hunting.

Operationalise this before hunting:
- Extract every audit PDF to text once (`pymupdf` in the repo venv — `pdftotext` may not be installed) and build a single `findings_known_index.md` by grepping the finding-ID headings (`[M-3]`, `[L-19]`, `[I-04]` …). Grep that file and the raw text before calling anything a finding; the fastest way to burn an hour is re-deriving an M-3 that was accepted a month ago.
- Grep the raw extracted text for the **accounting variables your hypothesis touches** (`totalDelegated`, `totalAssets`, `rate`, `slash`, `clawback`, `exchangeRate`), not only finding-ID headings. Audits title a finding by its symptom ("unhandled error in emergency clawback execution may prevent accounting lost funds"), so a variable-level hypothesis can already be listed as Fixed while matching no ID you would guess.
- **A public third-party writeup** (blog, GitHub security repo, portfolio post) on the same contract makes the same impact ineligible — treat it as known. But verify its factual claims against live state before reusing or dismissing it: these writeups are often AI-generated and wrong about counters, guards, or which function is even reachable. A wrong mechanism can leave a genuinely different impact eligible; the identical frozen-funds story does not become new because the writeup got the root cause wrong.
- Then **attack the fixes**: for every Medium/High touching your surface, locate its fix in the deployed code and try to break the fix. A bypass of a published fix is expressly eligible, and late-cycle fixes are the least-reviewed lines in the diff. On a target that reads as "exceptionally well built", this is the highest-EV angle and should be tried before another full manual pass. Read the project's response note in the report before judging the fix: responses often say "implemented an alternative approach, not try/catch", and the code fixes it with a different branch than the recommendation — miss that note and you will wrongly report the finding as still open.
- If `Known_issues/README.md` lists a component under "reported / fix pending" with no detail, treat that whole component as a conflict zone: a new report there can be rejected for sharing the root cause. Hunt outside the listed components, or wait until the fix and its diff are public.

## Step 5 — Hunt the fork delta, not the audited core
For a "fork of X" protocol the battle-tested upstream core is low-yield. Concentrate on the **newly authored (fork-only) modules** — the diff from the fork point (FORK_NOTES names the upstream commit). For a Morpho-Blue fork lending protocol the high-novelty surfaces are: Exit Books, Settlement Queue, Market Controller + Guardian signals, custom oracles (trailing-anchor), the ERC-4626 vault accounting boundary, and the guardian-daemon signing key. Run `x-ray` / pre-audit over the delta first.
The same applies to a **framework deployment** (BoringVault/7Seas Manager + RolesAuthority + Accountant + Teller + Decoder, or an Aave/Compound integration): the framework is audited open-source, so audit the thin custom contracts (an RFQ `*Station`, a `DistributorCodeDepositor` + fee module, a custom decoder), not the inherited base.

## Step 5b — Parallelise by novel subsystem
Split the fork-only delta into one subagent per subsystem (oracle, settlement/queue, collateral activation + throttle, exit books + 4626 vault, auth/proxy/live config). Every child needs: the deployed addresses and deployed commit, a working `RPC_URL`, the path to the extracted audit text, an explicit do-not-report list, and an output contract — `findings/<axis>.md` with file:line evidence, a test under `test/fork/PoC_<axis>_<name>.t.sol`, and real `forge test` output or an honest negative. Steer all of them at the fix-bypass angle for the H/M findings that touch their surface. A child's summary is a self-report: re-read the PoC and re-run the test yourself before you believe a claim.

## Step 5c — Build the PoC on the repo's own fork-test harness
Do not hand-deploy the protocol or invent a test base. Mature repos ship a fork suite that already wires the real deployed addresses; reuse it:
- `grep -RIn "function setUp\|function test_.*[Ss]etup" test | head -20` to find the base contract and its setup helpers.
- Make your PoC contract `is <RepoTestBase>` (the suite contract) and call its existing `test_*Setup()` helpers directly from your test body — inherited `test_*` functions run as ordinary calls inside your test.
- Fork suites are often gated behind a Foundry profile. Read `foundry.toml`; if the suite lives under `[profile.mainnet]`, run `FOUNDRY_PROFILE=mainnet forge test --match-test <yourTest> -vvvv`.
- Assert preconditions before acting (`console2.log` health factor, `canLiquidate()`, `maxRepay()`, `maxRelease()`), then make the attack call and assert the state delta.
- When the pass ends, remove temporary PoC files; `git status --short` in the clone must be empty. Put what was tried (including negatives) in `AUDIT-NOTES.md`, not in the repo.

## Step 5d — Invert the impact list when the first pass is clean
A clean read does not mean the surface is exhausted. The next pass must be driven by the program's own impact list, not by re-reading the same files.
- Write each listed Critical/High as a falsifiable condition in one line ("a swap settles at a price outside [bid, ask]", "a feed slot is written by a non-pusher", "a fee setter stores a value above its cap").
- Map each condition to the exact functions that could produce it, then review only those paths line-by-line. A review that cannot name the violating line is not a finding.
- Check the guard **and the branch where the guard is skipped**: sentinel/disabled values, zero/max sentinels, immutable-vs-mutable provider, `type(uint16).max` disables a check, `timelock == type(uint256).max` means immutable. Skipped and last-value branches are where guards die.
- If the mapping is exhausted with no violating line, declare the target clean and pivot or fuzz — do not start another full read of the same files.
Per-primitive checklist for price bands/staleness, oracle pusher auth, timelocks/fee caps, and router payment helpers: `references/impact-driven-deep-pass.md`.

## Step 5e — Diff guard coverage across sibling entrypoints
A pause/allowlist/cap guard is only a class fix if every entrypoint that moves the same asset carries it. Enumerate the deposit/withdraw family (`deposit`, `depositWithId`, `depositWithPermit`, `depositNative`, `depositNativeWithId`, …), then diff their modifiers and preconditions against the deployed proxy.
Prove a missing guard with a **zero-amount differential**:
1. Read the live flag (`depositsDisallowed()`, `paused()`, `isPaused()`, `frozen()`) — not the repo.
2. `cast call` the guarded entrypoint from a fixed `--from`; it must revert while the pause is active.
3. `cast call` the unguarded sibling from the same address with amount `0` (and `--value 0` for native). A `0x` success while the guarded call reverts isolates the absent modifier: the token transfer is a no-op, so balance/allowance cannot explain the difference.
4. Repeat on every in-scope chain; bridges often share one implementation.
Do not claim funds were lost from the zero-amount result. State the pause bypass and the user path that reaches the unguarded function; prove the deposit is not credited (deprecated/disabled off-chain processing) before rating High. If a nonzero PoC is required, build a fork test with a mock ERC20 or a real-token `deal`; never move mainnet funds.
Recipe: `references/guard-bypass-differential-poc.md`.

## Step 6 — Tooling
Check `skills_list` first — much is already installed locally (see `references/tooling-and-skills.md`). Only then add packs/tools. Vet any GitHub skill repo before activating (skills carry instructions = prompt-injection surface).

## Pitfalls (rule + why)
- **Triage EV before sinking hours: count audits + read `Known_issues` first.** A program with two-plus independent audits (e.g. `Zellic ×2 + Sherlock ×3`) plus a `Known_issues` list whose prime surfaces are marked "fix pending" is hardened — those root causes are **not eligible**, and the rest rarely has an obvious hole. Decide at Step 1 whether the program is worth the read; don't consume the whole codebase before realizing the surface you'd report is already known.
- **A behavior written in the spec is a known issue.** If `docs/specs/*.md` explicitly documents it (rounding boundaries, "reviving" requests, tie-breaking, a token that griefs a recipient), triage rejects it as intended. Hunt for what the spec does NOT cover, or a bypass of a documented fix — don't spend time "finding" documented design.
- **Don't report a theoretical access-control / IDOR bug you cannot prove.** A cross-user claim with no valid foreign object id (no second account, no obtainable id) is rejected as theoretical — it needs a real two-account PoC. If you can't obtain the id, say so and don't file it as a paid finding.
- **Attack window is bounded.** Only the initial window counts; ~1 hour if an emergency pause can stop the attack, else governance-upgrade time. A slow/noisy exploit that only drains funds outside the window doesn't count.
- **Respect an explicit "stop".** When the user says stop, halt all tool calls immediately, report one-line status, and await direction — do not keep executing.
- **A hardened fork (two recent pro audits + exhaustive specs) survives a full manual read.** When the delta keeps yielding only documented edges, stop re-reading: switch to an invariant fuzz harness (`halmos`/`medusa`/`fizz`) aimed at the accounting boundary (share/index accounting, settlement rounding, vault `_managedSupplyShares`), or conclude honestly "no confirmed finding" and offer the pivot. Never fabricate a Critical to fill the gap.
- **A failing fork `setUp()` is not a failed build.** Fork-heavy repos often have no local unit tests; `forge test` fails without a reachable archive RPC. Run `forge build` as the compile gate, export a working `RPC_URL` before judging fork tests, and do not report an environment failure as a product bug.
- **On a resumed engagement, read the repo's own pass log before hunting.** These engagements span sessions; the working dir usually carries `AUDIT-NOTES.md` (what was read, what was ruled out and why, which edges are documented) plus a `findings/` dir. Read it first and continue from its open questions — re-running a finished pass wastes the session and re-derives the same negatives. Then check whether the upstream repos moved (`git fetch` + `log --oneline HEAD..@{u}`): new commits, and especially new fixes, are the freshest attack surface and may not be in your last pass.
- **A passing PoC test with no failing assertion is not evidence.** If your new test exits 0 while only logging values, it proves nothing — add an explicit `assert*`/`expectRevert` or delete it. A green suite can be a prerequisite check, not a reproduction. Conversely, the exit code IS the verdict: `forge test` exit 0 means every assertion passed even when the captured output is one summary line. Add the missing assertion once, but do not rerun a green test hunting for visible output; when you need the trace, run `-vvvv` redirected to a file and read that file. Confirm the suspect path actually ran: grep the `-vvvv` trace for the target function/event — an empty grep means the test never exercised the hypothesis, so delete it and record the hypothesis INVALIDATED in `AUDIT-NOTES.md` instead of counting the green run as a pass.
- **When a fork PoC reverts in setup, diff your approvals/pranks against the repo's reference test before suspecting the protocol.** Fork tests need the same `deal`, ERC20 approvals (approve the vault and Permit2 exactly as the reference does), `enableCollateral`/`enableController`, and warps; a missing approval mimics a contract bug and sends you down a false trail.
- **Select the repo's Foundry profile before concluding tests are missing.** `Warning: No tests found in project!` is often a profile gate: inspect `foundry.toml` and rerun with `FOUNDRY_PROFILE=<profile>`.
- **A symbol missing from the leaf contract is usually in an inherited base.** `grep -RIn` the whole `src/` tree before concluding a function or path does not exist; vault implementations routinely inherit deposit/withdraw/health logic from an abstract base, and a leaf-only grep returns empty on a real path.
- **Aave liquidation forks: HF < 0.95 means 100% close factor.** To exercise a partial liquidation, compute the liquidation threshold that puts HF just inside (0.95, 1) (e.g. `ltBps = debt * 0.98e4 / collateral`); blindly lowering LT produces a full liquidation and hides the partial path.

Aave-integration invariants that kill common false leads (aToken transfer rounding, `finalizeTransfer` health gate, partial-liquidation close factor, wrapper rebalance exactness): `references/aave-integration-audit.md`.

## User preferences (this user)
- **Honest severity only — never fabricate a Critical.** Report what is provable; state plainly when something is a dead end or theoretical instead of inflating it.
- **A clean negative beats a weak filing.** Do not submit a Low/dust issue or an unproven design-risk guess just to have something to show; state the negative and offer the pivot.
- **Lead with the number/result**, then the detail. Concise; no long mode or tool dumps.
- **Before a multi-step run, give a short needs-list** (what input you require, e.g. an RPC URL) plus a realistic outcome expectation.
- **Local arsenal first, install second**; vet third-party skills before loading them.
