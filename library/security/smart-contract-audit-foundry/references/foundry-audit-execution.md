# Foundry audit execution — concrete commands

Tested on forge 1.10.1 with Solidity 0.8.36.

## Build
```bash
cd <repo>
forge build
# src-only when the test tree is broken (e.g. an empty nested submodule):
forge build --skip 'test/**' --skip 'script/**'
```

## Submodule recovery
```bash
git submodule update --init --recursive
git config --global url."https://github.com/".insteadOf "git@github.com:"   # nested submodules using SSH + no key
```

## Targeted unit tests (fast once the tree is warm)
```bash
forge test --match-path 'test/unit/*' --match-contract 'ContractA|ContractB|LibC'
```

## Invariant campaign — flags are ENV VARS, not --flags (forge 1.10.x)
```bash
# Explicit depth via env (there is NO --invariant-runs / --invariant-depth CLI flag):
FOUNDRY_INVARIANT_RUNS=100 FOUNDRY_INVARIANT_DEPTH=120 FOUNDRY_INVARIANT_FAIL_ON_REVERT=true \
  forge test --match-path 'test/invariant/*'

# Or let the foundry.toml file config drive the depth and just select suites:
forge test --match-path 'test/invariant/*' --match-contract 'Solvency|Conformance'
```

## Background heavy runs
Run via the terminal tool with `background=true` and `notify=true`; the foreground path gets SIGTERM'd on a long compile/test. Poll with the process-manage tool when the completion notice arrives. Pipe through `tail` to keep the terminal table and `Suite result: ok ...` summary visible:
```bash
forge test --match-path 'test/invariant/*' --match-contract 'Solvency|Conformance' 2>&1 | tail -90
```

## Fork tests against a deployed protocol
```bash
# one-time: compile the upstream artifacts the fixtures deploy with vm.deployCode
forge build script/Bundler3Anchor.sol script/VaultV2Anchor.sol script/CircuitBreakerAnchor.sol
# then bind the fork to a public RPC and run the suite
RPC_URL=https://ethereum-rpc.publicnode.com forge test --match-path 'test/fork/*.t.sol' -vv
```
- The fork test's own log line (`[fork] block: N`) is the proof the fork bound and the deployed addresses resolved — keep it as evidence.
- Read the repo's fork fixture base before writing a PoC (`_fork()`, `_bindMarket(role)`, `_freshActor(...)`, market-helpers like `_warpPastActivation`): it funds actors, deals tokens and sets pranks correctly, so the PoC starts from real deployed state instead of hand-rolled mocks.
- Put each hypothesis in its own `test/fork/PoC_<hypothesis>.t.sol` so it survives next to the repo's suite and stays re-runnable as a regression probe.

## Recovering fix history (when fixes are not named tests)
```bash
git fetch --unshallow                 # a shallow clone hides every fix commit

git log --oneline | grep -iE 'fix|settle|activat|exit|oracle'
git log --follow -- src/<file>.sol     # commits that touched the file

git show <commit> -- src/<file>.sol    # read the DIFF, not just the final state
```
Diff the fix for what it changed *and* what it left in place, then hunt sibling paths of the same class. Redesign commits that land after the audit are the freshest code in the tree.

## Live privilege topology without archive logs
```bash
ROLE=$(cast keccak MANAGER_ROLE)
cast call $PROXY 'getRoleMemberCount(bytes32)(uint256)' $ROLE
cast call $PROXY 'getRoleMember(bytes32,uint256)(address)' $ROLE 0
cast codesize <holder>              # 0 => EOA, >0 => contract (safe / agent / helper)
```
- Enumerate every role the repo declares (`grep -rh 'bytes32 public constant .*ROLE' src`) across each deployed proxy; `getRoleMemberCount == 0` on `DEFAULT_ADMIN_ROLE` means the topology is frozen (grants revoked), so future role changes are impossible.
- Compare the result with the repo's privilege document instead of judging by intuition: a "sole pauser" or "empty resumer set" is usually documented design, not a finding.
- Also read the live gate flags (`paused()`, `isPaused()`, `isFrozen()`) — a frozen topology combined with an active pause is a liveness note, verify it against the spec before writing it up.

