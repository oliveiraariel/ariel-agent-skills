---
name: domain-modeling
description: Build and sharpen a software domain model by testing vocabulary, invariants, relationships, lifecycle rules, and scenarios.
license: MIT
metadata:
  author: oliveiraariel
  version: "0.2.1"
---

# Domain Modeling

Model the problem language before encoding accidental database or framework structure.

## Workflow

1. Extract candidate entities, value objects, events, actors, states, and business terms from requirements and existing behavior.
2. Challenge synonyms and overloaded terms until each important word has one operational meaning.
3. Write invariants and lifecycle rules in domain language.
4. Stress-test the model with normal, boundary, invalid, deletion, concurrency, and recovery scenarios.
5. Record unresolved decisions separately from established domain truth. Map approved rules/invariants to stable IDs and the existing canonical rule catalog (or SRS section); update glossary entries without duplicating normative rules in diagrams or ADRs.
6. Update existing domain/context artifacts and ADRs rather than forking the vocabulary into a new document set.

## Context boundaries and ADR discipline

- When multiple bounded contexts exist, discover the project's existing context map and context-specific vocabulary; distinguish shared terms from homonyms whose meanings differ across contexts. Use a map or links to existing glossary locations rather than forcing a file convention.
- Compare asserted behavior against relevant code and tests; expose contradictions without treating implementation as automatic approval. Capture settled definitions promptly within authorized canonical artifacts.
- Reserve ADRs for material, costly-to-reverse choices whose rationale is not obvious and that involved real alternatives. Record changed decisions by superseding the earlier ADR rather than silently rewriting history.

## Completion gate

The model is ready when implementation-facing decisions can use the domain vocabulary without hidden ambiguity and the important invariants survive scenario testing.
