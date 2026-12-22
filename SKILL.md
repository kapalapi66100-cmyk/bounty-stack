---
name: bounty-stack
description: Use when planning a bug bounty hunt or skill stack.
version: 2.0.0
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

Library: the tool is a **router** — it only points at skills. The plans
reference 1300 skills (171 core skills referenced across 223 template slots, plus 58 merged from Claude-BugHunter, 13 workflow skills from mdpsec/bug-bounty-hunting-prompts, 62 recon skills from uphiago/recon-skills, 8 OSINT skills from elementalsouls/Claude-OSINT, Cloudflare security-audit, 98 Trail of Bits skills, 5 Pashov Solidity skills, 816 Anthropic cybersecurity skills, 78 Claude-Red offensive skills), so the tool is only useful
with a skills library installed. Default library is `~/.hermes/skills`;
point at another one with `--skills-dir` (before or after the subcommand)
or the `BOUNTY_STACK_SKILLS_DIR` environment variable. Each library gets
its own registry cache, and the cache rebuilds automatically when the
library changes. Run `doctor` to see coverage: an empty library resolves
0/223 refs and every plan phase comes out empty.

**Core library bundle:** `library/` (in this repo) is the full skills
library: 1300 skills across 25 packs. It resolves 223/223 refs on its own —
point `--skills-dir` at it to run bounty-stack standalone. Installing means
copying `library/` too (e.g. to `~/.hermes/skills/bounty-stack/library`),
not just the tool and this file, or the router finds an empty library.
A smaller core bundle (just the skills the plan templates reference, 100 at
v2.0.0) can be generated for sharing with `bundle --tarball`; it is a
generated artifact, not shipped in the repo, and is not the full library.

## Commands

```bash
S=~/.hermes/tools/bounty-stack/bounty_stack.py

# 0) version
python3 $S --version

# 1) create engagement folder + STACK.md
python3 $S init acme --type web --target acme.com --signals idor,graphql,jwt

# 2) print the stack (or write it to STACK.md)
python3 $S plan --type web --signals idor,graphql,jwt --target acme.com
python3 $S plan --type web3 --target isobath
python3 $S plan --type llm --target huntr-lockdown

# 2b) same, against a different library
python3 $S plan --type web --target acme.com --skills-dir ~/other-skills
BOUNTY_STACK_SKILLS_DIR=~/other-skills python3 $S plan --type web --target acme.com

# 3) find a skill/playbook by keyword
python3 $S search idor --limit 10

# 4) show a skill/playbook path + preview
#    (pack:name pins one copy when duplicate names exist)
python3 $S playbook hunt-idor --head 30
python3 $S playbook recon-skills:hunt-idor --head 30

# 5) registry health: duplicates, missing refs, rebuild
#    --json for machine-readable output; duplicates flag identical content
#    and mark the copy plans actually use with (used)
python3 $S doctor
python3 $S doctor --json

# 6) re-render STACK.md in an existing engagement (uses .bounty-stack.json
#    written by init, or --type/--target given explicitly)
python3 $S refresh --dir ~/bounty/acme
python3 $S refresh --dir ~/bounty/acme --type api --target acme.com

# 7) prune byte-identical duplicate skill dirs (dry run by default;
#    --confirm actually deletes; only dirs fully identical to the kept
#    copy are candidates, differing dirs are skipped; --subset also
#    prunes byte-identical subset copies of a superset kept copy)
python3 $S prune
python3 $S prune --confirm
python3 $S prune --subset --confirm

# 8) where is a skill referenced? (which plan templates, installed?)
python3 $S usage hunt-idor
python3 $S usage hunt-idor --json

# 9) (re)build the core library bundle from the current library
#    (--force to overwrite an existing bundle; --tarball to pack it)
python3 $S bundle --dir library --tarball --force
```

