---
name: ci-comment-trust-shell
description: 'CI trust-boundary failure: workflow searches issue/PR comments by marker text without validating author, races the real bot comment, then interpolates the returned comment body into a shell step — attacker comment becomes trusted automation state and shell injection inside a runner holding secrets. Checklist: reusable workflows, find-comment style lookups, ${{ }} interpolation into run:, author/provenance checks, local act-style validation with canary token. Own repo/fork proof only.'
---

# CI COMMENT TRUST — WORKFLOW STATE CONFUSION TO SHELL

Source: https://www.landh.tech/blog/20260701-find-comment-get-shell/
(dbt GitHub Actions; paraphrased).

## Pattern
- Reusable workflow looks up a prior bot comment by body substring
  (`find-comment`), never checks who authored the match.
- Any user can race the bot with a comment containing the marker text plus
  shell metacharacters; the workflow retrieves the attacker's comment.
- Returned body is interpolated directly into a `run:` shell conditional;
  breaking out of the quote context executes in the runner, which inherits
  workflow secrets (PATs) across repositories.

## Checklist
1. Read workflows + reusable workflows they call; trace every
   `${{ ... }}` interpolation into `run:` back to its data origin
   (title, body, comment, branch, outputs of third-party actions).
2. For comment/issue lookups: is author validated, or only marker text?
   Is there a race window before the bot posts?
3. Validate locally (act-style runner, mocked lookup, canary token) before
   touching any real repo. Proof ceiling: canary read in your own fork.
4. Fix direction: pass untrusted data via env vars, validate comment
   author, pin actions, least-privilege tokens per job.

Cross-reference: **hunt-cicd**, **agent-prompt-injection-scope**
(untrusted content crossing into execution).
