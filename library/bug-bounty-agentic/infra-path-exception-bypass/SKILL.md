---
name: infra-path-exception-bypass
description: 'Infrastructure path exception bypass: edge/WAF rules exempt paths like /.well-known/acme-challenge/* for validation, but the exemption is not bound to the right token/host, so requests traverse from the exempt path to application routes with no WAF evaluation. Use on CDN/WAF-fronted targets with well-known, health-check, or webhook exemptions.'
---

# INFRA PATH EXCEPTION BYPASS

Source: https://fearsoff.org/research/cloudflare-acme
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. List exemption paths: ACME, health checks, webhooks, .well-known/*, verification files.
2. Test whether the exemption checks the token/host binding or merely the path prefix (your own domain/zone only).
3. From the exempt path, test traversal/normalization variants toward app routes (../, ..;/, encoded) against your own origin.
4. Proof ceiling: your domain + origin + WAF rule; block-all rule, compare normal path vs exempt path responses. Never probe another host's exemption.

## Fix direction
Bind exemptions to the exact challenge token and hostname, normalize paths before rule evaluation, and re-evaluate WAF after traversal resolution.
