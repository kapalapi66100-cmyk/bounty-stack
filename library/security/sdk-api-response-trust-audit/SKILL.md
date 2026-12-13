---
name: sdk-api-response-trust-audit
description: Use when a client SDK turns API JSON into signed txs.
version: 1.1.0
author: hermes-curator
license: MIT
metadata:
  hermes:
    tags: [web3, sdk, bug-bounty, client-side, trust-boundary]
    related_skills: [web3-audit, bug-bounty]
---

# SDK / API-Response Trust-Boundary Audit

## When to Use

A bug bounty (or review) targets a **client SDK or wallet integration that takes a server/API JSON response and turns it into a transaction the user signs**, or into any privileged on-chain action. Think DEX-aggregator / swap / bridge / routing SDKs, `prepare-then-sign` flows, approval builders. The bug class is the *trust boundary*: which fields of the signed transaction are constrained to what the user requested, and which are taken verbatim from the server.

## Core model (state this before reading code)

Server JSON → SDK decode → invariant checks → build `TransactionRequest{to,data,value,chainId,from}` → wallet signs/broadcasts.

For **every** field that ends up in a signed tx (`to`/recipient, `data`/calldata, `value`, `chainId`, `from`, approval `spender` and amount), ask: *is this constrained to what the user asked for?* If a malicious or compromised API can set it freely, signing drains funds or grants an allowance. That is Critical in almost every program that scopes client tx-building.

## Fingerprint the deployed surface first

The endpoint in scope is often **not** the repo with the same name. Fingerprint before reading: for an MCP host, `POST /mcp` with `initialize` + `tools/list` and compare `serverInfo.version` and the tool names/schemas against the repo; for an API, hit `/api/version` and the OpenAPI document. A hosted "registry + codec (zero RPC)" server with six tools can be implemented in the *API* repo while the same-named repo ships a local stdio server with a different tool set and version. Audit the implementation that answers requests — the repo you cloned is only evidence about it, not the thing itself. Recipe: `references/deployed-surface-probes.md`.

## Procedure (gap-first, not read-in-order)

1. **Dupe-check is STEP 0.** Search the repo's public issues, advisories, and the program's disclosed reports for the same class *before* deep work. A public issue that claims the same root cause (even with no PoC) makes a later submission a dupe — confirm its status before investing or submitting. Never re-report a known issue. For client-SDK programs also read the program's **paid-reports/payout list**: it names the exact root causes already paid and the boundaries of the fixes. A paid sibling (e.g. the same check in another entrypoint) means audit the remaining entrypoints, not re-file the fixed one.
2. **Map the pipeline by grep, not by reading top-to-bottom.** Find and read, in this order: the invariant/assert function (`assert*Invariants`), the field decoders, the tx builder (`createTransactionRequest` / object with `to:` `data:` `value:` `from:`), and the layer that actually signs/broadcasts (viem/ethers/privy adapter).
3. **Compare step-type validation for asymmetry.** SDKs often apply strict checks to one step type and forget another. Classic: **approval steps** get `recipient == token`, `value == 0`, and calldata must be the *canonical* `approve(spender, amount)`; the **execution/swap step** only gets `chainId == source` + `sender == wallet` and nothing else — leaving `to`, `data`, `value` fully attacker-controlled. The asymmetry IS the finding.
3b. **Enumerate the named-template/action allowlist and read its guard.** When a server response is validated against a per-template table (`{template: [[conditionKind, target], ...]}`), diff the table against the set of templates the entrypoint accepts and read the guard's boolean. An explicit exemption (`if (!shape && template !== "X") bad(...)`) means that template gets **no** condition check at all. For each listed template, also check which condition fields its branch binds: a generic `kind`/`target` compare leaves `data` and `value` (threshold, poolId, quorum, window) chosen by the server. Recipe: `references/template-condition-allowlists.md`.
4. **Attack the "simulation" defense.** If the SDK has a `simulate*`/`estimateGas` step, read what it asserts. Gas estimation that merely checks the tx *would not revert* is **not** a drain defense — `transfer(attacker, balance)` estimates fine. Treat gas-only simulation as no protection.
5. **Grep for a target allowlist.** `allowlist|knownRouter|knownTarget|expectedTarget|isTrusted`. Absence of any known-`to` check means the recipient is arbitrary.
6. **Check the other endpoints too.** Recovery/status flows (`prepareRecoveryExecutionPlan`, status-driven action builders) frequently carry `recipient/calldata/value` from the server into a signable plan with zero content validation — often a distinct-enough surface from the main quote path.

