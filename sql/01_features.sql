-- Build purpose-separated, forward-looking features from synthetic source tables.
CREATE SCHEMA IF NOT EXISTS `nutrition_learning_features`;
CREATE SCHEMA IF NOT EXISTS `nutrition_learning_gold`;

CREATE OR REPLACE TABLE `nutrition_learning_features.nutrition_training` AS
WITH ordered_growth AS (
  SELECT
    g.*,
    LEAD(g.measured_at) OVER (PARTITION BY g.child_id ORDER BY g.measured_at) AS next_measured_at,
    LEAD(g.height_for_age_z) OVER (PARTITION BY g.child_id ORDER BY g.measured_at) AS next_height_for_age_z,
    LEAD(g.weight_for_height_z) OVER (PARTITION BY g.child_id ORDER BY g.measured_at) AS next_weight_for_height_z,
    LEAD(g.weight_for_age_z) OVER (PARTITION BY g.child_id ORDER BY g.measured_at) AS next_weight_for_age_z,
    LEAD(g.hemoglobin_g_dl) OVER (PARTITION BY g.child_id ORDER BY g.measured_at) AS next_hemoglobin_g_dl
  FROM `nutrition_learning_raw.growth_measurements` AS g
  JOIN `nutrition_learning_raw.children` AS c USING (child_id)
  WHERE c.consent_health = TRUE
),
features AS (
  SELECT
    g.child_id,
    g.measured_at AS as_of_date,
    c.age_months + DATE_DIFF(g.measured_at, c.observation_start, MONTH) AS age_months,
    c.sex,
    c.urban_rural,
    c.household_income_band,
    c.mother_education_level,
    g.height_for_age_z,
    g.weight_for_height_z,
    g.weight_for_age_z,
    g.hemoglobin_g_dl,
    g.next_measured_at,
    (
      g.next_height_for_age_z <= -2 OR
      g.next_weight_for_height_z <= -2 OR
      g.next_weight_for_age_z <= -2 OR
      g.next_hemoglobin_g_dl < 11
    ) AS synthetic_nutrition_signal,
    g.measured_at >= DATE '2025-07-01' AS is_eval
  FROM ordered_growth AS g
  JOIN `nutrition_learning_raw.children` AS c USING (child_id)
  WHERE g.next_measured_at IS NOT NULL
)
SELECT * FROM features;

CREATE OR REPLACE TABLE `nutrition_learning_features.learning_training` AS
WITH
assessment_pairs AS (
  SELECT
    a.*,
    LEAD(a.assessed_at) OVER (PARTITION BY a.child_id ORDER BY a.assessed_at) AS next_assessed_at,
    LEAD(a.grade_level_proficiency) OVER (PARTITION BY a.child_id ORDER BY a.assessed_at) AS next_grade_level_proficiency
  FROM `nutrition_learning_raw.learning_assessments` AS a
  JOIN `nutrition_learning_raw.children` AS c USING (child_id)
  WHERE c.consent_education = TRUE AND c.enrolment_status = 'enrolled'
),
attendance_90d AS (
  SELECT
    a.child_id,
    a.assessed_at AS as_of_date,
    SAFE_DIVIDE(COUNTIF(d.present), COUNT(d.attendance_date)) AS attendance_rate_90d,
    COUNTIF(NOT d.present AND d.absence_reason = 'illness') AS illness_absences_90d,
    COUNTIF(NOT d.present AND d.absence_reason = 'transport') AS transport_absences_90d,
    COUNTIF(NOT d.present AND d.absence_reason = 'financial') AS financial_absences_90d
  FROM assessment_pairs AS a
  LEFT JOIN `nutrition_learning_raw.attendance` AS d
    ON d.child_id = a.child_id
   AND d.attendance_date >= DATE_SUB(a.assessed_at, INTERVAL 90 DAY)
   AND d.attendance_date < a.assessed_at
  GROUP BY a.child_id, as_of_date
),
features AS (
  SELECT
    a.child_id,
    a.assessed_at AS as_of_date,
    a.grade,
    c.sex,
    c.urban_rural,
    c.household_income_band,
    c.mother_education_level,
    c.distance_to_school_km,
    a.reading_fluency_score,
    a.numeracy_score,
    COALESCE(att.attendance_rate_90d, 0) AS attendance_rate_90d,
    COALESCE(att.illness_absences_90d, 0) AS illness_absences_90d,
    COALESCE(att.transport_absences_90d, 0) AS transport_absences_90d,
    COALESCE(att.financial_absences_90d, 0) AS financial_absences_90d,
    NOT a.next_grade_level_proficiency AS synthetic_learning_support_signal,
    a.assessed_at >= DATE '2025-06-01' AS is_eval
  FROM assessment_pairs AS a
  JOIN `nutrition_learning_raw.children` AS c USING (child_id)
  LEFT JOIN attendance_90d AS att
    ON att.child_id = a.child_id AND att.as_of_date = a.assessed_at
  WHERE a.next_assessed_at IS NOT NULL
)
SELECT * FROM features;
