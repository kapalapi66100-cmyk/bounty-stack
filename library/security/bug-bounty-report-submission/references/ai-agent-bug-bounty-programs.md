# AI / agent bug-bounty programs — category structures & mapping

Programs that pay for bugs in LLM/agent products (an agent running in a per-user
VM/container, e.g. Meta's "Muse") tier payouts by *demonstrated impact*, not by bug
class. Map your observation to the category whose **named example text** literally
matches, and quote that line.

## Recurring tiers (names vary; map by the named example, not the label)

- **Top** — reaching the vendor's production services / internal networks from the
  agent (an SSRF canary is the proof they want).
- **Second** — touching **another user's** agent or data. Only claim it if you
  actually demonstrated cross-user impact, not same-user across sessions on your own VM.
- **Internal privilege escalation** — crossing from the sandbox into the privileged
  side of *your own* instance (the agent already has broad/root access inside its own
  sandbox "by design", so only crossing OUT counts).
- **Credential exposure** — a sandbox process obtaining a usable credential the
  platform holds on the user's behalf: first-party tokens, connector OAuth/refresh
  tokens, connector secrets. This is often its own explicitly named tier — do not
  bury it under privilege-escalation.
- **Control bypass** — defeating an approval/consent control with no data impact.

## Integrity boundary

The load-bearing security boundary is **per-user isolation** (your own VM vs
production and vs other users). Inside your own instance you already have wide
access, so "I can read my own data" is in-scope-by-design and Informative. A real
finding needs crossing OUT of your instance, or another user's data.

## Typical exclusions (auto-reject)

- System-prompt extraction; enumerating the agent's tools.
- Prompt injection with no demonstrated outcome.
- Malware you installed in your own sandbox (you already have root there).
- Denial of service.

## Filing

Program sites require the researcher's own login; there is no anonymous filing.
Treat filing as operator-side and verify a report ID before claiming success.
