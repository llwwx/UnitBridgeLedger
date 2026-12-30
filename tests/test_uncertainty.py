"""Regression cases for uncertainty."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import unitbridgeledger as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="uncertainty"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class UncertaintyTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("uncertainty.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "uncertainty.json"), "--json"]), 0)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_affine_and_area_spreads(self):
        probe, plot = check()["details"]["rows"]
        self.assertAlmostEqual(probe["output"], 0)
        self.assertAlmostEqual(probe["output_uncertainty"], 1)
        self.assertEqual((plot["output"], plot["output_uncertainty"]), (20000, 500))

    def test_inverse_and_zero_spread(self):
        row = load()["rows"][0]
        result = check(rows=[{**row, "from": "degC", "to": "degF", "value": 0, "uncertainty": 1}])
        converted = result["details"]["rows"][0]
        self.assertAlmostEqual(converted["output"], 32)
        self.assertAlmostEqual(converted["output_uncertainty"], 1.8)
        self.assertEqual(
            check(rows=[dict(row, uncertainty=0)])["details"]["rows"][0]["output_uncertainty"], 0
        )

    def test_large_values_isolated(self):
        rows = [
            {"id": "big", "from": "km", "to": "m", "value": 1e308},
            {"id": "same", "from": "km", "to": "km", "value": 1e308},
        ]
        result = check(rows=rows)
        self.assertFalse(result["ok"])
        self.assertEqual(result["details"]["rows"][0]["reason"], "numeric_overflow")
        self.assertEqual(result["details"]["rows"][1]["output"], 1e308)

    def test_invalid_uncertainty_and_interval(self):
        probe = load()["rows"][0]
        for bad in (None, True, -1):
            with self.assertRaises(ValueError):
                check(rows=[dict(probe, uncertainty=bad)])
        result = check(rows=[dict(probe, to="deltaC")])
        self.assertEqual(result["summary"]["converted_uncertainties"], 0)
        self.assertEqual(result["details"]["rows"][0]["reason"], "incompatible_dimension")
