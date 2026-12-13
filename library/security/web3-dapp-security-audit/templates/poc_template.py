#!/usr/bin/env python3
"""
Web3 dApp Security Audit PoC Template
======================================

Template for creating proof-of-concept exploits for Web3 dApp vulnerabilities.
Replace placeholders with actual target data.

Usage:
1. Fill in TARGET_* variables
2. Run: python3 poc_template.py
"""

import requests
import json
from datetime import datetime

class Web3DappAudit:
    def __init__(self):
        # REPLACE THESE WITH ACTUAL TARGET DATA
        self.privy_app_id = "TARGET_PRIVY_APP_ID"
        self.target_wallet = "0xTARGET_WALLET_ADDRESS"
        self.backend_url = "https://api.target.com"
        self.privy_api = "https://auth.privy.io"
        
    def check_privy_config(self):
        """Check Privy app configuration (unauthenticated)"""
        print("[*] Checking Privy configuration...")
        
        headers = {"privy-app-id": self.privy_app_id}
        response = requests.get(
            f"{self.privy_api}/api/v1/apps/{self.privy_app_id}",
            headers=headers
        )
        
        if response.status_code == 200:
            config = response.json()
            print(f"[+] App Name: {config.get('name')}")
            print(f"[+] CAPTCHA: {config.get('captcha_enabled')}")
            print(f"[+] MFA: {config.get('mfa_methods')}")
            print(f"[+] Account Merge: {config.get('merge_accounts_by_email')}")
            print(f"[+] WalletConnect ID: {config.get('wallet_connect_cloud_project_id')}")
            return config
        else:
            print(f"[-] Failed: {response.status_code}")
            return None
    
    def check_wallet_exists(self):
        """Check if wallet exists in Privy system"""
        print("[*] Checking wallet registration...")
        
        headers = {"privy-app-id": self.privy_app_id}
        response = requests.get(
            f"{self.privy_api}/api/v1/apps/{self.privy_app_id}/wallets/{self.target_wallet}",
            headers=headers
        )
        
        if response.status_code == 405:
            print(f"[+] Wallet EXISTS in Privy system")
            return True
        elif response.status_code == 404:
            print(f"[-] Wallet not found")
            return False
        else:
            print(f"[?] Unexpected: {response.status_code}")
            return None
    
    def check_export_endpoint(self):
        """Check if wallet export endpoint exists"""
        print("[*] Checking export endpoint...")
        
        headers = {"privy-app-id": self.privy_app_id}
        response = requests.get(
            f"{self.privy_api}/api/v1/apps/{self.privy_app_id}/wallets/export",
            headers=headers
        )
        
        if response.status_code == 401:
            print(f"[+] Export endpoint EXISTS (needs auth)")
            return True
        elif response.status_code == 404:
            print(f"[-] Export endpoint not found")
            return False
        else:
            print(f"[?] Unexpected: {response.status_code}")
            return None
    
    def enumerate_backend(self):
        """Enumerate backend API endpoints"""
        print("[*] Enumerating backend endpoints...")
        
        endpoints = [
            "/api/user/wallet", "/api/user/keys", "/api/user/token",
            "/api/user/auth", "/api/user/session", "/api/wallet",
            "/api/keys", "/health"
        ]
        
        found = []
        for endpoint in endpoints:
            response = requests.get(f"{self.backend_url}{endpoint}")
            if response.status_code != 404:
                found.append((endpoint, response.status_code))
                print(f"  [+] {endpoint} -> {response.status_code}")
        
        return found
    
    def generate_report(self, config, wallet_exists, export_exists, endpoints):
        """Generate vulnerability report"""
        print("\n" + "=" * 60)
        print("VULNERABILITY REPORT")
        print("=" * 60)
        
        vulns = []
        
        if config:
            if not config.get('captcha_enabled'):
                vulns.append(("No CAPTCHA", "HIGH"))
            if not config.get('mfa_methods'):
                vulns.append(("No MFA", "HIGH"))
            if config.get('merge_accounts_by_email'):
                vulns.append(("Account Merge Enabled", "CRITICAL"))
        
        if wallet_exists:
            vulns.append(("Wallet Registered in Privy", "MEDIUM"))
        
        if export_exists:
            vulns.append(("Export Endpoint Exists", "HIGH"))
        
        for endpoint, code in endpoints:
            if code in [400, 401, 405]:
                vulns.append((f"Endpoint Exists: {endpoint}", "MEDIUM"))
        
        for vuln, severity in vulns:
            print(f"  [{severity}] {vuln}")
        
        return vulns
    
    def run(self):
        """Run full audit"""
        print("=" * 60)
        print("WEB3 DAPP SECURITY AUDIT")
        print("=" * 60)
        print(f"Target: {self.backend_url}")
        print(f"Privy App ID: {self.privy_app_id}")
        print("")
        
        config = self.check_privy_config()
        wallet_exists = self.check_wallet_exists()
        export_exists = self.check_export_endpoint()
        endpoints = self.enumerate_backend()
        
        self.generate_report(config, wallet_exists, export_exists, endpoints)

if __name__ == "__main__":
    audit = Web3DappAudit()
    audit.run()
