---
name: batch-api-result-referencing
description: 'Batch API result referencing: composition/batch APIs that let later requests reference fields from earlier responses can forward values the caller cannot read cross-origin (device-trust cookies echoed as machine IDs) into attacker-readable sinks, defeating trusted-device recovery. Use on Graph/batch/composition APIs and device-trust cookies.'
---

# BATCH API RESULT REFERENCING

Source: https://ysamm.com/uncategorized/2026/01/15/steal-dtsg-cookie.html
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Find batch/composition APIs with result-reference syntax; map which internal fields can be referenced.
2. Check long-lived device-trust cookies whose value or twin appears in any API parameter/response.
3. Proof ceiling: your app, page, and accounts; prove your account B's device value appears in account A's readable output. Stop before any recovery flow; never create synthetic identity documents.

## Fix direction
Forbid referencing non-public fields in batch composition, rotate device-trust values, and require fresh auth for recovery.
