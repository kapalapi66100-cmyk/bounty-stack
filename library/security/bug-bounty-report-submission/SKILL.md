---
name: bug-bounty-report-submission
description: Use when filing a paid-program bug bounty report.
version: 1.0.0
author: hermes-curator
license: MIT
metadata:
  hermes:
    tags: [bug-bounty, reporting, submission, triage]
    related_skills: [report-writing, triage-validation]
---

# BUG BOUNTY REPORT SUBMISSION

## When to Use

Use when a finding is validated and you are about to file it with a specific paid program (HackerOne, Bugcrowd, Intigriti, Immunefi, Meta, or similar) — especially when the program tiers payouts by category, or when you must decide which category to claim.

The step between "finding validated" and "report filed". Programs pay by *demonstrated impact mapped to a named category*, and the category map changes silently — so the framing, not the bug, often decides the payout.

## STANDING RULE — the finding is fixed; the category framing is not

Same observation, different tier. Always map to the category whose **named example text** matches, and quote that text in the report.

## PROCEDURE

0. **Reconcile what the program already knows before drafting anything.** Search the operator mailbox: Sent for prior submissions to the program address, INBOX for triage replies. A local draft file that says "not sent" is not evidence — it goes stale the moment an earlier session (or a teammate) sends. Prior reports already carry ticket IDs and verdicts; re-sending a triaged report is noise and re-sending a rejected one burns credibility.
1. **Re-pull the live pages** for the exact target: scope, payout-guidelines, and the ineligibility list. Do this right before submitting — never trust a framing written against older guidelines.
2. **Map each observation to a category by its named example.** Quote the matching example line. If your observation is a literal named example of a higher- or lower-tier category than you framed it, re-frame — same finding, different payout.
3. **Read the ineligible list first — those are auto-rejects.** Common AI/agent-program exclusions: system-prompt extraction, tool enumeration, prompt injection with no demonstrated outcome, malware in your own sandbox (where you already have root), denial of service.
4. **Note the minimum payout** so you don't file below the floor.
5. **Persist the report on disk, versioned** (draft → vN) with the submission cover note beside it, so a re-frame never destroys the prior angle.
6. **Filing: portal = operator-side; email = you can send.** Portal programs (HackerOne, Bugcrowd, Intigriti, Immunefi, Sherlock bug-bounty contests) require the researcher's own wallet/account login — you cannot file autonomously. A headless agent usually has no usable browser/CDP to reach the portal either, so do not burn time trying to click Submit: assemble the handoff bundle (below), deliver it to the operator with exact paste-and-click steps, and wait. Direct email-submission programs (report to `security@…`) you CAN send from a configured mailbox — see **EMAIL DELIVERY**. Either way, never report a finding as "submitted" until you can read back evidence (a report ID, or the message in Sent + no bounce).
7. **Custom JSON forms are fillable, but still operator-gated.** A program's own `/bounty` page that POSTs JSON is not a login-gated portal, so the agent can build the exact payload. Derive the schema from the page bundle, never by test-POSTing: grep the JS chunk for `JSON.stringify(` and the `fetch('/api/...')` call, and copy the state object's exact keys (title/severity/component/description/steps/impact/poc/wallet/contact/website). Hidden inputs (`website`) are honeypots — include them, empty. `poc` is often a short **link** field; with no public link, leave it empty and put the full PoC under `steps` (usually no maxLength). Write `submit-payload.json` plus a one-command `submit.mjs`, run it only after explicit approval, and read back the returned report ID. Many custom forms expose no per-report read route — a GET on the id 404s or returns aggregate stats; treat the POST `{ok, id}` ack as the record and write `SUBMITTED.md` (id, payload sha256, wallet, timestamp) instead of hunting for a status endpoint.

## DELIVERABLE ASSEMBLY — one canonical file, rewritten not appended

1. Keep exactly **one** report per engagement (`<Target>-Security-Report.md`). Whenever the picture changes, rewrite it top-to-bottom. Never append `Addendum` / `UPDATE:` / `## 6b` blocks during a multi-day hunt: the file ends up with duplicate section numbers, a retraction stub in the middle of the findings and internal notes no vendor should read. The moment the operator asks for "the report", the append-log is raw material — restructure it, do not ship it.
2. Skeleton: `templates/security-report-skeleton.md` — metadata block, exec-summary table (ID / title / severity / CVSS), methodology (including the bound you respected: bounded bursts, no funds moved, own accounts only), one section per finding (what is exposed → measured evidence table → impact chain → one-command reproduction → remediation), an explicit **"tested and found not vulnerable"** table, retractions with the control that killed them, timeline, artifacts, contact.
3. **Compute CVSS, never estimate it:** `python3 scripts/cvss31.py AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:L/A:H` prints score + vector. Paste both. A severity band the vector does not produce is the fastest way to lose the triager's trust.
4. Mask secret material in the deliverable (`first8…last4`) and point to the exact bundle location for the full value. Never paste a live key, token or private key into a report or an email.
5. Build the artifacts with `python3 scripts/report_to_pdf.py <report.md>` → styled `<report>.html` + A4 `<report>.pdf` via headless Chromium (no pandoc needed). Put the cover email in `<target>-email.txt` beside it, same evidence discipline as the report: what was found, measured numbers, what was *not* found, explicit statement of the bounds respected.
6. Verify before sending: tables actually converted (`grep -c '<table>'` on the HTML), PDF page count non-zero, every finding has a reproduction command, and no unredacted credential string survives (`grep -cE 'quiknode|api-key=|0x[0-9a-f]{64}'`).
7. **Portal handoff bundle (for login-gated platforms you cannot submit to).** Ship one tarball so the operator can paste-and-attach in a minute and never re-run anything: `REPORT.md` (paste-ready body) + `poc/` (the scripts) + `evidence/` (re-run every PoC *now*, redirect stdout to `evidence/<name>.log`, record the exit code) + `SHA256SUMS` (`find . -type f ! -name SHA256SUMS -exec sha256sum {} \; | sort -k2`). Build with `tar czf <target>-submission.tar.gz -C <dir> .`, then print the tarball's `sha256sum` in the handoff message. Deliver the bundle to the operator (attach in chat) and hand off the final click — do not claim it is filed.

