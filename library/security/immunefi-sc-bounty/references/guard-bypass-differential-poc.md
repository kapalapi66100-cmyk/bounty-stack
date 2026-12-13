# Guard-bypass differential PoC (deployed proxy)

Use when a protocol has a global pause, allowlist, or cap and one entrypoint looks less guarded than its siblings. The repo tells you the root cause; the deployed proxy bytecode is the authority.

## 1. Read the live flag on the proxy

Get the current state from the address users actually call, not the implementation:

```bash
cast call $PROXY "depositsDisallowed()(bool)" --rpc-url $RPC
cast call $PROXY "paused()(bool)" --rpc-url $RPC
cast call $PROXY "maxDepositAmount(address)(int256)" $TOKEN --rpc-url $RPC
```

If the flag is active, the guarded entrypoints must revert. Note the proxy, implementation, chain, and flag value in the evidence log.

## 2. Enumerate sibling entrypoints

List every function that moves the same asset. Deposit family examples:

- `deposit(address,uint256)`
- `depositWithId(address,uint256,uint256)`
- `depositWithPermit(address,uint256,uint256,uint8,bytes32,bytes32,uint256)`
- `depositNative()`
- `depositNativeWithId(uint256)`
- `addFunds(address,uint256)` / `addFundsNative()`

Withdraw family examples: `withdrawV2`, `withdrawV2WithNative`, `withdrawNativeV2`, `removeFunds`, `removeFundsNative`.

For each, record its modifiers and preconditions from the source. A missing `_areDepositsAllowed`, `whenNotPaused`, `onlyAllowed`, or `checkMaxDepositAmount` is the lead.

## 3. Zero-amount differential

Use the same `--from` for both calls and amount `0`:

```bash
RPC=https://<chain-rpc>
P=0x<proxy>
T=0x<standard-erc20>
FROM=0x<your-address>

# Guarded: expect revert while the flag is active
cast call $P "deposit(address,uint256)" $T 0 --from $FROM --rpc-url $RPC

# Unguarded sibling: expect 0x (success) if the modifier is missing
cast call $P "depositWithId(address,uint256,uint256)" $T 0 0 --from $FROM --rpc-url $RPC

# Native variants
cast call $P "depositNative()" --from $FROM --value 0 --rpc-url $RPC
cast call $P "depositNativeWithId(uint256)" 0 --from $FROM --value 0 --rpc-url $RPC
```

Why zero: for a standard ERC20, `transferFrom(0)` succeeds without balance or allowance, so the only difference between the revert and the `0x` is the absent modifier. Use USDC/USDT or another standard token; if the token rejects zero transfers, prove it in a fork test with a mock ERC20 instead.

## 4. Confirm across chains

Bridges and multi-chain deployments usually share one implementation. Repeat the same reads and differential on every in-scope chain; record each proxy, implementation, flag value, and result. One chain proves the code path; several chains establish blast radius.

## 5. Impact framing

The zero-amount result proves the **guard bypass**, not theft. Before rating High:

- Show the user path that reaches the unguarded function (old UI, SDK, stale link, script).
- Show the deposit is not credited: off-chain processing is disabled, the bridge is deprecated, or the commitment ID cannot be obtained. If you cannot prove that, report a pause/guard bypass and the risk of uncredited deposits, not "funds stolen".
- If the program requires a nonzero PoC, deploy a mock ERC20 in a fork test, mint to the user, approve the bridge, call the unguarded entrypoint, and assert the bridge balance increased while the guarded entrypoint reverts. Never move mainnet funds.

## Pitfalls

- A proxy's `implementations[]` can be stale; the differential executes the proxy's current bytecode, so it is the authoritative check. The repo source explains the root cause, not the deployed behavior.
- A guarded function can revert for a different reason (token transfer, allowance, cap). Keep amount `0`, use a standard token, and compare against the same `--from`.
- `depositNativeWithId` is payable; pass `--value 0` explicitly so the call is well-formed.
- A program may exclude direct contract interaction or deprecated deployments. State the caveat in the report and let triage decide severity; do not inflate a guard bypass into a Critical.
