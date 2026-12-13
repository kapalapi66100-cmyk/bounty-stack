# White-box Solidity audit — perps / Gains-style DEX

Procedure for auditing a PUBLIC perps DEX source (finds what black-box cannot). Generic to any Solidity orderbook/perp protocol (Gains-v5 forks, Ostium-style vaults); not target-specific.

## 0. Setup & build
- Clone shallow, then BUILD so static analyzers see a full compilation:
  - Hardhat repo: `npm install --no-audit --no-fund` then `npx hardhat compile`.
  - Foundry repo: `forge build`.
  - Confirm "Compiled N Solidity files successfully". Slither on an unbuilt tree gives noise — a clean compile is prerequisite.
- Node 20/22 is fine; modern Hardhat toolbox pulls ~600 packages in ~20s.

## 1. Static analysis (slither) + detector TRIAGE
- Run: `slither . --hardhat-ignore-compile --exclude-dependencies --filter-paths "node_modules|test"` (log to a file — output is long). Expect hundreds of results, almost all LOW/INFO on a mature protocol.
- **Triage by known false-positive shapes — never report a raw detector hit:**

  | Detector | Typical meaning | Action before flagging |
  |---|---|---|
  | arbitrary-send-erc20 (`transferFrom(from,...)`) | often FALSE POSITIVE: `from` looks arbitrary but the fn is guarded by an access modifier and every caller passes a validated address | READ the modifier + the 3–5 callers. Only Critical if genuinely unguarded (e.g. `transferUsdc` with `onlyTradingOrCallbacks` = FP). |
  | reentrancy-eth / reentrancy-no-eth | informational for USDC/collateral vaults that are CEI and move no ETH on the flagged path; the flagged "eth" is usually a Chainlink verifier fee | Confirm the value-bearing path; usually informational. |
  | divide-before-multiply | precision loss | QUANTIFY magnitude at realistic params — usually protocol-favorable and sub-wei; a bug only if it crosses a bound (undercharge > gas). |
  | uninitialized-state / incorrect-equality / immutable / const suggestions | code hygiene | not security findings. |

- **Truncation check rule:** before calling `x / K` a precision bug, compare K to x's magnitude. If `x/K` loses <1 unit of the final quantity (e.g. `priceImpactP/100` where priceImpactP ~1e16 → relative loss ~1e-16), it is NEGLIGIBLE, not a bug. Only material truncation matters.
- **Unsigned underflow as DoS:** a `(ask - bid)` / `(a - b)` on `uint` reverts when the oracle momentarily crosses (bid>ask) → that path reverts (trade retries). Real LOW, not fund-loss.

## 2. Accounting-core review order (Gains-style perps vault)
The money bugs live in share/PnL accounting. Read in this order:
1. **Share price formula** — must resolve to `maxAcc - max(accPnlPerTokenUsed, threshold)` (or equivalent) so it cannot underflow (used is capped below maxAcc). Check every `int256→uint256` cast cannot go negative.
2. **`scaleVariables` / supply-change rescale** — check div-by-zero: on withdraw a `supply - shares` denominator MUST be protected (e.g. `shareLimit = totalSupply()-1` reserved). Check it scales on the correct sign branch (only when effective<0 is a common design).
3. **MM cashflow / rounding** — `_applyMMCashflow` (deposit applied BEFORE settlement, withdraw AFTER) must floor in FAVOR of the vault across all sign combos; rounding toward the trader leaks value slowly.
4. **`_executeAsyncDepositWithdraw`** — deltaShares mint/burn; watch the "all-or-nothing" withdrawal cancel (if aggregate `totalSharesToWithdraw > maxRedeemable` the whole epoch's withdrawals zero out → griefing LOW, users reclaim; not loss).
5. **OpenPnl mark-to-market (`updateAccTotalPnl`)** — canonical Gains pattern: apply the trade's PnL, then mark ALL existing OI to the new oracle, THEN adjust netOI. A double-count bug = the new trade is also marked in the second step. Verify the ordering.
6. **Price-impact function** — quadratic dynamic term (`excessVol²`); fuzz tradeSize vs netVolThreshold for underpricing.
7. **Liquidation margin** (`getTradeLiquidationMargin`) — divide-before-multiply here can misprice liq; quantify the truncation.

## 3. Report shape (pass-1) + where the bug hides
- Deliver a **pass-1**: (a) method (compiled, slither 0 High/Med, files read); (b) a **Verified-DEFENDED table** (each item checked → evidence → verdict); (c) LOW/INFO candidates with `file:line`; (d) **deep-dive hypotheses** for a Foundry invariant harness.
- On a **6×-audited protocol the real bug hides in**: (i) settlement × async deposit/withdraw queue interleaving (LP-vs-MM value conservation: `Δassets == Δ(shares·price) + buffer`); (ii) price-impact economics; (iii) partial-close PnL rounding that leaves protocol-favoring dust across repeated partials. These need a fork-based Foundry invariant harness — grep+slither will NOT find them.
- Never re-report a finding already in the program's published audits (ineligible). Hunt the **sibling/regression** of the class they fixed.
