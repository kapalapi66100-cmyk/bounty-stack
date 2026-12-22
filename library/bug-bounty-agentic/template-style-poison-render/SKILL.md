---
name: template-style-poison-render
description: 'Template style property pointing at log/report files, later evaluated — two-stage poison then render. Covers style/template property audit, file-path values in design settings, stored poison plus privileged render trigger, own-store proof.'
---

# TEMPLATE STYLE POISON-THEN-RENDER

Source: https://sansec.io/research/stylesmuggler
Paraphrased defensive checklist; own store/instance, benign markers.

## Core idea
A template/design style property accepts a value later treated as a file
path (log/report/template file) and evaluated/rendered. Stage 1: poison
the stored property. Stage 2: privileged render (admin preview, report,
email) evaluates it.

## Checklist
- Style/theme/template properties writable by lower roles or via
  import/API; which values become file paths or template source later?
- Path traversal / absolute path acceptance; log/report files reachable?
- Render triggers: who renders, what context, what privileges?
- Proof: own instance, benign marker in poisoned property, render shows
  marker evaluated; negative control plain value inert.
- Fix: allowlist style values, never evaluate stored properties, sandbox
  render, separate design data from code/file paths.
