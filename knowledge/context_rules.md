# NutritionLearning context rules

## Dataset boundary

NutritionLearning contains synthetic rows only. District, school, service, household, measurement, and scheme values are fictional. The synthetic data cannot establish medical status, program eligibility, population prevalence, or model fairness.

## Purpose and access

- Request only fields needed for the stated caseworker purpose.
- Check health and education scopes independently before every child-level read.
- Block access if scope is absent, expired, withdrawn, or mismatched.
- Log tool name, agent, purpose, input hash, output summary, and approval state.
- Redact child-level identifiers from district summaries.
- Never infer caste, religion, disability, family legal status, or diagnosis.

## Required distinctions

- Stunting uses height-for-age; wasting uses weight-for-height; underweight uses weight-for-age.
- Anaemia and iron deficiency are not interchangeable.
- Chronic-absence thresholds need a current local policy source.
- Never enrolled, out-of-school, dropout, and temporary absence are distinct states.
- Learning poverty is a defined aggregate indicator, not an individual low-score label.
- Risk signals support review; they never make a decision or diagnosis.
- Scheme rules must have an effective date, jurisdiction, owner, and official source before live use.

## Action protocol

1. Verify purpose and required consent scopes.
2. Return evidence with source, observation date, and uncertainty.
3. Offer at most three caseworker actions, each with an owner and due date.
4. Require a named caseworker to approve a specific action hash.
5. Recheck consent and approval inside the write transaction.
6. Write an idempotent action and immutable audit event together.
7. Never contact a child or family, deny a service, or rank children for exclusion.
