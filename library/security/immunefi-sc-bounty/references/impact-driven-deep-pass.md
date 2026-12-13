# Impact-driven deep pass

Use when the first full manual read of a target is clean and the user asks to go deeper. The program's impact list is the spec: each in-scope Critical/High is a falsifiable condition, and the audit is the search for one violating line.

## Method
1. Write each impact as a condition plus the state it violates ("swap price outside [bid, ask]", "feed slot written by a non-pusher", "admin fee above cap", "funds frozen past the attack window").
2. Map the condition to the smallest set of functions that could produce it (entrypoint -> accounting -> settlement). Review those only.
3. For every guard, review the skip branch: sentinel/disabled paths, zero/max sentinels, `if (x == 0) return`, immutable-vs-mutable provider, `type(uint16).max` disables a check, `timelock == type(uint256).max` means immutable.
4. Record each reviewed path in `AUDIT-NOTES.md` with a checked/no-issue reason. When the map is exhausted, declare the target clean and pivot or fuzz.

## Price band / staleness (anchored-price protocols)
- Band edges must round conservatively: bid down (floor), ask up (ceil); mid floored; a `+1` quantum covers 8-decimal cross-multiplication.
- Check the underflow path: `half = baseHalf + minMargin` can exceed 1e18 even when each term passes an individual `< 1e18` guard. Look for the combined-sum guard before any `1e18 - half` subtraction.
- Clamp direction: the final quote must never be tighter than the reference band (`bidOut = min(refBid, sourceBid)`, `askOut = max(refAsk, sourceAsk)`). Widening is intentional and hurts the trader, not the LP.
- Staleness must be checked per leg against `block.timestamp`, with `refTime == 0` and future timestamps failing closed. A provider that reverts on stall is safer than one returning a sentinel the caller ignores.
- The reference price passed to the swap must lie inside [bid, ask]. If the pool requires `ref != bid && ref != ask` when asymmetry checking is enabled, a quote that clamps ref to an edge makes every swap revert — a DoS shape, not a theft.
- "Open" sentinels differ per direction (0 vs `type(uint128).max`). Review any normalizer that maps the opposite sentinel; a wrong mapping makes the user's price limit unbounded.

## Oracle update auth / pusher
- Feed id codec: validate chain id, position < 4, creator != 0. A foreign/zero id must revert, not resolve to a default feed.
- Push path: writes must key on the pusher's own namespace or one the creator explicitly delegated. Check the remap slot cannot be written without the pusher's signature/consent, and that the consent signature covers chainid + contract + deadline + pusher + creator with a strictly increasing single-use deadline.
- `ecrecover` returns address(0) on invalid input in older libraries and reverts in OZ 5.x. If the code compares `recovered == stored`, also require the stored signer to be nonzero.
- Signed updates must be monotonic per slot (timestamp must increase); otherwise an old signed payload can replay over newer data.
- A documented one-slot-per-pusher overwrite is usually by-design griefing (feed DoS), not theft — check the docs before reporting it.

## Timelock / fee caps / roles
- Propose stores `executeAfter = now + timelock`; execute must re-check `now >= executeAfter` and clear the pending slot. When `timelock == type(uint256).max` is the immutable convention, propose must revert.
- The timelock value must be fixed at creation or itself timelocked; a settable timelock with no delay is the bypass.
- Fee setters must check the cap on the value being stored, not the old value; a batch setter must apply the same check per item.
- `onlyPoolAdmin` / `onlyFactory` / `requiresAuth` paths are trusted-role surface. Only an unauthorized caller reaching the setter is in scope.

## Router / periphery (Uniswap-V3 style)
- `pay`, `sweepToken`, `unwrapWETH9`, `refundETH` are public and stateless by design: anyone can move tokens/ETH left in the router. That is a user-leftover risk, not a protocol bug; do not file it.
- `multicall` / `sequence` delegatecalls to self; each delegated step must take the reentrancy guard itself. A dispatcher that only checks "not already entered" is fine.
- Callback auth: the swap callback must verify the caller is the expected factory pool. The deltas it pays are the pool's word, so a malicious user-chosen pool can drain approvals — trust hinges on the user picking a real pool (out of scope).
- Multi-hop exact-in/out protected only by `amountOutMinimum` / `amountInMaximum` is documented slippage protection; missing per-hop price limits is a design choice, not a bug.
- Extensions: stop-loss/high-watermark checks that run only on swaps have known shapes (unseeded watermark, stale HWM after removeLiquidity causing a swap freeze). Check the repo's `Known_issues` before treating a freeze as new.
