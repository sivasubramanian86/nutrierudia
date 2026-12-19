# Agent application boundary

The local ledger in `ledger.py` demonstrates purpose-specific consent, proposal-bound caseworker approval, idempotent writes, and audit records. `agents/consent_guardian.py` contains ADK-compatible before and after tool callbacks. Its SQLite consent source is local demo only; do not deploy it as live authorization.

The multi-agent design uses separate nutrition, learning, and caseworker companion agents. Read-only MCP tools return synthetic records or aggregates. The caseworker companion can draft a proposal but has no write tool. A human confirms the exact proposal before the AlloyDB write path. See `../toolbox/tools.yaml` and `../alloydb/`.

Production checklist: replace local consent lookup with authenticated AlloyDB policy check; use workload identity; scope BigQuery views; disable catalog result caching; redact tool logs; test withdrawal races; add retention and access review. No production service is configured here.
