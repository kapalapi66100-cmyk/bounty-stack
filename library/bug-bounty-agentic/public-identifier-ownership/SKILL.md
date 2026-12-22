---
name: public-identifier-ownership
description: 'Public identifier as ownership proof: connected-device/vehicle/IoT platforms treat a publicly visible identifier (VIN, serial, MAC) as proof of ownership for association, and the lowest guest role then reads far more (embedded SIM IDs, license/service metadata, pending requests with GPS) than the UI suggests. Use on connected-device, vehicle, and IoT platforms.'
---

# PUBLIC IDENTIFIER OWNERSHIP

Source: https://decoder.cloud/2026/05/08/oh-myaudi/
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Test association using only a public identifier on your own device/account.
2. Audit everything the lowest role can read across derived endpoints (pending requests, telemetry, callbacks), not only the UI.
3. Check GraphQL introspection and field-level authorization for guest roles.
4. Proof ceiling: your account and your own device, associated voluntarily. Never associate someone else's identifier even if visible.

## Fix direction
Require proof of possession/control for association, scope guest roles field-by-field, disable introspection in production.
