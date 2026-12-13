---
name: exposed-rpc-credential-impact
description: Use when a JS bundle leaks RPC API keys; prove impact.
version: 1.0.0
author: Hivera (agent lanelall)
license: MIT
metadata:
  hermes:
    tags: [security, bug-bounty, evm, rpc, secrets]
    related_skills: [bug-bounty, web2-recon]
---

# Exposed RPC credential → proven impact

## When to Use

- Static analysis of a production bundle surfaces a provider URL with an embedded token (QuickNode, Alchemy, Helius, Infura, Ankr).
- A bounty report needs severity for leaked infra credentials, and "key exposed" alone would be triaged informational.
- You must decide whether to report or drop a candidate (dead key, builder code, staging leftover).

Reporting "a key is in the JS bundle" gets triaged as informational. Report what the key *lets an attacker do*, with numbers.

## 1. Extract and verify

```bash
curl -s https://target/assets/index-*.js -o app.js
python3 - <<'EOF'
import re
s=open('app.js',encoding='utf-8',errors='ignore').read()
pat=r'https://[a-z0-9.-]+\.(quiknode\.pro|alchemy\.com|helius-rpc\.com|infura\.io)/[^"\'` ]+'
for u in sorted(set(re.findall(pat,s))): print(u)
EOF
```

Grep the lazily loaded chunk directory too — keys often live in chunks, not the entry bundle. Then prove liveness with one `eth_blockNumber` / `getHealth`. A dead key (401/403) is **not a finding**; check before writing anything.

## 2. Prove it is production wiring, not dead config

Find the module-level call site (`const X = buildTransport()` executed at load, or `rpcUrl:` defaults used by the app's own order/wallet path) and quote the snippet. Without it a reviewer can call it a staging leftover.

## 3. Capability matrix (this sets severity)

| Probe | What it proves |
|---|---|
| `eth_getBalance` @ block `0x1` | archive node (premium tier) |
| `debug_traceBlockByNumber` (`callTracer`, `prestateTracer`+`diffMode`) | heaviest CPU class allowed |
| `trace_block` / `debug_traceCall` | tracing surface |
| `txpool_status` | node mempool visibility |
| `eth_sendRawTransaction` with `"0x00"` | method live (`typed transaction too short` = accepted) → free broadcast relay |
| `qn_getWalletTokenTransactions`, `qn_fetchNFTs` | add-on gating (403 = disabled) |

## 4. Measure the ceiling (bounded, then stop)

```
120 × eth_blockNumber sequentially → count 200s, elapsed, EXACT 429 body
one HTTP POST with 50 batched calls → 50 answers?
heaviest trace: request bytes vs response bytes (amplification factor)
```

Map the 429 body to the vendor plan (QuickNode: `50/second request limit reached` = Build; 15 rps free, 200 = Scale). Quota math: `rps × 3600 × hours` vs monthly credit pool.

## 5. Grade evidence before writing

- Proven: unauthenticated access, archive/trace/sendRaw enabled, exact limit message, payload sizes, module-level wiring.
- Inferred: per-endpoint vs per-IP scoping (vendor docs, `limit_by_ip` default false); "the app calls it on every page" — verify with a headless network capture, which often shows zero calls at page load because RPC only fires in wallet/order flows.

Label inferred claims. Never present a vendor-doc inference as a measurement.

## 6. Pitfalls that cost credibility

- A 64-hex constant near the RPC config is often a **builder/fee code** (`builder_maker_fee_rate_bps` neighbours), not a private key. Verify before shouting "private key leaked".
- Other providers in the same bundle (Helius/Solana) may be dead — test each, list only live ones.
- Do not run sustained flood tests: cap at ~100-120 calls and stop once the limit message is captured.
- A 503 on signup reproduced only through the raw auth REST flow is usually a missing client-side wallet-creation step, not a bug: control-test by checking whether users who registered the same day are active.

## 7. Report skeleton

Exposed keys table (chain, host, masked token) → capability matrix with status codes → measured ceiling + amplification block → impact chain (quota drain → suspension → product-wide 429 → tx-relay abuse) → remediation (rotate now; backend proxy `/api/rpc/:chain` with session auth + method allowlist; deny `debug_*`/`trace_*`/`txpool_*`/`admin_*`; vendor JWT/referrer protection; `limit_by_ip`; spend cap).
