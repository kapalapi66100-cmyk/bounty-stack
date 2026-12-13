#!/usr/bin/env python3
"""
EVM token flow forensics — reconstruct holder flows from transfer logs alone.

Usage:
  python3 token_flow_forensics.py <TOKEN_ADDRESS> [RPC_URL] [PAIR_ADDRESS]

Default RPC: Robinhood Chain (4663). Works on any EVM chain that supports
eth_getLogs. Assumes 18 decimals.

Output:
  1. Token metadata (name/symbol/supply via eth_call)
  2. Mint trace (from-0x0 events -> deployer + first hop)
  3. Top receivers / senders by value
  4. Round-trip / bot wallets (in~out, threshold auto = 0.1% of supply)
  5. Net position ranking (estimated still-held, from logs)
  6. On-chain balanceOf cross-check for top net holders
  7. Block->UTC timestamp anchors for timeline work

No explorer API needed — works when Blockscout is Cloudflare-blocked.
Requires User-Agent spoofing (curl/8.5.0) on RPCs that 403 urllib defaults.
"""
import json, sys, time, datetime, collections, urllib.request

TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
DEFAULT_RPC = "https://rpc.mainnet.chain.robinhood.com"
ZERO = "0" * 40


def call(rpc, method, params, retries=4):
    req = urllib.request.Request(rpc, data=json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "curl/8.5.0"})
    for i in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r).get("result")
        except Exception:
            if i == retries - 1:
                return None
            time.sleep(1.5 * (i + 1))


def eth_call(rpc, to, data):
    h = call(rpc, "eth_call", [{"to": to, "data": data}, "latest"])
    return h if h and h != "0x" else "0x0"


def decode_str(h):
    try:
        return bytes.fromhex(h[2:]).decode(errors="ignore").replace("\x00", "").strip()
    except Exception:
        return "n/a"


def balance_of(rpc, token, addr):
    # calldata = selector + 24 zeros + address (lowercase, no 0x)
    data = "0x70a08231" + "0" * 24 + addr.lower().replace("0x", "")
    return int(eth_call(rpc, token, data), 16)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    token = sys.argv[1]
    rpc = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_RPC
    pair = sys.argv[3].lower().replace("0x", "") if len(sys.argv) > 3 else None

    def label(a):
        return "LP " if pair and a == pair else ""

    name = decode_str(eth_call(rpc, token, "0x06fdde03"))
    symbol = decode_str(eth_call(rpc, token, "0x95d89b41"))
    supply = int(eth_call(rpc, token, "0x18160ddd"), 16) / 1e18
    print(f"token: {name or '?'} ({symbol or '?'})  supply={supply:,.0f}")
    print(f"rpc:   {rpc}")

    logs = call(rpc, "eth_getLogs", [{"fromBlock": "0x0", "toBlock": "latest",
        "address": token, "topics": [TRANSFER_TOPIC]}]) or []
    print(f"transfer logs: {len(logs)}")
    if not logs:
        return

    ev = [{"blk": int(l["blockNumber"], 16),
           "frm": l["topics"][1][-40:], "to": l["topics"][2][-40:],
           "val": int(l.get("data", "0x0"), 16) / 1e18,
           "tx": l["transactionHash"]} for l in logs]
    ev.sort(key=lambda e: e["blk"])

    print("\n== MINT (from 0x0) ==")
    for e in ev:
        if e["frm"] == ZERO:
            print(f"  blk {e['blk']}  {e['val']:,.0f} -> {label(e['to'])}0x{e['to']}  tx={e['tx']}")

    in_v, out_v = collections.Counter(), collections.Counter()
    in_n, out_n = collections.Counter(), collections.Counter()
    first_in, last_out = {}, {}
    for e in ev:
        in_v[e["to"]] += e["val"]; in_n[e["to"]] += 1
        out_v[e["frm"]] += e["val"]; out_n[e["frm"]] += 1
        first_in.setdefault(e["to"], e["blk"]); last_out[e["frm"]] = e["blk"]

    print("\n== TOP RECEIVERS (by value in) ==")
    for a, v in sorted(in_v.items(), key=lambda x: -x[1])[:10]:
        print(f"  {label(a)}0x{a}  n={in_n[a]:<5} in={v:,.0f}")

    print("\n== TOP SENDERS (by value out) ==")
    for a, v in sorted(out_v.items(), key=lambda x: -x[1])[:10]:
        print(f"  {label(a)}0x{a}  n={out_n[a]:<5} out={v:,.0f}")

    min_vol = max(supply * 0.001, 1000) if supply > 0 else 0
    print(f"\n== ROUND-TRIP WALLETS (both directions, >= {min_vol:,.0f}) ==")
    rows = []
    for a in set(in_v) & set(out_v):
        if min(in_v[a], out_v[a]) >= min_vol:
            rows.append((a, in_v[a], out_v[a],
                         out_v[a] / in_v[a] if in_v[a] else 99.0,
                         first_in.get(a, 0), last_out.get(a, 0)))
    rows.sort(key=lambda r: -min(r[1], r[2]))
    for a, iv, ov, r, fb, lo in rows[:15]:
        print(f"  {label(a)}0x{a}  bought={iv:,.0f} sold={ov:,.0f} "
              f"ratio={r:.2f}  blk {fb}->{lo}")
    if not rows:
        print("  (none above threshold)")

    print("\n== NET POSITION (est. still held) ==")
    net = collections.Counter()
    for e in ev:
        net[e["to"]] += e["val"]; net[e["frm"]] -= e["val"]
    top_net = sorted(net.items(), key=lambda x: -x[1])[:12]
    for a, v in top_net:
        print(f"  {label(a)}0x{a}  net {v:>18,.0f}")

    print("\n== ON-CHAIN BALANCE CROSS-CHECK (top 3 net) ==")
    for a, v in top_net[:3]:
        try:
            bal = balance_of(rpc, token, "0x" + a)
            print(f"  {label(a)}0x{a}  log_net={v:,.0f}  chain_bal={bal:,.0f}")
        except Exception:
            print(f"  0x{a}  (balanceOf failed)")

    latest_hex = call(rpc, "eth_blockNumber", [])
    if latest_hex:
        latest = int(latest_hex, 16)
        picks = sorted({ev[0]["blk"], ev[len(ev) // 2]["blk"], ev[-1]["blk"], latest})
        anchors = {}
        for b in picks:
            h = call(rpc, "eth_getBlockByNumber", [hex(b), False])
            if h:
                anchors[b] = int(h["timestamp"], 16)
            time.sleep(0.3)
        if anchors:
            print("\n== TIME ANCHORS ==")
            for b, t in sorted(anchors.items()):
                print(f"  blk {b} = {datetime.datetime.utcfromtimestamp(t):%Y-%m-%d %H:%M} UTC")
        gap = latest - ev[-1]["blk"]
        print(f"\nlast transfer blk {ev[-1]['blk']} vs latest {latest} (gap {gap} blocks)")


if __name__ == "__main__":
    main()
