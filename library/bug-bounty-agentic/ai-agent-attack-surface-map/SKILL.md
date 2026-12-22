---
name: ai-agent-attack-surface-map
description: 'Methodology for assessing agentic AI systems before payloads: five mapping questions (untrusted input channels incl. indirect ingestion, tools ranked by severity, privilege/identity, downstream interpreters of output, exfiltration sinks), stack-from-metal recon, hidden input paths (alternate fields, API params, sub-agent/tool traffic), OWASP Agentic ASI01-ASI10 classes. Impact means reaching data/action/system through the model, not misbehavior. Own accounts/data, benign markers.'
---

# AI AGENT ATTACK SURFACE MAP

Source: https://darkmarc.substack.com/p/the-hackers-guide-to-attacking-ai
(paraphrased methodology).

## Five questions (answer before any payload)
1. Untrusted input: direct prompts plus indirect — browsed pages, ingested
   docs, retrieved chunks, memory, tickets, emails, other agents' output.
2. Tools: rank every tool by severity of action enabled, read to money move.
3. Privilege: as whom, what scope — read-only vs shared admin credential.
4. Processing: what interprets output downstream (query, shell, URL, code)
   is an injection sink fed by the model.
5. Output: every sink is an exfiltration path, including non-obvious ones.

## Recon order
- Delivery channel and integrations first; stack from metal up (host/OS,
  runtime/sandbox, framework/orchestration, model/guardrails last).
- Hidden paths: alternate input fields, raw API parameters the UI hides,
  sub-agent/tool-call traffic, indirect ingestion points. The gap between
  guarded and unguarded path is often the whole attack.
- Core weakness: model cannot separate instructions from data; exploitation
  is input crossing from data to instruction, indirect channels remove the
  attacker from the session.
- Classes: OWASP Agentic ASI01 goal hijack, ASI02 tool misuse, ASI03
  identity/privilege abuse, ASI04 supply chain, ASI05 unexpected code
  execution, ASI06 memory poisoning, ASI07 inter-agent comms, ASI08
  cascading failures, ASI09 human trust exploitation, ASI10 rogue agents.

## Proof ceiling
Own account/contact/data, benign marker payloads, marked-vs-unmarked
negative controls. Misbehavior alone (swearing, persona break) is not a
finding; show data reached, action performed, or system touched.

Cross-reference: **agent-prompt-injection-scope**, **mcp-tool-ssrf**,
**embedded-browser-ai-assistant**, **agent-role-proof-gate**.
