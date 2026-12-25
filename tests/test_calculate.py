"""Exercise the same isolated, standalone CLI used in exported skills."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "tooling/helpers/calculate.py"


class CalculateTests(unittest.TestCase):
    def invoke(self, *args, error=None):
        result = subprocess.run(
            [sys.executable, "-I", "-S", str(SCRIPT), *args],
            capture_output=True, text=True, timeout=10,
        )
        if error is not None:
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn(error, result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(result.stdout, "")
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def csv(self, content, error=None):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "costs.csv"
            path.write_bytes(content.encode("utf-8"))
            response = self.invoke("csv", str(path), error=error)
            self.assertEqual(path.read_bytes(), content.encode("utf-8"))
            return response

    def test_signed_sum(self):
        result = self.invoke("sum", "--unit", "USD", "0.10", "0.20", "-0.05")
        self.assertEqual(result, {"unit": "USD", "count": 3, "total": "0.25"})

    def test_fractional_quantity(self):
        result = self.invoke("cost", "--unit", "GBP", "2.5", "0.013")
        self.assertEqual(result, {"unit": "GBP", "count": 1, "total": "0.0325"})

    def test_delta_order(self):
        self.assertEqual(self.invoke("delta", "--unit", "hours", "4.5", "3")["total"], "-1.5")

    def test_preserves_precision_beyond_default_decimal_context(self):
        result = self.invoke("sum", "--unit", "USD", "9" * 60, "0.01")
        self.assertEqual(result["total"], "9" * 60 + ".01")
        result = self.invoke("cost", "--unit", "USD", "9" * 80, "9" * 80)
        self.assertEqual(result["total"], str((10**80 - 1) ** 2))

    def test_credit_rollup_bom_quoted_id_and_reordered_fields(self):
        result = self.csv('\ufeffunit,id,amount\r\nUSD,"line,1",25.24\r\nUSD,line2,-4.99\r\n')
        self.assertEqual(result, {"unit": "USD", "count": 2, "total": "20.25"})

    def test_cost_rollup(self):
        result = self.csv("id,unit,quantity,unit_cost\n1,USD,2,0.12\n2,USD,0.5,0.33\n")
        self.assertEqual(result, {"unit": "USD", "count": 2, "total": "0.405"})

    def test_invalid_csv_structure(self):
        for content, diagnostic in (
            ("", "expected exactly"),
            ("id,amount\nA,1\n", "expected exactly"),
            ("id,unit,amount,amount\nA,USD,1,2\n", "expected exactly"),
            ("id,unit,amount,tax\nA,USD,1,2\n", "expected exactly"),
            ("id,unit,amount\n", "at least one data row"),
            ("id,unit,amount\nA,USD\n", "wrong number"),
            ("id,unit,amount\nA,USD,5,6\n", "wrong number"),
            ('id,unit,amount\nA,USD,"3', "unexpected end"),
        ):
            with self.subTest(content=content):
                self.csv(content, diagnostic)

    def test_rejects_entire_batch_on_bad_row(self):
        for row, diagnostic in (
            (" A ,USD,2", "duplicate id"),
            ("B,EUR,2", "mixed units"),
            ("B,,2", "unit label"),
            (",USD,2", "nonblank"),
            ("B,USD,NaN", "plain decimal"),
            ("B,USD,=1+1", "plain decimal"),
            ("B,USD,", "plain decimal"),
        ):
            with self.subTest(row=row):
                self.csv(f"id,unit,amount\nA,USD,1\n{row}\n", diagnostic)
        self.csv("id,unit,quantity,unit_cost\nA,EUR,1,-3\n", "nonnegative")

    def test_invalid_direct_inputs(self):
        for value in ("NaN", "Infinity", "1e99", "1_000", "1,000", "1 USD", "0" * 81):
            with self.subTest(value=value):
                self.invoke("sum", "--unit", "USD", value, error="error:")
        self.invoke("cost", "--unit", "USD", "-2", "3", error="nonnegative")
        self.invoke("sum", "--unit", "USD", error="required")


if __name__ == "__main__":
    unittest.main()
