---
name: agent-role-proof-gate
description: 'Agent role separation + proof gate — split hunting agents into discovery, weaponization/proof, and passive review roles, with a hard proof gate before anything is called a finding. Covers role boundaries, validator independence, evidence standards, and stopping rules for LLM-assisted hunts.'
---

# AGENT ROLES + PROOF GATE

Source: https://www.yeswehack.com/learn-bug-bounty/llm-series-summary
Paraphrased method below.

## Core idea

One agent doing everything hallucinates findings and rationalizes scope
drift. Split roles, and put a proof gate between "candidate" and
"finding" that no role can waive.

## Roles

| Role | Job | Must not |
|---|---|---|
| **Discovery** | Recon, hypothesis generation, candidate list with evidence pointers | Claim severity, send anything |
| **Weaponization / proof** | Turn one candidate into a reproduced state delta on own accounts/data, negative controls, repeat twice | Widen scope, touch real users |
| **Passive review** | Re-read evidence cold, duplicate check, scope check, severity honesty, report wording | Trust the other roles' conclusions without re-running the proof |

## Proof gate (all required)

1. Reproduced end-to-end, twice, with timestamps.
2. Negative control: same test fails when the bug is absent/fixed path.
3. State delta shown (before/after), not just a status code or reflection.
4. In scope, own accounts/data only, no third-party data retained.
5. Duplicate check done; severity matches proven impact, not imagined chain.
6. Validator independently repeated the requests.

Anything failing the gate stays a **candidate** — labelled as such to the
user, never dressed as a finding, never submitted.

## Operating rules

- Roles communicate through files/evidence, not vibes; each handoff
  carries exact requests, responses, and what remains unproven.
- Discovery volume is cheap; proof time is the budget. Kill candidates
  fast at the gate instead of polishing writeups.
- Human owns send/submit/pay decisions; agents prepare up to that line.
