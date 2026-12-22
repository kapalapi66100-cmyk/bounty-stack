---
name: device-key-ownership-ble
description: 'Cloud endpoint decrypts device keys without ownership check; BLE characteristics writable without pairing. Covers IoT device-key custody, BLE GATT permission audit, own-device proof.'
---

# DEVICE KEY OWNERSHIP + BLE

Source: https://boschko.ca/g1-ble-rce/
Paraphrased defensive checklist; own devices only.

## Checklist
- Cloud endpoints decrypting/returning device keys or pairing secrets:
  ownership predicate per device serial/ID? A/B own devices; never
  extract real users' keys.
- BLE GATT characteristics readable/writable without pairing/bonding;
  which trigger config/OTA/unlock/provisioning? Benign marker writes.
- Chain: cloud key leak + unauthenticated BLE write = device takeover.
  Prove each link separately on own hardware.
- Fix: ownership check on device-key operations, bonded pairing for
  sensitive characteristics, per-device keys, revoke on transfer.
