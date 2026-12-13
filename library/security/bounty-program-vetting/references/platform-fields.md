# Where each platform hides KYC / fee / cap

All of these are read-only public endpoints. Fetch with a browser User-Agent.

## Immunefi

- Pages: `https://immunefi.com/bug-bounty/<slug>/information/` and `/scope/`.
- The HTML embeds a JSON blob with the program object. Keys that matter:
  - `\"kyc\":false` — payout KYC flag (string-escaped inside the blob).
  - `\"payToSubmitFeeUsdc\":25` — present only when a submission fee applies.
  - `\"maxBounty\`:15000` — plain key, sometimes unescaped.
  - `tags.general` — contains `KYC Not Required`, `Paid Submissions`, `PoC Required`,
    `Primacy of Impact` / `Primacy of Rules`.
  - `\"updatedDate\"` — freshness.
- Rendered badges mirror the tags: `KYC not required` / `KYC required`, `Runnable PoC Required`.
- Scope page lists targets as `<name> | Added on` rows; the `Impacts in Scope` body states
  which finding classes pay.
- Fee mechanics: pay-to-submit, USDC, on-chain from a verified wallet, non-refundable for
  invalid reports; reimbursed as credits (1 credit = $1) for valid ones, duplicates of
  valid ones, private known issues, and mediations decided in the researcher's favour.

### Enumerating the whole catalogue ("cari yang free")

`GET https://immunefi.com/bug-bounty/` embeds one JSON object per listed program (~150).
The blob is string-escaped, so unescape before regexing, then scan a window after each slug:

```python
h = urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"})).read().decode().replace('\\"', '"')
for m in re.finditer(r'"slug":"([a-z0-9][a-z0-9-]{1,60})"', h):
    w = h[m.start():m.start() + 6000]
    kyc = re.search(r'"kyc":(true|false)', w)
    if not kyc: continue          # sub-objects, not programs
    # isPayToSubmit, payToSubmitFeeUsdc, maxBounty, updatedDate, launchDate,
    # proofOfConceptType, language, ecosystem, productType, general
```

Keep a row only when `"kyc":false` **and** `"isPayToSubmit":false` — that pair is what
"gratis tanpa KYC" means; about 16 of 150 qualify. Then re-fetch each survivor's
`/information/` page and confirm the same keys (unescaped there, and the badge text reads
`KYC not required`). `?page=2` returns the identical payload — no pagination exists.

Sorted output is the deliverable: max bounty descending, with launch date, last update and
languages, so the user can pick by freshness rather than by headline number.

## HackerOne

- Program: `https://hackerone.com/<handle>`; scope/reward tables: `/policy_scopes`; public awards: `/hacktivity`.
- CSV: `https://hackerone.com/teams/<handle>/assets/download_csv.csv` (public, no auth). Columns include `identifier`, `asset_type`, `instruction`, `eligible_for_bounty`, `max_severity`.
- `/policy_scopes` has one section per bounty table (`# Low Bounty Tier`, `# Extreme Tier Eligible`, `# Smart Contract`, ...). An asset-specific row overrides the wildcard and can cap a "Critical" asset at $10–$500.
- Stats table gives total paid, average/top range, 90-day paid and reports, signal requirement, and response times.
- `hacktivity` shows individual awards — use it to estimate the realistic median.
- KYC is not one flag: product KYC (exchange/app account) can gate testing, while payout KYC is separate. Check both.

## bugbounty.fyi

- Page: `https://bugbounty.fyi/programs/<slug>`.
- Chips in the header carry the verdict: `Paid without KYC`, `Newly launched`, `Full safe harbor`.
- Body has a literal `Fee per report USDC 25` row when a fee applies.
- Embedded JSON-LD / config exposes `program_max_bounty`, `program_status`, `platform`
  (the listing is an aggregator — the real platform is often Immunefi, so the fee/KYC shown
  is that platform's).
- Filter views worth using: `/programs?nokyc=1&kind=bounty`.

## HackenProof

- Page: `https://hackenproof.com/programs/<slug>`.
- Plain text on the page reads `KYCRequired`, `KYC for paymentRequired`, `PoCRequired`,
  `Reputation <N> points required`, `Total rewards $<n>`, `Program is: active now`.
- No submission deposit; the gate is reputation (e.g. 150 points) plus possible invite-only
  code access via Discord.
- Contest-format programs withhold 5–10% of the reward as a triage/services fee.

## In-house portals (Wormhole-style, own domain)

- `GET /api/config` → `{programName, targetRepos, termsVersion, deposit:{programId, mint,
  amount, scriptUrl, scriptSha256, rpcUrl}}`. Deposit amount is in token units.
- `GET /api/session` → `{"authenticated":false}` when not logged in; submission requires
  GitHub OAuth, so scope lists may stay hidden without a login.
- JS-only terms: `curl <host>/terms.html` → find `<script src="/terms.js">` → grep that
  bundle for `fetch('` → GET the route (often `/api/terms`, served as `text/markdown`).
- Verify the escrow on Solana: `getAccountInfo(programId)` → `executable: true`, owner
  `BPFLoaderUpgradeab1e11111111111111111111111`. Token decimals via
  `getAccountInfo(mint, {encoding:"jsonParsed"})` → `data.parsed.info.decimals`.
- Price the deposit: `https://api.coingecko.com/api/v3/simple/price?ids=<coin>&vs_currencies=usd`,
  or DexScreener by mint address for illiquid tokens.

## Platform-wide rules that gate entry

- Deposits are forfeited on objective events, not on judgement: out of scope, known issue,
  PoC that does not run, unverified AI output, materially false code references,
  resubmission/splitting, false statements.
- AI is usually allowed but disclosed and human-verified; automated *submission* is what
  gets banned, not automated *analysis*.
- Testing is confined to local forks / private environments on most programs — mainnet,
  public testnets, and validator/guardian infrastructure are prohibited.
