---
name: search-index-oracle
description: 'Search index contains forbidden fields; substring oracle both directions leaks hidden data character by character. Covers index field audit, blind substring extraction proof on own records, field-level authorization in search.'
---

# SEARCH INDEX ORACLE

Source: https://kymu.dev/article/BlindOracle/
Paraphrased defensive checklist; own records only.

## Core idea
Indexes contain fields UI never shows. Substring matching over them with
observable result/count differential is a blind oracle extracting hidden
values character by character, prefix and suffix directions.

## Checklist
- Indexed vs displayed fields; search matches own record's hidden-field
  marker substring?
- Oracle quality: presence/count/timing differential, position
  sensitivity, rate limits.
- Cross-tenant scoping before or after matching? A/B own markers.
- Proof ceiling: extract own marker, count queries.
- Fix: index only searchable-by-design fields, field-level authorization
  before matching, exact-token matching for sensitive fields.
