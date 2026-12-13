# Re-verifying a finding after a version bump

Use when a live program ships a new contract/market version (vN → vN+k) while an advisory or report is still a draft. The deliverable is a verdict backed by a fresh run, plus updated addresses and commit hash.

## Sequence

1. **Sync the repo, don't clone over it.**
   ```bash
   cd <repo> && git remote -v
   git pull --ff-only
   git log -1 --format='%H | %cs | %s'
   git diff --stat <old-commit>..HEAD -- contracts/
   ```
   Untracked engagement files and PoCs survive a fast-forward; a fresh clone loses them and can overwrite local notes.

2. **Read the project's own security review first.** Build the ID index (`B-*`, `R-*`, `F-*`) with severity, status, contract, and root cause. This is the dupe-check: a candidate whose root cause matches a documented item is a DUPLICATE, not a finding. Pay special attention to residuals of a fix — e.g. an accounting gap fixed only *after* liquidation leaves the *pre-liquidation* window open; that is the same root cause.

3. **Run the full suite once.** New versions add tests for their own fixes; inherited fixtures and getter shapes change. A green baseline proves the PoC still compiles and the fixture is intact.
   ```bash
   forge test
   ```

4. **Re-run the existing PoC unchanged.** Same test body, same parameters, same setup. Never tune conditions to force a pass: a test you adjusted is not evidence. Capture command and output:
   ```bash
   forge test --match-test <test_name> -vv 2>&1 | tee /tmp/<finding>-vN.log
   ```

5. **Record the evidence file** (`engagement/evidence/<target>-vN-reverify.log`): date, commit, market/engine/oracle addresses, full command, PASS/FAIL with gas, and the verdict paragraph. Copy the updated PoC into `engagement/pocs/` and rebuild the submission zip.

## Decision table

| Verdict | Evidence | Action |
|---|---|---|
| STILL VALID | PoC PASS on new commit, assertions unchanged | Update advisory affected address + commit + rerun output; draft only until reset/approval |
| FIXED | PoC reverts/fails on new commit | Record fix version and failing evidence; do not resubmit as open |
| DUPLICATE | Root cause matches documented `B-*`/`R-*`/`F-*`; PoC may still PASS | Name the ID and mechanism; mark the advisory duplicate; do not submit as new |
| INCOMPLETE-FIX BYPASS | Prior fix rejects only the exact degenerate input; general case still PASSes | Eligible as a new report, but state the duplicate risk and why the trigger differs |

## Pitfalls

- A version bump does not fix your finding by default; the money path may be untouched while the test fixture changes. Re-run before rewriting anything.
- Do not reuse the old market address in a new advisory. Versioned deployments retire in place; stale addresses read as unverified.
- Do not "fix" the PoC to make it pass after an API change (e.g. a public mapping becoming a function). If the test no longer compiles, adapt the call shape only — never the assertions or setup values.
- GitHub private advisories are rate-limited per repository. If creation is blocked, stop retrying: retries do not refill the window. Queue the drafts, wait for the reset, and submit only with explicit operator approval.
- Keep the engagement state (`STATE.md`, notes, evidence log) updated in the same pass. A verdict that lives only in chat is lost by the next session.
