# Contributing to NutriErudia

Contributions that improve synthetic data realism, temporal evaluation, semantic grounding, consent enforcement, or test coverage are welcome.

## Before You Edit

1. Read [`.agents/skills/nutrierudia/SKILL.md`](.agents/skills/nutrierudia/SKILL.md), [`data/DATASET_CARD.md`](data/DATASET_CARD.md), [`knowledge/context_rules.md`](knowledge/context_rules.md), and [`app/README.md`](app/README.md).
2. Keep all data synthetic and all identifiers in clear English.
3. Never commit secrets, credentials, `.env` files, or generated CSV archives (`data/generated/`).

## Local Verification

Run all checks before opening a pull request:

```powershell
python -m unittest discover -s tests -v
pytest -v
python knowledge/validate_glossary.py
python data/generator/generate_nutrition_learning.py --output-dir data/generated --children 200 --months 24
```
