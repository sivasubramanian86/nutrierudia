---
name: nutrierudia
description: Build and review synthetic, consent-aware nutrition and learning analytics across BigQuery ML, Knowledge Catalog, federated lakehouse, AlloyDB, and ADK with MCP Toolbox. Use for this repository's labs and extensions.
---

# NutriErudia implementation skill

Use this skill when extending the NutritionLearning demo or reviewing its five-lab data path.

## Required behavior

1. Treat all repository records as synthetic. Never claim clinical validity, causal effect, real-world fairness, prevalence, or eligibility.
2. Keep health and education consent separate. Cross-domain reads require both. Check consent before each child-level read and again before any write.
3. Ground terms in `knowledge/glossary.json` and cited source notes. Distinguish stunting, wasting, underweight, anaemia, absence, dropout, and learning poverty.
4. Use forward time splits. Fit transforms and models on training dates only. Report threshold, class balance, calibration, and group slices; do not optimize one accuracy score alone.
5. Keep BigQuery model outputs as review signals. Do not diagnose or rank a child for exclusion.
6. Use federated lakehouse references only after catalog access is approved. Disable caching for child-level cross-domain data.
7. Keep writes in AlloyDB. Require a named caseworker to approve the exact proposal hash. Use idempotency keys and append an audit event.
8. Agents may not contact families, make autonomous referrals, or decide benefit eligibility. Tool callbacks must deny unapproved write tools.
9. Do not store raw personal data or tool arguments in logs. Hash arguments; retain only purpose, tool, decision, and bounded result summaries.
10. Mark cloud templates unexecuted until a user runs them in an approved project and records evidence.

## Five-lab workflow

1. Generate and inspect `data/`; validate consent gates and schema.
2. Run BigQuery feature SQL and the nutrition and learning BQML scripts; inspect temporal evaluation and limitations.
3. Curate glossary entries and context bundle; validate every definition's owner, source, and constraints.
4. Configure catalog federation in place; verify identities, permissions, and suppressed aggregates.
5. Apply AlloyDB schema, configure BigQuery FDW, start MCP Toolbox, then connect read-only ADK specialists and the human-gated caseworker agent.

## Before changing code

- Read `data/DATASET_CARD.md`, `knowledge/context_rules.md`, and `app/README.md`.
- Add synthetic fixtures for new table grains or tool contracts.
- Add a small check for consent boundaries, time leakage, result suppression, or write authorization.
- Keep identifiers and tests in clear English.
