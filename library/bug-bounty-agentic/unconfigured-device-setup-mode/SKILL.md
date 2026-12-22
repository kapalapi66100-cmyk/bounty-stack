---
name: unconfigured-device-setup-mode
description: 'Unconfigured-device setup-mode hunt: devices never set up by their owner stay in setup mode forever, probing a fixed setup SSID with a crackable password and exposing local services with shared default credentials; 'not connected to WiFi' is the vulnerability. Use on IoT/consumer devices with setup flows.'
---

# UNCONFIGURED DEVICE SETUP MODE

Source: https://innerfirez.github.io/posts/the-secret-life-of-probe-requests/
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Wardrive probe requests for repeated setup/default SSIDs with a consistent vendor OUI (your own environment).
2. On your own unit, test setup-mode exposure: fixed SSID, weak/crackable password, shared default service credentials.
3. Proof ceiling: your device in an isolated RF lab only. Mapping or touching other people's units is outside the ceiling.

## Fix direction
Expire setup mode, use per-device unique credentials, and require physical interaction to re-enter setup.
