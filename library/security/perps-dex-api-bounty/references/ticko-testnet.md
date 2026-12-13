# Ticko testnet — concrete API contract (perps DEX, permanent bounty)

## Bases
- API: `https://api.testnet.ticko.xyz/v1/` — envelope `{code,msg,data,trace_code}`, success `code:"0"`.
- Unit/faucet API: `https://unit-api.testnet.ticko.xyz/api/v1/` (separate host). `/api/v1/ref-data` (chains), `/api/v1/faucets` (GET — POST returns 405).
- Signature chain id: 84257. EIP-712 domain `{name:"Ticko",version:"1",chainId:84257,verifyingContract:0x0}`.
- Testnet bridge network = Ethereum Sepolia (ticko_network_id 3, from `/api/v1/ref-data`).

## Auth
- `POST /v1/auth/challenge {address, purpose:"WALLET_LOGIN", signature_chain_id:84257, context:{action:"BIND_CODE",code}}` (or `{action:"VERIFY_WALLET"}` once bound) → `{challenge_id, typed_data}`.
- Sign typed_data with eth_account `Account.sign_typed_data(key, full_message=typed_data)` → `POST /v1/auth/wallet-login {challenge_id, signature}` → `{access_token, refresh_token, code_bound}`.
- `POST /v1/auth/refresh {refresh_token}` → new access_token (TTL ~15m).
- Invite code single-use → `10024 Invitation code has already been bound`. Fresh code from Discord #access-code. A second fresh code DOES auth a fully independent wallet (different owner) → cross-owner 2-party tests become possible.
- `/v1/auth/session` (Bearer) → `{address, scope:["frontend:preferences"], session_id}`. No cookie auth (cookie variants → 401).

## Signing
- `actionHash = keccak(bytes1(tag) ++ utf8(canonicalJSON(params)))` — key-sorted JSON, no inner keccak.
- `Agent{signerAddress, [targetAddress], actionHash, nonce:uint64, expiresAfter:uint64}` — add `targetAddress` when acting for a sub-account. nonce = Date.now() ms; expiresAfter = nonce + minutes*60000; sig `{r,s,v}` v in {27,28}.
- Action tags: Deposit2, PlaceOrder7, CancelOrder8, CancelAll9, SetPositionMode10, SetLeverage11, ModifyOrder12, ChaseOrder13, UpdateMargin15, BatchCancel16, BatchOrder17, BatchModify18.
- `Transfer{signerAddress,tickoChain:"Testnet",fromAddress,coinId:uint32,amount:string,toAddress,nonce,expiresAfter}`; body also carries signature_chain_id:84257. A→sub works (amount ≥ min; below-min → 13522); self-transfer blocked; over-balance 13521. No Bearer token needed for signed actions (signature = authority).
  - **`toAddress` type = `address`, NOT `string`** — a wrong type still returns `10001 Invalid signature` (digest changes), mimicking an auth failure. Get exact types from the bundle WalletSign chunk, not a hand-written schema.
  - Signer binding: agent key signing a Transfer with struct `signerAddress=owner` (or body signer=owner) → `10001` (server ecrecover-binds signature to claimed signer). Authz per from_address: signer not owner of `fromAddress` → `60005`. Owner→another-owner `from` → `60005`; owner→own sub-account → allowed.
- `CreateSubAccount{signerAddress,tickoChain,label,nonce,expiresAfter}` → returns sub address.

## Order body (verified working)
- LIMIT: `{symbol_id,is_buy,order_type:"limit",client_order_id,quantity:"<str>",position_side,margin_mode,time_in_force:"gtc",price:"<str>"}`.
- MARKET: `{symbol_id,is_buy,order_type:"market",client_order_id,quantity,margin_mode,market_order_type:"base",slippage:"0.05"}` (position_side per mode).
- position_side: hedge → "long"/"short"; one_way → "both". Check `/v1/account/settings?address=` (`position_mode`).
- Place: `POST /v1/trade/orders`. Cancel: `POST /v1/trade/orders/batch/cancel` signed tag 16 with `{orders:[{order_id}]}` — single CancelOrder body rejects 10006.

