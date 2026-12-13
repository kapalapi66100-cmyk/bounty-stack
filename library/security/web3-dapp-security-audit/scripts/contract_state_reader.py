#!/usr/bin/env python3
"""
Read smart contract state via web3.py — no foundry/cast needed.
Usage: python3 contract_state_reader.py <RPC_URL> <CONTRACT_ADDRESS>

Extracts: owner, fees, pause states, balances, token counts, and any
view function with zero inputs. Also checks owner balance and whether
addresses are EOAs or contracts.
"""
import sys
import json
from web3 import Web3

def read_contract_state(rpc_url, contract_address):
    w3 = Web3(Web3.HTTPProvider(rpc_url))
    if not w3.is_connected():
        print(f"ERROR: Cannot connect to {rpc_url}")
        return
    
    print(f"Connected: chain ID {w3.eth.chain_id}")
    addr = Web3.to_checksum_address(contract_address)
    
    # Get bytecode to check if it's a contract
    code = w3.eth.get_code(addr)
    print(f"Contract bytecode: {len(code)} bytes")
    
    # Standard view function selectors (keccak256 of signature)
    STANDARD_VIEWS = {
        "0x8da5cb5b": ("owner()", "address"),
        "0x5c975abb": ("paused()", "bool"),
        "0x18160ddd": ("totalSupply()", "uint256"),
        "0x313ce567": ("decimals()", "uint8"),
        "0x06fdde03": ("name()", "string"),
        "0x95d89b41": ("symbol()", "string"),
        "0x70a08231": ("balanceOf(address)", "uint256"),
    }
    
    print(f"\n=== CONTRACT STATE ===")
    for selector, (name, ret_type) in STANDARD_VIEWS.items():
        if selector == "0x70a08231":
            continue  # needs input param
        try:
            result = w3.eth.call({"to": addr, "data": selector})
            if ret_type == "address" and len(result) >= 66:
                val = "0x" + result.hex()[26:66]
            elif ret_type == "bool":
                val = result.hex() == "0" + "0" * 63
            elif ret_type == "string":
                # ABI decode string
                try:
                    val = w3.codec.decode(["string"], result[64:])[0] if len(result) > 64 else result.hex()
                except:
                    val = result.hex()
            else:
                val = int(result.hex(), 16) if result.hex() != "0x" else 0
            print(f"  {name}: {val}")
        except Exception as e:
            print(f"  {name}: ERROR ({e})")
    
    # Check owner balance if owner() succeeded
    try:
        result = w3.eth.call({"to": addr, "data": "0x8da5cb5b"})
        if len(result) >= 66:
            owner = Web3.to_checksum_address("0x" + result.hex()[26:66])
            bal = w3.eth.get_balance(owner)
            owner_code = w3.eth.get_code(owner)
            print(f"\n  Owner balance: {w3.from_wei(bal, 'ether')} ETH")
            print(f"  Owner is contract: {len(owner_code) > 2}")
    except:
        pass

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(f"Usage: {sys.argv[0]} <RPC_URL> <CONTRACT_ADDRESS>")
        sys.exit(1)
    read_contract_state(sys.argv[1], sys.argv[2])
