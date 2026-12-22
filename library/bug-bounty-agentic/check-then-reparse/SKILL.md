---
name: check-then-reparse
description: 'Check-then-reparse injection — a value is validated, then serialized without escaping and parsed again downstream, so embedded delimiters/directives survive the check and inject into the second parse. Covers serialization boundary hunting, directive/config injection, and differential proof.'
---

# CHECK-THEN-REPARSE INJECTION

Source: https://blog.viettelcybersecurity.com/sharepoint_cve-2026-65660/
Paraphrased method below.

## Core idea

Validation happens on the structured value; then the value is serialized
into a string (config, directive list, query, template, header block)
without escaping, and a downstream parser re-reads that string. Delimiters
or directive syntax inside the value — harmless during the check — become
structure in the second parse: injected directives, extra fields, config
override.

## Checklist

1. **Find serialize→reparse boundaries**: value checked → joined into
   string → parsed by another component (search query builders, config
   generators, email/header assembly, XML/JSON built by concatenation,
   directive-based parsers, log/CSV re-ingestion).
2. **Delimiter inventory**: what separates fields/directives in the
   serialized form (`;`, newline, `&`, quotes, brackets, comment markers)?
   Does validation reject them, or only check type/length/allowlist of
   the whole value?
3. **Injection proof (own data)**: benign marker directive/field that
   only takes effect if re-parsed as structure (extra filter, changed
   sort, marker header). Negative control: same value with delimiter
   escaped/removed = inert.
4. **Second-order reach**: stored values re-parsed later (admin view,
   export/import, sync jobs) upgrade persistence and audience.
5. **Sibling sweep**: every field flowing into the same serializer;
   every serializer feeding the same parser.

## Severity / fix

Directive injection reaching auth/config/query semantics: High.
Fix: escape at serialization, use structured APIs instead of string
building, validate after serialization round-trip, allowlist characters
per field.