## Pitfalls (rules + why)

- **Shape validation is not intent validation.** `isAddress(to)`/hex checks only prove `to` is *a* valid address; they never prove it is the *expected* address. Do not accept "the field is validated" when the validation is structural.
- **A template-specific exemption in an allowlist guard is the finding, not a documented exception.** If the table has no entry for template X and the code says `template !== "X"`, the entire condition-validation block is skipped for X; a hostile server can return any condition kind (e.g. `time_after` already true) and the SDK signs it. Report against the exemption line, and state why the sibling entrypoint's fix does not cover this one.
- **Kind/target checks do not bind the threshold.** Comparing only `(kind, target)` proves the condition reads the right contract, not the right value: a server-chosen `value`/`data` can make a real kind/target trivially true (max threshold, wrong poolId). Check that every user parameter (price, amount, deadline, quorum, token) has a matching field comparison.
- **A constraint gated on `authorization`/metadata silently skips tx without it.** If the strict `to==token && from==owner` check lives inside an integrity function called only when `transaction.authorization` exists, every execution/swap step (no authorization) bypasses it. Read the call-site condition, not just the check body.
- **Canonical-encoding checks only protect the calldata, not the recipient of the tx.** Approval calldata can be the exact canonical `approve(spender, amount)` while `spender` is attacker-chosen and `amount <= inputAmount` — that grants an allowance to the attacker. "drains user approvals" counts as Critical in many programs.
- **A public GitHub issue claiming the bug = dupe risk even without PoC.** First-to-report is judged on root cause, not on who wrote the better PoC. Confirm known-status before submitting; otherwise it is grief.
- **Instances of one root cause are ONE finding.** Unvalidated `to`/`data`/`value` on the quote execution step, on the recovery/status action builder, and on the approval `spender` are three *instances* of the same root cause, not three classes. Package them as one report with one PoC each — that is the strongest, most defensible submission and it still beats a public issue that names only one instance. Reserve "second finding" for a genuinely different bug class.
- **A hosted endpoint is not the repo of the same name.** Same version string, same product, different codebase: a hosted MCP can be a zero-RPC codec living in the API worker while the same-named repo is a local stdio server. Always `initialize` + `tools/list` first and diff tools/schemas/version; auditing the wrong tree wastes the whole session.
- **A pure (zero-RPC) decoder cannot authenticate the result — the caller-pinned minimum is the defense.** In `prepare → run eth_call yourself → decode` flows the result is caller-supplied, so a self-consistent forgery is always possible; the only real guard is refusing calldata unless the caller supplies a floor from its own source (`min_required`), and requiring the decoded result to encode that same floor (`result_mismatch` when it was added after the fact). Check the decoder comments for a prior disclosure before claiming "forged result accepted" — this class is routinely already reported and fixed.
- **Provider-text hygiene (ANSI/OSC/bidi/tag chars) is not a finding without a live sink.** Missing sanitization in one producer is Low/defense-in-depth unless a reachable renderer writes the bytes raw. Check the host's renderer first (e.g. a CLI that strips OSC and parses ANSI into styles neutralizes clipboard/link injection); a data-only gap that every sink already sanitizes is not Medium.

## PoC (white-box, no network, no real funds)

Prove the drain with a **stubbed fetch returning a crafted quote**, then inspect the plan the SDK produces. Reuse the repo's own valid test fixture and mutate only the execution tx (recipient→token/attacker, calldata→`transfer`/`transferFrom`, value→`0`) — that keeps every unrelated invariant satisfied so the PoC isolates the real gap. Concrete tsx harness: `references/mock-server-poc.md`. For a plain-JS SDK served live from the program's domain with a template endpoint, stub the template fetch, any price fetches the SDK makes for fee caps, and the wallet's `sendTransaction`; decode the captured calldata with the known ABI and print the condition tuple. Variant: `references/template-condition-allowlists.md`.

Success criterion (assert in code, print it): SDK accepts the quote (`state === 'ready-to-execute'`), `plan.steps[0].to === token`, `decodeFunctionData(plan.steps[0].data)` yields `transfer(attacker, amount)`. That plan, signed, moves the user's own tokens with no approval.

