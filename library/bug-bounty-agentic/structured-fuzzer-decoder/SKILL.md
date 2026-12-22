---
name: structured-fuzzer-decoder
description: 'Structured fuzzer for one decoder component — keep the file/container valid, mutate only fields the target decoder parses (lengths, counts, offsets, dimensions), with coverage/crash triage and minimization. Covers harness scoping, grammar-aware mutation, integer-overflow field hunting, and safe local-only execution.'
---

# STRUCTURED FUZZER — ONE DECODER

Source: https://remedio.io/blog/cve-2026-81983-integer-overflow-vulnerability-enables-out-of-bounds-write-in-adobe-acrobat/
Paraphrased method below.

## Core idea

Random fuzzing dies at the container parser. Structured fuzzing keeps
the container valid and mutates only the fields one decoder component
actually reads — lengths, counts, offsets, dimensions, enum values —
so executions reach deep parsing where integer overflows and OOB writes
live.

## Checklist

1. **Pick one component**: one codec/decoder/parser (image, PDF object,
   font, archive entry, protobuf message). Harness calls it directly,
   locally, with sanitizers (ASan/UBSan) where possible.
2. **Seed corpus**: minimal valid files exercising that component.
3. **Field-aware mutation**: parse the structure, mutate numeric fields
   toward boundaries (0, -1, 2^31-1, 2^32-1, count×size overflow pairs),
   keep checksums/lengths consistent where the format demands.
4. **Triage**: crash → minimize → check reachability from real product
   surface (upload, preview, thumbnail, import) → version scope.
5. **Proof ceiling**: local crash + minimized input + reachability
   argument. No exploit development against production; report the
   memory-safety defect class with the minimized sample per program rules.

## Severity / fix

OOB write in a widely-deployed decoder reachable by file open/upload:
High/Critical. Fix: checked arithmetic on count×size, bounds validation
before allocation/copy, fuzz in CI with the same structured harness.
