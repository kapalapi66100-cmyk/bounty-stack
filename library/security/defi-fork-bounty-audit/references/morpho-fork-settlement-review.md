# Morpho-Blue-fork: settlement & activation review checklist

Use when the fork adds a lender-side `settle` (burn supply shares -> cancel borrower debt + seize collateral), a settlement queue (risk-ordered heap), or a collateral-activation gate. Verify value conservation before reporting any accounting "bug".

## Par conversion (core `settle`)
- Debt canceled: `borrowSharesCanceled.toAssetsUp(totalBorrowAssets, totalBorrowShares)` — loan assets, rounded up.
- Collateral seized: `borrowSharesCanceled.toAssetsDown(...) * ORACLE_PRICE_SCALE / oracle.price()` — rounded down, priced at the oracle.
- The settler pays >= the oracle value received; rounding is against the settler. Not a finding unless a path lets the *receiver* take more than par.
- A `floor`->`ceil` round-trip on the vault budget can add 1 wei and underflow `remainingSupplyShares` — a self-reverting DoS for the caller, not theft.
- The core must reject `seizedAssets > collateral`; that is what blocks full close on an insolvent borrower. A partial cut on an insolvent borrower is a par risk-transfer, not theft.

## ERC4626 vault budget
- `settlingSupplyShares = previewRedeem(shares).toSharesDown(supplyAssets, supplyShares)`; the quote's `slice.supplyShares` must equal the core's exact burn formula `canceled.toAssetsUp().toSharesUp()`, else shares/asset drift or underflow.
- Shortfall: `sharesBurned = ceil(shares * settled / settling)` — against the exiting holder, for remaining holders. Neutral.
- Cuts capped by `budget.toAssetsDown().toSharesDown()`; the same borrower listed twice re-quotes from updated state (second slice = 0).

## Personal slice vs root policy
- Personal path (borrower opted into `settlementLtv`) skips `_settleableSupplyAssets`: neutral, because cancelling debt reduces `totalSupplyAssets` and `totalBorrowAssets` 1:1, so free liquidity and other lenders' claims are unchanged.
- Root-beyond-personal path requires `isRiskiestBorrower` AND `borrowAssetsCanceled <= supplyAssets - freeLiquidity` (only illiquid supply converts).
- `setSettlementLtv(0)` clears; ltv bounded `< WAD`; a position already at its target yields slice 0.

## Collateral activation invariant
`collateral == active + dust + activating` must survive every operation:
- `credit`: instant only for allowlisted callers (no state change); `assets < minDepositAmount` reverts; `assets + dust < minActivationAmount` parks the amount as inactive dust; otherwise activating with delay = f(tx inflow), timer extended only if `now + delay > activatingStart + activatingDelay`.
- `debit`: while `activating != 0` and `now < activatingStart + activatingLockDuration`, only `amount <= active`; once the lock ends the request must cover the whole inactive balance and clears dust + activating (user can always exit by giving up activation).
- `seize`: takes active -> dust -> activating, reversing the same-tx inflow for the taken activating part.
- EIP-1153 transient inflow: baseline = decayed persistent value at tx start; increments clamp the persistent value to max; decrements are capped by the borrower's own contribution this tx, so prior-tx / other borrowers' collateral can never be reversed. Per-tx reset is by design.
- Freeze: blocks borrowing for debtors and skips maturation, but debt-free withdrawal still works; freeze is role-gated (guardian/steward), so it is a trusted-role action, not attacker-reachable.

## Where a real bug can still live
- Fork-only primitives only. The base Morpho accounting is audited; the novel surface is settle / queue / activation / proxy / new oracles.
- Test names encode accepted trade-offs — a green suite naming `...lenderBearsRounding`, `badDebt_blocks*`, `pendingInterest_*QuoteExecutes`, reentrant-redeem parity means those exact behaviours are documented-expected.
- Pre-launch program (no initialized market, no TVL): a funds-at-risk PoC cannot be built. Report the depth reached and rotate.
