#!/usr/bin/env python3
"""bounty-stack — build the right skill + playbook stack for a bug bounty target.

Scans a skills library for SKILL.md and PLAYBOOK.md, then renders an ordered
phase plan (scope -> recon -> classify -> hunt -> validate -> report) for a
target type. Nothing here attacks anything; it only routes knowledge.

The skills library defaults to ~/.hermes/skills. Point at another library
with --skills-dir or the BOUNTY_STACK_SKILLS_DIR environment variable.
Each library gets its own registry cache, and the cache rebuilds
automatically when the library changes.

Usage:
  bounty_stack.py plan --type web --signals idor,graphql,jwt --target acme.com
  bounty_stack.py search idor
  bounty_stack.py playbook hunt-idor
  bounty_stack.py doctor
  bounty_stack.py prune
  bounty_stack.py usage hunt-idor
  bounty_stack.py bundle --dir library --tarball --force
  bounty_stack.py init acme --type web --target acme.com
  bounty_stack.py refresh --dir ~/bounty/acme
  bounty_stack.py --version
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

VERSION = "2.0.0"

HOME = Path.home()
DEFAULT_SKILLS = HOME / ".hermes" / "skills"
CACHE = HOME / ".hermes" / "cache" / "bounty-stack"

PACK_PRIORITY = [
    "cloudflare-security-audit", "claude-bughunter", "mdpsec-prompts",
    "trailofbits", "pashov", "recon-skills", "claude-osint",
    "bug-bounty-hunter", "bug-bounty-agentic",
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
    "push": "push-notification-idor", "device": "push-notification-idor",
    "notification": "push-notification-idor",
    "deeplink": "mobile-oauth-redirect-hijack",
    "scheme": "mobile-oauth-redirect-hijack",
    "oauth-mobile": "mobile-oauth-redirect-hijack",
    "form-ssti": "form-ssti-error-page", "template": "form-ssti-error-page",
    "infra": "infra-misconfig-weaponization",
    "s3": "infra-misconfig-weaponization",
    "envoy": "infra-misconfig-weaponization",
    "akamai": "infra-misconfig-weaponization",
    "param-miner": "infra-misconfig-weaponization",
    "third-party": "third-party-domain-leak",
    "launchdarkly": "third-party-domain-leak",
    "delegate": "upload-interpreter-delegate",
    "imagemagick": "upload-interpreter-delegate",
    "ghostscript": "upload-interpreter-delegate",
    "agent-injection": "agent-prompt-injection-scope",
    "scope-drift": "agent-prompt-injection-scope",
    "commit-diff": "commit-diff-deep-review",
    "incomplete-fix": "commit-diff-deep-review",
    "supabase-deep": "supabase-deep-audit", "rls": "supabase-deep-audit",
    "mcp-ssrf": "mcp-tool-ssrf",
    "browser-ai": "embedded-browser-ai-assistant",
    "weak-jwt": "weak-jwt-secret-forge",
    "callback": "data-as-code-callback",
    "session-upload": "php-session-upload-progress",
    "sandbox-escape": "python-sandbox-match-escape",
    "state-invariant": "state-invariant-audit",
    "redirect-leak": "state-invariant-audit",
    "fuzzer": "structured-fuzzer-decoder",
    "decoder": "structured-fuzzer-decoder",
    "proof-gate": "agent-role-proof-gate",
    "session-cookie": "session-cookie-secret-pickle",
    "pickle": "session-cookie-secret-pickle",
    "rpc-route": "generic-rpc-route",
    "media-url": "rich-message-media-url",
    "cache-poison": "cache-poisoning-gadget",
    "strict-dynamic": "cache-poisoning-gadget",
    "header-smuggling": "header-smuggling-differential",
    "parser-differential": "header-smuggling-differential",
    "patch-diff": "binary-patch-diffing",
    "dnr": "dnr-redirect-privileged",
    "extension": "dnr-redirect-privileged",
    "reparse": "check-then-reparse",
    "jwt-unverified": "jwt-unverified-claim",
    "slicing": "codebase-slicing-hypothesis",
    "style-poison": "template-style-poison-render",
    "ownership": "ownership-predicate-audit",
    "padding-oracle": "cbc-padding-oracle",
    "profile-idor": "profile-update-idor",
    "actuator": "actuator-sso-bypass",
    "ble": "device-key-ownership-ble",
    "search-oracle": "search-index-oracle",
    "stage2": "login-stage2-bypass",
    "blueprint": "blueprint-file-write",
    "xslt": "admin-annotation-xslt",
    "content-type": "content-type-confusion",
    "parser-branch": "content-type-confusion",
    "cspt": "cspt-url-builder",
    "prototype-lookup": "cspt-url-builder",
    "selector-injection": "canonicalization-selector-injection",
    "canonicalization": "canonicalization-selector-injection",
    "pre-activation": "canonicalization-selector-injection",
    "ci-comment": "ci-comment-trust-shell",
    "github-actions": "ci-comment-trust-shell",
    "ide": "ide-webview-keybinding-bridge",
    "vscode": "ide-webview-keybinding-bridge",
    "confused-deputy": "android-confused-deputy-provider",
    "content-provider": "android-confused-deputy-provider",
    "js-bridge": "android-js-bridge-file-write",
    "webview": "android-js-bridge-file-write",
    "agent-map": "ai-agent-attack-surface-map",
    "ai-key": "exposed-ai-api-key-hunting",
    "gemini-key": "exposed-ai-api-key-hunting",
    "git-integration": "git-integration-argument-injection",
    "argument-injection": "git-integration-argument-injection",
    "parameter-prompt": "parameter-to-prompt-streaming",
    "streaming-sanitizer": "parameter-to-prompt-streaming",
    "client-auth": "client-side-auth-forge",
    "alb": "alb-routing-graph-bypass",
    "routing-graph": "alb-routing-graph-bypass",
    "acme": "infra-path-exception-bypass",
    "path-exception": "infra-path-exception-bypass",
    "npx": "npx-bin-confusion",
    "dependency-confusion": "npx-bin-confusion",
    "filename-language": "filename-as-language",
    "autofill": "html-injection-autofill-escalation",
    "html-injection": "html-injection-autofill-escalation",
    "agent-telemetry": "agent-telemetry-stored-xss",
    "rmm": "agent-telemetry-stored-xss",
    "localhost-trust": "localhost-trust-collapse-agent",
    "header-reflection": "header-reflection-type-confusion",
    "rsc": "header-reflection-type-confusion",
    "request-line": "request-line-absolute-url-ssrf",
    "task-type": "internal-task-type-oracle",
    "filter-oracle": "internal-task-type-oracle",
    "xs-leaks": "xs-leaks-identity-oracle",
    "iframe-sandbox": "iframe-sandbox-auth-dialog",
    "weak-prng": "weak-prng-callback-prediction",
    "math-random": "weak-prng-callback-prediction",
    "claimable-path": "allowlisted-domain-claimable-path",
    "batch-api": "batch-api-result-referencing",
    "enumeration-oracle": "enumeration-oracle-rate-limit",
    "ipv6-rotation": "enumeration-oracle-rate-limit",
    "hallucination-gate": "hallucination-gate-hunt-orchestration",
    "public-identifier": "public-identifier-ownership",
    "vin": "public-identifier-ownership",
    "setup-mode": "unconfigured-device-setup-mode",
    "guest-upload": "guest-checkout-rest-upload",
    "magento": "guest-checkout-rest-upload",
    "iis": "iis-legacy-path-confusion",
    "shortname": "iis-legacy-path-confusion",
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
    "solana": "solana-vulnerability-scanner", "solidity": "solidity-auditor",
    "wordpress": "hunt-wordpress", "supabase": "hunt-supabase",
    "firebase": "hunt-firebase", "osint": "org-attack-surface",
    "takeover2": "subdomain-takeover-hunt", "secrets": "github-secret-hunting",
    "audit": "security-audit", "duplicate": "bb-duplicate-check",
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
                ("org-attack-surface", "OSINT attack-surface mapping"),
                ("github-secret-hunting", "leaked secrets in public repos"),
                ("third-party-domain-leak", "unfiltered history: flag/analytics/chat payloads leak prompts, emails, traits"),
                ("subdomain-takeover-hunt", "dangling DNS takeover hunt"),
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
                ("form-ssti-error-page", "form error page compiles input as template; second render, context traversal"),
                ("infra-misconfig-weaponization", "S3/Wasabi response overrides, Envoy internal headers, Akamai Pragma debug"),
                ("upload-interpreter-delegate", "image upload forwarded to Ghostscript/ImageMagick/Pillow delegates"),
                ("weak-jwt-secret-forge", "crack HS256 secret offline, forge UserId A/B proof"),
                ("data-as-code-callback", "stored callback/render array reaching call_user_func"),
                ("php-session-upload-progress", "upload_progress session injection + handler mismatch / LFI chain"),
                ("commit-diff-deep-review", "one-line diff opening an old sink in another file"),
                ("state-invariant-audit", "credentials/state surviving redirect, reuse, context change"),
                ("session-cookie-secret-pickle", "decode own session cookie: secret inside signed object, pickle sink"),
                ("generic-rpc-route", "generic RPC dispatcher reaching unmapped methods, backend prefix confusion"),
                ("cache-poisoning-gadget", "unkeyed reflection + anonymous cache poison + strict-dynamic gadget"),
                ("header-smuggling-differential", "CR/dot-peeling parser differentials, identity header spoofing"),
                ("binary-patch-diffing", "patched vs unpatched diff as map to sibling bugs"),
                ("check-then-reparse", "validated value serialized unescaped, re-parsed as directives"),
                ("jwt-unverified-claim", "signature unverified, claim mapped to local username/admin"),
                ("codebase-slicing-hypothesis", "slice per hypothesis, triage clusters, dynamic harness proof"),
                ("template-style-poison-render", "style property as file path, poison then privileged render"),
                ("ownership-predicate-audit", "domain+alias lookup predicate, mass assignment, preview SSRF, verification scope"),
                ("cbc-padding-oracle", "CBC without MAC, distinguishable padding errors"),
                ("profile-update-idor", "user_id parameter without ownership, email change takeover"),
                ("actuator-sso-bypass", "actuator log leaks admin username, SSO username-only"),
                ("device-key-ownership-ble", "cloud device-key decrypt ownership, BLE write without pairing"),
                ("search-index-oracle", "forbidden fields indexed, substring oracle both directions"),
                ("login-stage2-bypass", "stage-2 parameter skips password when 2FA config empty"),
                ("blueprint-file-write", "exposed Blueprint file write, filename interpretation differential"),
                ("admin-annotation-xslt", "missing admin authorization annotation, XSLT external functions"),
                ("content-type-confusion", "parser-branch mismatch: JSON overrides trusted file object"),
                ("cspt-url-builder", "front-end URL concatenation traversal + prototype lookup gate"),
                ("canonicalization-selector-injection", "canonical slug vs raw selector, trusted UI auto-click, pre-activation code"),
                ("ci-comment-trust-shell", "comment marker trust + shell interpolation in CI runner"),
                ("ide-webview-keybinding-bridge", "synthetic keydowns from webview, workspace trust substitution"),
                ("git-integration-argument-injection", "git CLI over user repos: dash names, ref traversal, config directives"),
                ("client-side-auth-forge", "SPA guard/storage auth while API checks nothing; forge storage shape"),
                ("filename-as-language", "filename parameter as mini-language: outfile clauses, schemes, filters"),
                ("html-injection-autofill-escalation", "injected form + password autofill + referrer leak under strict CSP"),
                ("header-reflection-type-confusion", "reflected headers override Content-Type/Refresh, CDN caches it"),
                ("request-line-absolute-url-ssrf", "absolute URL in request line turns reverse proxy into forward proxy"),
                ("allowlisted-domain-claimable-path", "token allowlist domain hosts user-claimable namespaces/paths"),
                ("batch-api-result-referencing", "batch result references forward unreadable fields to readable sinks"),
                ("enumeration-oracle-rate-limit", "recovery oracle: per-IP limits, IPv6 rotation, cross-form token replay"),
                ("guest-checkout-rest-upload", "pre-login checkout upload endpoints without session/allowlist"),
                ("iis-legacy-path-confusion", "8.3 shortnames, cookieless segments, NTFS normalization vs WAF"),
                ("infra-path-exception-bypass", "ACME/well-known exemption not bound to token/host, traversal out"),
                ("xs-leaks-identity-oracle", "cross-origin observable differences by identity parameter"),
                ("iframe-sandbox-auth-dialog", "401 auth dialog is browser UI, sandbox allow-popups does not govern it"),
                ("weak-prng-callback-prediction", "Math.random security values, observable PRNG stream, forced regeneration"),
                ("hunt-ssrf", "URL fetchers, webhooks, PDF/render pipelines"),
                ("web-api-security-audit", "systematic web API audit"),
                ("subdomain-takeover-verification", "prove dangling DNS takeover"),
                ("provider-takeover-verification", "prove SaaS/provider takeover with evidence"),
            ]),
            ("4. Validate", [
                ("security-finding-evidence-validation", "prove a state delta, not a payload reflection"),
                ("triage-validation", "7-question gate before writing"),
                ("bb-triage-gate", "evidence-first gate: proven, in scope, not duplicate"),
                ("bb-duplicate-check", "self duplicate-check before submit"),
                ("fp-check", "false-positive check (Trail of Bits)"),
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
                ("supabase-deep-audit", "open signup, per-operation RLS, non-public schemas, column grants, share tokens"),
                ("web-api-security-audit", "systematic web API audit"),
                ("exposed-rpc-credential-impact", "exposed RPC endpoints/credentials: impact check"),
                ("perps-dex-api-bounty", "perps/DEX API: orderflow, liquidation, oracle surfaces"),
            ]),
            ("4. Validate", [
                ("sdk-api-response-trust-audit", "does the client trust unverified server JSON?"),
                ("security-finding-evidence-validation", "state delta proof"),
                ("triage-validation", "pre-report gate"),
                ("bb-triage-gate", "evidence-first gate"),
                ("bb-duplicate-check", "self duplicate-check before submit"),
                ("fp-check", "false-positive check (Trail of Bits)"),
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
                ("solidity-auditor", "Pashov multi-pass Solidity audit"),
                ("x-ray", "Pashov pre-audit x-ray"),
                ("solana-vulnerability-scanner", "Trail of Bits Solana scanner"),
                ("token-integration-analyzer", "token integration pitfalls"),
                ("audit-context-building", "understand invariants before hunting"),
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
                ("bb-triage-gate", "evidence-first gate"),
                ("bb-duplicate-check", "self duplicate-check before submit"),
                ("fp-check", "false-positive check (Trail of Bits)"),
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
                ("agent-prompt-injection-scope", "target content as data not instructions; sandbox + scope drift"),
                ("mcp-tool-ssrf", "tool URL argument + token attached to any host / redirect"),
                ("embedded-browser-ai-assistant", "page steering in-browser agent: code exec, local file, UI spoof"),
                ("dnr-redirect-privileged", "DNR weaken/redirect + broad externally_connectable into agent context"),
                ("python-sandbox-match-escape", "match/case __match_args__ implicit attribute read vs AST sandbox"),
                ("agent-role-proof-gate", "discovery vs weaponization vs passive review; proof gate before finding"),
                ("ai-agent-attack-surface-map", "five questions: input channels, tools, privilege, downstream sinks, exfil"),
                ("parameter-to-prompt-streaming", "prompt from URL parameter, streaming render before sanitizer, CSP fetch channel"),
                ("localhost-trust-collapse-agent", "local control plane trusts localhost; browsing agent is localhost"),
                ("hallucination-gate-hunt-orchestration", "findings start as hallucinations: promotion gates, negative-result memory"),
                ("exposed-ai-api-key-hunting", "AI keys in JS/source maps/Wayback/APK; restriction-aware validation"),
            ]),
            ("3. Validate", [
                ("evidence-hygiene", "reproducible transcript, no third-party data"),
                ("triage-validation", "pre-report gate"),
                ("bb-triage-gate", "evidence-first gate"),
                ("bb-duplicate-check", "self duplicate-check before submit"),
                ("fp-check", "false-positive check (Trail of Bits)"),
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
                ("push-notification-idor", "device registration ownership: fuzz unused CRUD verbs, A/B own-device proof"),
                ("mobile-oauth-redirect-hijack", "custom scheme vs App Links, state/PKCE binding, decoy app proof"),
                ("rich-message-media-url", "message media URL fields auto-loaded by recipient device"),
                ("structured-fuzzer-decoder", "valid container, mutate decoder fields: lengths, counts, offsets"),
                ("android-confused-deputy-provider", "exported provider dereferences caller URI with host permissions"),
                ("android-js-bridge-file-write", "unchecked second JS bridge, filename traversal, native cache integrity"),
                ("hunt-api-misconfig", "mobile API surface"),
            ]),
            ("3. Validate", [
                ("evidence-hygiene", "device/account proof"),
                ("triage-validation", "pre-report gate"),
                ("bb-triage-gate", "evidence-first gate"),
                ("bb-duplicate-check", "self duplicate-check before submit"),
                ("fp-check", "false-positive check (Trail of Bits)"),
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
                ("infra-misconfig-weaponization", "documented infra features vs trust boundary: storage overrides, proxy/CDN debug headers"),
                ("hunt-cicd", "pipeline and secret exposure"),
                ("hunt-metrics-exposure", "/metrics and actuator leakage"),
                ("alb-routing-graph-bypass", "listener rule shadowing, shared target group, direct origin exposure"),
                ("npx-bin-confusion", "npx bin name vs package name, registry fetch in CI/agent tooling"),
                ("agent-telemetry-stored-xss", "agent-supplied fields rendered in operator console, fleet RCE chain"),
                ("internal-task-type-oracle", "debug schema oracle, internal task types, filter-oracle UUID extraction"),
                ("public-identifier-ownership", "VIN/serial as ownership proof, guest role reads telemetry/pending requests"),
                ("unconfigured-device-setup-mode", "never-configured device stays in setup mode with shared defaults"),
                ("hunt-subdomain", "dangling DNS takeover"),
                ("subdomain-takeover-verification", "prove dangling DNS takeover"),
            ]),
            ("3. Validate", [
                ("security-finding-evidence-validation", "state delta proof"),
                ("triage-validation", "pre-report gate"),
                ("bb-triage-gate", "evidence-first gate"),
                ("bb-duplicate-check", "self duplicate-check before submit"),
                ("fp-check", "false-positive check (Trail of Bits)"),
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
- Duplicate-check and triage-gate run before every submit, no exceptions.
- Proven means reproduced with a negative control, not just observed once.
- Any severity counts, Low included: a proven Low beats an assumed Critical.
- Every finding must be clear and real, never assumption: reproduced end to end,
  with a negative control showing the same test fails when the bug is absent.
- No proof, no finding: label unproven candidates as candidates, never as bugs.
- If it cannot be reproduced, it does not go in the report, whatever it looks like.
"""