## False-positive guards (verify these are bound — do NOT report if they are)

- **Plan-id / content binding.** If `plan.id` (e.g. `computeExecutionPlanId`) hashes the **full** step content (`to`, `data`, `value`, `operation`, `authorization`), a plan-id↔transaction mismatch (TOCTOU) is NOT a bug — the id commits to exactly what gets signed. Confirm it covers `to`/`data`/`value` before claiming anything.
- **Executor binding.** If the signing adapter calls something like `validateExecutorBinding(plan, account.address, chain.id)` before `sendTransaction`, then `from`/`chainId` are bound to the connected wallet — the exploitable gap is `to`/`data`/`value`, not the account or chain. Don't report a "wrong chain/account" bug when this is enforced.
- **Amount & decoder strictness.** When the response `inputAmount.raw` must equal the requested raw, and display fields are cross-checked (e.g. slippage `percent` must equal the value derived from `bps`), the server cannot silently change amount/scale. Only report decimals/slippage "confusion" if a raw amount actually diverges from what the user requested.
- **Approval-path PoC needs a stubbed RPC client.** `state: 'approval-required'` fires only when an allowance read returns < required, so the harness must stub `publicClientProvider` too (`chain.id`, `getBlockNumber`, `readContract` → `allowance = 0`) on top of the fetch stub — otherwise the SDK skips the approval and goes straight to execution, and the approval-spender drain never reproduces.

## Verification breadth — SAST + black-box sweep, then stop

Make a "one class" verdict credible by sweeping the rest before concluding:
- **SAST:** semgrep is a Python package — `npx semgrep` fails ("could not determine executable to run"). Install then scan: `python3 -m venv /tmp/sgvenv && /tmp/sgvenv/bin/pip -q install semgrep`; then `/tmp/sgvenv/bin/semgrep scan --config=p/typescript --config=p/secrets --config=p/owasp-top-ten --metrics=off --no-git-ignore src`. `--config=auto` refuses to run with metrics off, so name explicit rulesets. Confirm the rules actually loaded: a real run prints "Ran N rules on M files: 0 findings"; a silent exit can mean nothing loaded — re-run without `--quiet`.
- **Black-box API recon (scope-permitting, non-destructive):** `curl -D-` a handful of the program's listed endpoints. Check error hygiene (no stack traces in the JSON error body), that authenticated routes give a uniform `401` without a key (no unauth data leak), and note the stack (`x-powered-by`, CDN headers). Ten GETs, not a scanner. Generate test hashes with `openssl rand -hex 32` — `head -c N /dev/urandom | xxd -p` leaves a trailing newline that makes curl reject the URL as malformed.
- **The ceiling is real.** These SDKs are hardened everywhere except the one trust boundary. Once the false-positive guards below all check out, that one class IS the verdict — do not manufacture a second "Critical" from Low nits (unbounded response body, error objects retaining full body+headers, non-HTTPS baseUrl, redirect-follow). Report those as separate Low/Info, never padded into the Critical.

## Program / operator rules (always on)

- Test only where the scope allows (white-box repo at the named commit; black-box host only for its listed endpoints; staging for intrusive). Do not assume mainnet testing is allowed.
- Mock fetch / local stub = no network, no real funds, no other users. Never use real wallets to demonstrate.
- **Draft only. Never submit/email until the operator says go.** Do not oversell severity; a claim without a reproducible PoC is a hypothesis, not a finding.
- Report the dupe reality honestly and let the operator decide submit-vs-pivot.
- **A "hardened, no finding" verdict needs executed evidence, not code-reading impressions.** Before saying a surface is clean, run the repo's own suites and build the harnesses: parity diff for ports of one spec, mock-RPC alignment fuzz for batched reads, and a live end-to-end test of the decoder guard. Deliver the assertions and artifacts (`references/port-parity-and-mock-rpc.md`). Never fabricate a finding to look productive — a second rejection costs more credibility than an honest zero.
- **Read the release notes and the project's own known-limits section before reading code.** A repo-scoped program's changelog names the surface that just moved and the external reports already fixed; a component "unchanged since vX" is not where the fresh bugs are. Documented gaps ("no rule", "known issue", "not verified") are prior knowledge, not findings — verify the changed surface and record reviewed vs remaining surface in `AUDIT-NOTES.md`.
