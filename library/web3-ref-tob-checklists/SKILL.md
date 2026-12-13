---
name: web3-ref-tob-checklists
description: Use when scoping or driving a smart-contract security review that needs attack-surface checklists. Trail of Bits style checklists: what to review, secure-development patterns, program analysis.
---

# ToB-style audit checklists (reference)

Installed from `crytic/building-secure-contracts` (shallow clone, 2026-12).

## Layout
- `references/development-guidelines/` — the real checklist set: `review_checklist.md`, `guidelines.md` (secure-dev patterns), `code_maturity.md`, `workflow.md`, `token_integration.md`, `non-standard-tokens.md`, `incident_response.md`, `rekt-test.md`.
- `references/program-analysis/` — tool chapters only: `slither/`, `echidna/`, `medusa/`, `manticore/`.
- `references/not-so-smart-contracts/` — vuln-class index the guidelines reference.

## How to use it
1. Open `references/development-guidelines/review_checklist.md` plus `guidelines.md`; walk each item against the target module (each question is a "review this and prove it" item).
2. For the module's shape, open the matching chapter under `references/not-so-smart-contracts/` or `references/development-guidelines/token_integration.md` for ERC-20/4626 assets.
3. Turn every unanswered question into a concrete grep or fork test — a checklist item you did not verify is not covered.

## Rule
The checklist decides *what to doubt*; it never decides *what is true*. Only target code and runnable PoCs do.