Every `plan` ends with a **Coverage** section when refs are missing
(`Resolved X/Y template refs from <library>`), plus the missing names.
`--json` includes the same coverage object. A signal whose skill is not
installed is shown as a note instead of being silently dropped.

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
- Duplicate names are real (146 on this library); `resolve` prefers a routable skill, then the official Claude-BugHunter pack. Pin one copy with `pack:name` (e.g. `playbook recon-skills:hunt-idor`). `doctor` flags duplicates whose copies have identical content (safe to reduce to one) vs differing content (human must pick), marks the copy plans actually use with `(used)`, shows each differing copy's description, and lists which files differ (`differs_in`). `prune` removes byte-identical duplicate dirs (dry run by default, `--confirm` to delete; dirs whose contents differ from the kept copy are skipped). `usage <name>` shows which plan templates reference a skill and whether it is installed. `bundle` rebuilds the core library bundle from the current library so it never goes stale when templates change.
- Check the plan's Coverage section: if refs are missing, install the skills or point `--skills-dir` at a fuller library before hunting.
- `init` writes `.bounty-stack.json` (type/target/signals) so `refresh` can re-render `STACK.md` later without re-typing them.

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

### 2.0.0 (2026-12-07, perfected by Muse)
- Prune completed on both libraries: the VPS library's 3 identical
  duplicate dirs (77 KB) were removed with `prune --confirm` after a
  backup, matching the local library's 59. Both libraries now have 0
  identical-content duplicates left to prune.
- Tests: 44 (was 43). New: a real-library health test that runs `doctor`
  against the machine's actual `~/.hermes/skills` and asserts 0 missing
  template refs (skips on machines without the full library). The suite
  no longer relies only on a fake library + the shipped bundle.
- Verified: 44/44 tests pass; doctor local 2378 skills, 0 missing;
  doctor VPS 2245 skills, 0 missing.

### 1.8.0 (2026-12-07, perfected by Muse)
- New `bundle` command: (re)builds the core library bundle from the
  current library (copies exactly the 89 template skills, preserving pack
  layout; `--tarball` also packs `bounty-stack-library.tar.gz`; `--force`
  to overwrite an existing bundle). The bundle is now a rebuildable
  generated artifact instead of a stale snapshot.
- `doctor` differing duplicates now list which files actually differ
  (`differs_in`, in `--json` and in the text output), so the human knows
  what to compare before picking a copy.
- Tests: 43 (was 39). New: bundle build / refuse-without-force / tarball,
  `differs_in` (differing + identical cases).
- Verified: 43/43 tests pass; doctor local 2437 skills, 0 missing.

### 1.7.0 (2026-12-07, perfected by Muse)
- New `usage` command: shows which plan templates reference a skill
  (type + phase) and whether it is installed, with the picked copy's path.
  `--json` supported. Useful before pruning a skill or judging whether a
  duplicate copy matters.
- `doctor` duplicates are now tell-apart-able: `--json` copies are objects
  with `type`/`pack`/`desc`/`path` (was a plain `type:pack` string), and
  the text output shows each differing copy's description. Identical
  copies stay on one line (their descriptions are the same by definition).
- `plan --json` now includes a `version` field, matching the rendered
  plan's footer.
- Tests: 39 (was 33). New: plan JSON version, doctor JSON copy objects +
  differing-desc text, `usage` (known / unknown / --json), and a
  README version-consistency test (SKILL.md version == README.md version
  == code VERSION).
- Verified: 39/39 tests pass; doctor local 2437 skills, 0 missing.

### 1.6.0 (2026-12-07, perfected by Muse)
- New `prune` command: removes byte-identical duplicate skill dirs. Dry run
  by default; `--confirm` actually deletes. Only a copy that `resolve()`
  would NOT pick is a candidate, and only when its whole directory tree is
  byte-identical to the kept copy's tree — dirs whose contents differ are
  skipped and reported. On this library: 59 prunable dirs (734 KB), 12
  skipped. `--json` supported.
- `doctor` now marks the copy plans actually use with `(used)` (and a
  `picked` field in `--json`).
- Plans carry a `Generated by bounty-stack X.Y.Z.` footer for traceability.
- Tests: 33 (was 27). New: prune dry-run / --json / --confirm /
  skip-differing-dirs, doctor used-marker + picked field, plan footer.
- Verified: 33/33 tests pass; doctor local 2437 skills, 0 missing;
  prune dry-run on the real library reports 59 candidates, deletes nothing.

### 1.5.0 (2026-12-07, perfected by Muse)
- `doctor --json`: machine-readable output (counts, duplicates with
  identical-content flag, missing refs, cache path).
