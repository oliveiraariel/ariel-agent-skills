---
name: technical-visualization
description: Communicate engineering mechanisms through accurate editable diagrams, evidence-linked technical presentations and verified visual artifacts.
license: MIT
metadata:
  author: oliveiraariel
  version: "0.1.0"
---

# Technical Visualization

Use for architecture, data or execution-flow diagrams, explanatory engineering visuals and technical presentations when requested. This is a communication capability, not a substitute for architecture, domain modeling, software specification or frontend implementation.

## Establish meaning before layout

Determine the audience, question the visual must answer, format and authoritative baseline. Locate relevant code, models, contracts or verified sources; distinguish inferred behavior from actual observations. For external factual claims, use technical-research when material. Do not invent a running system or demonstration to fill a visual.

Select a representation by meaning: sequence for runtime interactions, state transitions for lifecycles, entity/relationship notation for data structure, component/dependency views for static boundaries, or an annotated example for a transformation. Label the semantics of important relationships; a type dependency is not automatically a runtime call. Show actual input, changed state and output where causal behavior is the subject. Compare alternatives on equivalent conditions and identify the factor that changes.

## Compose an explanation or presentation

For a single diagram, produce only the requested diagram and needed legend/context. For a larger presentation, first arrange a compact narrative for the audience: the problem, conceptual model, mechanism or evidence, implications and limitations. Maintain a source map for nontrivial claims, with version/date and citations or repository references. Use one primary message per visual unit where feasible; split dense content before sacrificing readability. Keep notes, implementation detail and bibliography separate when that improves the explanation.

## Produce portable artifacts

Choose the requested medium and available tooling: editable Mermaid/PlantUML, SVG source, Excalidraw, native presentation, or another supported format. Preserve project conventions, source files, existing IDs where required and the user's write scope. Do not install integrations, publish scenes or alter canonical project artifacts without authority. An exported image is supplementary when editable source is required. If a tool or export is unavailable, provide a usable source or visual plan where possible and state exactly what was not produced.

## Validate and deliver

Check technical accuracy against the baseline, relationship direction and labels, layout legibility at target scale, non-color-only meaning and source traceability. Open/render the artifact and inspect it if supported; report actual verification separately from format validity. For presentations, check the order and navigation in the intended format when available. Deliver the editable source, requested exports and relevant references, with clear limitations. Never claim an unrendered diagram or unavailable online presentation was visually checked.
