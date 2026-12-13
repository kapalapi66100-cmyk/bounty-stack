# Forged-entry proofs for public ledger verifiers

Use when a project ships a client-side verifier for its game/protocol ledger (hash-chained entries, Merkle anchors, and a table of per-kind rules) and you suspect a rule does not enforce a value it should.

## Map the verifier first

- Entry shape: `{ seq, ts, kind, data (JSON string), prev, hash }`.
- Chain: `hash = H(prev, seq, ts, kind, data)`; the first entry's `prev` is `GENESIS`.
- `verifyEntry(e, entries, opts)` runs, in order: chain -> beacon/draw -> bound -> rule -> merkle/anchor. A rule-only test needs only chain + rule; leave `merkle`/`anchor` out and expect `skip` for those steps.
- Rule tables: `STATIC_RULES[kind].check(refs, data, entry)` and `STATIC_PAID[kind](refs, data, opts)`. A kind with a rule but no paid entry has no balance check.

## Minimal forged entry

```js
const data = JSON.stringify({ v: 2, kind, refs, delta });
const hash = await auditEntryHash(GENESIS, 1, ts, kind, data);
const e = { seq: 1, ts, kind, data, prev: GENESIS, hash };
const r = await verifyEntry(e, [e], { info });
// r.status, r.steps, r.why
```

A single-entry chain is enough for a rule-only test; the first `prev` is `GENESIS` by convention. The hash covers the exact `data` string, so build `data` once and reuse it.

## Test in pairs and print the project's expected value

1. **Forged**: the field under test is wrong (tax 0, price below the floor, missing fee).
2. **Legitimate baseline**: the same kind with the correct value.
3. **Expected**: call the project's helper (`taxOf`, `priceOk`, `rangeOf`, ...) and print its result next to the entry.

A gap is proven only when forged = `ok`, baseline = `ok`, and `expected != forged`.
The baseline proves your harness is wired correctly; if the baseline is `bad`, fix the entry before drawing conclusions.

## Pitfalls

- **Units**: entry amounts are often milli-tokens while the helper takes whole tokens. Apply the same `/1000` and `*1000` the correct rule uses. A value that looks under-taxed may be the legitimately rounded value for a small amount.
- **Rounding**: an integer helper can legitimately return 0 for small amounts. Test an amount where the correct value is nonzero; recompute the expected value with the helper, never by hand.
- **Both sides**: market/transfer flows usually have a buyer rule that checks a field and a seller rule that does not. Grep the release note's claimed fix per side; the claimed check may cover only the buyer or only the wallet path.
- **Delta checks**: a balance table (`STATIC_PAID`) requires the entry's delta to move exactly the claimed amount; a forged entry that passes the rule can still fail paid if the delta does not match the claim.
- **Release notes are claims, not code**: verify the field is actually compared in the current rule table.
- **Scope**: if the field is server-computed, the finding is a verifier coverage gap (a server error would go unnoticed), not a player-controlled exploit. Check the program's out-of-scope clause on server dishonesty and label that caveat in the report.

## Report shape

- Where: file and line of the rule, plus the release/version audited.
- PoC: the pair output (forged `ok`, baseline `ok`) and the helper's expected value, not just a status code.
- Impact: which value is not enforced and what a server error would let through.
- Fix: call the helper in the rule and compare it, mirroring the side that already does it.
