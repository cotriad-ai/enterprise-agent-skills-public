"""Check the packaged statistics CLI in an isolated standard-library process."""

from fractions import Fraction
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "tooling/helpers/statistics_calc.py"


class StatisticsTests(unittest.TestCase):
    def invoke(self, *args, error=None):
        result = subprocess.run(
            [sys.executable, "-I", "-S", str(SCRIPT), *args],
            capture_output=True, text=True, timeout=10,
        )
        if error is not None:
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual(result.stdout, "")
            self.assertNotIn("Traceback", result.stderr)
            self.assertIn(error, result.stderr)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        answer = json.loads(result.stdout)
        self.assertEqual(answer["operation"], args[0])
        self.assertIs(answer["exact"], args[0] != "normal")
        return answer

    def test_intersection_union_and_complements(self):
        result = self.invoke("events", "0.4", "0.5", "0.2")
        self.assertEqual(result["union"], "7/10")
        self.assertEqual(result["complement_a"], "3/5")
        self.assertEqual(result["complement_b"], "1/2")
        self.assertEqual(result["neither"], "3/10")
        self.assertEqual(self.invoke("events", ".8", ".7", ".5")["neither"], "0")
        self.invoke("events", ".8", ".7", ".49", error="inconsistent")
        self.invoke("events", ".8", ".7", ".71", error="inconsistent")

    def test_conditioning_denominator_and_impossible_events(self):
        self.assertEqual(self.invoke("conditional", "0.2", "0.5")["probability"], "2/5")
        self.assertEqual(self.invoke("conditional", ".3", ".3")["probability"], "1")
        self.invoke("conditional", "0", "0", error="positive probability")
        self.invoke("conditional", ".3", ".2", error="exceeds")
        self.invoke("conditional", "-.3", ".2", error="between 0 and 1")

    def test_bayes_normalization(self):
        result = self.invoke("bayes", "0.2", "0.8", "0.1")
        self.assertEqual(result["evidence"], "6/25")
        self.assertEqual(result["posterior"], "2/3")
        # Identical likelihoods should leave the prior unchanged.
        self.assertEqual(self.invoke("bayes", ".31", ".7", ".7")["posterior"], "31/100")
        self.invoke("bayes", ".2", "0", "0", error="zero-probability")
        self.invoke("bayes", ".2", "1.1", "0", error="between 0 and 1")

    def test_ordered_and_unordered_selection(self):
        result = self.invoke("count", "5", "2")
        self.assertEqual(result["combinations"], "10")
        self.assertEqual(result["permutations"], "20")
        empty = self.invoke("count", "0", "0")
        self.assertEqual((empty["combinations"], empty["permutations"]), ("1", "1"))
        self.assertEqual(self.invoke("count", "200", "200")["permutations"], str(math.factorial(200)))
        for n, k in (("5", "6"), ("5", "-1"), ("2.0", "1"), ("201", "1"), ("9" * 30, "0")):
            with self.subTest(n=n, k=k):
                self.invoke("count", n, k, error="error:")

    def test_binomial_mass_and_boundaries(self):
        self.assertEqual(self.invoke("binomial", "4", "2", ".5")["probability"], "3/8")
        self.assertEqual(self.invoke("binomial", "0", "0", "0")["probability"], "1")
        self.assertEqual(self.invoke("binomial", "4", "4", "1")["probability"], "1")
        self.assertEqual(self.invoke("binomial", "4", "3", "1")["probability"], "0")
        masses = [self.invoke("binomial", "3", str(k), ".2")["probability"] for k in range(4)]
        self.assertEqual(sum(map(Fraction, masses)), 1)
        self.invoke("binomial", "3", "4", ".5", error="k <= n")
        self.invoke("binomial", "4", "3", "-.01", error="between 0 and 1")

    def test_exact_extreme_binomial(self):
        result = self.invoke("binomial", "200", "200", ".000000000000000001")
        self.assertEqual(result["probability"], "1/1" + "0" * 3600)

    def test_normal_interval_and_domain(self):
        result = self.invoke("normal", "10", "2", "8", "12")
        self.assertAlmostEqual(result["probability"], 0.6826894921370859, places=14)
        self.assertEqual(self.invoke("normal", "0", "1", "4", "4")["probability"], 0)
        self.invoke("normal", "0", "0", "0", "1", error="positive")
        self.invoke("normal", "0", "-1", "0", "1", error="positive")
        self.invoke("normal", "0", "1", "1", "0", error="lower bound")

    def test_normal_tails_and_nearly_coincident_bounds(self):
        right = self.invoke("normal", "0", "1", "8", "9")
        left = self.invoke("normal", "0", "1", "-9", "-8")
        self.assertEqual(left["probability"], right["probability"])
        self.assertTrue(math.isclose(right["probability"], 6.21983198586583e-16, rel_tol=1e-12))
        narrow = self.invoke("normal", "0", "1", "1", "1.00000000000000001")
        self.assertTrue(math.isclose(narrow["probability"], 2.419707245191434e-18, rel_tol=1e-12))
        underflow = self.invoke("normal", "0", "1", "40", "41")
        self.assertEqual(underflow["probability"], 0)
        self.assertIn("warning", underflow)

    def test_summary_with_ties_and_signed_decimals(self):
        result = self.invoke("describe", "1.5", "-.5", "-0.5", "+1.50")
        self.assertEqual(result["count"], 4)
        self.assertEqual(result["mean"], "1/2")
        self.assertEqual(result["median"], "1/2")
        self.assertEqual(result["modes"], ["-1/2", "3/2"])
        self.assertEqual(result["range"], "2")
        single = self.invoke("describe", "-4")
        self.assertEqual(single["modes"], [])
        self.assertEqual(single["minimum"], single["maximum"])
        self.assertEqual(self.invoke("describe", "1", "8", "1")["modes"], ["1"])

    def test_unbiased_variance(self):
        self.assertEqual(self.invoke("variance", "1", "2", "3")["sample_variance"], "1")
        self.assertEqual(self.invoke("variance", "1", "1", "2")["sample_variance"], "1/3")
        self.assertEqual(self.invoke("variance", "0.1", ".2")["sample_variance"], "1/200")
        self.invoke("variance", "1", error="observations")

    def test_paired_least_squares(self):
        result = self.invoke("regression", "1", "1", "2", "2", "3", "2")
        self.assertEqual(result["count"], 3)
        self.assertEqual(result["slope"], "1/2")
        self.assertEqual(result["intercept"], "2/3")
        self.assertEqual(result["r_squared"], "3/4")
        descending = self.invoke("regression", "999999999999999998", "1", "999999999999999999", "0")
        self.assertEqual(descending["slope"], "-1")
        self.assertEqual(descending["intercept"], "999999999999999999")
        self.assertEqual(descending["r_squared"], "1")

    def test_degenerate_or_unpaired_regression(self):
        constant = self.invoke("regression", "0", "3", "2", "3")
        self.assertEqual(constant["slope"], "0")
        self.assertEqual(constant["intercept"], "3")
        self.assertIsNone(constant["r_squared"])
        self.invoke("regression", "1", "2", "1", "4", error="constant x")
        self.invoke("regression", "1", "2", "3", error="pairs")
        self.invoke("regression", "1", "2", error="observations")

    def test_rejects_untrusted_or_malformed_input(self):
        for value in ("1e3", "Infinity", "NaN", "0_1", " 1", "1+2", "1/2", "1,2", "9" * 19):
            with self.subTest(value=value):
                self.invoke("describe", value, error="error:")
        self.invoke("unknown", "1", error="error:")
        self.invoke("events", "0", "0", error="expected events")
        self.invoke("normal", "0", "1", "0", "1", "0", error="expected normal")
        self.invoke("describe", error="error:")

    def test_observation_bounds(self):
        self.assertEqual(self.invoke("describe", *(["0"] * 1000))["count"], 1000)
        self.invoke("variance", *(["1"] * 1001), error="observations")
        self.invoke("regression", *(["1", "2"] * 1001), error="too many")


if __name__ == "__main__":
    unittest.main()
