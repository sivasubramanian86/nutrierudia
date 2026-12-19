-- Synthetic forward learning-support signal model. This is not a dropout classifier.
CREATE OR REPLACE MODEL `nutrition_learning_gold.learning_loss_risk_model`
OPTIONS (
  MODEL_TYPE = 'LOGISTIC_REG',
  INPUT_LABEL_COLS = ['synthetic_learning_support_signal'],
  DATA_SPLIT_METHOD = 'CUSTOM',
  DATA_SPLIT_COL = 'is_eval',
  AUTO_CLASS_WEIGHTS = TRUE,
  ENABLE_GLOBAL_EXPLAIN = TRUE
) AS
SELECT
  grade,
  sex,
  urban_rural,
  household_income_band,
  mother_education_level,
  distance_to_school_km,
  reading_fluency_score,
  numeracy_score,
  attendance_rate_90d,
  illness_absences_90d,
  transport_absences_90d,
  financial_absences_90d,
  synthetic_learning_support_signal,
  is_eval
FROM `nutrition_learning_features.learning_training`;

SELECT * FROM ML.EVALUATE(
  MODEL `nutrition_learning_gold.learning_loss_risk_model`,
  (SELECT * FROM `nutrition_learning_features.learning_training` WHERE is_eval)
);

-- Explain one prediction for a caseworker review; attribution is not causation.
SELECT * FROM ML.EXPLAIN_PREDICT(
  MODEL `nutrition_learning_gold.learning_loss_risk_model`,
  (SELECT * FROM `nutrition_learning_features.learning_training` WHERE is_eval LIMIT 1),
  STRUCT(5 AS top_k_features)
);
