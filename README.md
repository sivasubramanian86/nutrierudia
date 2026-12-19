# NutriErudia

**Nutrition that stays long enough to become learning.**

NutriErudia is a synthetic, consent-aware research prototype for exploring how child nutrition and school participation signals could help community teams coordinate support. It implements local examples and cloud templates inspired by all five Code Vipassana Season 17 labs: BigQuery ML, Knowledge Catalog semantics, lakehouse federation, AlloyDB workflows, and ADK with MCP Toolbox. It does not reproduce or deploy every upstream lab workflow.

Every record is generated. The prototype is not a clinical tool, eligibility authority, or live child case system. No Google Cloud resource has been provisioned, and no model metric is claimed.

## Repo map

- `data/`: deterministic NutritionLearning generator, schema, dataset card
- `sql/`: feature preparation, BigQuery ML train/evaluate, federated views
- `knowledge/`: definitions, source notes, validation, local context bundle
- `lakehouse/`: catalog federation configuration example and setup notes
- `app/`: consent and human approval ledger plus ADK tool guard
- `app/command_center.py`: Streamlit visual dashboard for the five labs
- `deployment/`: explicit local/cloud status and deployment/cleanup plan
- `toolbox/`: MCP Toolbox tool definitions
- `.agents/skills/nutrierudia/`: reusable implementation skill
- `deployment/`: explicit local/cloud status and deployment/cleanup plan

## Five-lab alignment (Code Vipassana Season 17)

| Lab | Topic | Repo artifacts | Current state |
|---|---|---|---|
| 1 | Data Science Agent & BQML | `data/generator/`, `data/schema/`, `sql/01_features.sql`, `sql/02_bqml_nutrition.sql`, `sql/03_bqml_learning.sql` | Local generator verified; SQL/BQML templates |
| 2 | Knowledge Catalog Semantics | `knowledge/glossary.json`, `knowledge/validate_glossary.py`, `knowledge/context_bundle/`, `knowledge/sources/` | Local bundle validated; not published |
| 3 | Borderless Lakehouse (Iceberg) | `lakehouse/catalogs.example.yaml`, `lakehouse/README.md`, `sql/04_lakehouse_views.sql` | Architecture & SQL templates only |
| 4 | AlloyDB & Lakehouse Sync | `alloydb/schema.sql`, `alloydb/bigquery_fdw.sql`, `app/ledger.py` | Local SQLite demo verified; AlloyDB templates |
| 5 | Multi-Agent ADK & MCP App | `app/agents/agent.py`, `app/agents/consent_guardian.py`, `toolbox/tools.yaml`, `app/command_center.py`, `Dockerfile` | Local ADK callbacks & Streamlit UI verified |

Submission artifacts:
- **Agent Skill:** [`.agents/skills/nutrierudia/SKILL.md`](.agents/skills/nutrierudia/SKILL.md)
- **Deployment Status:** [`deployment/lab_status.json`](deployment/lab_status.json)

## Run local checks

Requires Python 3.10+. The generator, ledger, and glossary checks use the standard library. Install the dashboard dependencies before running the UI and its rendering test.

```powershell
python -m pip install -r requirements-ui.txt
python -m unittest discover -s tests -v
pytest -v
python knowledge/validate_glossary.py
python data/generator/generate_nutrition_learning.py --output-dir data/generated --children 200 --months 24
streamlit run app/command_center.py
```

The default generator creates 20,000 synthetic children. Generated CSV archives stay out of Git.

## Cloud lab path

1. Upload synthetic CSV files to BigQuery and run `sql/01_features.sql`.
2. Run `sql/02_bqml_nutrition.sql` and `sql/03_bqml_learning.sql` to train, evaluate, and inspect models.
3. Follow `knowledge/README.md` to curate terms and context in Knowledge Catalog.
4. Follow `lakehouse/README.md` to register Iceberg and federated catalogs. Keep cross-domain access gated.
5. Apply `alloydb/schema.sql` and `alloydb/bigquery_fdw.sql` to a disposable AlloyDB instance.
6. Configure MCP Toolbox and run the ADK agents locally or in a sandbox. Human approval gates every write.

Cloud files are templates. Replace placeholders, review IAM and policy, and deploy only in an approved project. `catalogs.example.yaml` is documentation; it contains no credentials or connected sources.

See [the deployment plan](deployment/README.md) for five cloud evidence gates, the likely API set, cost surfaces, and cleanup steps. It intentionally has no auto-deploy or project-delete command.

## Safety boundary

Consent is separate for health and education. The local SQLite ledger is a demo fixture. It is not a production consent service. The ADK callbacks use that fixture for local exercises. Production needs an authenticated AlloyDB backed consent check, least privilege, privacy review, and incident response. Agents cannot diagnose, determine benefits, contact families, or create an action without named caseworker approval. Synthetic output cannot support claims about real children or populations.

See `data/DATASET_CARD.md`, `knowledge/context_rules.md`, `app/README.md`, and the blog draft for limits and rationale.

## License

Licensed under the [MIT License](LICENSE).
