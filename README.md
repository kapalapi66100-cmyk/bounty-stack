# bounty-stack

A CLI router that builds the right skill + playbook stack for a bug bounty target.

It scans a skills directory for `SKILL.md` and `PLAYBOOK.md` files, then renders
an ordered phase plan (scope → recon → classify → hunt → validate → report)
for a target type. It does **not** attack anything — it only routes knowledge:
what to load, in what order, and why.

Version: **1.2.0**

## Install

Requires Python 3 (no extra dependencies).

```bash
git clone https://github.com/kapalapi66100-cmyk/bounty-stack.git
mkdir -p ~/.hermes/tools/bounty-stack ~/.hermes/skills/bounty-stack
cp bounty-stack/bounty_stack.py ~/.hermes/tools/bounty-stack/
cp bounty-stack/SKILL.md ~/.hermes/skills/bounty-stack/
chmod +x ~/.hermes/tools/bounty-stack/bounty_stack.py
```

`bounty-stack` reads skills from `~/.hermes/skills` (fixed path — the library
must live there).

## Usage

```bash
# Render the ordered stack for a target type (mandatory first step of a hunt)
bounty_stack.py plan --type web --signals idor,graphql,jwt --target acme.com

# Search skill/playbook names and descriptions
bounty_stack.py search idor

# Show a skill/playbook path and preview
bounty_stack.py playbook hunt-idor

# Registry health: stats, duplicate names, missing template refs
bounty_stack.py doctor

# Create an engagement folder with STACK.md for a target
bounty_stack.py init acme --type web --target acme.com
```

Target types: `web`, `api`, `web3`, `llm`, `mobile`, `cloud`, `ai`,
`smart-contract` (aliases: `sdk` → api, `mcp` → llm, `ai` → llm,
`contract` → web3, `smart-contract` → web3).

Signals (examples): `idor`, `auth`, `sqli`, `xss`, `ssrf`, `ssti`, `rce`,
`graphql`, `oauth`, `jwt`, `csrf`, `cors`, `race`, `logic`, `reentrancy`,
`oracle`, `flashloan`, `llm`, `mcp`, `mobile`, `aws`, and more — 58 signals
in total; see the `SIGNALS` dict in `bounty_stack.py` for the full list.

## Workflow

Every hunt begins with `plan` (or `init`) and follows the generated
`STACK.md`. Load only the skills named in that plan — no ad-hoc skill
loading before the plan exists.

## License

MIT — see `LICENSE`.
