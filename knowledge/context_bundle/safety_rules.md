---
type: document
title: NutritionLearning access and action rules
description: Purpose-specific access, evidence, and human approval contract.
---

# Access and action rules

1. Check purpose-specific consent before each child-level read and write.
2. Health consent and education consent are separate scopes.
3. Log agent, tool, purpose, input hash, output summary, and approval state.
4. The agent can recommend and draft; only a human caseworker can approve.
5. Recheck consent and approval during the write transaction.
6. Use an idempotency key and append an audit event in the same transaction.
7. Never diagnose, deny services, rank children for exclusion, infer protected traits, or contact families.
8. Clearly label synthetic results, source dates, and uncertainty.
