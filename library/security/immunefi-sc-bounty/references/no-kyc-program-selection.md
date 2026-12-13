# No-KYC Immunefi Program Selection

Use when the user asks for a program that pays without KYC, or when KYC eligibility would block a payout.

## Procedure

1. Open `https://immunefi.com/bug-bounty/<slug>/information/` and record:
   - max bounty and reward calculation basis;
   - payout asset (USDC preferred);
   - whether a **KYC required** tag is present;
   - whether filing carries a submission/platform fee (the user constraint can be "no KYC and no fee" — Immunefi SC filings are free, but gig-style platforms and some programs are not);
   - whether **PoC required** is stated;
   - number of audits and whether `Known_issues` exists.
2. Open `.../scope/` and count assets plus read the listed impacts and out-of-scope list. If `Primacy Of Impact` appears as an asset row, it means the impact list governs eligibility, not a separate codebase — map every listed impact to code anyway. Open `.../resources/` for repos, audits, specs, and reviewer notes.
3. Drop every program with a KYC-required tag. Treat a **missing** tag as no-KYC, but verify on the information page — do not infer from the project’s own website.
4. Prefer, in order:
   - no KYC + stated USDC payout + PoC required;
   - small, newly authored or fork-only surface;
   - few independent audits and a short `Known_issues` list;
   - a deployed-address scope that permits a real fork PoC.
5. Only then clone the repos. Run `forge build` first; export a working `RPC_URL` before running fork tests.

## EV heuristic

Headline max bounty is not expected value. Use:

`EV ≈ probability of an eligible novel finding × payout`

A $500k program with 5 audits and an exhaustive known-issues list can be lower EV than a $50k program with one small unaudited module. A fresh program with a narrow delta is the usual sweet spot.

## Candidate comparison (verify live; tags and payouts change)

| Program | Max | Payout | KYC | Surface | Notes |
|---|---:|---|---|---|---|
| Twyne | $50k | USDC | no tag | Solidity lending / credit delegation, 16 assets | Small codebase, repo `AGENTS.md` lists non-issues; good first pass |
| Metric | $500k | USDC | KYC not required | Solidity DEX / pool / oracle / authority | 5 audits (Zellic ×2 + Sherlock ×3) → hardened |
| GMTrade | $100k | USDC | no tag | Solana Rust perp DEX | Different toolchain; check Rust/Anchor capability first |
| Lido Lend | $2M | USDC | no tag | Morpho Blue fork | 3 audits; very crowded; audit the fork-only delta |

A no-KYC tag only removes the identity gate; it does **not** mean the program is unaudited or low-competition.

## Repo review before code

Read `AGENTS.md`, `SECURITY.md`, and any `docs/` reviewer notes. They often define explicit non-issues and the required PoC shape (fork-only, no mocks, exact impact). Follow those constraints verbatim; a technically correct finding that violates them is not payable.
