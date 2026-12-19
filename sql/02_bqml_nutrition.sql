-- Synthetic forward signal model. This is not a clinical prediction model.
CREATE OR REPLACE MODEL `nutrition_learning_gold.nutrition_risk_model`
OPTIONS (
  MODEL_TYPE = 'LOGISTIC_REG',
  INPUT_LABEL_COLS = ['synthetic_nutrition_signal'],
  DATA_SPLIT_METHOD = 'CUSTOM',
  DATA_SPLIT_COL = 'is_eval',
  AUTO_CLASS_WEIGHTS = TRUE,
  ENABLE_GLOBAL_EXPLAIN = TRUE
) AS
SELECT
  age_months,
  sex,
  urban_rural,
  household_income_band,
  mother_education_level,
  height_for_age_z,
  weight_for_height_z,
  weight_for_age_z,
  hemoglobin_g_dl,
  synthetic_nutrition_signal,
  is_eval
FROM `nutrition_learning_features.nutrition_training`;

-- Overall ranking/discrimination metrics for the temporal holdout.
SELECT * FROM ML.EVALUATE(
  MODEL `nutrition_learning_gold.nutrition_risk_model`,
  (SELECT * FROM `nutrition_learning_features.nutrition_training` WHERE is_eval)
);

-- Highest recall that meets the stated precision floor.
WITH roc AS (
  SELECT
    threshold,
    recall,
    SAFE_DIVIDE(true_positives, true_positives + false_positives) AS precision
  FROM ML.ROC_CURVE(
    MODEL `nutrition_learning_gold.nutrition_risk_model`,
    (SELECT * FROM `nutrition_learning_features.nutrition_training` WHERE is_eval)
  )
)
SELECT threshold, precision, recall
FROM roc
WHERE precision >= 0.80
ORDER BY recall DESC
LIMIT 1;

-- Brier score and reliability bins at the 0.80-precision threshold.
WITH chosen_threshold AS (
  SELECT threshold
  FROM (
    SELECT
      threshold,
      recall,
      SAFE_DIVIDE(true_positives, true_positives + false_positives) AS precision
    FROM ML.ROC_CURVE(
      MODEL `nutrition_learning_gold.nutrition_risk_model`,
      (SELECT * FROM `nutrition_learning_features.nutrition_training` WHERE is_eval)
    )
  )
  WHERE precision >= 0.80
  ORDER BY recall DESC
  LIMIT 1
), predictions AS (
  SELECT
    p.synthetic_nutrition_signal AS actual,
    (SELECT prob FROM UNNEST(p.predicted_synthetic_nutrition_signal_probs) WHERE CAST(label AS BOOL)) AS probability,
    p.sex,
    p.urban_rural,
    p.household_income_band
  FROM ML.PREDICT(
    MODEL `nutrition_learning_gold.nutrition_risk_model`,
    (SELECT * FROM `nutrition_learning_features.nutrition_training` WHERE is_eval)
  ) AS p
)
SELECT
  AVG(POW(probability - IF(actual, 1.0, 0.0), 2)) AS brier_score,
  APPROX_QUANTILES(probability, 10) AS probability_deciles,
  ANY_VALUE((SELECT threshold FROM chosen_threshold)) AS precision_floor_threshold,
  AVG(IF(actual AND probability < (SELECT threshold FROM chosen_threshold), 5.0,
         IF(NOT actual AND probability >= (SELECT threshold FROM chosen_threshold), 1.0, 0.0))) AS cost_weighted_error
FROM predictions;

-- Fairness audit slices. Compare support, recall, and false-positive rate before use.
WITH predictions AS (
  SELECT
    p.synthetic_nutrition_signal AS actual,
    (SELECT prob FROM UNNEST(p.predicted_synthetic_nutrition_signal_probs) WHERE CAST(label AS BOOL)) AS probability,
    p.sex,
    p.urban_rural,
    p.household_income_band
  FROM ML.PREDICT(
    MODEL `nutrition_learning_gold.nutrition_risk_model`,
    (SELECT * FROM `nutrition_learning_features.nutrition_training` WHERE is_eval)
  ) AS p
), chosen_threshold AS (
  SELECT threshold FROM (
    SELECT
      threshold,
      recall,
      SAFE_DIVIDE(true_positives, true_positives + false_positives) AS precision
    FROM ML.ROC_CURVE(
      MODEL `nutrition_learning_gold.nutrition_risk_model`,
      (SELECT * FROM `nutrition_learning_features.nutrition_training` WHERE is_eval)
    )
  ) WHERE precision >= 0.80 ORDER BY recall DESC LIMIT 1
)
SELECT 'sex' AS slice_name, sex AS slice_value, COUNT(*) AS support,
       SAFE_DIVIDE(COUNTIF(actual AND probability >= (SELECT threshold FROM chosen_threshold)), COUNTIF(actual)) AS recall,
       SAFE_DIVIDE(COUNTIF(NOT actual AND probability >= (SELECT threshold FROM chosen_threshold)), COUNTIF(NOT actual)) AS false_positive_rate
FROM predictions GROUP BY sex
UNION ALL
SELECT 'urban_rural', urban_rural, COUNT(*),
       SAFE_DIVIDE(COUNTIF(actual AND probability >= (SELECT threshold FROM chosen_threshold)), COUNTIF(actual)),
       SAFE_DIVIDE(COUNTIF(NOT actual AND probability >= (SELECT threshold FROM chosen_threshold)), COUNTIF(NOT actual))
FROM predictions GROUP BY urban_rural
UNION ALL
SELECT 'household_income_band', household_income_band, COUNT(*),
       SAFE_DIVIDE(COUNTIF(actual AND probability >= (SELECT threshold FROM chosen_threshold)), COUNTIF(actual)),
       SAFE_DIVIDE(COUNTIF(NOT actual AND probability >= (SELECT threshold FROM chosen_threshold)), COUNTIF(NOT actual))
FROM predictions GROUP BY household_income_band;
