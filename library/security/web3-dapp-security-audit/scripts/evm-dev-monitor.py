#!/usr/bin/env python3
"""
EVM Dev Deploy Monitor — Multi-wallet, Multi-chain
Polls Blockscout API for new contract deployments by specified dev wallets.
Sends Telegram alert when new token detected.

Usage: python3 evm-dev-monitor.py
Config: Edit DEV_WALLETS, TG_BOT_TOKEN, TG_CHAT_ID, CHAIN_ID, BLOCKSCOUT_API
"""

import requests
import time
import json
import sys

# === CONFIG ===
DEV_WALLETS = [
    "0x3bfC05a8b9e48FdFd6A443657caC5D983B664a05",  # Example dev 1
    "0xD9eC2db5f3D1b236843925949fe5bd8a3836FCcB",  # Example dev 2
]
TG_BOT_TOKEN = "YOUR_BOT_TOKEN"
TG_CHAT_ID = "YOUR_CHAT_ID"
POLL_INTERVAL = 10  # seconds
CHAIN_ID = 4663  # Robinhood Chain
BLOCKSCOUT_API = "https://robinhoodchain.blockscout.com/api/v2"

# For Base chain: CHAIN_ID = 8453, BLOCKSCOUT_API = "https://base.blockscout.com/api/v2"
# For Ethereum: CHAIN_ID = 1, BLOCKSCOUT_API = "https://eth.blockscout.com/api/v2"

HEADERS = {"User-Agent": "Mozilla/5.0"}
seen_txs = set()
seen_contracts = set()


def get_dev_deployments(wallet, retries=3):
    """Fetch recent transactions where dev is sender (potential contract creations)."""
    url = f"{BLOCKSCOUT_API}/addresses/{wallet}/transactions?order=desc"
    for attempt in range(retries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            if r.status_code == 500:
                print(f"[WARN] 500 error for {wallet[:12]}... (attempt {attempt+1}/{retries})")
                time.sleep(2 * (attempt + 1))
                continue
            r.raise_for_status()
            return r.json().get("items", [])
        except Exception as e:
            print(f"[ERROR] Failed to fetch transactions for {wallet[:12]}...: {e}")
            if attempt < retries - 1:
                time.sleep(2 * (attempt + 1))
    return []


def get_token_info(address):
    """Get ERC-20 token info if the contract is a token."""
    try:
        r = requests.get(f"{BLOCKSCOUT_API}/tokens/{address}", headers=HEADERS, timeout=15)
        if r.status_code == 200:
            return r.json()
    except:
        pass
    return None


def get_contract_source(address):
    """Get contract source and name."""
    try:
        r = requests.get(f"{BLOCKSCOUT_API}/smart-contracts/{address}", headers=HEADERS, timeout=10)
        if r.status_code == 200:
            return r.json()
    except:
        pass
    return None


def find_new_contracts(deployments):
    """Find contract creation transactions."""
    new_contracts = []
    for tx in deployments:
        tx_hash = tx.get("hash", "")
        if tx_hash in seen_txs:
            continue
        seen_txs.add(tx_hash)
        created = tx.get("created_contract")
        if isinstance(created, dict) and created.get("hash"):
            addr = created["hash"]
            if addr not in seen_contracts:
                seen_contracts.add(addr)
                new_contracts.append(tx)
    return new_contracts


def send_telegram(text):
    """Send message to Telegram."""
    url = f"https://api.telegram.org/bot{TG_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": TG_CHAT_ID, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    try:
        r = requests.post(url, json=payload, timeout=10)
        if r.status_code == 200:
            print(f"[TG] Alert sent")
        else:
            print(f"[TG] Failed: {r.status_code}")
    except Exception as e:
        print(f"[TG] Error: {e}")


def format_alert(tx, token_info, contract_info, dev_wallet):
    """Format Telegram alert message."""
    msg = f"🚨 <b>TOKEN BARU DILUNCURKAN</b> 🚨\n\n"
    msg += f"👤 <b>Dev:</b> <code>{dev_wallet[:12]}...{dev_wallet[-6:]}</code>\n\n"

    if token_info:
        msg += f"🪙 <b>{token_info.get('name', '?')}</b> (${token_info.get('symbol', '?')})\n\n"
        msg += f"📋 <b>Kontrak:</b>\n<code>{token_info.get('address', '?')}</code>\n\n"
        if token_info.get('exchange_rate'):
            msg += f"💰 <b>Harga:</b> ${float(token_info['exchange_rate']):.8f}\n"
        if token_info.get('volume_24h'):
            msg += f"📊 <b>Volume 24h:</b> ${float(token_info['volume_24h']):,.0f}\n"
        msg += f"👥 <b>Holders:</b> {token_info.get('holders_count', '?')}\n"
    else:
        msg += f"📋 <b>TX:</b> <code>{tx.get('hash', '?')}</code>\n"
        msg += f"⛓️ <b>Block:</b> {tx.get('block', '?')}\n"

    if contract_info and contract_info.get('name'):
        msg += f"📛 <b>Contract:</b> {contract_info['name']}\n"

    msg += f"\n🔗 <a href=\"https://robinhoodchain.blockscout.com/tx/{tx.get('hash', '')}\">Blockscout</a>"
    return msg


def main():
    print(f"[START] Monitoring {len(DEV_WALLETS)} dev wallets:")
    for w in DEV_WALLETS:
        print(f"  - {w}")
    print(f"[START] Chain ID: {CHAIN_ID}")
    print(f"[START] Poll interval: {POLL_INTERVAL}s")

    # Load initial deployments
    for wallet in DEV_WALLETS:
        initial = get_dev_deployments(wallet)
        for tx in initial:
            seen_txs.add(tx.get("hash", ""))
            created = tx.get("created_contract")
            if isinstance(created, dict):
                seen_contracts.add(created.get("hash", ""))
        print(f"[START] {wallet[:12]}...: {len(initial)} existing txs loaded")
    print(f"[START] Total seen: {len(seen_txs)} txs\n")

    while True:
        try:
            for wallet in DEV_WALLETS:
                deployments = get_dev_deployments(wallet)
                new_contracts = find_new_contracts(deployments)

                for tx in new_contracts:
                    print(f"[NEW] {wallet[:12]}... TX: {tx.get('hash', '?')[:16]}...")
                    created = tx.get("created_contract")
                    contract_addr = created["hash"] if isinstance(created, dict) else None

                    token_info = get_token_info(contract_addr) if contract_addr else None
                    contract_info = get_contract_source(contract_addr) if contract_addr else None

                    alert = format_alert(tx, token_info, contract_info, wallet)
                    send_telegram(alert)

        except KeyboardInterrupt:
            print("\n[STOP] Interrupted by user")
            sys.exit(0)
        except Exception as e:
            print(f"[ERROR] {e}")

        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    main()
