# Named-template condition allowlists (SDK trust-boundary variant)

## When this applies

The SDK entrypoint takes a **template/action name plus parameters** (`deal("some_template", {...})`, `create("milestone", ...)`) and the server returns a transaction carrying **conditions** (a tuple such as `kind`, `target`, `data`, `value`) or another rule set. The SDK's job is to prove that the returned tuple implements the named template with the user's parameters. The bug is any template whose tuple is not compared, or whose condition fields are only partly compared.

## Audit procedure

1. **List the templates.** Grep the SDK for the template strings and the entrypoint's switch/table. The docs and the entrypoint's parameter docs are the authoritative list.
2. **Find the allowlist.** Look for a `shape`, `conditionsFor`, `expectedConditions`, or similar table mapping template → `[[kind, target], ...]`.
3. **Diff the table against the accepted templates.** Note:
   - templates accepted by the entrypoint but missing from the table;
   - templates in the table whose branch binds only `kind`/`target`;
   - the guard's boolean, not just the table.
4. **Read the guard literally.** Example:
   ```js
   if (!shape && template !== "token_price_trigger") bad("unknown template");
   if (shape) { /* count, kind, target, per-template data/value */ }
   ```
   The `template !== "X"` exemption means X skips the whole `if (shape)` block: the server's condition is never compared to the user's parameters. That is the finding.
5. **Map every condition field to a user parameter.** Build a table: `kind`, `target`, `data`, `value` versus what the user passed (token, price, op, pool, deadline, quorum, holder). Any field without a comparison is server-chosen. A generic `(kind, target)` check still leaves `data` and `value` free — a real kind/target with `value = max` makes a threshold condition trivially true, and a different `data` (poolId/holder) reads another source.
6. **Check sibling entrypoints separately.** A fixed `agree(conditions)`/`create(plan)` path does not fix `deal(template)`: each builder has its own checks. A paid report for one path is a dupe boundary, not a fix for the other.

## PoC — plain-JS SDK served live

1. Fetch the served bundle and install its runtime dependency:
   ```bash
   curl <sdk-url> -o sdk.mjs
   npm init -y && npm i viem
   ```
2. Stub `globalThis.fetch` for the template/prepare endpoint **and** any price sources the SDK calls for fee caps (Coinbase/Kraken/Chainlink HTTP). Without the price stub it throws before building the tx.
3. Stub the wallet:
   ```js
   let captured = null;
   const wallet = {
     account: { address: ME },
     chain: { id: CHAIN_ID },
     getChainId: async () => CHAIN_ID,
     sendTransaction: async (tx) => { captured = tx; return "0x" + "ab".repeat(32); },
   };
   ```
4. Call the entrypoint with the real parameters; assert it returned an id/plan (i.e. accepted the response).
5. Decode `captured.data` with the create-call ABI and print the condition tuples.
6. **Compare against the real server.** POST the same template to the live API with a dummy payer and decode the returned calldata; print its condition tuples. That gives the expected pair and proves the mock substituted a different kind:
   ```
   real:  kind=8 target=<oracle/stateview> value=<threshold>, kind=7 same target value=1
   mock:  kind=0 target=0x0 value=<past timestamp>   // time_after, already true
   ```
   The SDK returning an id after the mock response is the evidence; the SDK's other checks (fee, payee, amount, expiry, termsHash) passing is camouflage.

## Report framing

- **Impact:** the counterparty can release the escrow immediately; the payer's funds move without the trigger. Escrow released against its published rules is Major in most client-SDK programs.
- **Distinct from a paid sibling:** quote the fixed entrypoint's condition check and the exemption line. The root cause is the missing template entry, not the already-paid condition bug.
- **Fix:** add the template's shape/custom check; bind `kind`, `target`, `data`, and `value` to the caller's parameters (or refuse when the conversion cannot be verified); never leave a template exempt from the guard.

## Pitfalls

- A condition kind used legitimately by another template (`time_after` for a scheduled payment) is still malicious when substituted into a price/escrow template. Judge by the template the user asked for, not by whether the kind exists.
- Condition count is part of the shape: a table that checks count catches an extra condition, an exemption does not.
- Do not infer template semantics from the SDK's parameter names; decode the real API response and the malicious one side by side.
