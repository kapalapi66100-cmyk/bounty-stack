# Mainnet-fork PoC harness — concrete recipes

Assumes a Foundry repo whose fork tests already bind the deployed market (a `ForkStack`-style base with
`_fork()`, `_bindMarket()`, `_pokeAccrue()`, `_warpPastActivation()`). Adapt names; keep the order.

## Run shape

```bash
export PATH=$HOME/.foundry/bin:$PATH
export RPC_URL=<public endpoint>          # must be exported in the same shell
forge test --match-path 'test/fork/<PoC>.t.sol' -vv 2>&1 | tail -40
```

Grep the output for `^[PASS|^[FAIL|Suite result` and the emitted log lines; a full `-vv` dump is dominated by
Solidity warnings and will bury the one error that matters.

## Missing artifacts on a fresh clone

`vm.deployCode` needs compiled artifacts for script anchors:

```bash
forge build script/<Bundler>Anchor.sol script/<Vault>Anchor.sol script/<Breaker>Anchor.sol
```

A full `forge build` on a large repo can exceed the command timeout; build only the anchor files you need.

## Simulating a price / rate shock the way the deployment sees it

Mock the function the **deployed oracle actually reads**, not the oracle's own `price()` — mocking `price()`
hides bugs in the oracle's own math and diverges from what the market uses.

```solidity
// Rate oracle that derives price from a wrapper's exchange rate:
vm.mockCall(
    address(WSTETH),
    abi.encodeWithSelector(IWstETH.getStETHByWstETH.selector, ORACLE_PRICE_SCALE),
    abi.encode(mockedPrice)
);
```

Derive the mocked value from the live position instead of hardcoding it, so the test lands at a chosen LTV
whatever the live rate is:

```solidity
uint256 valueAtTarget = Math.mulDiv(debtAssets, WAD, targetLtv);
uint256 mockedPrice   = Math.mulDiv(valueAtTarget, ORACLE_PRICE_SCALE, rawCollateral);
```

Then assert the shock did what you meant, in both directions:
`assertGt(debt, maxBorrow(collateral, mockedPrice))` (unhealthy) and
`assertGt(collateralValue(mockedPrice), debt)` (still solvent, no bad debt).

## Preconditions that silently invalidate a settlement/queue test

- Borrower must **opt in** to targeted settlement (`setSettlementLtv(1)`) or the personal slice is zero.
- The cut hits the **queue root**. Assert it loudly:
  `(address root,) = controller.nextSettlementBorrower(0); assertEq(root, BORROWER);`
  otherwise a pre-existing riskier position hijacks the cut and the assertions measure nothing.
- Measure idle liquidity after pinning it (`_pinFreeLiquidity` + `_freeLiquidity`), never assume it from the
  deposits — a shared deployed market already carries state.
- Read the slice before executing and assert it is non-empty when the test's point is that the loop proceeds:
  `(root, slice) = nextSettlementBorrower(budget); assertGt(slice.borrowShares, 0);`

## Liquidation PoC skeleton

1. Stake collateral, `supplyCollateral`, warp past activation.
2. Borrow at `maxBorrow = collateralValue * lltv / 1e18` (LTV == lltv exactly).
3. Warp time (interest makes it unhealthy without any price move); log `debt * 1e18 / value` vs `lltv`.
4. `liquidate(params, borrower, 0, repaidShares, "")` and the seized-denominated form
   `liquidate(params, borrower, seizedAssets, 0, "")` — both paths, twice in a row.
5. Assert hook/core agreement: controller buckets (`active + activating + dust`) == core collateral;
   keeper token deltas == the call's return values; queue re-key keeps the borrower reachable.
6. Assert the empirically realised incentive `seizedValue / repaidAssets` against the formula
   `min(cap, 1 / (1 - cursor * (1 - lltv)))`.

## Reporting the numbers

`emit log_named_uint` for every quantity you will quote in the report (block number, collateral, debt, LTV,
slice shares, seized, repaid). Copy them verbatim into `findings/<lead>.md`; do not re-derive from memory.