## Conditional / algo / TP-SL orders (new surface)
- CONDITIONAL (stop / limit-if-touched): `order_type:"market"|"limit"` + `algo_order_type:"conditional"` + `conditional:{trigger_price:"<str>", trigger_by:"last_price"|"mark_price"}`. Do NOT add `trigger_price_type` (client-only → 10006). Response stores `conditional.is_trigger_up`.
- `is_trigger_up` is DERIVED and correct on all four quadrants: BUY-above=true, BUY-below=false, SELL-above=true, SELL-below=false. Deterministic direction test (no price move needed): place all four and read `is_trigger_up`; an inversion = stop-loss misfires = Critical.
- ATTACHED TP/SL: `order_type:"limit"` + `algo_order_type:"attached_tpsl"` + FLAT `tpsl:{tp_trigger_price, tp_trigger_by:"last_price", tp_order_type:"market", sl_trigger_price, sl_trigger_by:"last_price", sl_order_type:"market"}`. Nested `{tp:{},sl:{}}` or top-level `tp_*`/`sl_*` reject 10006. Stored `tpsl_mode:"partial"`. TP-above/SL-below preserved correctly (no inversion).

## Leverage / bracket / margin endpoints
- Set leverage: `POST /v1/account/leverage` signed tag 11, body `{symbol_id, leverage, margin_mode, position_side}` → `code 0`. (`/v1/account/set-leverage` → 10005.)
- `GET /v1/account/leverage-bracket?symbol_id=&address=` → MMR tiers, MONOTONIC and correct (20002: 150x→mmr .004 cap 300k · 100x→.005/800k · 50x→.01 · 5x→.10 · …).
- `max-open-interest?symbol_id=` → single-account cap + pct. `discount-rate` → USDT(1001) discount 1.0.
- `borrow-info`, `coin-leverage` → 10005 (not enabled).

## Per-address reads — anonymous (by design on onchain DEX)
- `GET /v1/trade/executions?address=` (address REQUIRED; no whole-market dump) → per-fill rows incl. `counterparty_address` + `counterparty_order_id`, closed_pnl, fee.
- Also anonymous per-address: `/v1/account/positions/history`, `/v1/account/asset-flow`, `/v1/account/fee-tier`, `/v1/account/balance`, `/v1/account/positions`.
- These are the transparency model of an onchain perps DEX (dYdX/Hyperliquid identical) → likely by-design, not a payable bug; `counterparty_address` is the sharpest edge but still matches onchain transparency.
- **CONFIRMED by-design / not payable (do not report as a bug):** FAQ verbatim — *"unauthenticated access to another account's balances, positions, and trading history — No. Public by design."* AND `/v1/trade/executions?address=<ANY>` (MM and counterparty addresses, NO auth) returns `counterparty_address` + `counterparty_order_id`. So the WS `execution` channel adds NOTHING over REST — there is no differential → expect ~95% rejection. Frame any WS-data nudge at most as an Others-tier hardening note (gate/rate-limit real-time push), never Critical/Medium.

## WebSocket (testnet)
- Account (per-address private data): `wss://ws.testnet.ticko.xyz/v1/public/account`; market: `wss://ws.testnet.ticko.xyz/v1/public/market`.
- Subscribe relay envelope `{op,id,args}`. Discover required fields from the error strings in order: `Parameter op is invalid` → `Parameter id is required` → `Parameter id format is invalid` (wants a UUID string) → `Parameter args is required`. Working frame: `{"op":"subscribe","id":"<uuid4>","args":[{"channel":"order","address":"<addr>"}]}`. Success: `{"op":"subscribe","success":true,"args":[...]}`.
- Account channels `order`/`position`/`balance`/`execution` subscribe BY ADDRESS; market channels by symbol_id.
- FINDING (info/orderflow, likely by-design): the account channel accepts anonymous (no-token) subscriptions to ANY address and streams that address's live orders with `p`=price, `q`=qty, `d`=side, `e`=state(open/cancelled/filled), `i`=order_id, `k`=client_order_id, `r`=flags, `o`=order_type. Verified against a market-maker address not owned by the tester. Same transparency family as REST per-address reads → front-running / stop-hunt enabler, not direct fund loss; do not inflate to Critical.
- Conditional orders appear as `e:"untriggered"` in the order stream (existence + limit/side/qty disclosed) but the explicit trigger price is NOT in the compact payload.