## Differential vs pinned upstream
```bash
git -C ref/<upstream> log --oneline -1              # confirm the fork-point commit
# compare a contract function-by-function, or flatten both and diff:
diff <(cd . && forge flatten src/X.sol) <(cd ref/<upstream> && forge flatten src/X.sol)
# If git history exists in the fork, a direct diff against the commit is cheaper:
git diff <pinned-commit> -- src/X.sol
```

## PoC harness from the repo's existing fixture

Prefer inheriting the repo's own fixture over rebuilding tokens, oracle, and market:

```solidity
contract HuntTest is ExistingTest {
    function test_hypothesis() public { ... }
}
```

Foundry calls the inherited public `setUp`; base `internal` state (mock tokens, market,
keeper key, `vm`) is available. Write the file in the repo's `test/` tree so relative
imports resolve, then copy it to `engagement/pocs/` and compare hashes.

Set the deployed parameters before acting. Fixtures are often simplified for readability
(a small `kappaBps`, looser caps), while the live contract uses different numbers:

```solidity
engine.setParams(MARKET_ID, Engine.Params({... live values ...}));
market.setGuard(true, liveSupplyCap, liveCollateralCapUsd);
```

Read those values first with `cast call` (see below). A PoC that only passes under the
fixture defaults is evidence against a different contract.

To post a custom report, sign with the fixture keeper key and keep timestamps increasing:

```solidity
(v, r, s) = vm.sign(KEEPER_PK, source.digest(MARKET_ID, report));
source.post(MARKET_ID, report, v, r, s);
```

Respect the report's max age and split a large price move into steps that each stay under
its max jump (e.g. 20%); a single post outside that band reverts.

## Liquidation PoC math

`healthBps = collateralValue * ltBps / debt`. Health rises as debt is repaid, so a
liquidation loop reverts `Healthy()` once the position crosses back above the threshold.
A full-liquidation PoC therefore needs `quote().ltBps == 0` for the whole path; otherwise
assert the partial loss actually shown. Estimate calls as `debt / chunkUsd` plus margin —
a tiny chunk can mean thousands of calls and ~1B gas. Foundry's gas figure is a test
total, not a per-tx budget: at ~30M block gas a multi-thousand-call loop needs many
blocks, and the borrower can repay between them. Report the demonstrated sequence/race,
and compare total gas against the 5% liquidation bonus before claiming profitability.

`withdraw` can be a few wei short of the exact asset amount because of virtual shares and
rounding; withdraw `shares - dust` or leave dust shares instead of asserting an exact par
exit when cash is 1 wei short.

## Live deployment parameters and caps

```bash
MARKET=0x...
RISK=0x...
cast call $MARKET 'supplyCap()(uint256)' --rpc-url $RPC
cast call $MARKET 'collateralCapUsd()(uint256)' --rpc-url $RPC
cast call $MARKET 'open()(bool)' --rpc-url $RPC
cast call $MARKET 'totalAssets()(uint256)' --rpc-url $RPC
cast call $RISK 'params(bytes32)(uint256,uint256,uint256,uint256,uint256,uint256,uint256,uint256,uint256)' \
  $(cast keccak MARKET_ID) --rpc-url $RPC
```

Use the exact signature from the source; the getter may return a struct or a tuple.
Explorer `getsourcecode` may wrap the source in an extra `{{ }}`; strip one brace layer
before `json.loads`. Compare the deployed source size and function set to the repo: a
shorter deployed source can be an older build, so diff before trusting either side.

## Reading results
- `Suite result: ok. N passed; 0 failed` and the final `Ran M test suites in ...` line are at the END of output — keep them via `tail`.
- The invariant handler table lists each action and its call count + reverts; a high call count with 0 reverts (under `FAIL_ON_REVERT=true`) is strong evidence the handler never hit a broken path.
