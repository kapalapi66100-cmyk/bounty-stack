# Port parity harness + mock-RPC alignment fuzz

Use when the same spec has two or more implementations (API worker vs SDK vs Python plugin) or when a batched on-chain read decides per-token verdicts. Green unit suites do not prove the copies agree on edge inputs; a parity diff and an alignment fuzz do.

## Run the repo suites first

- Node: `npm ci --no-audit --no-fund && npm test`. `npm ci` skips devDeps only if the lockfile says so — if the test script imports `typescript`, run `npm install` instead before concluding the suite is broken.
- Python plugin: `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q` (a host plugin autoload can otherwise error at import).
- A failing security invariant is a lead; a green suite is negative evidence you can cite.

## Parity harness (TypeScript)

1. Import the **local** sources, not the published package: `import { usdFromVias } from '../sdk/src/usd.js'` from a scratch `.mts` file inside the repo whose `node_modules` has `viem`. TS `.js` specifiers resolve to `.ts` under `tsx`.
2. `tsx` can live in any sibling install; resolution is per source file, so run e.g. `<other-repo>/node_modules/.bin/tsx harness.mts` from the repo dir. If a repo has no `node_modules`, symlink a sibling's (`ln -s ../api/node_modules sdk/node_modules`) instead of reinstalling.
3. Import from the defining module: `Meter` is in `rpc.ts`, not re-exported by `symbols.ts` — importing it from the wrong module fails with "does not provide an export named".
4. Generate the same case list for both sides: decimals `0..24, 255`; amounts `1`, thresholds, `>uint128`; identity vs 2-leg vs missing reference rungs; `null`/zero measurements; rounding at the fee boundary. Normalize `bigint` vs decimal-string before diffing and compare every output field, not just the headline number.
5. Print `diffs: N` and exit non-zero on N>0; a run that prints only a sample cannot be cited as clean.

## Mock-RPC alignment fuzz (multicall batching)

Batched reads that bisect on transport errors are the classic place where result *i* silently becomes result *j* (a honeypot inheriting a safe token's verdict). Test it without a chain:

- Implement the minimal `ChainRpc` the code expects: `{ request({method, params}) }`. Answer `eth_call` by decoding `aggregate3(Call3[])`, producing one `{success, returnData}` per subcall in request order, and re-encoding with the same ABI.
- Encode call identity where the mock can read it: put the index in `callData` for raw `callMany` tests, and use `target = address(index+1)` for `readTexts` (symbol/name pairs).
- Force the bisect path: throw (`413 response too large`) whenever the subcall count exceeds a random limit, and mark random subcalls `success:false`.
- Assert, for every i: result i answers call i (`data` matches), and token i keeps token i's `symbol`/`name`; a poisoned token must be `FAILED`, never a neighbour's text. 300–700 randomized runs (~30k assertions) is cheap and convincing.
- Also cover the partial-prefix path: a budget stop must return only the completed prefix, and `readTexts` must keep only tokens whose *both* reads are in it.

## Public RPC probing

- Public endpoints often 403 a bare client: send a browser `User-Agent` and `Content-Type: application/json`.
- `https://base-rpc.publicnode.com` worked for Base `eth_call` when `mainnet.base.org`, `base.llamarpc.com`, `1rpc.io/base` and others refused; keep a short fallback list and print which endpoint answered.
