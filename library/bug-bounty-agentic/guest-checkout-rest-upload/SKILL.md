---
name: guest-checkout-rest-upload
description: 'Guest-checkout REST upload: e-commerce extensions expose upload endpoints designed for pre-login checkout (order attributes, custom options, quote attachments) that accept base64 files without session/cart, extension allowlist, or filename sanitization, writing into web-executable media paths. Use on Magento/WooCommerce-style extension ecosystems.'
---

# GUEST CHECKOUT REST UPLOAD

Source: https://sansec.io/research/amasty-order-attributes-file-upload
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Inventory upload endpoints reachable as guest, including store/locale variants.
2. Check whether validation binds to an attribute/option that actually exists and to the caller's cart/session.
3. Test filename traversal and extension handling in your lab store.
4. Proof ceiling: your lab store, benign marker file, prove write and (in lab) execution. Never probe production stores.

## Fix direction
Require session/cart binding and attribute existence, allowlist extensions, randomize stored filenames outside webroot.
