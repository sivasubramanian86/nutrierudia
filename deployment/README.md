# Google Cloud deployment plan

This run uses synthetic data only. Credits are reported expired, so review current billing and approve a spend ceiling before provisioning. Do not enable every AI API. Enable only dependencies for the selected five-lab path.

## Five live evidence gates

1. **BigQuery data science:** load the generated CSV tables, run `sql/01_features.sql`, train and evaluate both BQML models. Save job IDs, model metadata, and evaluation output. The code does not yet reproduce the full Data Science Agent tour through Data Canvas, Python EDA, BigQuery DataFrames, and Spark.
2. **Knowledge Catalog:** enable Dataplex API, publish glossary/context assets, configure a reviewed context set, and show a `lookupContext` or Remote MCP response. Context Sets and remote MCP access require IAM review.
3. **Lakehouse:** create an Iceberg table in a BigLake runtime catalog. Read it from BigQuery and a second engine, and record the same snapshot/schema evidence. The current repo has templates only.
4. **AlloyDB:** create a short-lived PostgreSQL 18 cluster, exercise BigQuery federation plus an approved operational transaction, capture audit evidence, then delete the cluster. Check trial eligibility and regional pricing first.
5. **ADK + MCP + GUI:** connect scoped read-only tools, launch the Streamlit command center on Cloud Run, and show all five lab states. The current GUI reads local SQLite only for the case-action demo; cloud writes remain disabled until an AlloyDB-backed approval path is implemented and verified.

For the GUI to read live BigQuery demo tables, set `NUTRIERUDIA_GCP_PROJECT` and grant the Cloud Run service identity read access to the synthetic source tables. Also set `GOOGLE_CLOUD_PROJECT` and `BIGQUERY_LOCATION` for MCP Toolbox. The dashboard's lab labels still come from `lab_status.json`; set a lab to `live` only after recording its execution evidence.

## Likely API set

Finalize this list against the selected deployment and current product docs before enabling services:

- BigQuery: `bigquery.googleapis.com`
- Knowledge Catalog: `dataplex.googleapis.com`
- Lakehouse: `biglake.googleapis.com`
- Storage for synthetic exports and Iceberg data: `storage.googleapis.com`
- AlloyDB: `alloydb.googleapis.com`; private networking may require `servicenetworking.googleapis.com`
- ADK model calls: `aiplatform.googleapis.com`
- GUI and agent service: `run.googleapis.com`, `artifactregistry.googleapis.com`, `cloudbuild.googleapis.com`, `secretmanager.googleapis.com`
- Enable only other APIs required by the chosen Spark runtime, networking path, or deployment method.

Enabling an API is not the same as creating a resource, but enabled services can incur charges when used. BigQuery jobs/storage, Dataplex scans, Cloud Storage, Spark compute, Gemini tokens, Cloud Run, networking, and AlloyDB each need separate cost review. A budget alert is not a spend cap.

## Cleanup plan

Prefer a fresh, isolated project for this demonstration. After evidence capture:

1. Delete the Cloud Run service and built images.
2. Delete the AlloyDB cluster and instances; confirm deletion completes.
3. Delete BigLake catalogs/tables, BigQuery datasets/models, Dataplex context assets/scans, and the storage bucket.
4. Check Billing reports until usage stops. Disabling APIs alone does not stop resource charges.
5. If the project contains only this demo, deleting the entire isolated project is the strongest cleanup. Project deletion is irreversible and removes all its resources and data.

No deployment or cleanup command is provided until the project, region, billing status, and spending ceiling are agreed. This prevents a copy-paste command from creating or deleting resources in the wrong project.
