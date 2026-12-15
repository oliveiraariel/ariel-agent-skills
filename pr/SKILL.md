---
name: pr
description: Draft an evidence-backed pull request body with concise change explanation, before/after evidence and merge risk.
license: MIT
metadata:
  author: Matt Pocock; adapted by Ariel Oliveira
  version: "0.1.0"
---

# Pull Request Description

Adapted from [Matt Pocock's pr skill](https://github.com/mattpocock/skills/tree/665a2d04a818b88e57e5f535f958794134857c25/skills/engineering/pr). The visual-summary approach is credited upstream to Dex Horthy's [show-me](https://github.com/humanlayer/skills/blob/main/plugins/show-me/skills/show-me/SKILL.md).

Use when preparing or revising a pull request description, not as a substitute for independent review or release authorization.

## Workflow

1. Confirm repository, target/base, exact head or WIP and originating requirements. Read the diff and existing PR body; preserve valid issue-closing references and repository templates.
2. Explain the actual change in the project's domain language. Prefer one concise diagram, file tree, call flow, pseudocode or diff sketch when it clarifies ownership, behavior or boundaries; omit visual noise for simple changes.
3. Record before/after evidence at the same meaningful seam where available: test output, reproducible commands or screenshots for visual changes. Label unavailable evidence and avoid claiming unexecuted tests passed.
4. Describe merge reversibility, blast radius, consumers, migrations, rollout and rollback when material. Distinguish risk from observed failures.
5. Prepare the description for the user or authorized publishing workflow; do not create, modify, approve or merge a PR without the applicable authority.

## Output

- Summary: intent, changes and non-goals, with a compact visual if useful.
- Evidence: baseline, resulting behavior, exact checks and residual gaps.
- Merge risk: reversibility, affected surfaces, operational sequencing and rollback.
- Traceability: issue/spec links and current head.

Done when reviewers can understand the change, inspect the evidence and judge integration risk without reconstructing the session.
