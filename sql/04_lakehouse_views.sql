-- Template: replace PROJECT_ID after approved Lakehouse federation setup.
-- Reads remote Iceberg tables in place. Keep caching disabled for this privacy-sensitive use case.
CREATE OR REPLACE VIEW `nutrition_learning_gold.cross_domain_case_view` AS
SELECT
  h.child_id,
  h.measured_at,
  h.height_for_age_z,
  h.weight_for_height_z,
  h.weight_for_age_z,
  h.hemoglobin_g_dl,
  e.school_id,
  e.attendance_date,
  e.present,
  c.consent_health,
  c.consent_education
FROM `nutrition_learning_raw.children` AS c
JOIN `PROJECT_ID`.`health_aws`.`health`.`growth_measurements` AS h USING (child_id)
JOIN `PROJECT_ID`.`education_gcp`.`education`.`attendance` AS e USING (child_id)
WHERE c.consent_health = TRUE
  AND c.consent_education = TRUE;

-- Portable edge table for graph-style exploration; it is not a native property-graph resource.
CREATE OR REPLACE TABLE `nutrition_learning_gold.relationship_edges` AS
SELECT child_id AS source_id, 'child' AS source_type,
       school_id AS target_id, 'school' AS target_type, 'enrolled_at' AS relationship
FROM `nutrition_learning_raw.children`
WHERE consent_education = TRUE AND enrolment_status = 'enrolled'
UNION ALL
SELECT child_id, 'child', anganwadi_id, 'anganwadi', 'served_by'
FROM `nutrition_learning_raw.children`
WHERE consent_health = TRUE AND anganwadi_id IS NOT NULL
UNION ALL
SELECT child_id, 'child', referral_id, 'referral', 'referred_to'
FROM `nutrition_learning_raw.referrals`
WHERE (consent_scope = 'consent_health' OR consent_scope = 'consent_education');

-- Publish only aggregates with a minimum group size; never expose a child-level dashboard by default.
CREATE OR REPLACE VIEW `nutrition_learning_gold.district_support_summary` AS
WITH growth_summary AS (
  SELECT child_id,
    COUNTIF(height_for_age_z <= -2 OR weight_for_height_z <= -2 OR weight_for_age_z <= -2) AS growth_signals
  FROM `nutrition_learning_raw.growth_measurements`
  GROUP BY child_id
), attendance_summary AS (
  SELECT child_id, COUNTIF(present = FALSE) AS absences
  FROM `nutrition_learning_raw.attendance`
  GROUP BY child_id
)
SELECT
  c.district,
  c.urban_rural,
  COUNT(DISTINCT c.child_id) AS children_with_both_scopes,
  SUM(COALESCE(g.growth_signals, 0)) AS synthetic_growth_signals,
  SUM(COALESCE(a.absences, 0)) AS recorded_absences
FROM `nutrition_learning_raw.children` AS c
LEFT JOIN growth_summary AS g USING (child_id)
LEFT JOIN attendance_summary AS a USING (child_id)
WHERE c.consent_health = TRUE AND c.consent_education = TRUE
GROUP BY c.district, c.urban_rural
HAVING COUNT(DISTINCT c.child_id) >= 10;
