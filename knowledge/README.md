# Knowledge Catalog context

`glossary.json` and `context_rules.md` are the validated local semantic sources. `context_bundle/` is a starting Open Knowledge Format bundle for the Google Cloud Data Agent Kit `curate-context` skill. The bundle is not published to a Google Cloud project.

Validate local materials:

```powershell
python knowledge/validate_glossary.py
```

To publish, install the official Data Agent Kit and scoped `@google-cloud/kcmd`, initialize the bundle against a project with the required Knowledge Catalog permissions, preview with `kcmd ... --dry-run`, review the proposed changes, then publish only after a human approves. Context sets are Preview; publishing is not part of local verification.
