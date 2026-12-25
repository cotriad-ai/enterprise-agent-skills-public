"""Black-box checks for the arithmetic helper copied into exported skills."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "tooling/helpers/arithmetic.py"


class ArithmeticTests(unittest.TestCase):
    def invoke(self, *args, invalid=False):
        result = subprocess.run(
            [sys.executable, "-I", "-S", str(SCRIPT), *args],
            text=True, capture_output=True, timeout=8,
        )
        if invalid:
            self.assertEqual(result.returncode, 2, result)
            self.assertIn("error:", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(result.stdout, "")
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        data = json.loads(result.stdout)
        self.assertEqual(data["operation"], args[0])
        return data

    def test_folds_preserve_operand_order_and_fraction_precision(self):
        for command, expected in (
            ("add 0.1 0.2 -1/10 -2e-2", "9/50"),
            ("sub 12 2 3 -1/4", "29/4"),
            ("mul -3/2 0.2 5/6", "-1/4"),
            ("div 24 -1/2 4 2", "-6"),
            ("add 1/3 1/3 1/3", "1"),
        ):
            with self.subTest(command=command):
                data = self.invoke(*command.split())
                self.assertEqual(data["exact"], expected)
                self.assertFalse(data["approximate"])

    def test_precision_only_affects_the_display(self):
        data = self.invoke("div", "1", "3", "--precision", "8")
        self.assertEqual(data["exact"], "1/3")
        self.assertEqual(data["decimal"], "0.33333333")
        self.assertTrue(data["approximate"])
        data = self.invoke("div", "1", "8", "--precision", "2")
        self.assertEqual(data["decimal"], "0.12")
        self.assertEqual(data["exact"], "1/8")
        self.assertTrue(data["approximate"])

    def test_percentage_change_uses_original_value(self):
        self.assertEqual(self.invoke("percent", "80", "100")["decimal"], "25")
        self.assertEqual(self.invoke("percent", "100", "80")["decimal"], "-20")

    def test_integer_powers_and_exact_roots(self):
        for command, expected in (
            ("power -2/3 -3", "-27/8"),
            ("power 5 0", "1"),
            ("root 81/16 4", "3/2"),
            ("root -27 3", "-3"),
            ("root 0 8", "0"),
            ("root 1e-256 128", "1/100"),
        ):
            with self.subTest(command=command):
                self.assertEqual(self.invoke(*command.split())["exact"], expected)

    def test_approximate_real_values(self):
        for command, expected in (
            ("root 2 2", "1.41421356237"),
            ("root -2 3", "-1.25992104989"),
            ("log 2 e", "0.69314718056"),
            ("log 5 3", "1.46497352072"),
        ):
            with self.subTest(command=command):
                data = self.invoke(*command.split(), "--precision", "12")
                self.assertIsNone(data["exact"])
                self.assertTrue(data["approximate"])
                self.assertEqual(data["decimal"], expected)

    def test_root_rounding_near_halfway_points(self):
        for operand, expected in (
            ("1.5625", "1.2"),
            ("1.56250000000000000000000001", "1.3"),
            ("1.82249999999999999999999999", "1.3"),
            ("1.8225", "1.4"),
        ):
            with self.subTest(operand=operand):
                data = self.invoke("root", operand, "2", "--precision", "2")
                self.assertEqual(data["decimal"], expected)

    def test_logs_distinguish_verified_powers_from_nearby_values(self):
        for command, expected in (
            ("log 1", "0"),
            ("log 8 2", "3"),
            ("log 8 4", "3/2"),
            ("log 1e-256 10", "-256"),
            ("log 27/8 2/3", "-3"),
        ):
            with self.subTest(command=command):
                self.assertEqual(self.invoke(*command.split())["exact"], expected)
        data = self.invoke("log", "8.000000000000000000001", "2", "--precision", "3")
        self.assertEqual(data["decimal"], "3")
        self.assertIsNone(data["exact"])
        self.assertTrue(data["approximate"])
        near_one = "1." + "0" * 110 + "1"
        self.assertEqual(self.invoke("log", near_one, near_one)["exact"], "1")

    def test_scientific_notation_and_rounding_carry(self):
        self.assertEqual(self.invoke("scientific", "-0.00012")["scientific"], "-1.2e-4")
        self.assertEqual(self.invoke("scientific", "0")["scientific"], "0e+0")
        data = self.invoke("scientific", "999.9", "--precision", "3")
        self.assertEqual(data["scientific"], "1e+3")
        self.assertEqual(data["exact"], "9999/10")
        self.assertTrue(data["approximate"])

    def test_ratios_and_proportions(self):
        self.assertEqual(self.invoke("ratio", "1.5", "9/4")["ratio"], "2:3")
        self.assertEqual(self.invoke("ratio", "1", "-2")["ratio"], "-1:2")
        self.assertEqual(self.invoke("proportion", "2", "3", "8")["exact"], "12")

    def test_domain_and_argument_errors(self):
        for command in (
            "div 1 0", "add 2/0 8", "log 2 1", "log 0 2", "log 2 -2", "root -1 2",
            "root 7 0", "power 0 0", "power 0 -1", "power 8 0.5", "ratio 1 0",
            "proportion 1 2 0", "proportion 0 3 8", "percent 0 5", "percent -4 2",
            "mul 1", "sub 1 2 --typo", "scientific 1 2", "log 8 2 3",
        ):
            with self.subTest(command=command):
                self.invoke(*command.split(), invalid=True)

    def test_reject_nonliteral_and_excessive_inputs(self):
        for token in ("NaN", "-Infinity", "0x10", "2**31", "print(1)", "4e999999", "1" * 129):
            with self.subTest(token=token):
                self.invoke("add", "1", token, invalid=True)
        for command in (
            "root 1 129", "power 2 -129", "power 1e256 100", "add 1 2 --precision 0",
            "sub 1 2 --precision 101", "mul " + "1e256 " * 5, "add " + "1 " * 65,
        ):
            with self.subTest(command=command):
                self.invoke(*command.split(), invalid=True)


if __name__ == "__main__":
    unittest.main()