## Error codes
10001 invalid signature · 10003 not authorized (per-target/agent scope) · 10004 expired · 10005 endpoint not supported · 10006 invalid body/parameter · 10016 JWT missing/invalid/expired · 10024 invite already bound · 12002 invalid nonce · 12003 duplicate tx · 13006 precision ok · 13009 must be flat (hedge) · 13010 leverage>max · 13103 qty not aligned to qty_step · 13105 qty>max · 13108 reduce_only needs opposite position · 13109 insufficient margin · 13131 invalid position_side for mode · 13160 price over limit · 13180 tier/aggregate limit · 13202 max reducible · 13203 insufficient add-margin · 13306 invalid market_order_type · 13307 price must be >0 · 13308 slippage out of range · 13521 transfer insufficient · 20001 account does not exist · 60002 chain not supported (withdraw disabled on testnet).

## Faucet / account creation (gated)
- Account does not exist until faucet-funded (`20001 Account does not exist` even with a valid session).
- `GET unit-api.../api/v1/faucets?user_address=&token_symbol=USDT&amount=10000` → `FAU0001` missing param → `FAU0002` "user has no assigned deposit address binding" → binding endpoint returns `SGN0007` (needs a signed deposit-address bind, multi-step Privy flow). Not replicated; time-boxed.
- Fastest reliable path to fund an independent B: give the user the fresh wallet's private key and have THEM import it into MetaMask + claim the in-app faucet (10 000 USDT, 24 h cooldown), then continue. Account/balance confirmed via `GET /v1/account/balance?address=`.

