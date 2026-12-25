"""Behavioral checks for the optional, isolated SymPy helper."""
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "tooling/helpers/symbolic.py"


@unittest.skipUnless(importlib.util.find_spec("sympy"), "requires the optional SymPy environment")
class SymbolicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tooling.helpers import symbolic
        cls.helper = symbolic

    def solve(self, operation, *operands):
        return self.helper.compute(operation, operands)

    def reject(self, *cases):
        for case in cases:
            with self.subTest(case=case), self.assertRaises((ValueError, ArithmeticError, SyntaxError)):
                self.solve(*case)

    def test_numeric_assignments_are_exact_and_complete(self):
        result = self.solve("evaluate", "log(x, 2) + y*z + cos(pi)", "z=1/3", "x=8", "y=-.5")
        self.assertEqual(result, {"domain": [], "expression": "11/6", "answer": "11/6"})
        self.reject(
            ("evaluate", "x+y", "x=1"),
            ("evaluate", "x", "x=2", "x=3"),
            ("evaluate", "x", "x=1", "y=1"),
            ("evaluate", "x-x"),
            ("evaluate", "x", "x=nan"),
            ("evaluate", "x", "x=1/0"),
        )

    def test_source_is_not_executed_or_parsed_by_sympy(self):
        with patch("builtins.print", side_effect=AssertionError("unexpected call")):
            self.reject(
                ("evaluate", "print(42)"),
                ("evaluate", "__import__('os')"),
                ("evaluate", "x.__class__", "x=1"),
                ("evaluate", "sin.__call__(1)"),
                ("evaluate", "(lambda: 12)()"),
                ("evaluate", "sin(x=0)"),
                ("evaluate", "1//2"),
                ("evaluate", "0b10+0xA"),
                ("evaluate", "1.0"),
                ("evaluate", "x**y", "x=2", "y=3"),
                ("evaluate", "1\n+2"),
                ("linear", "cos(0)", "1"),
            )

    def test_limits_are_applied_before_expansion(self):
        self.reject(
            ("evaluate", "1" * 221),
            ("evaluate", "1000000000000"),
            ("linear", "1" * 41, "1"),
            ("derivative", "x**13", "x"),
            ("derivative", "sin(cos(exp(x)))", "x"),
            ("polynomial", "+".join(["x"] * 30)),
            ("derivative", "x**4", "x", "5"),
            ("taylor", "x**3", "x", "0", "9"),
        )
        with patch.object(self.helper.sp, "expand", side_effect=AssertionError("expanded too soon")):
            self.reject(
                ("polynomial", "((x+y+z+1)**12)**12"),
                ("polynomial", "(x+y+z+pi+E+sin(1))**12"),
            )

    def test_real_domain_survives_cancellation(self):
        self.reject(
            ("evaluate", "x/x", "x=0"),
            ("evaluate", "0**0"),
            ("evaluate", "0**-1"),
            ("evaluate", "log(-1)"),
            ("evaluate", "log(1,1)"),
            ("evaluate", "log(2,-1)"),
            ("evaluate", "log(x)-log(x)", "x=-1"),
            ("evaluate", "1/(sin(1)**2+cos(1)**2-1)"),
            ("limit", "(log)(x)-(log)(x)", "x", "-1"),
            ("limit", "x + y/y", "x", "1"),
        )
        reduced = self.solve("derivative", "x/x", "x")
        self.assertEqual(reduced["answer"], "0")
        self.assertEqual(reduced["domain"], ["Ne(x, 0)"])

    def test_polynomial_expansion_and_linear_equation(self):
        data = self.solve("polynomial", "(x-y)**2+z")
        self.assertEqual(data["answer"], "x**2 - 2*x*y + y**2 + z")
        self.assertEqual(self.solve("linear", "-1/2", "1"), {"x": "2"})
        self.reject(("polynomial", "1/x"), ("polynomial", "sin(x)"), ("linear", "0", "3"))

    def test_quadratic_reports_only_distinct_real_roots(self):
        for constant, discriminant, roots in (("8", "4", ["2", "4"]), ("9", "0", ["3"]), ("10", "-4", [])):
            with self.subTest(constant=constant):
                result = self.solve("quadratic", "1", "-6", constant)
                self.assertEqual(result, {"discriminant": discriminant, "real_roots": roots})
        self.reject(("quadratic", "0", "1", "2"))

    def test_unique_systems_and_cross_product_order(self):
        self.assertEqual(self.solve("system", *"1 2 1 1 -2 0".split()), {"x": "1/2", "y": "1/4"})
        result = self.solve("system", *"1 1 0 3 0 1 1 5 1 0 1 4".split())
        self.assertEqual(result, {"x": "1", "y": "2", "z": "3"})
        self.assertEqual(self.solve("vector", *"1 2 3 4 5 6".split()), {"dot": "32", "cross": ["-3", "6", "-3"]})
        self.reject(("system", *"1 2 3 2 4 6".split()), ("system", *"1 2 3 2 4 5".split()))

    def test_angle_units_and_tangent_poles(self):
        self.assertEqual(self.solve("trig", "sin", "30", "deg")["answer"], "1/2")
        self.assertAlmostEqual(float(self.solve("trig", "sin", "1/2", "rad")["approximation"]), 0.479425538604203)
        self.reject(("trig", "tan", "90", "deg"), ("trig", "sin", "30", "degrees"))

    def test_derivative_gradient_and_restrictions(self):
        self.assertEqual(self.solve("derivative", "x**4", "x", "2")["answer"], "12*x**2")
        derivative = self.solve("derivative", "log(x)+x*y", "x")
        self.assertEqual(derivative["domain"], ["x > 0"])
        self.assertEqual(derivative["answer"], "y + 1/x")
        gradient = self.solve("gradient", "x**2*y+z")
        self.assertEqual(gradient["gradient"], {"x": "2*x*y", "y": "x**2", "z": "1"})

    def test_integrals_verify_orientation_and_exclusions(self):
        result = self.solve("integral", "2*x+3*y", "x")
        self.assertEqual(result["answer"], "x**2 + 3*x*y")
        self.assertIn("independent of x", result["constant"])
        result = self.solve("definite", "x**2", "x", "2", "-1")
        self.assertEqual(result["antiderivative"], "x**3/3")
        self.assertEqual(result["answer"], "-3")
        self.reject(("integral", "sin(x)", "x"), ("definite", "x/x", "x", "-1", "1"))

    def test_limits_and_taylor_polynomials(self):
        self.assertEqual(self.solve("limit", "(x**2-1)/(x-1)", "x", "1")["answer"], "2")
        self.assertEqual(self.solve("limit", "sin(x)/x", "x", "0")["answer"], "1")
        self.assertEqual(self.solve("limit", "exp(1/x)", "x", "0", "left")["answer"], "0")
        self.assertEqual(self.solve("taylor", "cos(x)", "x", "0", "4")["answer"], "x**4/24 - x**2/2 + 1")
        self.assertEqual(self.solve("taylor", "x**3", "x", "2", "1")["answer"], "12*x - 16")
        self.reject(
            ("limit", "1/x", "x", "0"),
            ("limit", "exp(1/x)", "x", "0", "right"),
            ("limit", "sin(1/x)", "x", "0"),
            ("taylor", "x/x", "x", "0", "2"),
        )

    def test_cli_handles_negative_arguments_and_rejects_malformed_input(self):
        def cli(*args):
            return subprocess.run(
                [sys.executable, "-I", "-B", str(SCRIPT), *args], capture_output=True, text=True, timeout=10
            )

        valid = cli("evaluate", "-x**2", "x=-1/2")
        self.assertEqual(valid.returncode, 0, valid.stderr)
        self.assertEqual(json.loads(valid.stdout)["answer"], "-1/4")
        fraction = cli("linear", "-1/2", "1")
        self.assertEqual(json.loads(fraction.stdout), {"x": "2"})
        for args in (("evaluate", "x+("), ("trig", "tan", "270", "deg"), ("linear",)):
            with self.subTest(args=args):
                invalid = cli(*args)
                self.assertEqual(invalid.returncode, 2, invalid.stderr)
                self.assertEqual(invalid.stdout, "")
                self.assertNotIn("Traceback", invalid.stderr)


if __name__ == "__main__":
    unittest.main()
