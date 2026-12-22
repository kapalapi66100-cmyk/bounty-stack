---
name: commit-diff-deep-review
description: 'Commit-diff deep review — a one-line diff (a fix, a feature, a refactor) can open an old sink in another file; review what the change makes reachable, not just what it changes. Covers security-fix diffing, incomplete-fix patterns, newly-reachable sinks, caller/callee tracing from the diff, and WordPress stored-XSS style chains. Use on open-source targets with public repos/changelogs, especially right after a security release.'
---

# COMMIT-DIFF DEEP REVIEW

Source: https://www.aikido.dev/blog/wordpress-stored-xss-deep-review (a small
diff exposing a stored-XSS sink elsewhere). Paraphrased method below.

## Core idea

Auditors read the diff. Attackers read what the diff **makes reachable**.
A one-line change — a new hook, a relaxed check, a new caller of an old
helper, a feature flag flip — can connect user input to a sink that sat
harmless in another file for years.

## Checklist

1. **Pick diffs**: security releases first (what was fixed, what sibling
   path was missed — incomplete fix), then feature commits touching auth,
   rendering, upload, AJAX/REST registration, capability checks.
2. **Trace outward from every changed line**:
   - New/changed callers: who can now reach this function? New nopriv
     AJAX action, REST route, shortcode, block, webhook?
   - Changed data flow: does user input now reach a sink (echo without
     escaping, unserialize, eval, SQL, file path) in a *different* file?
   - Removed/relaxed checks: capability, nonce, sanitization, escaping —
     search the codebase for other places relying on that check.
3. **Sink inventory**: grep the whole codebase for sinks
   (`echo $_`, `innerHTML`, `unserialize(`, `eval(`, `$wpdb->query` with
   interpolation) and ask of each: did this diff just make it reachable
   by a lower role or unauthenticated user?
4. **Stored-XSS pattern** (WordPress-style): settings/fields saved by a
   lower role, rendered unescaped in admin or frontend. Diff adds the
   field or the render path; the sink predates both.
5. **Prove locally**: own instance, lower-role/unauthenticated account,
   marker payload, negative control (patched version or capability
   restored). Repeat twice.

## Severity / never submit

Stored XSS reachable by subscriber/unauthenticated: Medium/High by
audience. A diff that merely *looks* risky with no reachable sink is not
a finding. Re-reporting the fixed issue itself is a duplicate — the
finding is the newly-opened sibling path, framed exactly that way.
