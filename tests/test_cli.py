"""Run the actual command-line entry point as a subprocess."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from inventory_analytics.__main__ import MAX_BYTES

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/observation.json"


def run_cli(path, *args):
    return subprocess.run(
        [sys.executable, "-m", "inventory_analytics", str(path), *args],
        cwd=ROOT, capture_output=True, text=True, timeout=10,
    )


class CliTests(unittest.TestCase):
    def test_json_output(self):
        run = run_cli(EXAMPLE)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stderr, "")
        expected = json.loads((ROOT / "examples/expected-report.json").read_text())
        self.assertEqual(json.loads(run.stdout), expected)

    def test_csv_output(self):
        run = run_cli(EXAMPLE, "--format", "review-csv")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stdout, (ROOT / "examples/expected-review.csv").read_text())

    def test_configuration_reaches_core(self):
        run = run_cli(EXAMPLE, "--overlap-mode", "off")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["summary"]["retained_detections"], 5)

    def test_bad_input_rejected_without_partial_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            for raw in (b'{', b'{"a":1,"a":2}', b'{"a":NaN}', b'\xff', b'[]', b' ' * (MAX_BYTES + 1)):
                path.write_bytes(raw)
                with self.subTest(raw=raw[:20]):
                    run = run_cli(path)
                    self.assertEqual(run.returncode, 2)
                    self.assertEqual(run.stdout, "")
                    self.assertIn("Input error:", run.stderr)
                    self.assertNotIn("Traceback", run.stderr)

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = run_cli(Path(tmp) / "missing.json")
            self.assertEqual(run.returncode, 2)
            self.assertEqual(run.stdout, "")
            self.assertIn("cannot read input", run.stderr)

    def test_invalid_setting(self):
        run = run_cli(EXAMPLE, "--confidence", "nan")
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stdout, "")
        self.assertIn("Input error", run.stderr)


if __name__ == "__main__":
    unittest.main()