- Duplicate detection is now actionable: `doctor` reports whether each
  duplicate name's copies have identical file content (safe to reduce to
  one copy) or differing content (a human must pick). Registry entries now
  carry a content `sha`.
- Registry cache format v2 + stronger fingerprint: sha1 over sorted
  (path, size, mtime) lines instead of count + newest mtime, so a file
  replaced with identical mtime no longer slips through. Old caches are
  detected and rebuilt.
- New `refresh` command: re-renders `STACK.md` in an existing engagement.
  `init` now writes `.bounty-stack.json` (type/target/signals) so `refresh`
  works without re-typing them; `--type/--target` can still override.
- `search` gains `--type skill|playbook` and `--pack` filters.
- Tests: 27 (was 20). New: `doctor --json`, identical-duplicate detection,
  search filters, `refresh` (meta file + explicit type + missing dir), and a
  version-consistency test (SKILL.md version == code VERSION) that caught
  the 1.5.0 doc bump being missed during the run.
- Verified: 27/27 tests pass; doctor local 2437 skills, 0 missing.

### 1.4.0 (2026-12-07, perfected by Muse)
- **Core library bundle:** `library/` holds the 89 core skills the plans
  reference (23M, 16 packs, same pack layout as the full library), plus
  `bounty-stack-library.tar.gz` (15M). It resolves 125/125 refs standalone —
  the tool + this bundle is now shareable with nothing else needed. This
  fixes the failed friend install (empty library = 0/125 refs) at the root.
- **Local library completed:** the 18 template skills missing from this
  machine's library were copied from the VPS (`security/` pack) — doctor
  now reports 0 missing refs here too (was 30), all 6 plan types resolve
  125/125.
- **Tests now cover the real thing:** 20 tests (was 14). New: template
  consistency checks (phases/slots non-empty, no duplicate slot in a phase,
  aliases point to real types, signal targets are well-formed names) and a
  bundle test that runs `doctor` against `library/` and asserts 0 missing
  refs / 89 skills. A wrongly-written test (signal targets must be template
  slots) was caught and fixed during the run — signals are extras by design.
- Verified: 20/20 tests pass; doctor local 2437 skills, 0 missing;
  doctor on the bundle 89 skills, 0 missing; VPS unchanged (2248 skills,
  0 missing).

### 1.3.0 (2026-12-07, perfected by Muse)
- `--skills-dir` (before or after the subcommand) + `BOUNTY_STACK_SKILLS_DIR`
  env var: point at any skills library instead of the hardcoded
  `~/.hermes/skills`. Each library gets its own registry cache.
- Registry cache is self-invalidating: it stores a fingerprint (file count +
  newest mtime) and rebuilds automatically when the library changes. Old
  bare-list caches are detected and rebuilt.
- `--version` prints `bounty-stack 1.3.0` (version now lives in the code).
- `plan` ends with a **Coverage** section when refs are missing
  (`Resolved X/Y template refs from <library>` + missing names); `--json`
  includes the same coverage object. A signal whose skill is not installed
  is shown as a note instead of being silently dropped.
- `resolve` accepts qualified names `pack:name` to pin one copy of a
  duplicate skill (e.g. `playbook recon-skills:hunt-idor`).
- `plan`/`init` accept `--rebuild`; `init` is now idempotent (re-running it
  no longer overwrites `findings/README.md`).
- Automated tests: `tests/test_bounty_stack.py` (stdlib unittest, 14 tests
  against a fake temp library — version, skills-dir, env var, all 6 plan
  types + aliases, signals, qualified names, init, cache invalidation,
  empty-library 125-missing case). Run: `python3 tests/test_bounty_stack.py`.
- Verified: 14/14 tests pass; `doctor` on the local library unchanged
  (2419 skills, 85 playbooks, 146 duplicates, 30 missing refs — same as
  v1.2.0); empty-library case resolves 0/125 refs, matching the failed
  friend install that motivated the coverage warning.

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

## Finding rules

- Any severity counts, Low included: a proven Low beats an assumed Critical.
- Every finding must be clear and real, never assumption: reproduced end to end,
  with a negative control showing the same test fails when the bug is absent.
- No proof, no finding: label unproven candidates as candidates, never as bugs.
- If it cannot be reproduced, it does not go in the report, whatever it looks like.
