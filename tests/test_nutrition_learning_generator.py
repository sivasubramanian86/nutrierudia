import csv
import gzip
import hashlib
import inspect
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "data" / "generator"))

from generate_nutrition_learning import TABLE_FIELDS, generate  # noqa: E402


def read_rows(directory: Path, table: str) -> list[dict[str, str]]:
    with gzip.open(directory / f"{table}.csv.gz", "rt", encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class NutritionLearningGeneratorTests(unittest.TestCase):
    def test_defaults_and_synthetic_coverage_contract(self) -> None:
        self.assertEqual(20_000, inspect.signature(generate).parameters["children"].default)
        self.assertEqual(24, inspect.signature(generate).parameters["months"].default)
        with tempfile.TemporaryDirectory() as temp:
            generate(Path(temp), seed=1, children=120, months=24)
            children = read_rows(Path(temp), "children")
            self.assertEqual({"TN-D01", "TN-D02", "TN-D03"}, {row["district"] for row in children})
            self.assertEqual({"urban", "semi_urban", "rural"}, {row["urban_rural"] for row in children})

    def test_seed_reproduces_identical_archives(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            left, right = Path(temp) / "left", Path(temp) / "right"
            generate(left, seed=17, children=24, months=24)
            generate(right, seed=17, children=24, months=24)
            for table in TABLE_FIELDS:
                self.assertEqual(
                    hashlib.sha256((left / f"{table}.csv.gz").read_bytes()).digest(),
                    hashlib.sha256((right / f"{table}.csv.gz").read_bytes()).digest(),
                )

    def test_scopes_gate_child_level_rows(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            generate(directory, seed=8, children=80, months=24)
            children = {row["child_id"]: row for row in read_rows(directory, "children")}
            for row in read_rows(directory, "growth_measurements"):
                self.assertEqual("True", children[row["child_id"]]["consent_health"])
            for table in ("attendance", "learning_assessments"):
                for row in read_rows(directory, table):
                    self.assertEqual("True", children[row["child_id"]]["consent_education"])
            for table in ("meals", "household_shocks"):
                for row in read_rows(directory, table):
                    child = children[row["child_id"]]
                    self.assertEqual("True", child["consent_health"])
                    self.assertEqual("True", child["consent_education"])
            for row in read_rows(directory, "referrals"):
                self.assertEqual("True", children[row["child_id"]][row["consent_scope"]])

    def test_schema_headers_and_enrollment_states(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            generate(directory, seed=2, children=120, months=24)
            for table, fields in TABLE_FIELDS.items():
                with gzip.open(directory / f"{table}.csv.gz", "rt", encoding="utf-8", newline="") as stream:
                    self.assertEqual(list(fields), next(csv.reader(stream)))
            statuses = {row["enrolment_status"] for row in read_rows(directory, "children")}
            self.assertIn("not_school_age", statuses)
            self.assertTrue(statuses & {"never_enrolled", "out_of_school", "dropout"})
            rules = read_rows(directory, "schemes")[0]["eligibility_rules_json"]
            self.assertIsInstance(json.loads(rules), dict)


if __name__ == "__main__":
    unittest.main()
