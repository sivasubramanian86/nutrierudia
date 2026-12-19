-- Template for approved AlloyDB and BigQuery connectivity.
-- Install the supported bigquery_fdw extension, then configure its server and
-- user mapping with secret-managed credentials. Never commit credentials.
CREATE EXTENSION IF NOT EXISTS bigquery_fdw;
-- Server / user mapping statements depend on project IAM and extension version.
-- Keep the operational tables in AlloyDB; expose only reviewed BigQuery views.
