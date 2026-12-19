import os
import tempfile
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parents[1] / "app" / "command_center.py")


class CommandCenterTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self._old_data_dir = os.environ.get("NUTRIERUDIA_DATA_DIR")
        os.environ["NUTRIERUDIA_DATA_DIR"] = self._temp.name

    def tearDown(self) -> None:
        if self._old_data_dir is None:
            os.environ.pop("NUTRIERUDIA_DATA_DIR", None)
        else:
            os.environ["NUTRIERUDIA_DATA_DIR"] = self._old_data_dir
        self._temp.cleanup()

    def test_command_center_shows_all_five_lab_sections(self) -> None:
        app = AppTest.from_file(APP_PATH, default_timeout=30).run()
        self.assertEqual([], list(app.exception))
        self.assertEqual(5, len(app.tabs))
        self.assertIn("Five lab concepts, one NutriErudia story", [item.value for item in app.subheader])

    def test_synthetic_cohort_populates_dashboard_charts(self) -> None:
        app = AppTest.from_file(APP_PATH, default_timeout=60).run()
        app.button[0].click().run()
        self.assertEqual([], list(app.exception))
        self.assertTrue(any(metric.label == "Synthetic children" for metric in app.metric))


if __name__ == "__main__":
    unittest.main()
