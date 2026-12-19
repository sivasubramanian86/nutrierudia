param(
    [int]$Children = 200,
    [int]$Months = 24,
    [switch]$SkipUi
)

$ErrorActionPreference = "Stop"

Write-Host "1/4 Running unittest suite..."
python -m unittest discover -s tests -v

Write-Host "2/4 Running pytest suite..."
pytest -v

Write-Host "3/4 Validating Knowledge Catalog glossary..."
python knowledge/validate_glossary.py

Write-Host "4/4 Generating synthetic NutritionLearning cohort ($Children children, $Months months)..."
python data/generator/generate_nutrition_learning.py --output-dir data/generated --children $Children --months $Months

if (-not $SkipUi) {
    Write-Host "Launching Streamlit Command Center..."
    streamlit run app/command_center.py
}
