---
name: web3-ref-vuln-patterns
description: Use when auditing Solidity/DeFi code for known bug classes. Indexed catalogue of 38 vulnerability patterns + crytic classics, each with root cause, vulnerable snippet and mitigation.
---

# Web3 vulnerability pattern catalogue (reference)

Installed from `kadenzipfel/smart-contract-vulnerabilities` + `crytic/not-so-smart-contracts` (shallow clone, 2026-12).

## Where things are
- `references/vulnerabilities/<pattern>/README.md` — 38 patterns: description, vulnerable code, mitigation, real-world exploits.
- `references/references/` — external reading list.
- `references/crytic-classics/` — crytic originals: `reentrancy/`, `integer_overflow/`, `race_condition/`, `unchecked_external_call/`, `unprotected_function/`, `denial_of_service/`, `bad_randomness/`, `forced_ether_reception/`, `incorrect_interface/`, `variable shadowing/`, `wrong_constructor_name/`, `honeypots/`.

## How to use it
1. Classify the surface you are reviewing (share accounting, oracle, access control, queue/liveness, upgrade, periphery).
2. Grep the pattern index for the class instead of inventing one:
   `grep -ril "<keyword>" ~/.hermes/skills/web3-ref-vuln-patterns/references/vulnerabilities | head`
3. Read the pattern README, then check every instance in the target. Pattern text names the *mechanism*; the target decides if it is reachable.
4. Report only with a concrete reachability path + PoC. A pattern match is a hypothesis, never a finding.

## Rule
Never cite this catalogue as evidence in a report. It only supplies the hypothesis; the proof must be target code (`file:line`) or a run (`forge test`).
