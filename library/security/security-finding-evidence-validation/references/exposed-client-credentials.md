# Exposed client-side credentials — from leak to measured impact

Use when a production bundle (or `env.js`, source map, npm package) ships provider credentials: QuickNode/Infura/Alchemy/Helius RPC URLs, `api-key=` query params, Privy/Stripe/WalletConnect identifiers, SDK tokens.

The deliverable is not "a key leaked". It is: *this credential, from this IP, unauthenticated, can do X for Y seconds per hour at Z cost, and here is the vendor document that makes that fatal.*

## 1. Extract, then separate live from dead

```bash
# every provider host + token in the bundle and in lazily imported chunks
grep -oE 'https://[a-z0-9.-]+\.(quiknode\.pro|infura\.io|alchemy\.com|helius-rpc\.com)[^"'\'' ]*' app.js chunks/*.js | sort -u
grep -oE 'api-key=[A-Za-z0-9-]+' app.js chunks/*.js | sort -u
```

Download *all* chunks named in the import map before grepping — keys are routinely in a lazy chunk the landing page never loads.

Then hit each one: `POST {"jsonrpc":"2.0","id":1,"method":"eth_blockNumber"}`. `401 Unauthorized` = already rotated → record as **dead, not a finding**, so the team is not asked to rotate a key that no longer exists.

## 2. Capability matrix (one table row per method, all executed)

| Probe | Enabled looks like | Meaning |
|---|---|---|
| `eth_getBalance [.., "0x1"]` | `200 {"result":"0x0"}` | archive access (premium tier) |
| `debug_traceBlockByNumber ["latest", {"tracer":"callTracer"}]` | `200` | full block re-execution |
| `debug_traceBlockByNumber` + `prestateTracer`/`diffMode` | `200` | heaviest call class; multi-MB body |
| `trace_block ["latest"]` | `200` | parity-style full trace |
| `debug_traceCall` | `200` | arbitrary EVM tracing |
| `txpool_status` | `200 {pending, queued}` | node mempool visibility |
| `eth_sendRawTransaction ["0x00"]` | `typed transaction too short` | method open → free broadcast relay |
| `admin_*`, `parity_*` | `-32604` / `-32601` | properly closed |
| `qn_getWalletTokenTransactions`, `qn_fetchNFTs` | `403 ... api is not enabled` | add-on off; note it as the only restriction |

Never send a value-bearing transaction — `0x00` exists precisely to prove the method without moving funds.

## 3. Ceiling, batching, amplification

```bash
# ceiling: sequential burst until 429; stop at the first one
time for i in $(seq 1 120); do curl -s -o /dev/null -w '%{http_code}\n' -X POST "$RPC" \
  -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_blockNumber","params":[]}'; done | sort | uniq -c
# → 100× 200, 20× 429 + body {"code":-32007,"message":"50/second request limit reached"}

# batching: one POST carrying N calls
# amplification: debug_traceBlockByNumber prestateTracer+diffMode → curl -w '%{size_download} %{time_total}'
```

Record: successful calls/second from **one** IP, recovery time after the first 429, whether JSON-RPC batches are honoured and how many sub-calls they carry, and bytes returned by the heaviest method versus the request size.

**Plan fingerprint:** the rps number in the 429 body identifies the vendor tier (QuickNode: 15 free / 50 Build / 200 Scale / 800 Business). Quote the vendor page so the triager can check the tier themselves.

**Per-endpoint vs per-IP:** QuickNode applies limits per endpoint unless `limit_by_ip` is enabled (default off, per their knowledge base and Terraform resource). That is what turns a leak into app-wide 429 — but if you could not test a second IP, mark it *per vendor documentation*, not as observed.

## 4. Quota math that a triager accepts

```
credits/hour = rps × 3600                       # 50 rps → 180,000/h ; 70 rps → 252,000/h
exhaustion   = plan_credits / credits_per_hour  # 15,000,000 / 252,000 ≈ 60 h
```

State the assumption (plan tier from the 429 body), the arithmetic, and the consequence chain: credits drained → throttled/suspended → price feed, orderbook, tx broadcast and deposit/withdraw watchers die on every chain the key serves, with no change to the target's own infrastructure.

## 5. Prove it is live configuration, not dead code

- Find the module-load evaluation: `const cfg = ist()` at top level, with `ist()` returning the provider URL as its first choice and no `VITE_*`/`process.env` override present in the bundle.
- Map each key to its consumer variable (`polymarketPolygonRpcUrl`, `rpcUrlPolygon`, …) so the report can say which product path uses it.
- A headless session on the landing page and one listing page that issues **zero** provider requests means the calls belong to authenticated/wallet flows. Write that as *inferred usage*, not *observed traffic* — the honest split is what makes the rest credible.

## 6. False alarms to kill before they reach the report

- 32-byte `0x…` constants near RPC config are usually **builder codes**, salts or storage-slot hashes. Check the neighbouring keys (`builder_maker_fee_rate_bps`, `fee_rate`, `code:` in a request body) before calling it a private key.
- Identifiers designed to be public (Privy app id, WalletConnect project id, Infura project id in some plans) are not findings on their own — rate them by what they unlock.
- A key that returns 401 is rotated: mention it once in an appendix so nobody re-tests it.

## 7. Remediation block vendors accept

1. Rotate every key referenced by the bundle and treat them as compromised.
2. Move RPC behind the backend (`/api/rpc/:chain`) with session auth, per-user limits and a method allowlist (`eth_call`, `eth_getBalance`, `eth_getBlockByNumber`, scoped `eth_getLogs`, `eth_sendRawTransaction` only for user-signed txs).
3. Deny `debug_*`, `trace_*`, `txpool_*`, `admin_*`, `parity_*` on any client-reachable path.
4. Enable provider endpoint protections (JWT/referrer/origin), set `limit_by_ip` if the endpoint must stay public, add spend alerts and a monthly cap.
5. Split keys per surface (web, backend, indexer) and per environment so one leak cannot take the product down.

## 8. Safety bounds for your own testing

Short bounded bursts (≤120 requests), stop at the first 429, never sustain load, never broadcast a signed transaction, and never re-measure a ceiling you already recorded. The finding is the capability and the arithmetic — not the volume.
