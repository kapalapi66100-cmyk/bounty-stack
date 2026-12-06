#!/usr/bin/env python3
"""bounty-stack — build the right skill + playbook stack for a bug bounty target.

Scans ~/.hermes/skills for SKILL.md and PLAYBOOK.md, then renders an ordered
phase plan (scope -> recon -> classify -> hunt -> validate -> report) for a
target type. Nothing here attacks anything; it only routes knowledge.

Usage:
  bounty_stack.py plan --type web --signals idor,graphql,jwt --target acme.com
  bounty_stack.py search idor
  bounty_stack.py playbook hunt-idor
  bounty_stack.py doctor
  bounty_stack.py init acme --type web --target acme.com
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

HOME = Path.home()
SKILLS = HOME / ".hermes" / "skills"
CACHE = HOME / ".hermes" / "cache" / "bounty-stack"
REGISTRY = CACHE / "registry.json"

PACK_PRIORITY = [
    "claude-bughunter", "bug-bounty-hunter", "bug-bounty-agentic",
    "bug-bounty-bountyforge", "web3-bb", "subhisec", "aboutsecurity",
    "reconskills", "claude-red", "agentic-hacking", "bug-bounty-triage",
    "security", "web3", "communitytools",
]

SIGNALS = {
    "idor": "hunt-idor", "auth": "hunt-auth-bypass", "ato": "hunt-ato",
    "sqli": "hunt-sqli", "xss": "hunt-xss", "ssrf": "hunt-ssrf",
    "ssti": "hunt-ssti", "rce": "hunt-rce", "lfi": "hunt-lfi",
    "upload": "hunt-file-upload", "graphql": "hunt-graphql",
    "oauth": "hunt-oauth", "jwt": "hunt-jwt-crypto", "csrf": "hunt-csrf",
    "cors": "hunt-cors", "redirect": "hunt-open-redirect",
    "host": "hunt-host-header", "smuggling": "hunt-http-smuggling",
    "cache": "hunt-cache-poison", "race": "hunt-race-condition",
    "logic": "hunt-business-logic", "mfa": "hunt-mfa-bypass",
    "saml": "hunt-saml", "ws": "hunt-websocket",
    "api": "hunt-api-misconfig", "mass": "hunt-mass-assignment",
    "proto": "hunt-prototype-pollution", "nosql": "hunt-nosqli",
    "xxe": "hunt-xxe", "deser": "hunt-deserialization",
    "leak": "hunt-information-disclosure", "source": "hunt-source-leak",
    "subdomain": "hunt-subdomain", "cloud": "hunt-cloud-misconfig",
    "k8s": "hunt-k8s", "cicd": "hunt-cicd", "metrics": "hunt-metrics-exposure",
    "shadow": "hunt-shadow-api", "schema": "hunt-schema-enumeration",
    "writegap": "hunt-write-gap", "llm": "hunt-llm-ai",
    "mcp": "mcp-server-audit", "prompt": "prompt-jailbreak",
    "mobile": "mobile-pentest", "aws": "cloud-pentest",
    # web3 / DeFi concepts (no dedicated hunt-* playbooks exist; route to the
    # reference that documents these classes — dedup in plan_data keeps one entry)
    "reentrancy": "web3-ref-vuln-patterns", "oracle": "web3-ref-vuln-patterns",
    "flashloan": "web3-ref-vuln-patterns", "access-control": "web3-ref-vuln-patterns",
    "bridge": "web3-ref-vuln-patterns", "governance": "web3-ref-vuln-patterns",
    "proxy": "web3-ref-vuln-patterns", "permit": "web3-ref-vuln-patterns",
    "price-manipulation": "web3-ref-vuln-patterns",
    # takeover / infra signals
    "takeover": "subdomain-takeover-verification",
    "rpc": "exposed-rpc-credential-impact",
    "dex": "perps-dex-api-bounty", "vault": "boring-vault-audit",
}

TYPES = {
    "web": {
        "label": "Web application / SaaS",
        "phases": [
            ("0. Scope & rules", [
                ("bug-bounty", "master workflow: intake -> hunt -> validate -> report"),
                ("scope-analysis", "turn the program page into an in/out-of-scope table"),
                ("recon-scope-triage", "verify asset ownership before touching anything"),
                ("bug-bounty-target-intel", "check program age, duplicates, payout history"),
            ]),
            ("1. Recon", [
                ("web2-recon", "subdomains -> HTTP probe -> crawl -> JS -> params"),
                ("subdomain-enum", "passive + active subdomain coverage"),
                ("jsmax", "mine JS bundles for endpoints, keys, hidden routes"),
                ("webapp-bundle-api-recon", "SPA bundles leak API routes, keys, hidden endpoints"),
                ("content-discovery", "directory/file/param fuzzing"),
                ("fingerprinting", "framework + version -> known CVE surface"),
                ("visual-recon", "screenshot triage of live hosts"),
            ]),
            ("2. Classify", [
                ("hunt-dispatch", "fingerprint -> pick the right bug classes"),
                ("bb-methodology", "ordering: what to test first for signal"),
            ]),
            ("3. Hunt", [
                ("hunt-idor", "object references and tenant boundaries"),
                ("hunt-auth-bypass", "forced browsing, 401/403 gaps, authz bypass"),
                ("hunt-api-misconfig", "mass assignment, verbose errors, shadow endpoints"),
                ("hunt-business-logic", "state machines, price/quantity, replay"),
                ("hunt-xss", "reflected/stored/DOM with execution proof"),
                ("hunt-ssrf", "URL fetchers, webhooks, PDF/render pipelines"),
                ("web-api-security-audit", "systematic web API audit"),
                ("subdomain-takeover-verification", "prove dangling DNS takeover"),
                ("provider-takeover-verification", "prove SaaS/provider takeover with evidence"),
            ]),
            ("4. Validate", [
                ("security-finding-evidence-validation", "prove a state delta, not a payload reflection"),
                ("triage-validation", "7-question gate before writing"),
                ("evidence-hygiene", "redact third-party data, keep decisive proof"),
            ]),
            ("5. Report", [
                ("report-writing", "impact-first report structure"),
                ("hackerone-reporting", "H1 title formula + severity"),
                ("bugcrowd-reporting", "VRT mapping"),
                ("bug-bounty-report-submission", "platform submission formats"),
            ]),
        ],
    },
    "api": {
        "label": "API / SDK / MCP surface",
        "phases": [
            ("0. Scope", [
                ("scope-analysis", "endpoints, versions, auth model"),
                ("bug-bounty-target-intel", "program history for this asset type"),
            ]),
            ("1. Recon", [
                ("api-noauth-hunt", "unauthenticated data and privileged operations"),
                ("hunt-shadow-api", "undocumented /v1,/internal,/beta routes"),
                ("graphql-audit", "introspection, field suggestions, batching"),
                ("jsmax", "client bundles leak endpoints and keys"),
                ("frontend-api-recon", "reverse the API from the SPA"),
                ("webapp-bundle-api-recon", "SPA bundles leak API routes, keys, hidden endpoints"),
            ]),
            ("2. Classify", [
                ("hunt-dispatch", "map protocol/auth style to bug classes"),
                ("hunt-schema-enumeration", "error-driven table/field discovery"),
            ]),
            ("3. Hunt", [
                ("hunt-api-misconfig", "mass assignment, CORS, error leakage"),
                ("hunt-idor", "BOLA/IDOR across tenants"),
                ("hunt-auth-bypass", "JWT/session/role boundary gaps"),
                ("hunt-mass-assignment", "sensitive field injection"),
                ("hunt-graphql", "node() IDOR, alias batching, depth"),
                ("hunt-write-gap", "read-protected but write-open endpoints"),
                ("web-api-security-audit", "systematic web API audit"),
                ("exposed-rpc-credential-impact", "exposed RPC endpoints/credentials: impact check"),
                ("perps-dex-api-bounty", "perps/DEX API: orderflow, liquidation, oracle surfaces"),
            ]),
            ("4. Validate", [
                ("sdk-api-response-trust-audit", "does the client trust unverified server JSON?"),
                ("security-finding-evidence-validation", "state delta proof"),
                ("triage-validation", "pre-report gate"),
            ]),
            ("5. Report", [
                ("report-writing", "impact-first"),
                ("hackerone-reporting", "H1 format"),
                ("bug-bounty-report-submission", "platform submission formats"),
            ]),
        ],
    },
    "web3": {
        "label": "Smart contract / DeFi / on-chain",
        "phases": [
            ("0. Scope", [
                ("web3-start-here", "start-here guide: scope, setup, first checks"),
                ("bounty-program-vetting", "KYC, payout chain, in-scope contracts"),
                ("onchain-bounty-preflight", "verify deployed addresses, proxy, admin"),
                ("defi-bounty-onchain-audit", "protocol-level threat model"),
            ]),
            ("1. Recon", [
                ("web3-hunt-foundation", "hunt foundation: scope, contracts, economics"),
                ("web3-grep-arsenal", "grep patterns for the 10 DeFi bug classes"),
                ("blockchain-token-forensics", "holders, dev wallet, liquidity"),
                ("crypto-token-analysis", "on-chain history and risk"),
            ]),
            ("2. Audit", [
                ("immunefi-sc-bounty", "Immunefi SC bounty workflow: scope -> audit -> report"),
                ("solidity-security-audit", "line-by-line + ToB checklist"),
                ("smart-contract-audit-foundry", "Foundry PoC workflow"),
                ("omega-audit-workflow", "scoping -> invariant -> report"),
                ("auditing-foundry-smart-contract-security", "pre-deploy audit pass"),
                ("web3-dapp-security-audit", "dApp audit: contracts + frontend + wallet flows"),
                ("web3-methodology-research", "methodology research: latest audit techniques"),
            ]),
            ("3. Classes", [
                ("web3-bug-classes", "web3 bug class catalogue"),
                ("web3-ref-vuln-patterns", "known bug classes and root causes"),
                ("web3-ref-exploit-pocs", "real exploit PoC patterns"),
                ("web3-ref-tob-checklists", "Trail of Bits review checklists"),
                ("defi-fork-bounty-audit", "fork-specific divergence checks"),
                ("perps-dex-api-bounty", "perps/DEX-specific classes"),
                ("boring-vault-audit", "vault-specific audit"),
                ("web3-game-audit", "web3 game-specific classes"),
            ]),
            ("4. Validate", [
                ("web3-poc-foundry", "runnable Foundry PoC + cheatcodes"),
                ("deployed-defi-bounty-verification", "verify the finding against the LIVE deployment"),
                ("security-finding-evidence-validation", "state delta proof"),
                ("web3-triage-report", "Immunefi severity + report"),
            ]),
            ("5. Report", [
                ("immunefi-report-submission", "Immunefi format"),
                ("report-writing", "impact-first"),
                ("bug-bounty-report-submission", "platform submission formats"),
            ]),
        ],
    },
    "llm": {
        "label": "LLM / AI agent / MCP",
        "phases": [
            ("0. Scope", [
                ("scope-analysis", "model endpoints, tools, data boundaries"),
                ("bounty-program-vetting", "AI-specific program rules"),
            ]),
            ("1. Recon", [
                ("hunt-llm-ai", "LLM feature bug classes"),
                ("mcp-server-audit", "tool poisoning, shadowing, rug pull"),
                ("ai-data-security", "RAG/vector/training-data exposure"),
                ("agent-security", "tool-call and multi-agent boundaries"),
            ]),
            ("2. Attack", [
                ("prompt-jailbreak", "direct/indirect jailbreak ladder"),
                ("prompt-injection", "indirect injection through fetched content"),
                ("cot-injection", "reasoning-trace manipulation"),
                ("testing-for-system-prompt-leakage", "prompt extraction"),
                ("prompt-leak", "system prompt reconstruction"),
            ]),
            ("3. Validate", [
                ("evidence-hygiene", "reproducible transcript, no third-party data"),
                ("triage-validation", "pre-report gate"),
            ]),
            ("4. Report", [
                ("report-writing", "impact-first"),
                ("hackerone-reporting", "H1 format"),
            ]),
        ],
    },
    "mobile": {
        "label": "Mobile app (Android / iOS)",
        "phases": [
            ("0. Scope", [
                ("scope-analysis", "app IDs, backend hosts, auth"),
                ("mobile-pentest", "mobile bounty workflow"),
            ]),
            ("1. Static / dynamic", [
                ("apk-redteam-pipeline", "APK decompile, secrets, endpoints"),
                ("ios-redteam-pipeline", "IPA, keychain, pinning"),
                ("mobile-backend", "backend API of the app"),
            ]),
            ("2. Hunt", [
                ("hunt-ato", "account takeover paths"),
                ("hunt-mfa-bypass", "OTP/MFA gaps"),
                ("hunt-idor", "object references"),
                ("hunt-api-misconfig", "mobile API surface"),
            ]),
            ("3. Validate", [
                ("evidence-hygiene", "device/account proof"),
                ("triage-validation", "pre-report gate"),
            ]),
            ("4. Report", [("report-writing", "impact-first")]),
        ],
    },
    "cloud": {
        "label": "Cloud / infrastructure",
        "phases": [
            ("0. Scope", [
                ("scope-analysis", "accounts, regions, asset ownership"),
                ("bounty-program-vetting", "cloud-specific rules"),
            ]),
            ("1. Recon", [
                ("cloud-pentest", "post-access AWS/GCP/Azure exploitation"),
                ("hunt-cloud-misconfig", "public storage, metadata, IAM"),
                ("cloud-iam-deep", "IAM privilege chains"),
                ("origin-ip-discovery", "bypass CDN/WAF"),
            ]),
            ("2. Hunt", [
                ("hunt-k8s", "cluster/container surface"),
                ("hunt-cicd", "pipeline and secret exposure"),
                ("hunt-metrics-exposure", "/metrics and actuator leakage"),
                ("hunt-subdomain", "dangling DNS takeover"),
                ("subdomain-takeover-verification", "prove dangling DNS takeover"),
            ]),
            ("3. Validate", [
                ("security-finding-evidence-validation", "state delta proof"),
                ("triage-validation", "pre-report gate"),
            ]),
            ("4. Report", [("report-writing", "impact-first")]),
        ],
    },
}

TYPE_ALIASES = {
    "sdk": "api", "mcp": "llm", "ai": "llm",
    "contract": "web3", "smart-contract": "web3",
}

RULES = """\
- Scope first: no request before the in/out-of-scope table exists.
- One source per phase: do not load two playbooks for the same class.
- Hunt phase is a menu, not a checklist: follow the signal, drop dead ends fast.
- A finding is not a finding until a state delta is reproduced twice.
- Report only what the PoC proves; severity follows impact, not payload.
"""


def parse_frontmatter(text: str) -> dict:
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end < 0:
        return {}
    meta = {}
    for line in text[3:end].splitlines():
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not m:
            continue
        key, val = m.group(1), m.group(2).strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
            val = val[1:-1]
        meta[key] = val
    return meta


def pack_of(rel: Path) -> str:
    return rel.parts[0] if len(rel.parts) > 1 else ""


def build_registry() -> list[dict]:
    entries = []
    if not SKILLS.exists():
        return entries
    for path in SKILLS.rglob("SKILL.md"):
        rel = path.relative_to(SKILLS)
        if ".git" in rel.parts:
            continue
        try:
            meta = parse_frontmatter(path.read_text(encoding="utf-8", errors="ignore"))
        except OSError:
            continue
        entries.append({
            "name": meta.get("name") or path.parent.name,
            "desc": meta.get("description", ""),
            "type": "skill",
            "path": str(path),
            "pack": pack_of(rel),
        })
    for path in SKILLS.rglob("PLAYBOOK.md"):
        rel = path.relative_to(SKILLS)
        if ".git" in rel.parts:
            continue
        try:
            meta = parse_frontmatter(path.read_text(encoding="utf-8", errors="ignore"))
        except OSError:
            continue
        entries.append({
            "name": meta.get("name") or path.parent.name,
            "desc": meta.get("description", ""),
            "type": "playbook",
            "path": str(path),
            "pack": pack_of(rel),
        })
    # stable + de-duplicated by exact path
    seen, out = set(), []
    for e in entries:
        if e["path"] in seen:
            continue
        seen.add(e["path"])
        out.append(e)
    out.sort(key=lambda e: (e["name"].lower(), e["type"], e["path"]))
    return out


def load_registry(rebuild: bool = False) -> list[dict]:
    if rebuild or not REGISTRY.exists():
        reg = build_registry()
        CACHE.mkdir(parents=True, exist_ok=True)
        REGISTRY.write_text(json.dumps(reg, indent=1), encoding="utf-8")
        return reg
    try:
        return json.loads(REGISTRY.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return build_registry()


def rank_key(e: dict):
    pack_rank = PACK_PRIORITY.index(e["pack"]) if e["pack"] in PACK_PRIORITY else 99
    return (0 if e["type"] == "skill" else 1, pack_rank, len(e["path"]))


def resolve(name: str, reg: list[dict]) -> dict | None:
    hits = [e for e in reg if e["name"] == name]
    return sorted(hits, key=rank_key)[0] if hits else None


def score(e: dict, q: str) -> int:
    q = q.lower().strip()
    name, desc = e["name"].lower(), e["desc"].lower()
    s = 0
    if name == q:
        s += 120
    elif name.startswith(q):
        s += 70
    elif q in name:
        s += 45
    if q in desc:
        s += 25
    for tok in re.split(r"[\s,]+", q):
        if tok and tok in name:
            s += 8
        elif tok and tok in desc:
            s += 3
    return s


def plan_data(args) -> dict:
    t = TYPES[args.type]
    reg = load_registry()
    phases = []
    for title, slots in t["phases"]:
        picked = []
        for name, why in slots:
            hit = resolve(name, reg)
            if hit:
                picked.append({"name": name, "why": why, "type": hit["type"], "path": hit["path"]})
        if any(k in title for k in ("Hunt", "Attack", "Classes")):
            extra = []
            for sig in [s.strip().lower() for s in (args.signals or "").split(",") if s.strip()]:
                cls = SIGNALS.get(sig)
                if not cls:
                    extra.append({"name": f"(unknown signal: {sig})", "why": "not mapped", "type": "note", "path": ""})
                    continue
                hit = resolve(cls, reg)
                if hit and all(p["name"] != cls for p in picked):
                    extra.append({"name": cls, "why": f"signal: {sig}", "type": hit["type"], "path": hit["path"]})
            picked.extend(extra)
        phases.append({"title": title, "items": picked})
    return {"type": args.type, "label": t["label"], "target": args.target or "(unnamed)",
            "signals": args.signals or "", "phases": phases, "rules": RULES}


def render_plan(d: dict) -> str:
    out = [f"# Bounty stack — {d['label']}", f"Target: {d['target']}"]
    if d["signals"]:
        out.append(f"Signals: {d['signals']}")
    out.append("")
    for ph in d["phases"]:
        out.append(f"## {ph['title']}")
        if not ph["items"]:
            out.append("- (no installed skill matched — install or skip this phase)")
        for i, it in enumerate(ph["items"], 1):
            if it["type"] == "note":
                out.append(f"{i}. {it['name']}")
            elif it["type"] == "skill":
                out.append(f"{i}. skill_view(name='{it['name']}') — {it['why']}")
            else:
                out.append(f"{i}. read {it['path']} — {it['why']}")
        out.append("")
    out.append("## Rules")
    out.extend(line for line in d["rules"].splitlines() if line.strip())
    return "\n".join(out)


def cmd_plan(args) -> int:
    d = plan_data(args)
    if args.json:
        print(json.dumps(d, indent=2))
    else:
        print(render_plan(d))
    return 0


def cmd_search(args) -> int:
    reg = load_registry(args.rebuild)
    q = " ".join(args.query)
    hits = sorted(((score(e, q), e) for e in reg), key=lambda x: (-x[0], rank_key(x[1])))
    hits = [h for h in hits if h[0] > 0][: args.limit]
    if not hits:
        print("no match")
        return 1
    for s, e in hits:
        kind = "skill" if e["type"] == "skill" else "playbook"
        print(f"{s:3d}  [{kind}] {e['name']:<32} {e['desc'][:90]}")
        print(f"      {e['path']}")
    return 0


def cmd_playbook(args) -> int:
    reg = load_registry(args.rebuild)
    e = resolve(args.name, reg)
    if not e:
        print(f"not found: {args.name}")
        return 1
    print(f"{e['name']} [{e['type']}] {e['path']}")
    if e["desc"]:
        print(f"desc: {e['desc']}")
    if args.head:
        try:
            lines = Path(e["path"]).read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError as exc:
            print(f"read error: {exc}")
            return 1
        print("")
        print("\n".join(lines[: args.head]))
    return 0


def cmd_doctor(args) -> int:
    reg = load_registry(rebuild=True)
    skills = [e for e in reg if e["type"] == "skill"]
    books = [e for e in reg if e["type"] == "playbook"]
    packs = {}
    for e in reg:
        packs[e["pack"] or "(root)"] = packs.get(e["pack"] or "(root)", 0) + 1
    print(f"registry: {len(skills)} skills, {len(books)} playbooks, {len(packs)} packs")
    duplicates = {}
    for e in reg:
        duplicates.setdefault(e["name"], []).append(e)
    dup = {k: v for k, v in duplicates.items() if len(v) > 1}
    print(f"duplicate names: {len(dup)}")
    for name in sorted(dup)[: args.limit]:
        kinds = ", ".join(f"{x['type']}:{x['pack']}" for x in dup[name])
        print(f"  {name:<32} {kinds}")
    missing = []
    for t, spec in TYPES.items():
        for _, slots in spec["phases"]:
            for name, _ in slots:
                if not resolve(name, reg):
                    missing.append(f"{t}:{name}")
    missing = sorted(set(missing))
    print(f"template refs missing: {len(missing)}")
    for m in missing[: args.limit]:
        print(f"  {m}")
    print(f"registry cache: {REGISTRY}")
    return 0


def cmd_init(args) -> int:
    root = Path(args.dir).expanduser() if args.dir else HOME / "bounty" / args.name
    root.mkdir(parents=True, exist_ok=True)
    for sub in ("findings", "evidence", "notes", "pocs", "reports"):
        (root / sub).mkdir(exist_ok=True)
    scope = root / "scope.md"
    if not scope.exists():
        scope.write_text(
            "# Scope\n\n## In scope\n- \n\n## Out of scope\n- \n\n## Rules\n- \n\n"
            "## Accounts / test data\n- \n", encoding="utf-8")
    notes = root / "notes.md"
    if not notes.exists():
        notes.write_text(
            f"# Notes — {args.name}\n\nTarget: {args.target or '(tbd)'}\n\n"
            "## Timeline\n- \n\n## Hypotheses\n- \n\n## Dead ends\n- \n", encoding="utf-8")
    (root / "findings" / "README.md").write_text(
        "# Findings\n\nOne file per candidate: state, impact, repro, evidence path.\n", encoding="utf-8")
    d = plan_data(args)
    (root / "STACK.md").write_text(render_plan(d) + "\n", encoding="utf-8")
    print(f"engagement: {root}")
    for sub in ("scope.md", "notes.md", "STACK.md", "findings/", "evidence/", "pocs/", "reports/"):
        print(f"  {sub}")
    print("\nNext: fill scope.md, then follow STACK.md top to bottom.")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="bounty-stack", description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    pl = sub.add_parser("plan", help="render the stack for a target type")
    pl.add_argument("--type", required=True, choices=sorted(set(TYPES) | set(TYPE_ALIASES)))
    pl.add_argument("--target", default="")
    pl.add_argument("--signals", default="", help="comma list, e.g. idor,graphql,jwt")
    pl.add_argument("--json", action="store_true")
    pl.set_defaults(func=cmd_plan)

    se = sub.add_parser("search", help="search skill/playbook names and descriptions")
    se.add_argument("query", nargs="+")
    se.add_argument("--limit", type=int, default=12)
    se.add_argument("--rebuild", action="store_true")
    se.set_defaults(func=cmd_search)

    pb = sub.add_parser("playbook", help="show a skill/playbook path and preview")
    pb.add_argument("name")
    pb.add_argument("--head", type=int, default=25)
    pb.add_argument("--rebuild", action="store_true")
    pb.set_defaults(func=cmd_playbook)

    dr = sub.add_parser("doctor", help="registry stats, duplicates, missing template refs")
    dr.add_argument("--limit", type=int, default=15)
    dr.set_defaults(func=cmd_doctor)

    ini = sub.add_parser("init", help="create an engagement folder with STACK.md")
    ini.add_argument("name")
    ini.add_argument("--type", required=True, choices=sorted(set(TYPES) | set(TYPE_ALIASES)))
    ini.add_argument("--target", default="")
    ini.add_argument("--signals", default="")
    ini.add_argument("--dir", default="")
    ini.set_defaults(func=cmd_init)

    args = p.parse_args(argv)
    if hasattr(args, "type"):
        args.type = TYPE_ALIASES.get(args.type, args.type)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
