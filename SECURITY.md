# Security Policy

## Synthetic Data Boundary

NutriErudia uses **wholly synthetic data** (`NutritionLearning`). It contains no real children, households, schools, measurements, or clinical records. Do not upload real personal data or production credentials to this repository.

## Architectural Security Controls

- **Separate Consent Scopes:** Health and education records are gated independently; cross-domain access requires both scopes.
- **Read-Only Agent Tools:** `app/agents/consent_guardian.py` enforces an explicit tool allowlist, declared purpose validation, and blocks write tools from agent execution.
- **Human-Gated Writes:** Operational actions require a named caseworker to approve the exact `proposal_hash`, with idempotency keys and append-only audit logs.
- **Secret Hygiene:** `.env`, `.local/`, `.streamlit/secrets.toml`, and `data/generated/` are gitignored, and Gitleaks scans every push and pull request.

## Reporting a Vulnerability

If you discover a security issue in the code, callbacks, or SQL templates, please open a private GitHub Security Advisory or contact the repository maintainer rather than posting exploit details publicly.
