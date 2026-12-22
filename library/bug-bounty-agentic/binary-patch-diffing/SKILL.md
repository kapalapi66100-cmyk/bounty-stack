---
name: binary-patch-diffing
description: 'Binary patch diffing — diff patched vs unpatched builds to locate the fixed bug, then use the patch as a map to sibling bugs in related apps/components sharing the code. Covers version acquisition, function-level diffing, patch-clue reading, and variant hunting with local proof.'
---

# BINARY PATCH DIFFING

Source: https://calif.io/research/the-great-glyph-grift — paraphrased
method below.

## Core idea

A security patch is a treasure map: it shows exactly where the bug was
and what invariant was missing. Diffing patched vs unpatched binaries
locates the fix; the same missing invariant usually exists in sibling
components, related apps, or other callers the patch did not touch.

## Checklist

1. **Acquire versions**: patched + immediately-prior unpatched build of
   the same component (app, library, firmware, font/parser engine).
2. **Function-level diff**: BinDiff/Diaphora/Ghidra version tracking;
   ignore compiler noise, focus on changed checks, bounds, sanitizers,
   new validation helpers and their callers.
3. **Read the patch as a clue**: what input class was unvalidated?
   Which length/count/type invariant was added? That invariant is your
   search pattern.
4. **Variant hunt**: grep/diff sibling apps and shared libraries for the
   same pattern without the fix; check other callers of the patched
   function and other formats reaching the same decoder.
5. **Proof**: local harness/replica crash or marker with minimized
   input; reachability from real surface. No exploit dev against
   production; report defect class + variant location.

## Severity / fix

Unpatched sibling of a known exploited bug: High/Critical. Fix: apply
the invariant everywhere the pattern occurs, audit related apps sharing
the component, add regression fuzz seeds from the original bug.
