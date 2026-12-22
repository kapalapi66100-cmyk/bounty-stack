---
name: internal-task-type-oracle
description: 'Internal API oracle and task-type abuse: debug/discovery endpoints leak internal schemas and client IDs, workflow engines accept internal task/step types whose parameters choose the backend RPC called with production identity, patches close the old endpoint name while counterparts stay live, and query filter comparisons become an oracle to reconstruct other tenants' UUIDs character by character. Use on workflow/automation products and large cloud APIs.'
---

# INTERNAL TASK TYPE ORACLE

Source: https://brutecat.com/articles/google-cloud-rce/
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Hunt discovery/debug endpoints as schema oracles (proto definitions, quota/client listings).
2. Enumerate task/step types a normal user can configure; look for internal types taking server/service/method parameters.
3. After a patch, test counterpart endpoint names, not only the reported one.
4. Test filter comparison operators as an identifier-extraction oracle on your own resources.
5. Proof ceiling: your project/account, benign RPC (e.g. list services), stop before touching another tenant's data.

## Fix direction
Remove debug endpoints from user-facing APIs, allowlist task types per tenant, authorize on resource ownership not URL project, rate-limit filter oracles.