# The skills library. Resolved once per run: --skills-dir (before or after
# the subcommand) wins, then BOUNTY_STACK_SKILLS_DIR, then ~/.hermes/skills.
SKILLS: Path = DEFAULT_SKILLS


def resolve_skills_dir(args) -> Path:
    raw = getattr(args, "skills_dir", None) or os.environ.get("BOUNTY_STACK_SKILLS_DIR")
    return Path(raw).expanduser() if raw else DEFAULT_SKILLS


def registry_path(skills_dir: Path) -> Path:
    digest = hashlib.sha1(str(skills_dir.resolve()).encode("utf-8")).hexdigest()[:12]
    return CACHE / f"registry-{digest}.json"


def library_fingerprint(skills_dir: Path) -> str:
    """Change detector: sha1 over sorted (rel path, size, mtime) lines.

    Stronger than count + newest mtime: it also catches a file replaced
    with identical mtime, or a rename that keeps the newest mtime.
    Stat only, no file reads.
    """
    lines = []
    if skills_dir.exists():
        for name in ("SKILL.md", "PLAYBOOK.md"):
            for p in skills_dir.rglob(name):
                try:
                    rel = p.relative_to(skills_dir)
                except ValueError:
                    continue
                if ".git" in rel.parts:
                    continue
                try:
                    st = p.stat()
                except OSError:
                    continue
                lines.append(f"{rel.as_posix()}:{st.st_size}:{st.st_mtime_ns}")
    lines.sort()
    return hashlib.sha1("\n".join(lines).encode("utf-8")).hexdigest()


