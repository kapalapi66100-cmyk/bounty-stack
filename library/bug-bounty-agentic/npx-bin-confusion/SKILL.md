---
name: npx-bin-confusion
description: 'npx bin-vs-package confusion: npx assumes binary name equals package name; when the binary is missing from node_modules/.bin, global, and cache, npx fetches a same-named package from the public registry and executes it. Scoped packages exposing unscoped binaries are structurally exposed, especially in CI and AI-agent tool fetching. Use when auditing repos, docs, and agent configs referencing npx.'
---

# NPX BIN CONFUSION

Source: https://www.landh.tech//blog/20260521-npx-used-confusion-and-its-super-effective
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Extract `npx <bin>` references and bin/scripts fields from repos, bundles, docs, agent configs.
2. Check whether the unscoped name is claimed on the registry and in what context it executes (outside project root, CI, agent auto-fetch).
3. Proof ceiling: resolution evidence only (local simulation + unclaimed name). Do not publish a malicious package; a benign canary only if the program explicitly allows it, handed over/removed per program rules.

## Fix direction
Pin full package names with versions, use `npx --no` / local binaries in CI and agent tooling, claim or scope binary names.
