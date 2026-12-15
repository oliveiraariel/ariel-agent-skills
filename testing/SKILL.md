---
name: testing
description: Design and execute risk-based software verification with reproducible evidence, appropriate test layers, and regression protection.
license: MIT
metadata:
  author: oliveiraariel
  version: "0.4.2"
---

# Testing

Choose the cheapest test layer that can reliably detect the failure being guarded against.

## Workflow

1. Derive test obligations from acceptance criteria, invariants, prior defects, trust boundaries, failure cost, and operational incidents.
2. Use red-green-refactor when a deterministic seam exists and the loop improves design or defect isolation; do not force it for every task.
3. Cover behavior at the appropriate mix of unit, integration, contract, end-to-end, static, and manual verification.
4. Exercise important boundaries: invalid input, empty state, concurrency/retry, permissions, error recovery, migration/compatibility, content extremes, process restart, and persistence/reconstruction when relevant.
5. Make failures reproducible and assertions diagnostic.
6. Record what was actually run and what remains unverified, linking important test IDs and run evidence to the approved requirement and rule IDs in the project's documentation manifest/traceability mechanism. A written test plan is not evidence of execution.

## Default verification cadence (cross-project rule)

- During implementation run the **cheapest causal regression and directly affected checks**. Do not run the complete test suite at every Work Unit or after non-code observations.
- Run the **project-required** full/integration gates at final source state (normally once at integration), plus any risk-triggered checks for security, finance, persistence, schema, concurrency or external contracts. Never downgrade a mandatory gate.
- Reuse earlier `PASS` only if source/WIP fingerprint, command, tools, dependencies, configuration, environment and covered criteria are equivalent. Mark as `REUSED` with the original evidence reference; do not claim that the test ran again.
- For a `RETURNED` caused by packaging/result reconciliation, inspect the exact authoritative `reason` and existing manifest/ZIP before repeating tests. Run only the affected checks unless the source/package changed.
- In read-only verification, avoid shell commands that create and automatically delete temporary directories; do not use destructive cleanup as an audit prerequisite. For test jobs, keep scratch operations isolated and within tool permissions.
- Report a short evidence ledger with `PASS`, `FAIL`, `REUSED`, `NOT_RUN`; avoid repeating full test transcripts or the same completion footer in multiple summaries.

## Evidence and failure classification

- Treat a red suite as evidence of a problem, not automatic proof of a production defect. Classify each failure as production code, test/fixture/double, environment/tooling, runtime/transport, or unresolved before changing the implementation.
- When the objective is to add coverage, make the delta auditable. Prefer exact test method names plus before/after test/assertion counts when meaningful. If no count changes because an existing test already covers the obligation, identify that test and the assertion/expectation that proves it.
- A passing subset does not waive missing requested scenarios. Map material acceptance criteria to tests/evidence and keep uncovered items explicit.
- Repair the test environment before drawing conclusions from a runner that cannot start. Prefer project-local tools/dependencies over assuming global `PATH` state.
- When a production defect is confirmed, add the smallest regression test that reproduces the causal behavior rather than merely increasing aggregate test count.

## Learned regression obligations

When the affected system is asynchronous, multiagent, event-driven, or stateful, explicitly consider tests for:

- wait timeouts as intermediate states rather than immediate task failure;
- recovery/reconciliation before redispatch and duplicate-worker prevention;
- delayed asynchronous completion and result recovery;
- `REPLAN_REQUIRED` continuing into a valid replanned frontier instead of silently terminating;
- review -> remediation -> re-review loops and stale review invalidation when HEAD changes;
- out-of-order/duplicate events, idempotent reconstruction, and stable correlation identifiers;
- producer/consumer contract compatibility for every public event type;
- refresh, browser reopen, and service restart preserving durable history;
- transient transport failures and reconnection behavior;
- environment resolution such as project-local virtualenv/tool binaries instead of assuming global `PATH`;
- privacy boundaries for observability: prompts, secrets, tokens, and sensitive payloads must not appear in operational event streams unless explicitly designed and authorized.

Additional regression cases for persistent investigation/recovery include:

- conversational state says a worker is active while correlated persisted liveness says it is not;
- a launcher/PID exists without a valid correlated worker lease/heartbeat;
- a legitimate `worker_recovered` or other new lifecycle event crosses the observability boundary without crashing the consumer;
- an accepted corrective child formally unblocks/reconciles the original returned Work Unit;
- exhausted strategy paths cause materially new recovery analysis rather than an equivalent blind retry;
- developer pause stops new dispatch while preserving resumable state and an exact stop report;
- a successful recovery retest triggers the learning lifecycle and records scoped dissemination obligations.

A bug that consumed meaningful debugging/recovery effort should normally receive the smallest reliable regression test that would have caught it before release.

Routine test construction/execution may use the economical model tier. Remediation of repeatedly failing code/test behavior is a candidate for the code-specialist tier; high-impact test strategy or acceptance analysis may justify a strong reasoning tier under orchestrator policy.

## Test seams and dependency fidelity

- For material test choices, explain what each proposed public seam detects and what it cannot detect. Prefer stable behavior-facing boundaries over internal methods and excessive test seams; agree on material acceptance gaps with the authorized decision-maker.
- Validate boundary doubles against independent dependency evidence such as documented contracts, captured responses or contract tests. A mock that behaves unlike the real dependency can produce a false pass. Keep internal implementation details out of assertions unless they are themselves a required contract.

## Completion gate

Testing is sufficient when material acceptance and regression risks have evidence at an appropriate layer, prior reproduced defects are protected where practical, and remaining gaps are explicit rather than implied away.