def dir_fingerprint(path: Path) -> dict:
    """Map of relative file path -> content sha1 for every file under a dir.

    Two skill dirs with equal fingerprints are byte-identical copies, so
    one of them can be removed without losing anything.
    """
    out = {}
    if not path.is_dir():
        return out
    for p in sorted(path.rglob("*")):
        if p.is_file() and ".git" not in p.relative_to(path).parts:
            try:
                out[p.relative_to(path).as_posix()] = hashlib.sha1(
                    p.read_bytes()).hexdigest()[:12]
            except OSError:
                out[p.relative_to(path).as_posix()] = "<unreadable>"
    return out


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


def build_registry(skills_dir: Path) -> list[dict]:
    entries = []
    if not skills_dir.exists():
        return entries
    for fname, kind in (("SKILL.md", "skill"), ("PLAYBOOK.md", "playbook")):
        for path in skills_dir.rglob(fname):
            rel = path.relative_to(skills_dir)
            if ".git" in rel.parts:
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            meta = parse_frontmatter(text)
            entries.append({
                "name": meta.get("name") or path.parent.name,
                "desc": meta.get("description", ""),
                "type": kind,
                "path": str(path),
                "pack": pack_of(rel),
                "sha": hashlib.sha1(text.encode("utf-8")).hexdigest()[:12],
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


CACHE_FORMAT = 2


def load_registry(skills_dir: Path, rebuild: bool = False) -> list[dict]:
    cache_file = registry_path(skills_dir)
    fp = library_fingerprint(skills_dir)
    if not rebuild and cache_file.exists():
        try:
            data = json.loads(cache_file.read_text(encoding="utf-8"))
            if (isinstance(data, dict) and data.get("version") == CACHE_FORMAT
                    and data.get("fingerprint") == fp):
                return data["entries"]
        except (OSError, json.JSONDecodeError, KeyError, TypeError):
            pass  # stale, legacy (bare list / v1 dict) or corrupt -> rebuild
    reg = build_registry(skills_dir)
    try:
        CACHE.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(
            json.dumps({"version": CACHE_FORMAT, "fingerprint": fp,
                        "entries": reg}, indent=1), encoding="utf-8")
    except OSError:
        pass
    return reg


def rank_key(e: dict):
    pack_rank = PACK_PRIORITY.index(e["pack"]) if e["pack"] in PACK_PRIORITY else 99
    return (0 if e["type"] == "skill" else 1, pack_rank, len(e["path"]))


def resolve(name: str, reg: list[dict]) -> dict | None:
    # Qualified name "pack:name" pins one copy when duplicates exist.
    pack = None
    if ":" in name:
        pack, name = name.split(":", 1)
    hits = [e for e in reg if e["name"] == name and (pack is None or e["pack"] == pack)]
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
    reg = load_registry(SKILLS, rebuild=getattr(args, "rebuild", False))
    phases = []
    total, resolved = 0, 0
    missing: list[str] = []
    for title, slots in t["phases"]:
        picked = []
        for name, why in slots:
            total += 1
            hit = resolve(name, reg)
            if hit:
                resolved += 1
                picked.append({"name": name, "why": why, "type": hit["type"], "path": hit["path"]})
            else:
                missing.append(f"{args.type}:{name}")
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
                elif not hit:
                    extra.append({"name": f"(signal {sig}: {cls} not installed)",
                                  "why": "skill missing from this library", "type": "note", "path": ""})
            picked.extend(extra)
        phases.append({"title": title, "items": picked})
    coverage = {"resolved": resolved, "total": total, "missing": sorted(set(missing))}
    recs = []
    if getattr(args, "deep", False):
        used = {i["name"] for ph in phases for i in ph["items"]}
        q = TYPE_KEYWORDS.get(args.type, "") + " " + (args.signals or "").replace(",", " ")
        recs = recommend(reg, q, used, getattr(args, "deep_limit", 12))
    return {"version": VERSION, "type": args.type, "label": t["label"],
            "recommendations": recs,
            "target": args.target or "(unnamed)",
            "signals": args.signals or "", "phases": phases, "rules": RULES,
            "coverage": coverage, "skills_dir": str(SKILLS)}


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
    if d.get("recommendations"):
        out.append("## Also relevant in this library (deep)")
        for r in d["recommendations"]:
            out.append(f"- skill_view(name='{r['name']}') [{r['pack']}] — {r['desc']}")
        out.append("")
    cov = d["coverage"]
    if cov["missing"]:
        out.append("## Coverage")
        out.append(f"Resolved {cov['resolved']}/{cov['total']} template refs "
                   f"from {d['skills_dir']}.")
        shown = cov["missing"][:20]
        out.append("Missing: " + ", ".join(shown)
                   + (f" (+{len(cov['missing']) - len(shown)} more)" if len(cov["missing"]) > len(shown) else ""))
        out.append("Install the missing skills, or point --skills-dir at a fuller library.")
        out.append("")
    out.append("## Rules")
    out.extend(line for line in d["rules"].splitlines() if line.strip())
    out.append(f"\n---\nGenerated by bounty-stack {VERSION}.")
    return "\n".join(out)


def cmd_plan(args) -> int:
    d = plan_data(args)
    if args.json:
        print(json.dumps(d, indent=2))
    else:
        print(render_plan(d))
    return 0


TYPE_KEYWORDS = {
    "web": "web application xss idor ssrf authentication session",
    "api": "api graphql jwt oauth authorization rate limit",
    "web3": "solidity smart contract defi solana evm",
    "llm": "llm prompt injection agent mcp ai security",
    "mobile": "android ios mobile apk push notification device registration",
    "cloud": "cloud aws kubernetes iam container",
}

def recommend(reg, query, exclude, limit=10):
    hits = []
    for e in reg:
        if e["name"] in exclude:
            continue
        toks = [tok for tok in re.split(r"[\s,]+", query.lower()) if tok]
        name_hits = sum(1 for tok in toks if tok in e["name"].lower())
        desc_hits = sum(1 for tok in toks if tok in e["desc"].lower())
        if name_hits == 0 and desc_hits < 2:
            continue
        generic = {"audit", "security", "auditing", "auditor"}
        strong = [tok for tok in toks if tok not in generic]
        if strong and not any(tok in e["name"].lower() or tok in e["desc"].lower() for tok in strong):
            continue
        s = name_hits * 40 + desc_hits * 10
        if e["pack"] in ("anthropic-cybersecurity",):
            s -= 15  # broad framework pack: prefer bounty-specific packs first
        if s > 0:
            hits.append((s, e))
    hits.sort(key=lambda x: (-x[0], rank_key(x[1])))
    seen, out = set(), []
    for s, e in hits:
        if e["name"] in seen:
            continue
        seen.add(e["name"])
        out.append({"name": e["name"], "pack": e["pack"], "score": s,
                    "desc": e["desc"][:120], "path": e["path"]})
        if len(out) >= limit:
            break
    return out

def cmd_recommend(args) -> int:
    reg = load_registry(SKILLS, rebuild=args.rebuild)
    q = " ".join(args.query)
    for r in recommend(reg, q, set(), args.limit):
        print(f"{r['score']:4d}  {r['name']:<36} [{r['pack']}] {r['desc'][:80]}")
    return 0

def cmd_search(args) -> int:
    reg = load_registry(SKILLS, rebuild=args.rebuild)
    q = " ".join(args.query)
    pool = reg
    if args.type:
        pool = [e for e in pool if e["type"] == args.type]
    if args.pack:
        pool = [e for e in pool if e["pack"] == args.pack]
    hits = sorted(((score(e, q), e) for e in pool), key=lambda x: (-x[0], rank_key(x[1])))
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
    reg = load_registry(SKILLS, rebuild=args.rebuild)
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


def cmd_prune(args) -> int:
    """Remove byte-identical duplicate skill dirs. Dry-run by default.

    Only a copy that resolve() would NOT pick is a candidate, and only when
    its whole directory tree is byte-identical to the kept copy's tree
    (same files, same content). Anything else is reported as skipped.
    --confirm actually deletes; without it, nothing is removed.
    """
    reg = load_registry(SKILLS, rebuild=True)
    by_name = {}
    for e in reg:
        by_name.setdefault(e["name"], []).append(e)
    candidates, skipped = [], []
    for name, copies in sorted(by_name.items()):
        if len(copies) < 2:
            continue
        if len({x.get("sha") for x in copies}) != 1:
            continue  # differing main-file content -> human must pick
        kept = resolve(name, reg)
        kept_dir = Path(kept["path"]).parent
        kept_fp = dir_fingerprint(kept_dir)
        for x in copies:
            if x["path"] == kept["path"]:
                continue
            d = Path(x["path"]).parent
            fp = dir_fingerprint(d)
            # With --subset, a copy whose every file exists byte-identical
            # in the kept copy is also prunable: the kept copy is a strict
            # superset (e.g. it also carries LICENSE/scripts), so removing
            # the subset loses no content.
            if fp == kept_fp or (getattr(args, "subset", False)
                                 and fp
                                 and all(kept_fp.get(k) == v
                                         for k, v in fp.items())):
                size = sum(p.stat().st_size for p in d.rglob("*")
                           if p.is_file())
                candidates.append((name, d, size))
            else:
                skipped.append((name, d, "dir contents differ from kept copy"))
    if args.json:
        removed = 0
        if args.confirm:
            for n, d, s in candidates:
                try:
                    shutil.rmtree(d)
                    removed += 1
                except OSError:
                    pass
        print(json.dumps({
            "library": str(SKILLS),
            "candidates": [{"name": n, "path": str(d), "bytes": s}
                           for n, d, s in candidates],
            "total_bytes": sum(s for _, _, s in candidates),
            "skipped": [{"name": n, "path": str(d), "reason": r}
                        for n, d, r in skipped],
            "confirm": bool(args.confirm),
            "removed": removed,
        }, indent=2))
        return 0
    total = sum(s for _, _, s in candidates)
    print(f"library: {SKILLS}")
    print(f"prunable identical duplicates: {len(candidates)} "
          f"({total / 1024:.0f} KB)")
    for n, d, s in candidates[: args.limit]:
        print(f"  {n:<32} {d} ({s / 1024:.1f} KB)")
    if skipped:
        print(f"skipped (identical SKILL.md but differing dir): {len(skipped)}")
        for n, d, r in skipped[: args.limit]:
            print(f"  {n:<32} {d} ({r})")
    if not candidates:
        return 0
    if not args.confirm:
        print("Dry run only — nothing removed. Re-run with --confirm to delete.")
        return 0
    removed = 0
    for n, d, s in candidates:
        try:
            shutil.rmtree(d)
            removed += 1
        except OSError as exc:
            print(f"  FAILED to remove {d}: {exc}")
    print(f"Removed {removed} duplicate dirs.")
    return 0


def cmd_bundle(args) -> int:
    """(Re)build the core library bundle from the current library.

    Copies exactly the skills the plan templates reference into the target
    dir (preserving pack layout). With --tarball, also packs it into
    bounty-stack-library.tar.gz next to the bundle dir. The bundle is a
    generated artifact: rebuilding it from a fuller library is safe, and
    it keeps the bundle from going stale when templates change.
    """
    import tarfile
    reg = load_registry(SKILLS, rebuild=args.rebuild)
    names = sorted(set(n for t, s in TYPES.items()
                       for _, sl in s["phases"] for n, _ in sl))
    target = Path(args.dir).expanduser()
    if target.exists() and not args.force:
        print(f"{target} already exists — pass --force to rebuild it")
        return 1
    if target.exists():
        shutil.rmtree(target)
    copied, missed = 0, []
    for n in names:
        e = resolve(n, reg)
        if not e:
            missed.append(n)
            continue
        src = Path(e["path"]).parent
        rel = Path(e["path"]).relative_to(SKILLS).parent
        shutil.copytree(src, target / rel)
        copied += 1
    print(f"bundle: {target}")
    print(f"copied: {copied} skills, missed: {len(missed)}")
    if missed:
        print("  missing: " + ", ".join(missed))
    if args.tarball:
        tar_path = target.parent / "bounty-stack-library.tar.gz"
        with tarfile.open(tar_path, "w:gz") as tf:
            tf.add(target, arcname=target.name)
        print(f"tarball: {tar_path} ({tar_path.stat().st_size / 1024 / 1024:.1f} MB)")
    return 0 if not missed else 1


def cmd_usage(args) -> int:
    """Show where a skill is referenced by the plan templates.

    Lists every (type, phase) slot that references the name, plus whether
    the skill is installed and which copy resolve() picks. Useful before
    pruning a skill or judging whether a duplicate copy matters.
    """
    reg = load_registry(SKILLS, rebuild=args.rebuild)
    name = args.name
    refs = []
    for t, spec in TYPES.items():
        for title, slots in spec["phases"]:
            for n, _ in slots:
                if n == name:
                    refs.append(f"{t}: {title}")
    entry = resolve(name, reg)
    if args.json:
        print(json.dumps({
            "name": name,
            "referenced_by": sorted(set(refs)),
            "installed": bool(entry),
            "picked": entry["path"] if entry else None,
        }, indent=2))
        return 0 if refs or entry else 1
    if not refs and not entry:
        print(f"no match: {name} is not referenced by any plan template "
              f"and is not installed")
        return 1
    print(f"{name}")
    if refs:
        print(f"  referenced by {len(set(refs))} template slot(s):")
        for r in sorted(set(refs)):
            print(f"    - {r}")
    else:
        print("  not referenced by any plan template")
    if entry:
        print(f"  installed: {entry['type']}:{entry['pack']} — {entry['path']}")
    else:
        print("  not installed in this library")
    return 0


def cmd_doctor(args) -> int:
    reg = load_registry(SKILLS, rebuild=True)
    skills = [e for e in reg if e["type"] == "skill"]
    books = [e for e in reg if e["type"] == "playbook"]
    packs = {}
    for e in reg:
        packs[e["pack"] or "(root)"] = packs.get(e["pack"] or "(root)", 0) + 1
    duplicates = {}
    for e in reg:
        duplicates.setdefault(e["name"], []).append(e)
    dup = {k: v for k, v in duplicates.items() if len(v) > 1}
    # A duplicate name whose copies have identical file content is safe to
    # reduce to one copy; differing content needs a human to pick.
    identical = {k: len({x.get("sha") for x in v}) == 1 for k, v in dup.items()}
    # Which copy resolve() actually picks (the one plans will use).
    picked = {k: resolve(k, reg)["path"] for k, v in dup.items()}
    # For differing duplicates: which files actually differ from the kept
    # copy (so the human knows what to compare).
    differs_in = {}
    for k, copies in dup.items():
        if identical[k]:
            differs_in[k] = []
            continue
        kept_fp = dir_fingerprint(Path(picked[k]).parent)
        diff = set()
        for x in copies:
            if x["path"] == picked[k]:
                continue
            fp = dir_fingerprint(Path(x["path"]).parent)
            for p in set(kept_fp) | set(fp):
                if kept_fp.get(p) != fp.get(p):
                    diff.add(p)
        differs_in[k] = sorted(diff)
    missing = []
    for t, spec in TYPES.items():
        for _, slots in spec["phases"]:
            for name, _ in slots:
                if not resolve(name, reg):
                    missing.append(f"{t}:{name}")
    missing = sorted(set(missing))
    if args.json:
        print(json.dumps({
            "version": VERSION,
            "library": str(SKILLS),
            "skills": len(skills),
            "playbooks": len(books),
            "packs": len(packs),
            "duplicates": {
                name: {"copies": [{"type": x["type"], "pack": x["pack"],
                                   "desc": x["desc"][:120], "path": x["path"]}
                                  for x in copies],
                       "identical_content": identical[name],
                       "differs_in": differs_in[name],
                       "picked": picked[name]}
                for name, copies in sorted(dup.items())},
            "template_refs_missing": missing,
            "registry_cache": str(registry_path(SKILLS)),
        }, indent=2))
        return 0
    print(f"library: {SKILLS}")
    print(f"registry: {len(skills)} skills, {len(books)} playbooks, {len(packs)} packs")
    print(f"duplicate names: {len(dup)}")
    for name in sorted(dup)[: args.limit]:
        if identical[name]:
            kinds = ", ".join(
                f"{x['type']}:{x['pack']}{' (used)' if x['path'] == picked[name] else ''}"
                for x in dup[name])
            print(f"  {name:<32} {kinds} [identical content]")
        else:
            # Differing copies: show each copy's description so they can be
            # told apart without opening the files, plus which files differ.
            print(f"  {name} [differing content]")
            for x in dup[name]:
                used = " (used)" if x["path"] == picked[name] else ""
                print(f"    - {x['type']}:{x['pack']}{used} — {x['desc'][:80]}")
            if differs_in[name]:
                print(f"    differs in: {', '.join(differs_in[name][:6])}"
                      + (f" (+{len(differs_in[name]) - 6} more)"
                         if len(differs_in[name]) > 6 else ""))
    if dup:
        print("  (pin one copy with pack:name, e.g. playbook recon-skills:hunt-idor;")
        print("   identical-content duplicates are safe to reduce to one copy)")
    print(f"template refs missing: {len(missing)}")
    for m in missing[: args.limit]:
        print(f"  {m}")
    if missing:
        print("  (install the missing skills, or point --skills-dir at a fuller library)")
    print(f"registry cache: {registry_path(SKILLS)}")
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
    findings_readme = root / "findings" / "README.md"
    if not findings_readme.exists():
        findings_readme.write_text(
            "# Findings\n\nOne file per candidate: state, impact, repro, evidence path.\n",
            encoding="utf-8")
    d = plan_data(args)
    (root / "STACK.md").write_text(render_plan(d) + "\n", encoding="utf-8")
    (root / ".bounty-stack.json").write_text(
        json.dumps({"name": args.name, "type": args.type,
                    "target": args.target or "", "signals": args.signals or "",
                    "version": VERSION}, indent=2), encoding="utf-8")
    print(f"engagement: {root}")
    for sub in ("scope.md", "notes.md", "STACK.md", "findings/", "evidence/", "pocs/", "reports/"):
        print(f"  {sub}")
    print("\nNext: fill scope.md, then follow STACK.md top to bottom.")
    return 0


def cmd_refresh(args) -> int:
    root = Path(args.dir).expanduser()
    if not root.is_dir():
        print(f"not found: {root}")
        return 1
    meta_file = root / ".bounty-stack.json"
    if getattr(args, "type", None):
        t, target, signals = args.type, args.target, args.signals
    elif meta_file.exists():
        try:
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
            t = TYPE_ALIASES.get(meta["type"], meta["type"])
            target, signals = meta.get("target", ""), meta.get("signals", "")
        except (OSError, json.JSONDecodeError, KeyError):
            print(f"cannot read {meta_file}; pass --type/--target explicitly")
            return 1
    else:
        print("no --type given and no .bounty-stack.json in that dir; "
              "pass --type/--target explicitly")
        return 1
    args.type, args.target, args.signals = t, target, signals
    d = plan_data(args)
    (root / "STACK.md").write_text(render_plan(d) + "\n", encoding="utf-8")
    meta_file.write_text(
        json.dumps({"name": root.name, "type": t, "target": target or "",
                    "signals": signals or "", "version": VERSION}, indent=2),
        encoding="utf-8")
    print(f"refreshed: {root / 'STACK.md'}")
    if d.get("recommendations"):
        out.append("## Also relevant in this library (deep)")
        for r in d["recommendations"]:
            out.append(f"- skill_view(name='{r['name']}') [{r['pack']}] — {r['desc']}")
        out.append("")
    cov = d["coverage"]
    print(f"coverage: {cov['resolved']}/{cov['total']} template refs resolved")
    return 0


def _add_skills_dir(p):
    p.add_argument("--skills-dir", default=argparse.SUPPRESS,
                   help="skills library path (default ~/.hermes/skills, or $BOUNTY_STACK_SKILLS_DIR)")


def main(argv=None) -> int:
    global SKILLS
    p = argparse.ArgumentParser(prog="bounty-stack", description=__doc__.splitlines()[0])
    p.add_argument("--version", action="version", version=f"bounty-stack {VERSION}")
    p.add_argument("--skills-dir", default=None,
                   help="skills library path (default ~/.hermes/skills, or $BOUNTY_STACK_SKILLS_DIR)")
    sub = p.add_subparsers(dest="cmd", required=True)

    pl = sub.add_parser("plan", help="render the stack for a target type")
    pl.add_argument("--type", required=True, choices=sorted(set(TYPES) | set(TYPE_ALIASES)))
    pl.add_argument("--target", default="")
    pl.add_argument("--signals", default="", help="comma list, e.g. idor,graphql,jwt")
    pl.add_argument("--json", action="store_true")
    pl.add_argument("--deep", action="store_true",
                    help="append scored recommendations from the whole library")
    pl.add_argument("--deep-limit", type=int, default=12)
    pl.add_argument("--rebuild", action="store_true", help="rebuild the registry cache")
    _add_skills_dir(pl)
    pl.set_defaults(func=cmd_plan)

    rc = sub.add_parser("recommend", help="scored skill recommendations for keywords")
    rc.add_argument("query", nargs="+")
    rc.add_argument("--limit", type=int, default=10)
    rc.add_argument("--rebuild", action="store_true")
    _add_skills_dir(rc)
    rc.set_defaults(func=cmd_recommend)

    se = sub.add_parser("search", help="search skill/playbook names and descriptions")
    se.add_argument("query", nargs="+")
    se.add_argument("--limit", type=int, default=12)
    se.add_argument("--rebuild", action="store_true")
    se.add_argument("--type", choices=["skill", "playbook"], default="",
                    help="only show skills or only playbooks")
    se.add_argument("--pack", default="", help="only show one pack")
    _add_skills_dir(se)
    se.set_defaults(func=cmd_search)

    pb = sub.add_parser("playbook", help="show a skill/playbook path and preview")
    pb.add_argument("name", help="skill name, or pack:name to pin one duplicate")
    pb.add_argument("--head", type=int, default=25)
    pb.add_argument("--rebuild", action="store_true")
    _add_skills_dir(pb)
    pb.set_defaults(func=cmd_playbook)

    dr = sub.add_parser("doctor", help="registry stats, duplicates, missing template refs")
    dr.add_argument("--limit", type=int, default=15)
    dr.add_argument("--json", action="store_true", help="machine-readable output")
    _add_skills_dir(dr)
    dr.set_defaults(func=cmd_doctor)

    pr = sub.add_parser("prune", help="list/remove byte-identical duplicate skill dirs")
    pr.add_argument("--limit", type=int, default=15)
    pr.add_argument("--json", action="store_true", help="machine-readable output")
    pr.add_argument("--confirm", action="store_true",
                    help="actually delete the duplicate dirs (default: dry run)")
    pr.add_argument("--subset", action="store_true",
                    help="also prune copies that are a byte-identical subset "
                         "of the kept copy (kept copy has extra files)")
    _add_skills_dir(pr)
    pr.set_defaults(func=cmd_prune)

    us = sub.add_parser("usage", help="show which plan templates reference a skill")
    us.add_argument("name")
    us.add_argument("--json", action="store_true", help="machine-readable output")
    us.add_argument("--rebuild", action="store_true")
    _add_skills_dir(us)
    us.set_defaults(func=cmd_usage)

    bu = sub.add_parser("bundle", help="(re)build the core library bundle")
    bu.add_argument("--dir", default="library",
                    help="bundle output dir (default: library)")
    bu.add_argument("--tarball", action="store_true",
                    help="also pack bounty-stack-library.tar.gz")
    bu.add_argument("--force", action="store_true",
                    help="rebuild even if the target dir already exists")
    bu.add_argument("--rebuild", action="store_true")
    _add_skills_dir(bu)
    bu.set_defaults(func=cmd_bundle)

    ini = sub.add_parser("init", help="create an engagement folder with STACK.md")
    ini.add_argument("name")
    ini.add_argument("--type", required=True, choices=sorted(set(TYPES) | set(TYPE_ALIASES)))
    ini.add_argument("--target", default="")
    ini.add_argument("--signals", default="")
    ini.add_argument("--dir", default="")
    ini.add_argument("--rebuild", action="store_true", help="rebuild the registry cache")
    _add_skills_dir(ini)
    ini.set_defaults(func=cmd_init)

    rf = sub.add_parser("refresh", help="re-render STACK.md in an existing engagement")
    rf.add_argument("--dir", required=True, help="engagement folder")
    rf.add_argument("--type", choices=sorted(set(TYPES) | set(TYPE_ALIASES)), default="",
                    help="defaults to the type stored in .bounty-stack.json")
    rf.add_argument("--target", default="")
    rf.add_argument("--signals", default="")
    rf.add_argument("--rebuild", action="store_true", help="rebuild the registry cache")
    _add_skills_dir(rf)
    rf.set_defaults(func=cmd_refresh)

    args = p.parse_args(argv)
    if hasattr(args, "type"):
        args.type = TYPE_ALIASES.get(args.type, args.type)
    SKILLS = resolve_skills_dir(args)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
