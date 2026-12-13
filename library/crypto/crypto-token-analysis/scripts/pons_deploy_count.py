#!/usr/bin/env python3
"""Count how many tokens a wallet launched on Pons V2 (Robinhood Chain, 4663).

Usage:
    python3 pons_deploy_count.py 0x<deployer> [--start 27027321] [--rpc URL]

Why this exists: a naive full-range eth_getLogs silently loses chunks. The public RPC caps
results at 10,000 logs per query and throttles per-IP by method cost, so a scan that "returns
0" can mean "the chunk failed and nobody noticed". This script refuses to print a number
unless every block from --start to head was actually covered.

Exit codes: 0 = verified count, 2 = coverage incomplete (count unknown, do NOT report a number).
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request

DEFAULT_RPC = "https://rpc.mainnet.chain.robinhood.com"
FACTORY = "0x7eD598BcEf8bd9Edd8C97A195C6d13f40801EC7e"
FIRST_PONS_LAUNCH = 27_027_321  # blocks below this legitimately have zero launches
LAUNCH_TOPIC0 = "0x8d4aad4953d0ca700d468f3753aa14432d1b35b43ec6409f051fb6aa43a89607"
MAX_SPAN = 9_000_000  # stay under the public node's 10M-block span cap


def make_rpc(url, retries=6):
    def rpc(method, params):
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
        last = None
        for attempt in range(retries):
            req = urllib.request.Request(
                url, data=body,
                headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"},
            )
            try:
                payload = json.loads(urllib.request.urlopen(req, timeout=90).read())
                if "error" in payload:
                    raise RuntimeError(payload["error"])
                return payload["result"]
            except urllib.error.HTTPError as exc:
                last = exc
                if exc.code in (429, 502, 503):
                    time.sleep(3 * (attempt + 1))
                    continue
                raise
            except (urllib.error.URLError, TimeoutError) as exc:
                last = exc
                time.sleep(2 * (attempt + 1))
        raise RuntimeError(f"rpc failed after {retries} attempts: {last}")
    return rpc


def scan_range(rpc, deployer_topic, lo, hi, covered):
    """Return launch logs in [lo, hi]. Bisect on the result cap; never drop a range silently."""
    try:
        logs = rpc("eth_getLogs", [{
            "address": FACTORY,
            "fromBlock": hex(lo),
            "toBlock": hex(hi),
            "topics": [LAUNCH_TOPIC0, None, None, deployer_topic],
        }])
        covered.append((lo, hi, True))
        return logs
    except RuntimeError as exc:
        msg = str(exc)
        if hi > lo and "exceeds limit" in msg:
            mid = (lo + hi) // 2
            return (scan_range(rpc, deployer_topic, lo, mid, covered)
                    + scan_range(rpc, deployer_topic, mid + 1, hi, covered))
        covered.append((lo, hi, False))
        print(f"  !! uncovered {lo:,}-{hi:,}: {msg[:90]}", file=sys.stderr)
        return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("deployer")
    ap.add_argument("--start", type=int, default=FIRST_PONS_LAUNCH)
    ap.add_argument("--rpc", default=DEFAULT_RPC)
    args = ap.parse_args()

    deployer = args.deployer.lower()
    if not (deployer.startswith("0x") and len(deployer) == 42):
        sys.exit(f"not an EVM address: {args.deployer}")

    rpc = make_rpc(args.rpc)
    head = int(rpc("eth_blockNumber", []), 16)
    topic = "0x" + deployer[2:].rjust(64, "0")

    print(f"factory  {FACTORY}")
    print(f"deployer {deployer}")
    print(f"range    {args.start:,} -> {head:,}")

    covered, launches = [], []
    start = args.start
    while start <= head:
        end = min(start + MAX_SPAN - 1, head)
        launches += scan_range(rpc, topic, start, end, covered)
        print(f"  {start:,}-{end:,} -> ok")
        start = end + 1
        time.sleep(0.3)

    gaps = [(lo, hi) for lo, hi, ok in covered if not ok]
    if gaps:
        print(f"\nCOVERAGE INCOMPLETE — {len(gaps)} range(s) unverified", file=sys.stderr)
        for lo, hi in gaps:
            print(f"  {lo:,}-{hi:,}", file=sys.stderr)
        print("Deploy count is UNKNOWN, not small. Re-run those ranges before answering.", file=sys.stderr)
        sys.exit(2)

    print(f"\nverified coverage: {args.start:,} -> {head:,} (no gaps)")
    print(f"launches: {len(launches)}")
    for log in launches:
        print(f"  block {int(log['blockNumber'], 16):,}  token 0x{log['topics'][1][-40:]}  tx {log['transactionHash'][:20]}…")


if __name__ == "__main__":
    main()
