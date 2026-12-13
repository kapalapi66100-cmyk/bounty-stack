# Robinhood Chain (4663) — Technical Reference

## Network Info
- **Chain ID:** 4663
- **Native Token:** ETH
- **Type:** L2 (Arbitrum Nitro)
- **Parent:** Ethereum Mainnet

## RPC Endpoints
```
Primary: https://rpc.mainnet.chain.robinhood.com
```
Standard JSON-RPC: eth_getBalance, eth_getCode, eth_call, eth_getLogs, eth_getTransactionByHash, eth_getTransactionReceipt, eth_blockNumber, eth_getTransactionCount

**NOT available:** trace_filter, txpool_content (not supported)

## Block Explorers
```
Blockscout: https://robinhoodchain.blockscout.com/api/v2/
```

### Working Endpoints
| Endpoint | Status |
|----------|--------|
| `/addresses/<addr>` | ✅ Works (address info, token, creator) |
| `/smart-contracts/<addr>` | ✅ Works (source code, verification) |
| `/tokens/<addr>/holders` | ✅ Works (top 50 holders) |
| `/transactions?address=<addr>` | ⚠️ Often times out |
| `/addresses/<addr>/transactions` | ❌ Returns 404 |
| `/tokens/<addr>/transfers` | ❌ Returns 404 |

### Key Fields from `/addresses/<addr>`
```json
{
  "is_contract": true/false,
  "creator_address_hash": "0x...",  // for contracts
  "creation_transaction_hash": "0x...",
  "token": {
    "name": "...",
    "symbol": "...",
    "holders_count": 12345,
    "total_supply": "1000000000000000000000000000",
    "decimals": "18"
  }
}
```

## DEX Infrastructure
- **Uniswap V3:** Deployed by `0x9701fb0aDe1E269c8f64Ec0C7b3cfADB31A13A52`
  - Factory: `0x1f7d7550B1b028f7571E69A784071F0205FD2EfA`
- **Uniswap V2:** Same deployer
  - Factory: `0x8bcEaA40B9AcdfAedF85AdF4FF01F5Ad6517937f`
- **hood.fun Launchpad:** `0x65050a9b7e5075a2ba5ced7b1b64ee66262c40dc` (TransparentUpgradeableProxy)
  - LaunchToken contract for token creation
- **WETH:** `0x0Bd7D308f8E1639FAb988df18A8011f41EAcAD73`
- **SwapRouter02:** `0xCaf681a66D020601342297493863E78C959E5cb2`
- **UniversalRouter:** `0x8876789976dEcBfCbBbe364623C63652db8C0904`

## Chainlist Reference
```json
{
  "name": "Robinhood Chain",
  "chainId": 4663,
  "rpc": ["https://rpc.mainnet.chain.robinhood.com"],
  "explorers": [{"url": "https://robinhoodchain.blockscout.com"}],
  "nativeCurrency": {"name": "Ether", "symbol": "ETH", "decimals": 18}
}
```

## Top Tokens by Holders (as of 2026-07-19)
1. 🪶 Feather — 619K holders
2. WETH — 173K
3. RIBBIT — 91K
4. ROBINWOOD — 70K
5. WAGMI — 66K
6. CASHCAT — 32K (verified, LP burned, 0/0 tax)

## Trending Tokens (as of 2026-07-31)

| Token | Vol 24h | Liquidity | Txns 24h | 24h% | Notes |
|-------|---------|-----------|----------|------|-------|
| CASHCAT | $18.2M | $3.8M | 22.5K | +27% | Blue chip, established |
| PIPEDOG | $17.7M | $9.3M | 14.6K | -20% | Highest liq on chain |
| HOODRAT | $7.8M | $367K | 31.2K | +164% | Most txns, high vol |
| STONKBROKER | $3.5M | $3.1M | 4K | +5.6% | Stable, deep liq |
| PONS | $3.2M | $1.6M | 3.3K | -5.1% | Community-driven |
| IF (What If) | $1.9M | $463K | 4.5K | +81% | Dev abandoned, holders hold |
| MarketCat | $1.4M | $44K | 11.2K | -29% | High txns, low liq |
| YOLO | $1.2M | $267K | 3.9K | +102% | Momentum play |
| JUGGERNAUT | $1.1M | $230K | 4.2K | +55% | Mid-cap |
| VEX | $846K | $222K | 2.8K | -17% | VIRTUAL ecosystem |
| ESKA | $457K | $18K | 4.7K | +1368% | Micro cap pump |
| DICE | $572K | $51K | 4.7K | +148% | |

