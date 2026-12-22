---
name: hallucination-gate-hunt-orchestration
description: 'Hallucination-gate hunt orchestration: autonomous hunting where findings start as hallucinations and are promoted only through gates (PoC compiles, reproduces on a clean snapshot, proven exploitable not just crashing, triggered as a standard user), with negative results and blocking defences recorded so dead targets are not retried, plus ROI scoring for target choice. Use when running agent-driven hunts at scale.'
---

# HALLUCINATION GATE HUNT ORCHESTRATION

Source: https://blog.zsec.uk/bullyingllms/
(paraphrased; verified against the page 2026-12-23).

## Checklist
1. Define promotion gates before hunting: compile, clean-snapshot reproduction, exploitable proof, low-privilege trigger.
2. Record negative results and the defence that blocked each attempt in searchable memory.
3. Score targets by expected ROI; kill dead ends fast.
4. Proof ceiling: your lab/VMs and low-privilege accounts; the gates are the ceiling.

## Fix direction
Keep the gate discipline in the pipeline: no finding is reported from a single unverified agent claim.
