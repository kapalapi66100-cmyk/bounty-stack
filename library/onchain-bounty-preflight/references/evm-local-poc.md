# Local PoC against a deployed EVM build

Use this when a source-level finding must survive the exact verified deployment before it is
reported. The goal is a deterministic local reproduction with no mainnet transaction.

## Inputs

- Verified source from the explorer (`getsourcecode`), not the current repo.
- Source hash and the deployed address.
- The function signatures and struct types from the deployed ABI.
- A single isolated EVM account set (`eth_tester` accounts or Anvil's default accounts).

## Compile the deployed source

Prefer the system compiler over a Python wrapper that may not have the matching solc version
installed:

```python
import json, pathlib, subprocess
base = pathlib.Path('path/to/deployed-source')
sources = {str(p.relative_to(base)): {'content': p.read_text()} for p in base.rglob('*.sol')}
payload = {
    'language': 'Solidity',
    'sources': sources,
    'settings': {
        'optimizer': {'enabled': True, 'runs': 200},
        'evmVersion': 'cancun',
        'outputSelection': {'*': {'*': ['abi', 'evm.bytecode.object']}},
    },
}
r = subprocess.run(['solc', '--standard-json'], input=json.dumps(payload),
                   capture_output=True, text=True, timeout=120)
out = json.loads(r.stdout)
assert not [e for e in out.get('errors', []) if e.get('severity') == 'error']
```

Save the contract ABI/bytecode artifact before deploying; use the exact path key emitted by
solc (`contracts/Name.sol` or a vendored path).

## Parameterize only the hardcoded token address

If the constructor or a constant hardcodes a mainnet token, do **not** try to inject a mock's
runtime code at that address in `eth_tester`. That can mutate a VM copy while `eth_call` still
sees no code. Instead:

1. Deploy a mock ERC-20 at a normal address.
2. Make a **test copy** of the source and replace every occurrence of the hardcoded token
   address (constant and constructor allowlist) with the mock address.
3. State in the report that this single token-address substitution is the only source change.

## Mock token behavior

The mock must move balances, not just mint to the recipient:

```solidity
contract MockToken {
    mapping(address => uint256) public balanceOf;
    function mint(address to, uint256 amount) external { balanceOf[to] += amount; }
    function transferFrom(address from, address to, uint256 amount) external returns (bool) {
        balanceOf[from] -= amount;
        balanceOf[to] += amount;
        return true;
    }
    function transfer(address to, uint256 amount) external returns (bool) {
        balanceOf[msg.sender] -= amount;
        balanceOf[to] += amount;
        return true;
    }
}
```

A credit-only mock hides the drain; a mock with no source balance produces `Panic(0x11)` or
`SafeERC20FailedOperation`. Mint enough to the victim and assert the vault's token balance goes
to zero after execution.

## Signatures and ABI shape

- Build the exact signed digest from the contract source. For an Ethereum-prefixed digest:
  `encode_defunct(primitive=inner_hash)`.
- Pass arrays as the ABI declares them. A `bytes[]` parameter is `[signature]`, not `signature`.
- Use a test private key from the local tester; never a real key.

```python
inner = keccak(packed.encode_packed(
    ['uint256','address','address','address','uint256','bytes32'],
    [chain_id, contract, token, victim, amount, withdrawal_id]))
sig = Account.sign_message(encode_defunct(primitive=inner), private_key=tester_key)
```

## State and time

- Deposit or set up the exact precondition through the public function.
- Advance the timelock with `tester.time_travel(timestamp + delay + 1)` and mine.
- Call the vulnerable function from the attacker account, not the owner/guardian account.
- Assert the security property, not just transaction success:

```python
assert mock.functions.balanceOf(attacker).call() == amount
assert mock.functions.balanceOf(vault).call() == 0
assert contract.functions.balances(token, victim).call() == amount
assert contract.functions.processedWithdrawals(withdrawal_id).call() is True
```

Save the JSON of addresses, balances, and booleans under `evidence/`.

## Report caveats

- Say **local PoC against the exact verified source**, never "drained the live vault".
- Quote the live token balance, whether the trigger already exists, and what legitimate user
  action would create it. A latent bug is still a bug; do not invent a live exploit.
- Include the deployed source hash and the one test-only substitution.
- Do not send mainnet transactions, even for a read-only-looking proof, if the program forbids
  production testing.