### Key Observations (July 2026)
- Total top 20 trending volume = **$79M+ in 24h** — chain is alive
- 12,000+ tokens launch daily on hood.fun
- VIRTUAL ecosystem has arrived (VEX/VIRTUAL pair)
- NOXA DEX still active ($45K vol)
- Neron/Lyra AI guardian bots ($55K vol) — reads contracts, scan service
- Multiple "HOOD"/"ROBINHOOD" named tokens exist (mostly low MC copycats, not the chain token)

### DexScreener Chain Search
```python
# DexScreener API does NOT support chain:robinhood search syntax
# Use token address directly:
url = f"https://api.dexscreener.com/latest/dex/tokens/{token_address}"
# Or search by name (returns multi-chain, filter chainId='robinhood'):
url = f"https://api.dexscreener.com/latest/dex/search?q={token_name}"
```

### GeckoTerminal Trending for RH Chain
```python
url = "https://api.geckoterminal.com/api/v2/networks/robinhood/trending_pools"
# Returns top 20 trending pools with full data
# Fields: volume_usd.h24, price_change_percentage.h24, reserve_in_usd, transactions.h24
```

## Quirks & Pitfalls
- Blockscout `/transactions` endpoint often times out — use RPC `eth_getLogs` instead
- Transfer event search must use correct block range (chain tip ~13.3M as of July 2026)
- Many tokens deployed via hood.fun LaunchToken factory — deployer will be a contract, trace back to EOA
- Free RPC tier has rate limits — batch requests when possible
- DexScreener returns multiple pairs per token (same address, different DEX/pairs) — aggregate for totals
- robinscan.io API: `GET /api/addresses/<ADDR>` returns deployer evidence via `contractCreationTx` and `contractCreator` fields. Both `null` means that address never deployed a contract, even if it is an active EOA with many transactions.
- robinscan.io token/pair endpoints may return `not found` even when contracts exist on-chain; verify contract existence via RPC first.
- EIP-1167 minimal proxy: an exact 45-byte runtime starting `0x363d3d373d3d3d363d73` and ending `0x5af43d82803e903d91602b57fd5bf3` **does** expose its implementation — it is bytes 10..30 of the runtime (`"0x" + code[2:][20:60]`). Extract it and analyze the implementation; do not hand-wave "it's a proxy, can't tell". Only larger/non-matching runtimes need a factory lookup. A token whose wrapper is this small is a clone — the logic (and any risk) lives in the implementation, so the struct/proxy split is also a hint that business logic is in a shared factory contract.
- **`robin.etherscan.io` is Cloudflare-walled and `robinhoodchain.blockscout.com/api/v2/addresses/<addr>` returns 404** — do not spend turns on explorer endpoints for deployer/launch questions. Read the launchpad factory over plain RPC instead (`references/pons-v2-launch-forensics.md`).
- Pons V2 factory `0x7eD598BcEf8bd9Edd8C97A195C6d13f40801EC7e` emits launch events with `topic1=token`, `topic2=curve`, `topic3=deployer` — filter `topics=[None,None,None,padded_deployer]` to count deploys in one query. RPC caps: 10M blocks/request, 10k results/request.
- Non-standard transfer errors: `transfer()` returning `0xf4d678b8` instead of standard success `0x` or `0x08c379a0` indicates custom transfer logic. Possible causes include honeypot, blacklist, fee-on-transfer, or whitelist-only transfers. Without source/ABI, the exact rule cannot be determined from RPC alone.
- Owner-contract fingerprinting: when token owner is a contract, test known selectors (`setup` `0x28d6ff57`, `delay` `0x5f490822`, `create2` `0x7b24e7c7`). If all revert, it is a custom contract and cannot be typed without source. Size > 10KB + nonce 1 suggests a newly deployed governance/multisig contract.
