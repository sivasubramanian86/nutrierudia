# Cross-cloud Iceberg plan

The project uses Lakehouse runtime catalog federation and its Apache Iceberg REST endpoint. It preserves remote table files and disables cross-cloud block caching in the example configuration. The old BigLake metastore (classic) is not the target; Google now recommends the Lakehouse runtime catalog.

## Sources

| Catalog | Example source | Purpose scope | Data movement |
|---|---|---|---|
| `education_gcp` | Google Cloud Storage Iceberg | Education | Metadata cataloged; table files remain in Cloud Storage. |
| `health_aws` | AWS Glue and S3 Iceberg | Health | Remote files read in place through Lakehouse federation. |
| `case_snowflake` | Snowflake Horizon Iceberg | Case management | Remote tables queried in place; no ETL copy. |

These are target connections only. This repository contains no real source credentials, cloud resource IDs, or real child data. They are not provisioned until an owner supplies approved endpoints, IAM, and budget.

## Consent boundaries

Health and education use separate catalogs and scopes. The only cross-domain view requires both consent flags and exposes pseudonymous synthetic IDs. Production deployments must apply dataset IAM, policy tags, row access policies, and purpose checks before making a cross-domain query available. Knowledge Catalog context does not grant data access.

## Provision and query

1. Create a Lakehouse runtime catalog and GCP education namespace.
2. Create AWS Glue and Snowflake Horizon federated catalogs with service identity or OIDC federation. Grant least-privilege read access to specific Iceberg namespaces.
3. Keep cross-cloud block caching disabled if policy forbids local data blocks. Review egress costs before enabling it.
4. Replace `PROJECT_ID` in `sql/04_lakehouse_views.sql` with the catalog-owning project ID, then run after all namespaces are approved and available.
5. Validate that the actual remote schemas match the documented table contracts before creating views.

Nothing here claims that a catalog or query is live. Google Cloud documents the four-part BigQuery path as `project.federated_catalog.namespace.table`.
