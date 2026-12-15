# Skillpper comparison and integration decisions

Date: 2026-12-15. Source: [Skillpper upstream snapshot](https://github.com/kipperacademy/skillpper/tree/9c20c28a411c55ebfe4d0564e2aa77cbb29cd1c1). Local baseline: c83b49777159240e8a5d0fdc962163489ac6da94. Compared the 17 upstream skill entry points with the 23 local skill entry points by responsibility rather than name; inspected targeted local validators and references. This is a content/design assessment, not a benchmark of agents or a complete audit of every upstream supporting file.

## Decisions

| Upstream skill | Local destination | Decision |
|---|---|---|
| ai-memory-obsidian | project-handoff | Add optional, authorized external memory pointers with freshness and privacy checks; no Obsidian/daemon dependency. |
| aprender | none | General tutoring outside the engineering delivery core; retain as external option. |
| construir | none | Learner-led project curriculum outside core; engineering construction already covered by implementation. |
| codificar-com-subagentes | engineering-lifecycle, implementation, code-review, testing | Existing orchestrator/independence model retained; explicitly report unavailable required worker roles, preserve initial WIP. |
| concept-to-excalidraw | technical-visualization | New tool-neutral editable diagrams and technical communication capability. |
| construir-com-spec | implementation, testing | Preserve existing stronger evidence and recovery rules; baseline/role clarification only. |
| criar-spec | software-specification | Explicit observation boundary, test conditions, numeric comparator, aggregation and evidence. |
| debugging | debugging | Add diagnosis-only authority, earliest observed divergence, controls and intermittent-failure evidence. |
| design-craft | web-frontend-design | Existing framework-neutral design, restraint, hierarchy, accessibility and polish already cover the central mechanisms; no duplicate. |
| explique-melhor | ordinary communication / technical-visualization when visual | No standalone conversational explanation skill needed for the engineering ecosystem. |
| good-design | web-frontend-design | Add optional journey-level UX evaluation, outcome metrics and ethical constraints. |
| grill-me | grilling | Support optional host-native interaction with conversational fallback, preserve local IDs/frontier/authority. Existing thin grill-me entrypoint remains unchanged. |
| planejamento | project-discovery, grilling, software-specification | Already covered; keep existing decision governance rather than require a second planning stage. |
| prepare-technical-slides | technical-visualization, technical-research | Evidence-linked narrative and editable delivery; no fixed source catalog, language, proprietary host or compulsory slides. |
| revisao | code-review | Add forward/reverse requirement traceability and evidence-gap distinction without merging independent review axes. |
| skillpper-saver | execution-efficiency | New optional cost/context capability; no fixed model list, arbitrary context cutoff, forced truncation or weakened review/test gates. |
| study-quiz | none | Generic assessment generation is outside engineering delivery core; use upstream separately if appropriate. |

## Integration contracts and check scenarios

- A quota-constrained implementation still requires every project-mandated independent review and acceptance check. Efficiency never updates scheduler policy or claims estimated savings as measured.
- Repeated identical errors require state inspection and a changed premise; an active recoverable run is not duplicated.
- An authorized memory record may help discovery, but stale history cannot override a current spec, HEAD or runtime state; no new service installation or second canonical handoff.
- If a numeric rule has an exclusive bound, an observation exactly at that bound fails; specify aggregation and conditions instead of accepting a convenient mean.
- A diagnosis-only task does not authorize patching; an intermittent success alone does not establish cause.
- A structured interview cannot silently approve a decision or require proprietary UI; ordinary conversation remains valid.
- A diagram request must preserve relationship semantics and evidence; if rendering or native editing tools are absent, disclose the actual output level.
- A product journey change must preserve accessibility, clear consent and exit paths; a visual proposal alone is not proof of conversion improvement.

## Licensing and scope

No repository-level license was observed in the inspected upstream snapshot. General concepts were independently expressed in local instructions. No upstream skill files, scripts, examples, visual assets or references were vendored or relicensed. The existing local license and upstream MIT notices are unchanged. New capabilities are optional, with no new runtime dependency, no required lifecycle step and no Adaptive configuration changes. Generic education skills remain available upstream rather than inflating the delivery core.
