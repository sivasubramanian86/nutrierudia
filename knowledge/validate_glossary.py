#!/usr/bin/env python3
"""Validate local glossary completeness and source references."""

import json
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parent
REQUIRED_TERMS = {
    "Stunting", "Wasting", "Underweight", "Anaemia", "Chronic Absenteeism",
    "Learning Poverty", "Out-of-School", "Dropout", "Scheme Eligibility", "Consent Scope",
}


def validate() -> list[str]:
    glossary = json.loads((ROOT / "glossary.json").read_text(encoding="utf-8"))
    errors: list[str] = []
    terms = [entry["term"] for entry in glossary["entries"]]
    if len(terms) != len(set(terms)):
        errors.append("duplicate glossary term")
    if not REQUIRED_TERMS.issubset(terms):
        errors.append(f"missing terms: {sorted(REQUIRED_TERMS - set(terms))}")
    for entry in glossary["entries"]:
        for key in ("definition", "source_document", "owner", "last_reviewed", "constraints"):
            if not entry.get(key):
                errors.append(f"{entry.get('term')}: missing {key}")
        if entry.get("source_document") and not (ROOT / entry["source_document"]).is_file():
            errors.append(f"{entry['term']}: source document missing")
        try:
            date.fromisoformat(entry["last_reviewed"])
        except (KeyError, ValueError):
            errors.append(f"{entry.get('term')}: invalid last_reviewed date")
    return errors


if __name__ == "__main__":
    problems = validate()
    if problems:
        raise SystemExit("\n".join(problems))
    print("Glossary valid: 10 sourced terms with owners and review dates.")
