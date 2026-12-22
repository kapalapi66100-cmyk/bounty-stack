---
name: codebase-slicing-hypothesis
description: 'Codebase slicing per hypothesis + triage clusters + dynamic harness — slice a large codebase into hypothesis-sized pieces for agent review, cluster findings by root cause, and confirm with a dynamic harness before reporting. Covers slicing strategy, cluster triage, and proof discipline for AI-assisted code audit.'
---

# CODEBASE SLICING PER HYPOTHESIS

Source: https://blog.quarkslab.com/from-ai-agents-to-rce-building-a-vulnerability-research-workflow.html
Paraphrased method below.

## Core idea

Agents drown in whole-codebase context. Slice the code by **hypothesis**
(one bug class, one data flow, one component boundary per slice), review
each slice independently, cluster the raw findings by root cause, then
confirm survivors with a dynamic harness. Volume comes from slicing;
credibility comes from the harness.

## Workflow

1. **Hypotheses first**: list bug classes × entry points (parser X
   length handling, auth boundary Y, deserialization Z). Each becomes a
   slice with its own file/function set and question.
2. **Slice construction**: call-graph/data-flow neighbourhood of the
   entry point, trimmed to what the hypothesis needs; include callers
   that supply attacker-controlled input and callees that sink it.
3. **Independent review per slice**: agent answers only its hypothesis
   with evidence pointers (file:line, data flow), labelled
   proven-candidate / plausible / dead.
4. **Triage clusters**: group findings by root cause; duplicates and
   same-invariant siblings collapse into one reportable unit; rank by
   reachability × impact, kill clusters with no attacker path.
5. **Dynamic harness**: build/run the component, feed the candidate
   input, observe crash/state delta with sanitizers where applicable.
   No harness confirmation = candidate, not finding (see
   agent-role-proof-gate).
6. **Variant loop**: confirmed root cause becomes a new hypothesis;
   slice sibling components for the same invariant.

## Rules

- Slices are disposable; evidence files are not. Keep exact inputs,
  harness commands, and outputs per confirmed finding.
- Never report cluster volume as impact; one proven root cause beats
  fifty plausible ones.
