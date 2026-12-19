#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <PROJECT_ID> [REGION] [BUCKET_NAME]"
  exit 1
fi

PROJECT_ID="$1"
REGION="${2:-us-central1}"
BUCKET_NAME="${3:-nutrierudia-demo-${PROJECT_ID}}"

echo "Running NutriErudia BigQuery & GCS lab pipeline in project '${PROJECT_ID}' (${REGION})..."
python data/generator/generate_nutrition_learning.py --output-dir data/generated --children 1000 --months 24

gcloud storage buckets create "gs://${BUCKET_NAME}" --project="${PROJECT_ID}" --location="${REGION}"
gcloud storage cp data/generated/*.csv.gz "gs://${BUCKET_NAME}/raw/"

for ds in nutrition_learning_raw nutrition_learning_features nutrition_learning_gold; do
  bq --project_id="${PROJECT_ID}" --location="${REGION}" mk -d "${ds}" || true
done

for t in children growth_measurements attendance learning_assessments meals schemes referrals household_shocks; do
  bq --project_id="${PROJECT_ID}" --location="${REGION}" load --source_format=CSV --autodetect --replace "nutrition_learning_raw.${t}" "gs://${BUCKET_NAME}/raw/${t}.csv.gz"
done

bq --project_id="${PROJECT_ID}" --location="${REGION}" query --use_legacy_sql=false < sql/01_features.sql
bq --project_id="${PROJECT_ID}" --location="${REGION}" query --use_legacy_sql=false < sql/02_bqml_nutrition.sql
bq --project_id="${PROJECT_ID}" --location="${REGION}" query --use_legacy_sql=false < sql/03_bqml_learning.sql

echo "Done. Review deployment/README.md before provisioning AlloyDB or Cloud Run, and clean up temporary resources afterward."
