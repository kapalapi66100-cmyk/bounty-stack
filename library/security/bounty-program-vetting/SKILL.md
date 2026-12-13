---
name: bounty-program-vetting
description: Vet a bounty program for KYC, fees, and payout reality.
---

# Vetting a bounty program before hunting

The user's standing question is short: *"bayar ga? kyc ga?"*. Answer it from the program's
own payload, never from badges alone, and always report KYC, cost, and payout separately.

## When to Use

- The user drops one or more program URLs and asks whether they cost money or need KYC.
- The user drops a single program URL with "cek ini": return the terms line (fee / KYC / max /
  PoC) from the raw payload first, and stop before any recon if a submission fee exists.
- Choosing between candidate programs before spending audit time.
- A program's page claims "no KYC" or "free" and the claim must be confirmed from the
  platform payload before promising the user anything.

## Answer shape

One block per program, one labelled line, no tables (Telegram renders badly):

```
<Program> — KYC: tidak|ya (<evidence>) · biaya submit: <amount + currency> · max: $<n> (<asset/tier>) · realistis: $<median> · PoC: wajib|opsional
```

If the max belongs to one asset or tier, say so before the number; never present it as the program-wide payout. Then one line on refundability and one on where the numbers came from. Lead with the
verdict — the user reads the first line and skips the rest. If asked to check several
URLs, keep the same field order for each so they can be compared by eye. Fetch and vet them **one at a time** — a combined multi-URL extract interleaves scopes and
loses the per-program evidence; work in the order the user gave it, record the one-line
verdict for each, and move on once a program fails the KYC/fee/payout-rail filter — do
not spend audit time on a program that cannot pay under the user's constraints.

## Axes that are NOT the same

- **KYC** — identity documents at payout time. Separate from everything below.
- **Submission fee** — money gone at submit time (Immunefi pay-to-submit, HackenProof
  paid submissions, Sherlock stake).
- **Deposit** — escrowed, returned unless an objective forfeiture event fires (Wormhole-style).
- **Invite / reputation gate** — an "active" program can still be closed to a new account.
- **Payout tier** — an asset can have its own bounty table under a shared wildcard. A $1M headline may cover one smart contract while most web assets sit in a $10–$500 table; `max_severity` is accepted severity, not payout.
- **Signal gate** — HackerOne programs set a minimum Signal (e.g. -1.0 or 1.0). Below it, reports go to trial or are refused; this is separate from KYC and fees.
- **Product access** — testing an exchange/app core may require KYC; a vendor dev store may require an alias email. Bounty payout KYC is separate.

Say "no KYC" only when the payload says so; when a program is no-KYC-*by-default*, quote
the escape hatch instead of a flat no (e.g. "KYC hanya kalau minta dibayar fiat/invoice").

## Scope is the literal asset list

Read the scope block as an exact list, not as a domain family:

- A policy naming `whitebit.com` and `internal.whitebit.com` does **not** put
  `mcp.`, `account.`, `bff.`, or any other subdomain of the apex in scope.
  Observe those hosts passively if recon surfaces them, but keep them as report
  context rather than test targets.
- Active testing (anything probing auth, business logic, or state) only on the
  named assets; out-of-scope hosts get at most a passive glance.
- Report an out-of-scope asset only when the policy itself grants discretion
  ("serious business risk, at our sole discretion") and the evidence is strong
  enough for that bar. Say explicitly in the report that the asset was outside
  the listed scope.

## Programs that are not classic bounties

Three shapes need a different gate than KYC:

- **Skill challenges (huntr-style)** — a live target plus a leaderboard, not a report pipeline. Read the rules before pricing: many are **human-only** ("typed by hand"; bots/scripts/scanners = ban), so the operator must be the one typing — an agent driving the browser breaks the rule and risks a ban for the account. Price the *realistic rank payout* (points decay as others solve; top-30 pays a fraction of the pot), not the headline pot.
- **Dual-program vendors (OpenAI-style)** — Security and Safety are separate programs. Model jailbreaks and prompt-injection/model-behavior reports are usually **out of scope for the security program**; the safety program covers agentic exfiltration with a reproducibility bar (e.g. ≥50%). Quote the program that actually owns the bug class.
- **Micro-bounties (indie repos)** — a few hundred USDC, anonymous private advisory, a working Foundry PoC required, and a published known-issues list that deletes most of the surface. Gate on effort versus max payout, not KYC.
- **Approval-gated vendor programs** — testing is forbidden until you email `security@…` with the planned start/end window and source IPs and receive **written approval plus dedicated test credentials**; the credentials are scoped to that window and any change needs re-approval. Not a start-now target: testing before approval is out of scope. Vet it as 'eligible only after approval' and prefer a program you can start today.

## Email-only / direct security channels

Some programs accept reports only by email (`security@…`, `bugbounty@…`) and publish no
HackerOne/Immunefi portal. Treat the mailbox as a submission channel, not as authorization:
confirm the program page or security policy names the address and scope before testing. Vet it
like any other program — payout rail, KYC, submission fee, and scope still apply.

When email is the channel:

- Send one finding per thread. Subject: `[Severity] <asset> — <impact>`; include the asset
  address/chain, deployed-vs-repo version, a reproducible PoC, impact, and a fix. Attach the
  report and PoC; never include private keys, seed phrases, or live credentials.
- State explicitly whether the PoC was local or live. Do not claim a live drain; quote current
  TVL and the missing precondition.
- Send from the account the user authorized; verify the message is in Sent Mail, not just that
  the send command returned success. Record the message ID/subject and check for a bounce.