## EMAIL DELIVERY (direct-to-`security@` programs)

Send from the operator-designated mailbox via the `himalaya` CLI (config `~/.config/himalaya/config.toml`; confirm the intended `[accounts.<name>]` and that it is `default`).

1. **Gmail blocks raw `.zip` attachments** — the send is rejected with *"violates Google policy for executables and archives"*. Testnet/bundle evidence is usually zipped, so fix it: base64-encode the zip and attach the `.txt` instead. `base64 poc.zip > poc.b64.txt`; verify `base64 -d poc.b64.txt | cmp - poc.zip`; put the decode one-liner + the zip's `sha256` in the email body.
2. **himalaya v1.2.0 specifics:** account is chosen per-command with `-a NAME` (there is NO global `--account` flag); sending reads MML from stdin — `himalaya template send -a personal < msg.mml`; attach with `<#part filename="/abs/path" name="display.b64.txt"><#/part>`; the account's `folder.aliases.sent` MUST equal the server's real name (Gmail: `[Gmail]/Sent Mail`) or the command exits non-zero AFTER SMTP already delivered — a blind retry then double-sends.
3. **Self-test before the real send:** send the exact message to your own address first; confirm it in Sent AND INBOX (no bounce); download the attachment and `sha256`-compare it to the source; THEN send to the program. A blocked attachment usually bounces within seconds.
4. **One finding per email.** Never bundle two findings or two attachments in one message — a triager reads that as one report covering two issues.
5. **Body must be neat, clear, and detailed:** sections Summary → Impact → Reproduction (exact commands / tx hash / balances) → Evidence (file list + sha256) → Suggested fix → Scope note → payout address. A terse or scruffy report is an unverifiable one.

## TRIAGE VERDICTS — the lifecycle does not end at send

- The moment a verdict arrives, write ticket ID + verdict + requested follow-up into the report file. A report file still labelled "draft / not sent" after triage is a trap: the next session will try to send it again.
- `duplicate` — dead. Same root cause is closed; hunt a different issue. Do not re-argue.
- `not confirmed` / `needs repro` — ask once, in one message, which exact step failed to reproduce, and offer a corrected minimal repro (fewer moving parts, one command). Do not resend the same package.
- `informative` / out-of-scope — dead. Move on; scope pages change between phases, so re-read the live scope before any follow-up.
- **Credibility budget:** after two rejections on a program, do not file hygiene findings (defense-in-depth gaps, unsanitized output, missing-but-harmless checks) that lack a demonstrated outcome. Each weak report makes the next real one cheaper in the triager's eyes. Keep them in a candidate file instead.

## PITFALLS

- **GitHub private advisories need admin/security-manager on the repo.** A fork or throwaway account with pull access gets `403 You must have the repository security advisories scope and administrative/security management rights to create an advisory.` This is a permission fact, not a retryable error. Put the manual `github.com/<owner>/<repo>/security/advisories/new` URL in the operator handoff and stop retrying.
- Framing a finding under a stale/wrong category **costs the payout silently** — triage starts from the category that best matches demonstrated impact, not from your title.
- Claiming "submitted" without a verifiable report ID is a false success signal the user will catch.
- Over-claiming a higher tier you did not demonstrate (e.g. cross-user impact when you only tested your own instance) gets the whole report downgraded.
- Do not promote an inference to a fact. "The budget is per endpoint, so one host starves the app" is only reportable as *per vendor documentation* unless you actually tested from a second IP; a triager who catches one overstatement discounts the entire document.
- A leaked credential report that stops at "key is public" pays little. Include the liveness check, the capability table, the rate ceiling with the exact 429 body, and the amplification/quota arithmetic — that is what turns exposure into demonstrated impact.
- Retractions belong in the report with the control that disproved them. Silently deleting a withdrawn candidate looks like you cannot tell the difference between the two.
- **The mailbox, not the draft folder, is the source of truth for "already reported".** Folder message IDs are folder-scoped: an ID taken from All Mail and read against `[Gmail]/Sent Mail` returns an empty message/0-byte export. List the folder, then read the ID from that same listing.
- **An unsanitized-output or prompt-injection candidate is not a finding until a model acts on it.** Run an agent-in-the-loop PoC first: real tool output → real model → mock dangerous sink that records its arguments. If the model flags or ignores the payload, it is hygiene (Low/none) — do not file it as injection. Recipe: `references/agent-in-the-loop-injection-poc.md`.

## REFERENCES

- `templates/security-report-skeleton.md` — section order and table shapes for a vendor-facing report.
- `scripts/cvss31.py` — CVSS 3.1 base score from a vector string (band included), replaces hand-waving in the summary table.
- `scripts/report_to_pdf.py` — markdown → styled HTML → A4 PDF through headless Chromium; no pandoc/wkhtmltopdf dependency.

- `references/ai-agent-bug-bounty-programs.md` — category structures and mapping for LLM/agent products.
- `references/agent-in-the-loop-injection-poc.md` — harness to prove (or kill) a prompt-injection finding before filing.
