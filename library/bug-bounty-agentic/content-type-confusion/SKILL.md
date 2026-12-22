---
name: content-type-confusion
description: 'Content-Type confusion / parser-branch mismatch: middleware branches on Content-Type (multipart file parser vs JSON body parser) but a downstream file handler trusts server-populated fields (req.body.files, filepath) without re-checking the branch, so a JSON body can override the trusted file object and point it at local files. Checklist: map parser branches, find handlers that skip the content-type guard their siblings have, own-instance proof with marker file, negative controls. Use on webhook/form/upload endpoints, workflow automation, and any req.body-style shared object.'
---

# CONTENT-TYPE CONFUSION — PARSER-BRANCH MISMATCH

Source: https://www.cyera.com/research/ni8mare-unauthenticated-remote-code-execution-in-n8n-cve-2026-21858
(Ni8mare, CVE-2026-21858, CVSS 10.0 in n8n; paraphrased).

## Pattern
- Middleware picks a parser by `Content-Type`: multipart -> file parser
  populates trusted fields (`req.body.files` with server-chosen temp
  `filepath`); other types -> body parser stores decoded JSON in the same
  object, so the caller can supply `files` themselves.
- A sibling handler verifies multipart before touching files; the vulnerable
  one does not. The guard's absence in one branch is the bug.
- Impact chain: controlled `filepath` -> arbitrary local file read into the
  workflow -> session secret + user DB on disk -> forged admin session.

## Checklist
1. Inventory every endpoint sharing the body object; note which parser each
   content type triggers and which fields each parser is trusted to set.
2. For each file handler, check for an explicit content-type guard. Diff
   siblings: one guarded, one not = candidate.
3. Own instance only: send JSON body overriding the file object, point
   `filepath` at a marker file you planted. Read-back of the marker = proof.
4. Negative controls: same request with multipart (normal upload works),
   JSON without the override (error), guarded sibling endpoint (rejects).
5. Proof ceiling: marker-file read on your instance. Do not read real
   secrets, databases, or other tenants' files on a live target; stop at
   demonstrating the override reaches a file you control.

## Fix direction
Re-check content type in the handler, keep parser output in separate
namespaces the body parser cannot write, validate resolved paths stay in
the upload temp dir.

Cross-reference: **upload-interpreter-delegate**, **check-then-reparse**.
