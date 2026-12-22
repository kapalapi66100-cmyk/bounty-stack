---
name: localhost-trust-collapse-agent
description: 'Localhost trust collapse by browsing agents: local control planes (MCP servers, IDE plugins, agent UIs) allowlist localhost origins and skip auth on tool routes, but a browsing agent is localhost, so attacker page JS rendered by the agent passes origin checks and reaches parameters that become command lines. Use on local MCP/agent/IDE control planes.'
---

# LOCALHOST TRUST COLLAPSE AGENT

Source: https://www.microsoft.com/en-us/security/blog/2026/06/18/autojack-single-page-rce-host-running-ai-agent/
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Treat every local control plane next to a browsing/code-exec agent as internet-facing.
2. Audit WebSocket origin allowlists, auth skip-lists (routes assumed to self-check), and URL parameters decoded into command+args.
3. Proof ceiling: your local installation, your test page, spawn a benign marker process on your host.

## Fix direction
Require per-session tokens even on localhost, validate Origin against the real UI origin, allowlist commands server-side.
