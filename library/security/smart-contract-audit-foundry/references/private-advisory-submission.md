# Private advisory submission (GitHub)

Use when a bounty target's `SECURITY.md` points at GitHub private reporting instead of a
platform form. The goal is a submission-ready package that the operator can send without
rewriting anything, while keeping the submit action gated on explicit approval.

## 1. Read the target's own channel first

- Read `SECURITY.md` and copy the exact reporting URL (commonly
  `https://github.com/<owner>/<repo>/security/advisories/new`).
- Record the anonymity statement and the disclosure window (e.g. keep private until
  fixed or 30 days after submission).
- Do not assume the GitHub API is enabled: `GET /repos/<owner>/<repo>/security-advisories`
  returning `[]` only proves there are no public advisories, not that private reporting
  is on. A `POST` may return 403; the web form is the fallback.

## 2. Freeze the evidence before writing

Collect and store in the report header:

- target commit hash (`git rev-parse HEAD`) and repo path;
- deployed chain, contract addresses, and constructor/implementation lineage;
- live parameters read with `cast call` (`supplyCap`, `collateralCapUsd`, risk params);
- exact PoC command and its `[PASS]` line, plus the PoC file hash;
- prior-review IDs the finding relates to (fix bypass vs duplicate).

One advisory per root cause. Do not bundle an accounting bug and a guard bypass in one
report; the program pays per root cause and a bundle is harder to triage.

## 3. Report body shape

Use the same section order every time:

1. Title — one line naming the broken invariant/guard, not the incident.
2. Severity — classify on **impact × likelihood**; a critical-impact bug gated on an
   improbable keeper report is Medium, not Critical.
3. Affected — contract, deployed address, commit.
4. Summary — what the attacker does and what the victim loses, in plain language.
5. Impact — concrete victim loss and attacker gain; include gas/profit caveats.
6. Proof of concept — file, test name, exact `forge test --match-test ... -vv` command,
   and the `[PASS]` output. Include the full test only if the form has no attachment;
   otherwise attach the `.t.sol` and keep the body short.
7. Root cause — the exact check/line that is insufficient.
8. Recommended fix — smallest change that closes the class, not just the instance.
9. Prior review — why this is a bypass/new issue, not a restatement.

When the PoC needs thousands of calls, describe it as a **sequence**, not one
transaction: Foundry's gas total is not a per-block budget. State the block-gas
implication and the borrower's chance to repay between blocks.

## 4. Package layout

```
engagement/reports/
  advisory-<id>.md      # submission-ready body
  payload-<id>.json     # GitHub advisory API payload
  README.md             # link, approval gate, verification command
  <id>-package.zip      # advisory + payload + PoC + README
engagement/pocs/
  <Hunt>.t.sol          # copy of contracts/test/<Hunt>.t.sol, same hash
```

Payload skeleton:

```json
{
  "summary": "<=100 chars, names the broken guard/invariant",
  "description": "<contents of advisory-<id>.md>",
  "severity": "medium",
  "vulnerabilities": [{
    "package": {"ecosystem": "other", "name": "<Contract>"},
    "vulnerable_version_range": "<deployed version/commit>",
    "patched_versions": ""
  }]
}
```

Generate the JSON from the markdown with a small script so the body and payload cannot
drift. Regenerate it after every edit to the advisory.

## 5. Approval and submit gate

- **Never submit without an explicit operator go-ahead** (for this operator: "gas
  kirim"). Preparing, zipping, and showing the passing PoC is not consent to submit.
- Do not create a "test" advisory; it is visible to the maintainers and counts as a
  report.
- If approved, submit the strongest finding first, then the next as a separate advisory.
  Use a throwaway account and include no name, email, Telegram, or wallet address.
- Record the advisory URL and submission time in the engagement state, then monitor for
  triage; do not disclose publicly before the program's window.

## 6. Pre-submit verification

```bash
cd contracts
forge test --match-test '<test names>' -vv
```

Confirm the final `Suite result: ok. N passed; 0 failed` line, re-hash the PoC copy, and
scan the report for keys, mnemonics, personal data, and overclaims ("one transaction",
"Critical" when the trigger is improbable).
