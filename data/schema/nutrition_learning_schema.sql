-- BigQuery table contract for synthetic NutritionLearning exports.
-- Create the `nutrierudia_raw` dataset in the intended region before running this file.

CREATE TABLE IF NOT EXISTS `nutrierudia_raw.children` (
  child_id STRING NOT NULL,
  age_months INT64 NOT NULL,
  sex STRING NOT NULL,
  district STRING NOT NULL,
  urban_rural STRING NOT NULL,
  household_income_band STRING NOT NULL,
  mother_education_level STRING NOT NULL,
  distance_to_school_km FLOAT64,
  anganwadi_id STRING,
  school_id STRING,
  enrolment_status STRING NOT NULL,
  observation_start DATE NOT NULL,
  consent_health BOOL NOT NULL,
  consent_education BOOL NOT NULL
)
CLUSTER BY child_id;

CREATE TABLE IF NOT EXISTS `nutrierudia_raw.growth_measurements` (
  child_id STRING NOT NULL,
  measured_at DATE NOT NULL,
  height_cm FLOAT64,
  weight_kg FLOAT64,
  muac_cm FLOAT64,
  hemoglobin_g_dl FLOAT64,
  edema BOOL,
  height_for_age_z FLOAT64,
  weight_for_height_z FLOAT64,
  weight_for_age_z FLOAT64,
  bmi_for_age_z FLOAT64
)
PARTITION BY measured_at
CLUSTER BY child_id;

CREATE TABLE IF NOT EXISTS `nutrierudia_raw.attendance` (
  child_id STRING NOT NULL,
  school_id STRING NOT NULL,
  attendance_date DATE NOT NULL,
  present BOOL NOT NULL,
  absence_reason STRING
)
PARTITION BY attendance_date
CLUSTER BY school_id, child_id;

CREATE TABLE IF NOT EXISTS `nutrierudia_raw.learning_assessments` (
  child_id STRING NOT NULL,
  assessed_at DATE NOT NULL,
  grade INT64 NOT NULL,
  reading_fluency_score INT64,
  numeracy_score INT64,
  grade_level_proficiency BOOL
)
PARTITION BY assessed_at
CLUSTER BY child_id;

CREATE TABLE IF NOT EXISTS `nutrierudia_raw.meals` (
  child_id STRING NOT NULL,
  meal_date DATE NOT NULL,
  meal_served BOOL NOT NULL,
  calories INT64,
  protein_g FLOAT64,
  fortification_flag BOOL
)
PARTITION BY meal_date
CLUSTER BY child_id;

CREATE TABLE IF NOT EXISTS `nutrierudia_raw.schemes` (
  scheme_id STRING NOT NULL,
  scheme_name STRING NOT NULL,
  benefit_type STRING NOT NULL,
  eligibility_rules_json JSON,
  state STRING NOT NULL,
  active BOOL NOT NULL
);

CREATE TABLE IF NOT EXISTS `nutrierudia_raw.referrals` (
  referral_id STRING NOT NULL,
  child_id STRING NOT NULL,
  referral_type STRING NOT NULL,
  referred_to STRING,
  created_at DATE NOT NULL,
  status STRING NOT NULL,
  closed_at DATE,
  outcome STRING,
  consent_scope STRING NOT NULL
)
PARTITION BY created_at
CLUSTER BY child_id;

CREATE TABLE IF NOT EXISTS `nutrierudia_raw.household_shocks` (
  child_id STRING NOT NULL,
  shock_month DATE NOT NULL,
  shock_type STRING NOT NULL,
  severity INT64 NOT NULL
)
PARTITION BY shock_month
CLUSTER BY child_id;
