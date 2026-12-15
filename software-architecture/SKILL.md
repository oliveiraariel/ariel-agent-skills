---
name: software-architecture
description: Design software boundaries, interfaces, seams, data flow, and trade-offs that fit the existing project rather than a preferred stack.
license: MIT
metadata:
  author: oliveiraariel
  version: "0.3.3"
---

# Software Architecture

Prefer deep modules: small stable interfaces hiding meaningful implementation complexity. Architecture should reduce coordination cost, not maximize layers.

When an architecture-style or pattern selection is material, consult [the pattern decision guide](references/pattern-decision-guide.md). Establish domain constraints, measurable quality attributes and existing architecture first. Compare realistic alternatives with operational costs; do not force a named pattern without evidence. This guide may also support the upstream `grilling` and `grill-with-docs` interviews, but approved architecture remains owned by the project's architecture process.

## Workflow

1. Start from the specification, domain invariants, and existing architecture.
2. Identify responsibilities, boundaries, dependency direction, state ownership, integration points, trust boundaries, and recovery ownership.
3. Define seams that are testable through public interfaces.
4. For producer/consumer integrations, define the event/API contract explicitly: identifiers, required/optional fields, lifecycle semantics, compatibility behavior, and contract/version ownership.
5. Separate transient transport from persistent source of truth. Operational state that must survive refresh/restart requires a canonical durable store or a reconstructable append-only history; in-memory state and disposable `/tmp` artifacts are not sufficient by themselves.
6. Compare realistic alternatives and record the trade-off that selects one.
7. Preserve established architecture unless evidence shows it blocks the requirement; avoid rewrite reflexes.
8. Record material decisions in the project's existing ADR/architecture mechanism. When a documentation catalog is in scope, keep architecture, API/event schemas, deployment/recovery and security boundaries linked to the approved SRS/rules through `documentation-governance`; do not present design choices as product approval.

## Learned operating invariants

- Producer and consumer event vocabularies must evolve together. Add contract tests or a shared/versioned schema so a newly emitted event cannot be silently dropped by the consumer.
- Correlation identifiers are part of the architecture, not incidental logging. Preserve orchestration, work, execution/run/session, attempt, and model correlation across process boundaries when the use case requires recovery or observability.
- Distinguish logical domain/UI entities from storage/event projection keys. Renaming a Work Unit card to “Agent” does not create an agent identity; model the real identity if the product promises it.
- Define authoritative state and reconstruction rules so refresh, browser reopen, or service restart does not lose durable history.
- Observability must remain a safe projection: enough metadata for diagnosis and learning without leaking raw prompts, secrets, credentials, or unnecessary sensitive payloads.

## Recovery and liveness identity

For recoverable orchestration, model these as separate facts rather than one generic "running" state:

- controller/launcher liveness;
- worker/execution liveness;
- Work Unit progress/semantic state.

When a system must suppress duplicate recovery, correlate orchestration id, Work Unit id, execution/external id, worker/session identity, lease, and heartbeat. A process PID or controller heartbeat by itself is not a sufficient worker lease.

Recovery/observability event vocabularies are public contracts between producer and consumers. New lifecycle events such as recovered-worker, recovery-analysis, pause, or learning events must be accepted/versioned across the event boundary before deployment; an observer must not crash merely because the producer emitted a legitimate recovery event.

Architecture and cross-boundary contract decisions are high-responsibility work; prefer a strong reasoning tier when model routing is available.

## Interface depth and improvement candidates

Prefer interfaces that hide meaningful complexity behind a small, stable contract. Consider injecting external dependencies and returning explicit results rather than hiding effects; respect the domain and runtime rather than applying these as absolute rules. When proposing refactors, identify observed friction, compare plausible designs and explain which changes reduce the number of places a future change must touch. Keep refactoring proposals separate from authorized implementation.

## Completion gate

Architecture is ready when implementers know the owning module, public/versioned contracts, dependency direction, state/data flow, persistence/recovery authority, test seams, correlation semantics where required, and the risks accepted by the decision.