## Already-tested black-box vectors (hardened) — do not re-run blind
- Auth/replay: nonce unique (12002), expiry (10004), duplicate tx (12003), JWT alg:none (reads are address-public anyway), target-authz for other accounts (10003).
- Withdraw disabled on testnet (60002). Transfer self blocked; fund-math safe.
- Margin/tier/leverage enforced (13105/13109/13180/13160/13010); reduce-only (13108); order-type semantics (IOC/FOK/post-only don't rest wrongly); batch/modify re-validate per item; leverage-bracket MMR monotonic.
- Ledger `/v1/account/trading-flow` consistent (0 mismatch).
- Mark/oracle external-anchored (book sweep does not move mark; mark ≈ oracle). TradFi symbols (20003/4/5) status `trading` = Regular → oracle external, not book-derived.
- CORS: reflects arbitrary Origin + AC-A-Credentials true, but NOT exploitable (no cookie auth; tokens are Bearer).
- Mass-assignment / prototype-pollution payloads → rejected 10006.
- Conditional order direction (4-quadrant `is_trigger_up`) correct; attached TP/SL stored with correct TP-above/SL-below (no inversion). Algo/conditional layer implementation-clean.
- STP same-owner: A top-bid + B-sub crossing sell at same price → A's maker STP-cancelled, ZERO A↔B fill = same-owner wash BLOCKED.
- STP cross-owner: A (owner A) bid + B (independent wallet, owner B) sell at same price → BOTH fill (A long 5 / B short 5) = cross-owner self-trade possible. BUT no profit: mark barely moves (mark−oracle ~ -0.04%), and maker fee 0.02% + taker 0.05% = 0.07% net loss per round, no maker rebate → wash is economically dead.

- Signature binding: tampering qty/price/is_buy after signing while keeping the old signature → `10001` (server recomputes actionHash from the body; no order forgery). Injecting an extra `action_hash` field → `10006`.
- Order-field tampering battery ALL rejected: qty 0→10005, qty -1→10006, qty below step→13103, qty over-max→13105; price 0→13307, negative→10006, over-limit→13160; `is_buy` string / bogus position_side|margin_mode|order_type→10006; market_order_type quote|contract→13306; slippage 9.9→13308 (bounded). Execution validation-clean. Privileged-field injection ALSO dead: `order_source:"liquidation"|"adl"|"system"`, `flags`, `price_match:"any"|"none"` added to the order body → `10006` (strict schema rejects unknown fields; cannot self-label an order as a system/liquidation order to bypass risk checks).
- reduce_only over-close race: 3 concurrent closes of a 10-long → 1 fill, 2 rejected `13108`, ends FLAT (no flip). Plain non-reduce_only sell > long flips to short (normal one_way).
- WS anon orderflow: account WS accepts anonymous per-address `order/position/balance/execution` subscriptions → live full order details for any (incl. non-owned) address — see the WebSocket section.

## Order-lifecycle / accounting / spec-deviation (tested & defended)
- Position-mode switch with ANY open order/position → `13009 must be flat`. ModifyOrder re-validates the price band (`13160` over-limit; 0→`10004`, -1→`10006`) — no bypass vs place. Matching: modifying QUANTITY KEEPS queue priority (modified order still fills first — spec-compliant). Hedge over-close (sell 10 vs long 5) → fills 5, no flip/phantom (IOC-capped). Cross-account cancel/modify of another owner's order_id → `13003 order not found`. Agent-scope: agent signing Transfer(from=owner)→`60005`; CreateSubAccount→`13002`; ApproveAgent→`10010 "authorized_address is not permitted for this signer"`. SpendPermission/preferences/explorer block-tx/auto-borrow/isolated-margin-adjust → `10005` (disabled).

## Docs spec = white-box substitute; source publishes after audit
- `docs.ticko.xyz/llms.txt` indexes the full spec (matching-rules, self-trade-prevention, liquidations, funding, oracles-and-mark-prices, ticko-bug-bounty + FAQ). Scope explicitly includes "logic errors in Ticko Core (VM + onchain order book)". FAQ: contracts undergoing audit → **source code published once the audit completes** → that is the real white-box moment (watch @tickoxyz). Until then, hunt documented-rule violations (Step 6b). A full docs-vs-impl spec-compliance matrix (matching/STP/liquidation/oracle/funding + `/v1/market/symbols` config) came back **MATCH on every observable dimension**; the only deviation is STP mode not client-settable (docs say "each order can specify an STP mode", API rejects `stp_mode` → `10006`, server default cancel_maker) = Low/Info doc gap, not fund-loss. Liquidation / funding settlement / Extended-oracle layers stay white-box-only.

## TradFi oracle (20003/4/5) — tested NEGATIVE; all symbols Regular
- `GET /v1/market/symbols` WORKS (rich per-symbol: asset_category crypto|tradfi, impact_margin_notional [crypto 10000, tradfi 5000 — the notional used for impact_bid/ask], price_limit_pct [crypto .01, tradfi .03] = order-price band, max_leverage, funding params, status, trading_mode). All 5 symbols now `status:"trading"`, `trading_mode:"normal"` — NO calendar/Closed/Extended state is exposed by the API.
- 20005 (tradfi) book sweep (marketable buy 10 @ +1% above ask) → book bid UNCHANGED (660.47), oracle FLAT (~660.4±0.1), mark≈oracle → **TradFi oracle is external-anchored too, NOT book-derived** on testnet. The 'wait for Closed→internal oracle→manipulable' path is NOT reachable (no Closed state, oracle external); report NEGATIVE, do not inflate.

## Pro perps checklist applied (solanabr/auditor-skill `methodologies/perps.md`) — results
- §5 Sub-account isolation (Cypher $1M class): **DEFENDED**. Sub (own bal ~1456) order needing margin > sub-bal → `13109 insufficient margin`, main (6597) UNTOUCHED → sub cannot draw main collateral; margins isolated per account. NEGATIVE.
- §12 Two-step/conditional: conditional (`algo_order_type:conditional` + `conditional{trigger_price,trigger_by}`) is accepted (`0`) and appears in `GET /v1/trade/orders?address=&status=open` (NOT in `/open`) as a pending order; cancel (tag 8) works. Pending-mutation = own-order free-option only (not fund loss); not pursued.
- Not black-box observable / PROHIBITED: §2 OI symmetry, §3 funding scaling, §6 liquidation (needs mark move — external-anchored), §7 insurance/ADL, §8 uPnL-cap-as-collateral (Mango), §9 admin durable-nonce, §11 CU/DoS (DoS out of scope per program). Already-covered negatives: §1 oracle external-anchored, §2 caps (13105), §4 margin enforced, §10 STP.
- REUSABLE black-box checks for ANY perps orderbook DEX (from auditor-skill): sub-account margin isolation (>sub-bal order must deny, main untouched); no-mutate-pending-conditional; partial-fill rounding favors protocol; funding rate non-zero on a tiny mark−index spread (no divide-to-zero truncation); uPnL not usable as collateral; mark-vs-index divergence bounded; settlement from TWAP not spot-at-call; admin tx carry valid_until.

## Open
- One new non-fund-loss surface: anonymous WS order-flow disclosure (see WebSocket section). Everything else black-box is hardened across ~40 vectors (1-account + 2-account same/cross-owner + algo/conditional/TP-SL + margin/bracket + IDOR). Remaining realistic paths: white-box source (private, gated), or waiting for a TradFi symbol to enter calendar `Closed` so its oracle becomes book-derived (potentially manipulable).
