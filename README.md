# bounty-stack

A CLI router that builds the right skill + playbook stack for a bug bounty target.

It scans a skills directory for `SKILL.md` and `PLAYBOOK.md` files, then renders
an ordered phase plan (scope → recon → classify → hunt → validate → report)
for a target type. It does **not** attack anything — it only routes knowledge:
what to load, in what order, and why.

Version: **2.0.0**

## Install

Requires Python 3 (no extra dependencies).

```bash
git clone https://github.com/kapalapi66100-cmyk/bounty-stack.git
cd bounty-stack
mkdir -p ~/.hermes/tools/bounty-stack ~/.hermes/skills/bounty-stack
cp bounty_stack.py ~/.hermes/tools/bounty-stack/
cp SKILL.md ~/.hermes/skills/bounty-stack/
cp -r library ~/.hermes/skills/bounty-stack/library
chmod +x ~/.hermes/tools/bounty-stack/bounty_stack.py
# Verify the installed library resolves every plan reference:
python3 bounty_stack.py doctor --skills-dir ~/.hermes/skills/bounty-stack/library
# Or skip installing and run straight from the clone:
python3 bounty_stack.py plan --type web --target acme.com --skills-dir library
```

## The library matters

`bounty-stack` is a **router**, not the knowledge itself. The plans reference
1300 skills (171 core skills referenced across 223 template slots, plus 58 merged from Claude-BugHunter, 13 workflow skills from mdpsec/bug-bounty-hunting-prompts, 62 recon skills from uphiago/recon-skills, 8 OSINT skills from elementalsouls/Claude-OSINT, Cloudflare security-audit, 98 Trail of Bits skills, 5 Pashov Solidity skills, 816 Anthropic cybersecurity skills, 78 Claude-Red offensive skills), so the tool is only useful with a skills
library installed. The default library is `~/.hermes/skills`. Point at
another one with `--skills-dir` (before or after the subcommand) or the
`BOUNTY_STACK_SKILLS_DIR` environment variable. Each library gets its own
registry cache, and the cache rebuilds automatically when the library changes.

Run `doctor` to see coverage. An empty library resolves 0/223 refs and every
plan phase comes out empty — if that is what you see, install the skills
library first, the tool alone is not enough.

## Core library bundle (standalone)

`library/` is the full skills library: 1300 skills across 25 packs. It
resolves every template ref on its own — that is the library to install.

A smaller core bundle (just the skills the plan templates reference, 100 at
v2.0.0) can be generated for sharing. It is a generated artifact and is not
shipped in this repo, so generate it fresh from the full library instead of
downloading an old tarball:

```bash
python3 bounty_stack.py bundle --skills-dir library --dir core-bundle --tarball
python3 bounty_stack.py doctor --skills-dir core-bundle
```

## Usage

```bash
# Version
bounty_stack.py --version

# Render the ordered stack for a target type (mandatory first step of a hunt)
bounty_stack.py plan --type web --signals idor,graphql,jwt --target acme.com
# Deep plan: append scored recommendations from the whole 1300-skill library
bounty_stack.py plan --type web3 --signals solana --deep --skills-dir library
# Recommend skills for keywords
bounty_stack.py recommend wordpress supabase --skills-dir library

# Same, against a different skills library
bounty_stack.py plan --type web --target acme.com --skills-dir ~/other-skills

# Search skill/playbook names and descriptions
bounty_stack.py search idor

# Show a skill/playbook path and preview
# (pack:name pins one copy when duplicate names exist)
bounty_stack.py playbook hunt-idor
bounty_stack.py playbook recon-skills:hunt-idor

# Registry health: stats, duplicate names, missing template refs
# (--json for machine-readable output; duplicates flag identical content
# and mark the copy plans actually use with (used))
bounty_stack.py doctor
bounty_stack.py doctor --json

# Prune byte-identical duplicate skill dirs (dry run by default;
# --confirm actually deletes; differing dirs are skipped;
# --subset also prunes copies that are a byte-identical subset of the
# kept copy, e.g. the kept copy additionally carries LICENSE/scripts)
bounty_stack.py prune
bounty_stack.py prune --confirm
bounty_stack.py prune --subset --confirm

# Where is a skill referenced? (which plan templates, installed?)
bounty_stack.py usage hunt-idor
bounty_stack.py usage hunt-idor --json

# (Re)build the core library bundle from the current library
# (--force to overwrite an existing bundle; --tarball to pack it)
bounty_stack.py bundle --dir library --tarball --force

# Create an engagement folder with STACK.md for a target
bounty_stack.py init acme --type web --target acme.com

# Re-render STACK.md in an existing engagement
# (uses .bounty-stack.json written by init, or --type/--target explicitly)
bounty_stack.py refresh --dir ~/bounty/acme
```

Every `plan` ends with a **Coverage** section when template refs are missing
(`Resolved X/Y template refs from <library>` + the missing names). `--json`
includes the same coverage object, so a script can check it before hunting.

Target types: `web`, `api`, `web3`, `llm`, `mobile`, `cloud`, `ai`,
`smart-contract` (aliases: `sdk` → api, `mcp` → llm, `ai` → llm,
`contract` → web3, `smart-contract` → web3).

Signals (examples): `idor`, `auth`, `sqli`, `xss`, `ssrf`, `ssti`, `rce`,
`graphql`, `oauth`, `jwt`, `csrf`, `cors`, `race`, `logic`, `reentrancy`,
`oracle`, `flashloan`, `llm`, `mcp`, `mobile`, `push`, `deeplink`, `form-ssti`, `infra`, `aws`, and more — 183 signals
in total; see the `SIGNALS` dict in `bounty_stack.py` for the full list.

## Workflow

Every hunt begins with `plan` (or `init`) and follows the generated
`STACK.md`. Load only the skills named in that plan — no ad-hoc skill
loading before the plan exists.

## Tests

Stdlib-only, no network. Builds a fake skills library in a temp dir and
exercises the real CLI against it (version, `--skills-dir`, env var, all 6
plan types + aliases, signals, qualified names, init, cache invalidation,
empty-library case, `doctor --json`, identical-duplicate detection,
`differs_in`, search filters, `refresh`, `prune` dry-run / --json /
--confirm / skip-differing, `usage` known / unknown / --json, `bundle`
build / refuse-without-force / tarball), plus template consistency checks,
version-consistency checks (SKILL.md version == README.md version == code
VERSION), a test that runs `doctor` against the shipped `library/` bundle
and asserts 0 missing refs, and a real-library health test that runs
`doctor` against the machine's actual `~/.hermes/skills` and asserts 0
missing refs (skips on machines without the full library).

```bash
python3 tests/test_bounty_stack.py   # 44 tests
```

## License

MIT — see `LICENSE`.

## Finding rules

- Any severity counts, Low included: a proven Low beats an assumed Critical.
- Every finding must be clear and real, never assumption: reproduced end to end,
  with a negative control showing the same test fails when the bug is absent.
- No proof, no finding: label unproven candidates as candidates, never as bugs.
- If it cannot be reproduced, it does not go in the report, whatever it looks like.
