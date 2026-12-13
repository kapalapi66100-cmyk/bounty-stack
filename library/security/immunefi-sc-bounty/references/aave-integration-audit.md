# Aave integration audit notes (aToken wrappers, AaveV3 collateral vaults)

Use when the target wraps Aave positions or builds a vault/operator on top of Aave V3 (aToken wrapper, collateral vault, teleport/deleverage operator). These invariants decide whether a "rounding dust" or "partial liquidation" hypothesis is real before you spend a PoC on it.

## aToken transfer rounding is half-up, not down
`AToken.transfer` calls `TokenMath.getATokenTransferScaledAmount`, a half-up `rayDiv` of the amount by the normalized income. A 1-wei aToken transfer moves 1 scaled unit; a transfer leaves no sub-unit dust behind. A wrapper rebalance that computes `_convertToAssets(scaledBalanceOf(cv) - shares, Floor)` and then transfers that amount converges exactly:
- after the transfer `scaledBalanceOf(cv) == shares`; the delta equals the floor amount and the aToken transfer rounds up.
- Do not report "rounding dust stuck in the vault" without a concrete non-identity sequence; the direction is protocol-favourable.
- `scaledBalanceOf` is the accounting unit: aToken amount = scaled × index / RAY.

## Moving aTokens out is health-gated
`AToken.transfer`/`transferFrom` calls `Pool.finalizeTransfer` -> `SupplyLogic.executeFinalizeTransfer` -> `validateHFAndLtvzero` when the sender uses the reserve as collateral and is borrowing. A transfer that would leave the sender's health factor < 1 (or a non-zero LTV on the transferred reserve) reverts.
Consequences:
- A "partial teleport" of collateral out of a borrowing position must leave enough collateral for the remaining debt; Aave reverts otherwise. It cannot create bad debt by moving all aTokens while keeping debt unless other collateral backs it.
- Only repaying the full debt (or holding other collateral) frees all aTokens; a full-migration path that repays first is safe.
- The health gate applies to the sender (user/CV), not the receiver; confirm who is `msg.sender` to the pool.

## Partial external liquidation
- Aave's close factor is 100% when HF < 0.95; to exercise a partial path, set the liquidation threshold so HF lands in (0.95, 1) (e.g. `ltBps = debt * 0.98e4 / collateral`) instead of lowering LT blindly.
- After a partial liquidation the position may still be healthy; handlers that require `healthFactor >= 1e18` will pass. An unhealthy leftover is often an explicit repo non-issue ("external liquidation leaving the position unhealthy is as designed") — check `AGENTS.md` before reporting it.
- Split math usually starts from `getUserAccountData().totalDebtBase` (1e8 USD) and the wrapper's `latestAnswer` (price × rate / RAY); keep units straight before claiming over/under-payment.
- Handlers must repay the external debt before rebalancing the wrapper's aTokens, because the wrapper's redeem needs the aTokens present.

## Wrapper accounting
- An ERC-4626 wrapper over aTokens can report `totalAssets()` virtually as `totalSupply × rate / RAY` while collateral vaults hold their aTokens outside the wrapper. The wrapper's actual aTokens plus the CVs' aTokens equal the virtual total; a CV rebalance that moves the difference preserves the invariant.
- `rebalanceATokens_CV(shares)`: if `shares > scaledBalanceOf(cv)` the wrapper transfers aTokens to the CV, else the CV transfers to the wrapper; the amount is `_convertToAssets(|scaledBalance - shares|, Floor)` and the transfer rounds up, so the CV ends at exactly `shares`.
- `burnShares_CV` burns the CV's wrapper shares; verify the share count equals the seized aToken scaled amount before calling it.
- `skim` on the wrapper converts stray underlying into shares for the receiver; a third party cannot use it to take a CV's backing unless the wrapper actually holds unaccounted underlying.

## Aave pool signatures to check
- `IPool.repay` exists in a legacy 4-arg form `repay(asset, amount, interestRateMode, onBehalfOf)` (the `2` is the rate mode) and a 3-arg V3.1 form. Read the pinned interface before assuming which one a handler calls; a wrong argument order silently repays someone else.
- `getUserAccountData` returns `(totalCollateralBase, totalDebtBase, availableBorrowsBase, currentLiquidationThreshold, ltv, healthFactor)`; base values are 1e8, `healthFactor` is 1e18.
- `getReserveNormalizedIncome(asset)` is the ray index; use it to convert between scaled and actual aToken units.

## Test harness
- Fork suites are usually behind `FOUNDRY_PROFILE=mainnet` and a base contract (`AaveTestBase`-style) that already wires the pool, oracle, and wrapper; inherit it and call its `test_*Setup` helpers instead of redeploying.
- Assert in scaled units and log the HF / `scaledBalanceOf` / wrapper `balanceOf` before and after.
