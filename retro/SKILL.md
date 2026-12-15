---
name: retro
description: Review a coding session to recommend durable improvements to agent guidance, tools and deterministic quality gates.
license: MIT
metadata:
  author: Matt Pocock; adapted by Ariel Oliveira
  version: "0.1.0"
---

# Engineering Retrospective

Adapted from [Matt Pocock's retro skill](https://github.com/mattpocock/skills/tree/665a2d04a818b88e57e5f535f958794134857c25/skills/engineering/retro).

Use when explicitly reviewing a coding session to prevent recurring friction. For an active incident or a formal Adaptive recovery-learning lifecycle, use the existing investigation capability and its authoritative workflow instead.

## Workflow

1. Reconstruct the session from available evidence: mistakes, repeated tool calls, missed context, review findings and actual outcomes. Distinguish observed causes from hypotheses.
2. Inspect existing guidance, CI, check commands, tests, documentation pointers and environment capabilities. Prefer fixing a broken or unwired existing check to inventing another.
3. Route each improvement to its smallest correct layer. Mechanical rules belong in deterministic lint, tests or CI where feasible; judgment calls belong in concise repository standards; routing and execution guarantees belong to their authoritative runtime. Avoid duplicating instructions across skills.
4. Identify unnecessary instructions, repeated exploration and missing navigation pointers. Recommend only changes with an evidence-backed benefit; distinguish one-off local facts from reusable lessons.
5. Present a prioritized, bounded proposal with evidence, destination, expected effect, verification method and owner. Do not alter shared guidance, install tools, publish, or trigger orchestration without separate applicable authority.

## Completion

Return concrete, verifiable recommendations or an explicit no-change conclusion. Report what was inspected and what remains unknown. A retrospective does not certify that recommendations have been implemented.
