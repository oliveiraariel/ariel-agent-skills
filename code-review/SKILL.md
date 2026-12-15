---
name: code-review
description: Independently review a software change against both the originating specification and the repository's engineering standards.
license: MIT
metadata:
  author: oliveiraariel
  version: "0.2.2"
---

# Code Review

Review from a fixed diff/base point. Keep **Spec** and **Standards** as independent axes so one does not bias the other.

## Review identity

Bind every review to the exact code state inspected: repository, base/head or commit SHA, and relevant specification version. A verdict does not automatically transfer to a later HEAD.

If the reviewed code changes materially after the verdict, mark the prior review stale/superseded and perform a fresh independent review of the new code state before using the verdict as a merge/release gate.

## Spec axis

Verify each acceptance obligation against the implementation and tests. Missing required behavior is a finding even when the code is elegant.

## Standards axis

Check correctness, maintainability, architecture boundaries, error handling, naming, duplication, test quality, performance risks, clean-code/SOLID concerns where material, and repository-specific standards. Prefer concrete evidence over stylistic preference.

## Verdict and remediation lifecycle

Classify findings by severity and location. Distinguish blocker, required revision, conditional acceptance, and accepted outcomes.

Learned rules:

- Do not interpret an unrun, timed-out, still-running, or unreconciled required review as acceptance.
- `REQUEST CHANGES`/required revision blocks the corresponding integration gate until the findings are remediated, relevant tests pass, and the corrected HEAD receives a new independent review.
- Do not reuse an `APPROVE` text fragment recovered from search/history when the authoritative review/run is still active or refers to an older HEAD.
- Produce findings in a structured form suitable for corrective Work Units: severity, location, evidence, required change, and verification expectation.
- A reviewer should not implement its own required fixes unless the workflow explicitly assigns a separate implementation role; preserve independence between author/remediator and final reviewer when required by the project.

Code review is high-responsibility analytical work. When model routing supports tiers, use the strongest reasoning/review tier rather than downgrading required independent review to an economical implementation tier.

## Review inputs and independent execution

- Resolve the review baseline before inspection. Include committed changes since the merge base and, when in scope, staged, unstaged and untracked files. Record a working-tree fingerprint for uncommitted work; HEAD alone cannot identify it.
- Locate the governing specification through explicit references, the originating issue or canonical project documents. Locate repository coding standards and contribution rules. If a required spec is missing, report that axis as unverified, never as passed.
- If the runtime supports separate reviewers, give each axis a fresh context, identical pinned diff and only its relevant authorities. Otherwise keep separate review passes and report that independence limitation. Report each axis separately, including scope creep and the strongest finding within that axis.
- Treat common design smells (duplication, feature envy, data clumps, primitive obsession, scattered changes and speculative generality) as evidence-led heuristics, not automatic violations. Repository standards prevail; do not duplicate deterministic lint findings.

## Requirement-level traceability

Within the Spec axis, assess every in-scope requirement ID against the agreed observation boundary and exact reviewed revision. Record expected behavior, observed evidence and a per-obligation verdict (satisfied, contradicted or insufficient evidence). Trace changed externally observable behavior back to approved requirements or delegated decisions as a reverse coverage check. Report unauthorized scope expansion separately from legitimate internal implementation choices. If the only issue is absent evidence, distinguish that from a proven defect; it still cannot satisfy a required gate. Preserve the independent Standards axis and any required security review.

## Completion gate

Review is complete when both required axes have explicit evidence, the verdict is bound to the exact reviewed code state, every blocking finding points to a reproducible or inspectable reason, and the workflow can determine unambiguously whether remediation/re-review is still required.
