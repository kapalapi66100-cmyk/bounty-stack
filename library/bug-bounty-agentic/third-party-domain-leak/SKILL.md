---
name: third-party-domain-leak
description: 'Third-party domain leak check — do not filter out-of-scope hosts out of proxy history; SaaS widgets/SDKs (LaunchDarkly-style flag eval/SSE streams, analytics, chat, AI copilots) often receive system prompts, internal emails, user traits, and config in their payloads. Covers Burp scope-filter trap, inspecting third-party request/response bodies, SSE/stream endpoints, and reporting only target data leaked to third parties, never attacking the third party itself.'
---

# THIRD-PARTY DOMAIN LEAK CHECK

Source: https://medium.com/@tinopreter/1-500-ai-system-prompt-leak-using-this-burp-suite-configuration-e1cb6ab27dc5
($1,500 for an AI system prompt + internal email leaked via a LaunchDarkly
`/eval/` SSE stream). Paraphrased method below.

## The trap

Hunters set Burp scope to the target domain and filter history to in-scope
only. The leak lives in requests to **third-party hosts** the target's own
frontend calls: feature-flag eval, analytics, session replay, chat widgets,
AI copilots, error trackers. Filtering them out hides the finding.

## Checklist

1. Browse the target with history **unfiltered** (scope highlight on, filter
   off). List every third-party host the app talks to.
2. For each, read request **and response bodies**, not just URLs:
   - Flag/eval endpoints (`/eval/`, `/sdk/evalx/`, streaming SSE): context
     objects often carry user traits, internal emails, roles, tenant data —
     and in AI products, system prompts or prompt variables shipped as flags.
   - Analytics identify/track payloads: emails, names, plan, internal IDs.
   - Chat/copilot widgets: system instructions, knowledge-base contents,
     tool definitions sent client-side.
   - Error trackers: breadcrumbs with tokens, internal URLs, stack traces.
3. SSE/stream endpoints: hold the connection, watch pushed updates — flag
   changes and context refreshes may disclose more than the first response.
4. Check what the **anonymous/unauthenticated** context receives vs your
   logged-in context; leaks to any visitor rate higher.
5. Confirm the data is the **target's** (their prompt, their users, their
   internal email) and was not intended public. A public flag name is not a
   finding; a system prompt or internal identity is.

## Boundaries

- Never attack the third-party service itself (LaunchDarkly etc. is out of
  scope); the finding is the target leaking its data into it / to visitors.
- Do not use leaked prompts/emails beyond minimal proof; redact in report,
  show structure + a few words, not the full prompt.
- Own account data only for authenticated comparisons.

## Severity / fix

System prompt + internal email to anonymous visitors: Medium (higher if
prompt contains secrets, tool credentials, or bypass instructions).
Fix: move prompts/secrets server-side, strip traits from client contexts,
use anonymous contexts with minimal attributes, audit every third-party
payload in CI.