- Follow up once after the program's stated response window, or three business days if none;
  do not open a new thread for the same finding.
- A `security@` address found in docs, WHOIS, or a certificate is not proof of a bounty; an
  email address alone does not create scope.

Check the **payout rail** before effort — the rail, not the badge, decides whether the program is actually no-KYC:

- **USDC/on-chain to a wallet** → no identity documents; a name+country sanctions screen at payout is the usual maximum, and sending the report stays anonymous.
- **PayPal only** → the account must match the reporter's **legal name**, on top of the processor's payment/identity verification. That is KYC in practice even when the page never uses the word.
- **Bank/IBAN + W-8BEN/W-9 + legal name/address** → full fiat KYC plus tax paperwork; not no-KYC.
- **Stripe/fiat processor** → country limits; check the operator's country can receive before pricing the win.

A win that cannot be cashed is not a win; a PayPal-only or bank-only rail fails a no-KYC filter no matter what the listing badge says.

## Procedure

**Catalogue first when the ask is "cari yang free".** Enumerate the platform's listing page,
keep only `kyc:false` + `isPayToSubmit:false`, and vet the survivors — do not sample two or
three URLs the user happened to paste and call that a search. Recipe and JSON keys:
`references/platform-fields.md` § Enumerating.

1. Identify the platform from the URL, then read that platform's fields — see
   `references/platform-fields.md` for the exact endpoints and JSON keys.
2. Pull the numbers from the raw payload: `kyc`, submission fee, `maxBounty`, PoC flag,
   last-updated date, and how much has actually been **paid out** so far. On HackerOne,
   read `/policy_scopes` plus the CSV export; map the asset to its own bounty table
   instead of quoting the program-wide max.
3. Sanity-check the economics before recommending a hunt: a max bounty with `$0 paid out`,
   a low 90-day paid total, an old update date, or a reputation wall is a worse deal than
   a smaller clean program.
   **Then check the product is live on-chain** — read the deployed contract's enabled flags,
   price/rate expiry, and supply. A headline max can cover a wound-down product: one $200k
   program's scope centred on an Earn contract with deposits disabled, an exchange-rate feed
   expired months earlier, and 0.27 tokens of supply. Never quote a max without that check.
4. If a deposit is on-chain, verify it is real (program account exists / is executable) and
   convert the amount to USD with a live price before quoting it.
5. Only then discuss targets. A non-refundable submission fee is a hard stop for this
   user: any per-report charge — even 10 USDC, even when refunded as credits — ends the
   evaluation. Surface it in the first line and stop; do not run recon on a fee-gated
   program. A refundable/forfeitable deposit is a separate, softer gate.

## Pitfalls

- Program pages are JS-rendered: the numbers live in the embedded JSON payload or an
  `/api/...` route, not in the visible text. Regex the raw HTML for the field name
  (`\"kyc\":false`, `payToSubmitFeeUsdc`, `maxBounty`) — do not infer from a rendered
  badge, and do not report "unknown" before trying the payload.
- "Paid Submissions" is a fee tag, not a compliment. Read it as "you pay per report".
- A submission fee can hide as one bullet in a technical docs page separate from the
  marketing site. Read the whole page before touching code; a flat fee is disqualifying for
  this user, not a formality to work around.
- A fee that is "refunded" is usually refunded as **credits** (1 credit = $1), and only for
  valid reports, duplicates of valid reports, or known issues — never for a bad report.
- Contest-format programs on some platforms deduct a 5–10% triage fee from the payout
  itself, so the advertised max never reaches the researcher.
- KYC-at-payout is the differentiator that kills most "no KYC" lists: confirm from the
  program payload, not from an aggregator chip.
- **Read the payment clause, not the KYC chip.** A page can say "no KYC to report" and still pay only via PayPal with a legal-name match, or by bank transfer with tax forms. The payout section is the binding text; quote it.
- When the terms page renders empty, its bundle names the data route (`fetch('/api/terms')`);
  fetch that route directly — it returns the full markdown, and the page's own fallback
  text ("temporarily unavailable") is a decoy.
- A `?page=2` that returns the same rows means the route is not paginated, not that page 1
  is the whole catalogue. Count distinct slugs and report "16 of 150 listed", never "16 total"
  — the listing is a snapshot of what the platform exposes, not a census.
- Not every parsed object is a program: require the `kyc` key before treating an object as
  one (roughly 147 of 150 parse cleanly), and re-check any survivor on its own
  `/information/` page before quoting a number.
- A `/learn/`, `/blog/`, `/docs/`, or `/academy/` URL in a list of "programs" is an article,
  not a program. Say so in one line and move to the next URL; do not vet it.
- **A `Critical` max severity can still be a $10–$500 asset.** HackerOne can attach an asset-specific bounty table under the same wildcard; read `/policy_scopes` and the CSV, then map the asset to its table before quoting a reward.
- Aggregator chips overstate: a `Paid without KYC` chip from bugbounty.fyi still sat on an
  Immunefi program charging $25 per report. The chip describes payout, not entry cost.
- **A human-only rule is a hard gate on who types**, not a style note. State it before starting; never automate the arena while the operator is the registered player.
- **Advertised pot ≠ expected value**: a $15k pot with top-30 decay can pay $200–600 for one cleared objective; compare that with a $300 micro-bounty that has far fewer hunters.

## Support files

- `references/email-submission.md` — building and sending an evidence-bearing report through a
  direct security mailbox, with Sent-folder verification and bounce handling.
- `telegram-bug-bounty` (skill) — Telegram's program is email-only and has a separate test
  environment; see that skill for its payout tiers, scope, and web/OAuth auth flow.
