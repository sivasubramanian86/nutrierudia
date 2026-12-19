#!/usr/bin/env bash
set -euo pipefail

CHILDREN="${CHILDREN:-200}"
MONTHS="${MONTHS:-24}"
SKIP_UI="${SKIP_UI:-false}"

echo "1/4 Running unittest suite..."
python -m unittest discover -s tests -v

echo "2/4 Running pytest suite..."
pytest -v

echo "3/4 Validating Knowledge Catalog glossary..."
python knowledge/validate_glossary.py

echo "4/4 Generating synthetic NutritionLearning cohort (${CHILDREN} children, ${MONTHS} months)..."
python data/generator/generate_nutrition_learning.py --output-dir data/generated --children "${CHILDREN}" --months "${MONTHS}"

if [[ "${SKIP_UI}" != "true" ]]; then
  echo "Launching Streamlit Command Center..."
  streamlit run app/command_center.py
fi
