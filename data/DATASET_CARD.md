# NutritionLearning dataset card

## Purpose and status

NutritionLearning is a wholly synthetic dataset for developing and evaluating data workflows that connect child nutrition and education signals. It contains no real children, households, schools, measurements, referrals, or scheme decisions. The project is not a clinical tool, eligibility authority, or child-protection case system.

The generated district codes (`TN-D01` to `TN-D03`), school IDs, and anganwadi IDs are fictional. They do not identify real places or institutions. Scheme names and rules are illustrative and are not official Tamil Nadu or Government of India policy.

## Reproducibility and files

The generator uses Python's standard library. Default run creates 20,000 synthetic child records over 24 months, split across three fictional district codes and urban, semi-urban, and rural strata. It writes stable, gzip-compressed CSV files under `data/generated/`; the fixed seed and gzip timestamp make identical arguments produce identical bytes.

```powershell
python data/generator/generate_nutrition_learning.py
python data/generator/generate_nutrition_learning.py --output-dir data/generated --seed 1729 --children 20000 --months 24 --start-month 2024-01
```

Each file's grain:

| File | Grain | Scope gate in synthetic generator |
|---|---|---|
| `children.csv.gz` | One row per synthetic child | Identity contains only a deterministic synthetic ID and coarse attributes. |
| `growth_measurements.csv.gz` | One row per child per three-month measurement interval | Written only when `consent_health` is true. |
| `attendance.csv.gz` | One row per enrolled child per generated school weekday | Written only when `consent_education` is true. |
| `learning_assessments.csv.gz` | One row per enrolled child per six-month assessment interval | Written only when `consent_education` is true. |
| `meals.csv.gz` | One row per enrolled child per generated school weekday | Written only when both health and education consent are true. |
| `schemes.csv.gz` | One row per illustrative scheme | Rules are synthetic, not policy. |
| `referrals.csv.gz` | One synthetic referral event | Written only for its declared consent scope. |
| `household_shocks.csv.gz` | One synthetic household-shock event | Written only when both consent flags are true. |

Consent flags and gates are test fixtures, not legal consent. Real deployments require purpose-specific authorization, withdrawal handling, retention rules, and an access-control service before any child data can be read or written. Child IDs are repeatable synthetic keys, not a technique for anonymizing real people.

`children.csv.gz` deliberately combines synthetic profile fields and both consent flags to support the lab workflow. A real system must split or strictly scope profile access; the presence of a consent flag does not authorize every agent to read every column.

## Fields and synthetic generation

`children` includes age in months at the start of the generated period, a synthetic sex category, fictional district/stratum, coarse synthetic income and maternal education bands, distance, fictional service IDs, a distinct enrollment state, and separate health/education consent flags. It has no name, exact birth date, address, phone, or real institution identifier.

Growth, hemoglobin, attendance, meal, and assessment values are sampled to create correlated but noisy teaching data. The values are not clinically calibrated, representative of any population, or suitable for medical decisions. The generator encodes simple patterns so feature engineering and evaluation can be demonstrated; these patterns can make model results unrealistically easy.

## Semantic traps to preserve

1. **Stunting, wasting, and underweight are different concepts.** Height-for-age, weight-for-height, and weight-for-age z-scores are separate synthetic signals. Do not collapse them into one diagnosis.
2. **Anaemia is not iron deficiency.** Hemoglobin is a synthetic measurement field; it does not establish iron deficiency or its cause.
3. **Absence thresholds depend on policy.** The dataset contains daily presence records, not an authoritative chronic-absence rule. Make thresholds explicit and source them from a reviewed policy before use.
4. **Enrollment states differ.** `never_enrolled`, `out_of_school`, `dropout`, `enrolled`, and `not_school_age` are separate labels; absence is not evidence of dropout.
5. **Learning poverty is not a low score.** The synthetic proficiency flag uses a simple internal cutoff and is not a validated learning-poverty measure.
6. **A risk flag is not a diagnosis.** Any model output is a research signal for evaluation, never a clinical conclusion.
7. **Consent is purpose-specific.** Health consent does not grant education access, and education consent does not grant health access. The generator withholds scoped records when the corresponding synthetic flag is false.
8. **Scheme rules change.** The sample rules are invented and must never be used to decide real eligibility. Production matching needs current, authoritative rules and an accountable owner.
9. **Synthetic correlations are not causal evidence.** Income, setting, shocks, attendance, and outcomes are generated with simple correlations for pipeline exercises.
10. **Group metrics need context.** Sex, income band, and urban/rural slices are synthetic audit dimensions. They do not establish real-world fairness or justify differential service.

## Intended and prohibited use

Intended use: test schema handling, consent gates, semantic grounding, model evaluation, tool auditing, and human-approved case workflows using synthetic records.

Prohibited use: training or evaluating real child decisions, clinical diagnosis, benefit denial, ranking children for exclusion, contacting families, or claiming population prevalence, fairness, impact, or model accuracy from these records.

## Limitations

This dataset is not a substitute for real-world validation, medical review, policy review, consent processes, community consultation, or security assessment. A passing synthetic check cannot prove safety in a live child-welfare setting.
