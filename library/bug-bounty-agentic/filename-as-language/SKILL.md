---
name: filename-as-language
description: 'Filename-as-language: a 'filename' parameter is secretly a mini-language (extended filename syntax with outfile clauses, protocol schemes, filter expressions, raw-data wrapping), so file-open APIs become copy/SSRF/exfil primitives; unsanitized request lines in legacy drivers add header injection. Use on any API that opens files by user-supplied string, especially scientific/legacy parsers.'
---

# FILENAME AS LANGUAGE

Source: https://blog.doyensec.com/2026/05/19/cfitsio-weaponized-filenames.html
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Inventory drivers/schemes/clauses the filename parser recognizes (copy-out, http/ftp/root schemes, filters).
2. Test copy-to-own-path and callback-to-own-listener with canary files in your lab.
3. Check for newline/header injection in legacy HTTP drivers; metadata endpoints often require a special header.
4. Proof ceiling: your playground/lab or own service with canary files. Never fetch real metadata tokens.

## Fix direction
Treat filename parameters as code: allowlist plain paths, disable extended syntax and remote drivers for untrusted input.
