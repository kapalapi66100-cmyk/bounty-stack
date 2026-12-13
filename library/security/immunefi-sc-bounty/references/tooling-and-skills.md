# Tooling & skill arsenal for SC bounty hunting

Reusable across any smart-contract bounty. Check what is already installed before adding — avoid duplicate packs.

## Already-installed local skill packs (check `skills_list` first)
Commonly present from the `bug-bounty-bountyforge` pack (mirrored in other web3 packs):
- `smart-contract-audit` — end-to-end audit framework
- `solidity-auditor` — audit-while-you-develop
- `x-ray` — pre-audit report (overview + attack surface + storage) — run this first on the delta
- `fizz` + `fizz-convert` + `fizz-sync` — Echidna/Medusa property harness from English properties
- `web3-poc-foundry` — Foundry PoC writing (Immunefi-format)
- `web3-bug-classes` — 10 DeFi bug classes
- `web3-grep-arsenal` — grep command arsenal
- `web3-triage-report` — triage validation + report format

## GitHub skill repos worth pulling (vet before activating)
- `immunefi-team/forge-poc-templates` — official Foundry PoC scaffolds (fork + real txs)
- `immunefi-team/bugfix-reviews-pocs` — examples of accepted PoCs → learn the report/PoC shape
- `pashov/skills` — `solidity-auditor` (loop mode) + `x-ray`, top-tier open audit group
- `daoism-systems/solidity-audit-skills` — aggregator; contains `omega-*` and `quillshield` skills NOT in the common pack and highly relevant to lending/exit/settlement: `omega-asset-exit-paths`, `omega-share-and-index-accounting`, `omega-ordering-and-approval-races`, `dos-griefing-analysis`, `behavioral-state-analysis`
- `awarexone/web3-bug-bounty-hunting-ai-skills` — 18-file SC bug-bounty skill set
- `tradingstrategy-ai/openaudit` — multi-agent audit pipeline (Claude Code / Codex)
- `Blackbeardaegis/bounty-hunter` — unified SC bounty suite (Immunefi / HackenProof / Hashlock)
- `carni-ships/SolidSecs` — orchestrates multiple audit tools

## CLI tools
- **Foundry** (`forge`, `anvil`, `cast`) — PoC + fork tests. Install: `curl -L https://foundry.paradigm.xyz | bash && foundryup` (lands in `~/.foundry/bin`).
- **Slither** — static analysis (Trail of Bits).
- **Aderyn** — fast Rust static analyzer.
- **Halmos** — symbolic execution for Solidity.
- **Medusa / Echidna** — property-based fuzzers (pair with `fizz`).
- **solc-select** — manage compiler versions to match the target's pinned solc.

## Static-analysis gotchas (modern Solidity / Foundry)
- **Slither crashes on contracts using `layout at erc7201(...)` custom storage (Solc 0.8.3x):** internal `AttributeError: 'NoneType' object has no attribute 'to_detailed_str'` in `find_variable`, and no JSON is written. It is a slither PARSER limitation, not a code finding — do not chase it. Fall back to a manual read of that repo, and run slither separately on the plain (non-custom-layout) core, which still works.
- **A Morpho-Blue-style fork's core slither Mediums are known-benign:** `reentrancy-*` = the external controller `_hook` (mitigated by the transient `_hookInProgress` lock that slither cannot model); `incorrect-equality` = the standard `market.lastUpdate == block.timestamp` accrual guard; `uninitialized-local` = Solidity zero-init locals. Grep the handler to confirm, then dismiss.
- **Triage slither JSON into a compact table before reading prose.** Run `slither . --json /tmp/slither.json`, then write only High/Medium rows to a file and read that file:
  ```python
  import json
  d = json.load(open('/tmp/slither.json'))
  rows = sorted({(x['impact'], x['confidence'], x['check'],
                  x['elements'][0]['source_mapping']['filename_relative'])
                 for x in d['results']['detectors']
                 if x['impact'] in ('High', 'Medium')})
  open('/tmp/slither-summary.txt','w').write('\n'.join('\t'.join(r) for r in rows))
  ```
  Common false positives on audited DeFi cores: `arbitrary-send-eth` on an `onlyAdmin` escape hatch (`doCall`), `incorrect-equality` on `== 0` sentinels, `reentrancy-no-eth` where `nonReentrant`/EVC checks exist, `unused-return` on `safeTransfer`, `uninitialized-local` (zero-init), `write-after-write` on a deliberately overwritten slot. Confirm each against the handler and record the one-line reason in the notes.
- **Long `forge test -vvvv` or slither output may come back compressed to a single line.** Redirect to a file (`> /tmp/trace.txt 2>&1`) and read that file; the full trace is already on disk, and rerunning the same command will not reveal more.

## Fork-PoC shape
- `forge test --fork-url $RPC_URL --match-path ...` against the deployed addresses; assert the state delta an attacker causes.
- No direct storage writes; drive everything through real calls a user could send.
- Compute and state funds-at-risk explicitly in the report.
- Prefer the repo's own fork suite: inherit its base contract and call its existing `test_*Setup()` helpers instead of hand-deploying (Step 5c).
- Remove throwaway PoC files before closing the pass; `git status --short` in the clone must be empty.
