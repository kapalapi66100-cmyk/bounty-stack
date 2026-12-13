#!/usr/bin/env python3
"""Dump verified source for EVM contracts, resolving one level of proxy.

Key: free key from https://etherscan.io/register (no KYC). Store it once:
    mkdir -p ~/.config/etherscan && printf '%s' "$KEY" > ~/.config/etherscan/api-key
    chmod 600 ~/.config/etherscan/api-key

Endpoint that works across chains (v2 multichain):
    https://api.etherscan.io/v2/api?chainid=<id>&module=contract&action=getsourcecode&address=0x..&apikey=..
Free tier covers `getsourcecode`; it does NOT cover `logs`/`proxy` on side chains —
use a public JSON-RPC (e.g. https://bsc-dataseed.binance.org) for eth_call/eth_getLogs.

Usage:
    python3 evm_source_dump.py --chain 56 --out ~/hunt/<target>/src \\
        --addr asBTC-Token=0x184b...25d6 --addr asBTC-Minting=0x8a3C...e6A

Writes <out>/<LABEL>__<ContractName>/ with the full source tree, plus _address.txt.
Prints one summary line per contract: label, name, files written, compiler, proxy/impl.
"""
import argparse, json, os, pathlib, sys, urllib.request

CFG = pathlib.Path(os.path.expanduser("~/.config/etherscan/api-key"))


def api_key(cli_value=None):
    if cli_value:
        return cli_value.strip()
    if CFG.exists():
        return CFG.read_text().strip()
    sys.exit(f"missing API key: write it to {CFG} (chmod 600) or pass --key")


def fetch_source(chain, addr, key):
    url = (f"https://api.etherscan.io/v2/api?chainid={chain}&module=contract"
           f"&action=getsourcecode&address={addr}&apikey={key}")
    req = urllib.request.Request(url, headers={"User-Agent": "curl/8"})
    payload = json.loads(urllib.request.urlopen(req, timeout=40).read().decode())
    if payload.get("status") != "1" or not payload.get("result"):
        raise RuntimeError(f"{payload.get('message')}: {payload.get('result')}")
    return payload["result"][0]


def write_tree(dest, raw):
    """Handle the three SourceCode shapes: {{json}}, {json}, flattened file."""
    dest.mkdir(parents=True, exist_ok=True)
    body = raw[1:-1] if raw.startswith("{{") and raw.endswith("}}") else raw
    if body.startswith("{"):
        try:
            sources = json.loads(body).get("sources") or {}
        except json.JSONDecodeError:
            sources = {}
        if sources:
            for path, entry in sources.items():
                fp = dest / path.replace(":", "_")
                fp.parent.mkdir(parents=True, exist_ok=True)
                fp.write_text(entry.get("content", ""))
            return len(sources)
    (dest / "flat.sol").write_text(body)
    return 1


def dump(chain, label, addr, out, key, depth=0):
    info = fetch_source(chain, addr, key)
    name = info.get("ContractName") or label
    dest = out / f"{label}__{name}"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "_address.txt").write_text(addr + "\n")
    n = write_tree(dest, info.get("SourceCode") or "")
    impl = (info.get("Implementation") or "").strip()
    print(f"{label:<24} {name:<28} files={n:<3} {info.get('CompilerVersion')} "
          f"proxy={info.get('Proxy') or 0} impl={impl or '-'}")
    if impl and impl != "0x" + "0" * 40 and depth == 0:
        # resolve ONE level: the implementation is what actually runs
        dump(chain, f"{label}-impl", impl, out, key, depth + 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chain", type=int, required=True, help="56 (BSC), 1, 8453, …")
    ap.add_argument("--out", required=True, help="output dir, e.g. ~/hunt/<target>/src")
    ap.add_argument("--addr", action="append", required=True, metavar="LABEL=0xADDR")
    ap.add_argument("--key", default=None)
    args = ap.parse_args()
    key = api_key(args.key)
    out = pathlib.Path(os.path.expanduser(args.out))
    for item in args.addr:
        label, _, addr = item.partition("=")
        if not addr.startswith("0x"):
            sys.exit(f"bad --addr {item!r}, expected LABEL=0xADDR")
        try:
            dump(args.chain, label, addr, out, key)
        except Exception as exc:            # one bad address is not fatal
            print(f"{label:<24} ERROR {exc}")


if __name__ == "__main__":
    main()
