param(
    [Parameter(Mandatory = $true)][string]$ProjectId,
    [string]$Region = "us-central1",
    [string]$BucketName = ""
)

$ErrorActionPreference = "Stop"
if (-not $BucketName) {
    $BucketName = "nutrierudia-demo-$ProjectId"
}

Write-Host "Running NutriErudia BigQuery & GCS lab pipeline in project '$ProjectId' ($Region)..."
python data/generator/generate_nutrition_learning.py --output-dir data/generated --children 1000 --months 24

gcloud storage buckets create "gs://$BucketName" --project=$ProjectId --location=$Region
gcloud storage cp data/generated/*.csv.gz "gs://$BucketName/raw/"

foreach ($ds in @("nutrition_learning_raw", "nutrition_learning_features", "nutrition_learning_gold")) {
    bq --project_id=$ProjectId --location=$Region mk -d $ds
}

foreach ($t in @("children", "growth_measurements", "attendance", "learning_assessments", "meals", "schemes", "referrals", "household_shocks")) {
    bq --project_id=$ProjectId --location=$Region load --source_format=CSV --autodetect --replace "nutrition_learning_raw.$t" "gs://$BucketName/raw/$t.csv.gz"
}

Get-Content -Raw sql/01_features.sql | bq --project_id=$ProjectId --location=$Region query --use_legacy_sql=false
Get-Content -Raw sql/02_bqml_nutrition.sql | bq --project_id=$ProjectId --location=$Region query --use_legacy_sql=false
Get-Content -Raw sql/03_bqml_learning.sql | bq --project_id=$ProjectId --location=$Region query --use_legacy_sql=false

Write-Host "Done. Review deployment/README.md before provisioning AlloyDB or Cloud Run, and clean up temporary resources afterward."
