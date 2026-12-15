# Ariel Agent Skills

A compact, runtime-neutral software-engineering skill ecosystem maintained by Ariel Oliveira.

## Origins, attribution and ongoing maintenance

This collection originated from a fork of [Matt Pocock's Skills](https://github.com/mattpocock/skills). Matt Pocock and the upstream contributors deserve explicit credit for the original skills, engineering practices, and ideas that formed the foundation of this repository.

Ariel Agent Skills is an independently maintained derivative collection, not an official Matt Pocock project. It continues to draw on upstream improvements, selectively adapting and integrating them into its own engineering ecosystem. It also includes original skills, independent extensions, and appropriately licensed skills or ideas discovered in other projects. Original authors retain credit for their respective contributions; inclusion here does not imply authorship by the maintainer.

Please visit the [original repository](https://github.com/mattpocock/skills) for upstream releases and consider supporting its contributors. See the [third-party attribution and MIT notice](./docs/THIRD-PARTY-SKILLS-NOTICE.md) and [upstream evaluation](./docs/MATT-SKILLS-EVALUATION.md) for provenance and adaptation decisions.

Additional ideas were evaluated from [Skillpper / KipperDev](https://github.com/kipperacademy/skillpper); see the [Skillpper comparison and licensing decision](./docs/SKILLPPER-SKILLS-EVALUATION.md). No unlicensed upstream files were imported.

The repository favors a small set of high-leverage skills over collecting every upstream idea. Skills are selected for broad reuse, clear boundaries, composability, and verifiable outcomes. Provider-specific or low-value workflows are not promoted into the core ecosystem merely because they exist upstream.

## Core engineering lifecycle

```text
objective
  ↓
project-discovery
  ↓
technical-research / domain-modeling (when needed)
  ↓
documentation-governance (applicable documentation/elicitation contract)
  ↓
grilling / grill-with-docs (only when decisions are unresolved)
  ↓
software-specification
  ↓
work-decomposition
  ↓
software-architecture
  ↓
implementation ↔ testing ↔ debugging
  ↓
code-review + security-review (+ web-frontend-design when relevant)
  ↓
integration-release
  ↓
project-handoff when crossing an execution/session boundary
```

`engineering-lifecycle` is the coordinating skill. It selects only the stages required by the task; it is not an instruction to run every skill every time.

## Skills

| Skill | Primary role | Status |
|---|---|---|
| [engineering-lifecycle](./engineering-lifecycle/) | Select and coordinate the engineering flow, including terminal obligations and recovery-aware continuity | `0.6.2` |
| [project-discovery](./project-discovery/) | Understand the real project, repository root, runtime, and environment before planning | `0.2.1` |
| [technical-research](./technical-research/) | Evidence-backed technical investigation with authority-aware runtime research | `0.2.1` |
| [domain-modeling](./domain-modeling/) | Vocabulary, invariants, scenarios, and domain decisions | `0.2.1` |
| [documentation-governance](./documentation-governance/) | Proportional artifact catalog, elicitation coverage, traceability, authority and audits | `0.3.1` |
| [grilling](./grilling/) | Evidence-led and dependency-ordered decision elicitation; architecture and documentation guide selection when relevant | `1.1.2` |
| [grill-me](./grill-me/) | User-facing, runtime-neutral entry point to grilling | `1.1.1` |
| [grill-with-docs](./grill-with-docs/) | Elicit and persist approved decisions, glossary/ADR records and document-ready handoffs | `1.1.1` |
| [software-specification](./software-specification/) | Turn intent into an implementable contract | `0.2.2` |
| [work-decomposition](./work-decomposition/) | Build a dependency graph, executable frontier, remediation work, and bounded replanning | `0.5.0` |
| [software-architecture](./software-architecture/) | Boundaries, durable state, versioned contracts, correlation, and ADR-grade decisions | `0.3.3` |
| [implementation](./implementation/) | Build scoped vertical slices and bounded remediations | `0.3.2` |
| [testing](./testing/) | Risk-based verification, recovery/contract checks, and regression protection | `0.4.2` |
| [debugging](./debugging/) | Recovery-aware diagnosis, failure classification, and regression-safe fixes | `0.4.2` |
| [code-review](./code-review/) | Independent spec/standards review bound to the exact code state | `0.2.2` |
| [security-review](./security-review/) | Threat- and evidence-driven review including observability/privacy boundaries | `0.2.1` |
| [integration-release](./integration-release/) | Current-HEAD review, CI, merge, post-integration validation, release, and rollback discipline | `0.3.0` |
| [project-handoff](./project-handoff/) | Recovery-safe continuity across agents/sessions | `0.3.2` |
| [web-frontend-design](./web-frontend-design/) | Framework-neutral web UI/UX, accessibility, and semantically truthful operational dashboards | `0.3.1` |
| [adaptive-orchestrator-bridge](./adaptive-orchestrator-bridge/) | Thin OpenClaw → Adaptive invocation bridge that preserves skills and incomplete/recovery state | `1.3.1` |
| [investigation](./investigation/) | Evidence-driven recovery and learning analysis | `0.3.0` |
| [pr](./pr/) | Evidence-backed pull request description and merge risk | `0.1.0` |
| [retro](./retro/) | Optional engineering-session retrospective and environment improvements | `0.1.0` |
| [execution-efficiency](./execution-efficiency/) | Optional context, tool and cost discipline without reducing evidence quality | `0.1.0` |
| [technical-visualization](./technical-visualization/) | Optional evidence-linked diagrams and editable technical presentations | `0.1.0` |

### Interview and architecture scope

The three interview skills were adapted into this repository from `oliveiraariel/mattpocock-skills-fork` ([migration and acceptance scenarios](./docs/INTERVIEW-SKILL-MIGRATION.md), [MIT attribution](./docs/THIRD-PARTY-SKILLS-NOTICE.md)): `grilling` is the decision-tree engine, `grill-me` is a thin user entry point, and `grill-with-docs` persists decisions in a project's existing canonical documentation. They no longer assume a provider-specific Skill tool. For software, interviews consult the [documentation catalog and elicitation coverage](./documentation-governance/references/elicitation-coverage.md), and architecture choices consult [the architectural pattern decision guide](./software-architecture/references/pattern-decision-guide.md). An interview does not substitute for requirements approval, architecture review or verification.

### Web frontend scope

`web-frontend-design` is the general web frontend design skill. It is not a WordPress-only skill and does not select or impose a framework. It can be used with React, Vue, Angular, Svelte, server-rendered frameworks, template engines, or plain HTML/CSS/JavaScript. WordPress remains supported through a focused adapter loaded only when the target project actually uses WordPress.

## Documentation governance

[documentation-governance](./documentation-governance/SKILL.md) selects and audits a six-area, twenty-artifact logical documentation catalog. Essential information need not be a separate file; conditional artifacts depend on risk and project shape. Its [catalog](./documentation-governance/references/artifact-catalog.md), [elicitation coverage](./documentation-governance/references/elicitation-coverage.md) and [artifact contracts](./documentation-governance/references/artifact-contracts.md) prevent interview decisions from being stranded in chat and keep requirements, design, code and verification linked. Existing project sources of truth take precedence over a competing generated tree.

## Machine-readable registry

- `registry/skills.json` is the portable skill catalog.
- `registry/capabilities.json` is the capability vocabulary used for orchestration and selection.
- Registry versions are validated against each skill's frontmatter.
- Skills that absorbed field learning may publish `execution_profile` and `learned_invariants` metadata. These fields document the responsibility/model-tier intent and the operational rules embedded directly in the corresponding `SKILL.md`; they do not replace the Adaptive runtime's authoritative model-routing policy.

## Field-learning discipline

A lesson is not considered incorporated merely because it appears in a postmortem. Operational learning should be distributed to the smallest correct layer:

- deterministic execution/recovery guarantees → orchestrator/runtime core;
- role-specific judgment and working rules → the relevant skill;
- routing/discovery metadata → the machine-readable registry;
- regression-prone behavior → executable tests;
- provenance and cross-skill rationale → concise field-learning documentation.

Do not copy every lesson into every skill. Keep each worker's context specialized to the knowledge that benefits its role.

## Execution-integrity field learning

Operational lessons from the SGFP/OpenClaw/Adaptive sessions on 2026-09-12/13 were distributed to the smallest correct skills instead of creating a duplicate catch-all skill. See [`docs/EXECUTION-INTEGRITY-FIELD-LEARNING-2026-09-13.md`](./docs/EXECUTION-INTEGRITY-FIELD-LEARNING-2026-09-13.md).

## Validation

Run:

```bash
python3 scripts/validate_ecosystem.py
python3 scripts/validate_interview_integration.py
python3 web-frontend-design/scripts/validate_skill.py
```

GitHub Actions runs both classes of validation on `main`, feature branches, and pull requests.

## Design rules

- Prefer broad engineering capability over author- or provider-specific behavior.
- Keep runtime-specific mechanics in adapters, not in the skill's core contract.
- Use progressive disclosure and context pointers rather than loading every reference by default.
- Define checkable completion criteria and evidence for important claims.
- Preserve existing architecture unless the task explicitly requires changing it.
- Treat security, integrity, and explicit human authority as constraints on autonomy.
- Avoid duplicate skills when one coherent skill can absorb the useful mechanism.

The upstream evaluation and keep/discard decisions are documented in [`docs/MATT-SKILLS-EVALUATION.md`](./docs/MATT-SKILLS-EVALUATION.md).

## Full-system profile

[Start from an idea and govern delivery](documentation-governance/references/full-system.md) with the optional full-system/v1 profile.
