#!/usr/bin/env python3
"""
Bot & Wash Trade Detector for EVM Tokens
Usage: python3 bot_detector.py <RPC_URL> <TOKEN_ADDRESS>

Parses all Transfer events and detects:
- Wallets that both bought and sold (round-trip)
- Rapid buy-sell patterns (potential bots)
- Wallets that sold more than they bought (suspicious)
- Overall wash trading score
"""

import json
import sys
import urllib.request
from collections import defaultdict

def rpc_call(url, method, params):
    payload = json.dumps({"jsonrpc": "2.0", "method": method, "params": params, "id": 1}).encode()
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())

def get_all_transfer_logs(rpc, token_address, from_block="0x0", to_block="0xffffff"):
    TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
    result = rpc_call(rpc, "eth_getLogs", [{
        "fromBlock": from_block,
        "toBlock": to_block,
        "address": token_address,
        "topics": [TRANSFER_TOPIC]
    }])
    return result.get("result", [])

def analyze(rpc, token):
    print(f"Fetching Transfer events for {token}...")
    logs = get_all_transfer_logs(rpc, token)
    print(f"Total transfers: {len(logs)}")

    pair = None
    dead = "0x000000000000000000000000000000000000dead"
    null = "0x0000000000000000000000000000000000000000"

    # Parse transfers
    buys = []
    sells = []
    from_addrs = defaultdict(int)
    to_addrs = defaultdict(int)

    for log in logs:
        topics = log.get("topics", [])
        fr = "0x" + topics[1][26:] if len(topics) > 1 else "N/A"
        to = "0x" + topics[2][26:] if len(topics) > 2 else "N/A"
        val = int(log.get("data", "0x0"), 16)
        block = int(log.get("blockNumber", "0x0"), 16)

        # Detect pair address (most common recipient/sender)
        if fr != null and fr != dead:
            from_addrs[fr] += 1
        if to != null and to != dead:
            to_addrs[to] += 1

    # Find pair (most active address)
    all_addrs = defaultdict(int)
    for k, v in from_addrs.items():
        all_addrs[k] += v
    for k, v in to_addrs.items():
        all_addrs[k] += v
    pair = max(all_addrs, key=all_addrs.get) if all_addrs else None
    print(f"Detected pair/router: {pair}")

    # Classify buys and sells
    for log in logs:
        topics = log.get("topics", [])
        fr = "0x" + topics[1][26:]
        to = "0x" + topics[2][26:]
        val = int(log.get("data", "0x0"), 16)
        block = int(log.get("blockNumber", "0x0"), 16)

        if fr == pair and to not in (dead, null):
            buys.append({"addr": to, "value": val, "block": block})
        elif to == pair and fr not in (dead, null):
            sells.append({"addr": fr, "value": val, "block": block})

    print(f"\nBuys: {len(buys)} | Sells: {len(sells)}")
    print(f"Volume bought: {sum(b['value'] for b in buys)/10**18:,.0f}")
    print(f"Volume sold: {sum(s['value'] for s in sells)/10**18:,.0f}")

    # Find round-trip wallets
    buyers = set(b["addr"] for b in buys)
    sellers = set(s["addr"] for s in sells)
    both = buyers & sellers
    print(f"\nWallets both bought AND sold: {len(both)} ({len(both)/max(len(buyers),1)*100:.1f}%)")

    # Rapid buy-sell detection
    print("\n=== RAPID BUY-SELL (potential bots, <100 blocks gap) ===")
    bot_count = 0
    for addr in both:
        b_blocks = sorted([b["block"] for b in buys if b["addr"] == addr])
        s_blocks = sorted([s["block"] for s in sells if s["addr"] == addr])
        for bb in b_blocks:
            for sb in s_blocks:
                if 0 < sb - bb < 100:
                    bot_count += 1
                    if bot_count <= 20:
                        print(f"  {addr[:15]}... Buy@{bb} → Sell@{sb} (gap: {sb-bb} blocks)")
                    break
    print(f"Total rapid flips: {bot_count}")

    # Suspicious wallets (sold >> bought)
    print("\n=== SOLD >> BOUGHT (suspicious) ===")
    suspicious = 0
    for addr in both:
        b_total = sum(b["value"] for b in buys if b["addr"] == addr)
        s_total = sum(s["value"] for s in sells if s["addr"] == addr)
        if s_total > b_total * 1.5:
            suspicious += 1
            if suspicious <= 10:
                print(f"  {addr[:15]}... Bought {b_total/10**18:,.0f} / Sold {s_total/10**18:,.0f} (ratio: {s_total/max(b_total,1):.1f}x)")
    print(f"Total suspicious: {suspicious}")

    # Score
    total_wallets = max(len(buyers), 1)
    bot_pct = len(both) / total_wallets * 100
    print(f"\n=== WASH TRADE SCORE ===")
    print(f"Round-trip wallets: {bot_pct:.1f}%")
    print(f"Rapid flips: {bot_count}")
    print(f"Suspicious sellers: {suspicious}")
    if bot_pct > 30 or bot_count > 50:
        print("VERDICT: 🔴 HEAVY bot/wash trading")
    elif bot_pct > 15 or bot_count > 20:
        print("VERDICT: 🟡 MODERATE bot activity")
    else:
        print("VERDICT: 🟢 LOW bot activity")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 bot_detector.py <RPC_URL> <TOKEN_ADDRESS>")
        sys.exit(1)
    analyze(sys.argv[1], sys.argv[2])
