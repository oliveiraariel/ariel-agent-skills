---
name: execution-efficiency
description: Reduce avoidable context, tool, and model costs in engineering work without weakening correctness, authority, or evidence gates.
license: MIT
metadata:
  author: oliveiraariel
  version: "0.1.0"
---

# Execution Efficiency

Use when the user requests lower token/cost consumption, or when the work is large enough that repeated inspection and context growth materially affect delivery. This is a task-level policy for economical engineering, not a worker scheduler or a replacement for testing, security, review, recovery or handoff.

## Establish the budget

Identify the required outcome and mandatory verification first. Use actual context, quota, cost or runtime telemetry when exposed; otherwise identify qualitative pressure without inventing token counts, cache behavior, prices or thresholds. Record a limit only if the user or runtime actually sets one. Prioritize the largest avoidable source of repeated work.

## Minimize repeated information transfer

- Discover relevant files and symbols through indexes, path listings, diffs and targeted searches. Read the whole artifact when its contract, control flow or surrounding context is necessary.
- Reuse previously inspected content only if its source and relevant revision still match. Re-read when the state is mutable, evidence is incomplete or a downstream decision requires confirmation.
- Prefer stable references to large unchanged artifacts. Keep compact notes of resolved decisions, rejected hypotheses and next evidence needs. Send only relevant slices to delegated workers and give independent reviewers enough authority/context to perform real review.
- Capture large diagnostic outputs in an authorized, access-controlled artifact when supported. Extract failure identity, causal context, totals, exit status and relevant diagnostics, retaining a pointer to the complete evidence. Do not truncate away failing cases or expose secrets.
- Use semantic browser observations for structural behavior when sufficient. Obtain actual visual evidence for rendering, layout and other appearance-sensitive acceptance.

## Choose economical execution

Use simple deterministic tooling for mechanical checks; delegate only if parallelism, isolation or independent judgment materially benefits the work. Prefer the least costly available model tier that can reliably meet the role's acceptance contract. Do not choose a model by a hard-coded vendor list, override Adaptive routing, or reduce high-consequence reasoning/review requirements to save tokens.

When an equivalent tool failure repeats, inspect the underlying state and change a relevant premise before trying again. Distinguish still-running, unavailable, rejected and failed operations. Obey the existing recovery and retry budget; do not redispatch recoverable work or substitute an unverified result.

## Context transition

If the active context no longer supports reliable work, or a genuine budget limit is imminent, use the existing project-handoff convention before an authorized transition. Preserve the active run identifiers and pending obligations. Do not clear context or terminate a worker simply because of elapsed time or a guessed cache limit. Resume from authoritative state, not from an unverified summary.

## Completion

Deliver the requested outcome and required evidence, not merely a shorter conversation. Report material cost/context observations only when measured; distinguish estimates and qualitative improvements from measured savings. Disclose any checks not run and why; a required gate cannot be waived by this skill.
