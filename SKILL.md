---
name: bounty-stack
description: Use when planning a bug bounty hunt or skill stack.
version: 1.2.0
author: Hermes (built for Hivera)
license: MIT
metadata:
  hermes:
    tags: [bug-bounty, orchestration, router, planning]
    related_skills: [bug-bounty, hunt-dispatch, claude-bughunter]
---

# Bounty Stack — skill/playbook orchestrator

## When to Use

- Starting a new bug bounty target and unsure which skills to load.
- Choosing between overlapping packs (Claude-BugHunter, bug-bounty-hunter, subhisec).
- Setting up an engagement folder with scope, findings, and evidence.
- A hunt stalled and you need the next class to test.

A CLI that indexes every installed `SKILL.md` and `PLAYBOOK.md`, then renders the
right ordered stack for a target type. It does not attack anything; it decides
what to load, in what order, and why.

Tool: `~/.hermes/tools/bounty-stack/bounty_stack.py`

## Commands

```bash
S=~/.hermes/tools/bounty-stack/bounty_stack.py

# 1) create engagement folder + STACK.md
python3 $S init acme --type web --target acme.com --signals idor,graphql,jwt

# 2) print the stack (or write it to STACK.md)
python3 $S plan --type web --signals idor,graphql,jwt --target acme.com
python3 $S plan --type web3 --target isobath
python3 $S plan --type llm --target huntr-lockdown

# 3) find a skill/playbook by keyword
python3 $S search idor --limit 10

# 4) show a skill/playbook path + preview
python3 $S playbook hunt-idor --head 30

# 5) registry health: duplicates, missing refs, rebuild
python3 $S doctor
```

Types: `ai`, `api`, `cloud`, `contract`, `llm`, `mcp`, `mobile`, `sdk`, `smart-contract`, `web`, `web3`.

## Workflow

1. `init` the engagement; fill `scope.md` before any request.
2. Follow `STACK.md` top to bottom: scope → recon → classify → hunt → validate → report.
3. In the hunt phase, load **one** class at a time (`skill_view` for skills, `read_file` for playbooks).
4. Stop a class after two failed primitives; move to the next signal.
5. A finding exists only after a reproduced state delta; then run the validate phase.
6. Report only what the PoC proves.

## Rules

- **Mandatory first step (Hivera, v1.2.0):** every bounty hunt begins with `plan` (or `init`) and follows the generated `STACK.md`; load only the skills named in that plan. No ad-hoc skill loading before the plan exists.
- Scope first — no request before the in/out-of-scope table exists.
- One source per phase; never load two playbooks for the same class.
- Hunt phase is a menu, not a checklist; follow the signal.
- `doctor` rebuilds the registry after installing new skills.
- Duplicate names are real (89 at last check); `resolve` prefers a routable skill, then the official Claude-BugHunter pack.

## Layout

```
~/bounty/<engagement>/
  scope.md       # in/out of scope, rules, accounts
  STACK.md       # generated plan for this target
  notes.md       # timeline, hypotheses, dead ends
  findings/      # one file per candidate
  evidence/      # screenshots, pcaps, state-delta proof
  pocs/          # runnable PoCs
  reports/       # final reports
```

## Changelog

### 1.2.0 (2026-12-03, perfected by Muse)
- Fixed crash in `doctor`, `search`, `playbook` (line 564: `--type` aliasing ran for
  every subcommand; now only for `plan`/`init`).
- `--signals` now works for all target types (was web/api only).
- Templates expanded with verified-installed skills: `bug-bounty`,
  `webapp-bundle-api-recon`, `web-api-security-audit`,
  `subdomain-takeover-verification`, `provider-takeover-verification`,
  `exposed-rpc-credential-impact`, `perps-dex-api-bounty`,
  `bug-bounty-report-submission`, `web3-start-here`, `immunefi-sc-bounty`,
  `web3-dapp-security-audit`, `web3-methodology-research`, `web3-bug-classes`,
  `boring-vault-audit`, `web3-game-audit`, `deployed-defi-bounty-verification`.
- New signals: reentrancy, oracle, flashloan, access-control, bridge,
  governance, proxy, permit, price-manipulation, takeover, rpc, dex, vault.
- Verified: `doctor` (2241 skills, 85 playbooks, 89 duplicates, 0 missing refs),
  all 6 plan types resolve with 0 unmatched phases.
