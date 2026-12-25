"""Check the offline science CLI, including units and rejected measurements."""
import json
from pathlib import Path
import subprocess
import sys
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "tooling/helpers/science.py"


class ScienceTests(unittest.TestCase):
    def invoke(self, *args, invalid=False):
        result = subprocess.run(
            [sys.executable, "-I", "-S", str(SCRIPT), *args],
            text=True, capture_output=True, timeout=10,
        )
        if invalid:
            self.assertEqual(result.returncode, 2, result.stdout)
            self.assertEqual(result.stdout, "")
            self.assertIn("error:", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout)

    def test_conversion_groups_in_both_directions(self):
        for left, source, right, target in (
            ("1", "km", "100000", "cm"), ("1", "h", "3600000", "ms"),
            ("1", "kg", "1000000", "mg"), ("36", "km/h", "10", "m/s"),
            ("1", "m3", "1000000", "mL"), ("1", "atm", "101.325", "kPa"),
            ("1", "kN", "1000", "N"), ("1", "kJ", "1000", "J"),
            ("1", "MHz", "1000000", "Hz"), ("2", "A", "2000", "mA"),
            ("1", "V", "1000", "mV"), ("2", "kohm", "2000", "ohm"),
            ("1.25", "kW", "1250", "W"),
            ("68", "F", "20", "C"), ("100", "C", "373.15", "K"),
            ("-459.67", "F", "0", "K"), ("-40", "F", "-40", "C"),
        ):
            with self.subTest(source=source, target=target):
                self.assertEqual(self.invoke("convert", left, source, target),
                                 {"value": right, "unit": target})
                self.assertEqual(self.invoke("convert", right, target, source),
                                 {"value": left, "unit": source})

    def test_dimension_and_temperature_limits(self):
        for bad in ("1 M m", "1 m kg", "1 C m", "1 C", "1 K k", "-1e-34 K K",
                    "-273.1500000001 C F", "-459.6700001 F C"):
            with self.subTest(bad=bad):
                self.invoke("convert", *bad.split(), invalid=True)

    def test_precision_and_decimal_cancellation(self):
        self.assertEqual(self.invoke("convert", "1", "km/h", "m/s")["value"],
                         "0.2777777777777777777777777777777778")
        self.assertEqual(self.invoke("convert", "-273.1499999999999999999999999999999", "C", "K")["value"],
                         "0.0000000000000000000000000000001")

    def test_kinematics_signed_displacement(self):
        self.assertEqual(self.invoke("kinematics", "2", "3", "4"), {
            "final_velocity": {"value": "14", "unit": "m/s"},
            "displacement": {"value": "32", "unit": "m"},
        })
        reversed_motion = self.invoke("kinematics", "2", "-2", "3")
        self.assertEqual(reversed_motion["final_velocity"]["value"], "-4")
        self.assertEqual(reversed_motion["displacement"]["value"], "-3")
        self.assertEqual(self.invoke("kinematics", "-3", "0", "0")["displacement"]["value"], "0")

    def test_net_force_and_kinetic_energy(self):
        self.assertEqual(self.invoke("force", "5", "-2"), {"value": "-10", "unit": "N"})
        self.assertEqual(self.invoke("force", "3", "-2e-3"), {"value": "-0.006", "unit": "N"})
        self.assertEqual(self.invoke("kinetic", "2", "3"), {"value": "9", "unit": "J"})
        self.assertEqual(self.invoke("kinetic", "5", "-0"), {"value": "0", "unit": "J"})

    def test_voltage_and_polarity(self):
        self.assertEqual(self.invoke("ohm", "0.25", "20"), {"value": "5", "unit": "V"})
        self.assertEqual(self.invoke("ohm", "-.5", "3.2"), {"value": "-1.6", "unit": "V"})
        self.assertEqual(self.invoke("ohm", "-1", "0"), {"value": "0", "unit": "V"})

    def test_ideal_gas_si_units(self):
        volume = self.invoke("convert", "25", "L", "m3")
        self.assertEqual(volume["value"], "0.025")
        self.assertEqual(self.invoke("gas", "1", "300", volume["value"]),
                         {"value": "99773.55141783888", "unit": "Pa"})

    def test_wave_speed(self):
        self.assertEqual(self.invoke("wave", "5", "2"), {"value": "10", "unit": "m/s"})
        self.assertEqual(self.invoke("wave", "2.5e6", "4e-4"), {"value": "1000", "unit": "m/s"})

    def test_independent_uncertainties(self):
        self.assertEqual(self.invoke("uncertainty", "sum", "2", "0.3", "4", "0.4"), {
            "value": "6", "unit": "m", "standard_uncertainty": "0.5",
            "method": "first-order, independent",
        })
        self.assertEqual(self.invoke("uncertainty", "product", "3", "0.2", "4", "0.2"), {
            "value": "12", "unit": "m^2", "standard_uncertainty": "1",
            "method": "first-order, independent",
        })

    def test_uncertainty_with_zero_and_signed_estimates(self):
        zero = self.invoke("uncertainty", "product", "0", "0.1", "-4", "0.2")
        self.assertEqual(zero["value"], "0")
        self.assertEqual(zero["standard_uncertainty"], "0.4")
        exact = self.invoke("uncertainty", "sum", "2", "0", "-2", "0")
        self.assertEqual(exact["standard_uncertainty"], "0")
        self.assertEqual(exact["value"], "0")

    def test_invalid_physical_domains(self):
        for bad in (
            "kinematics 1 2 -3", "force 0 1", "force -1 2",
            "kinetic 1 -3", "kinetic 0 2", "ohm 2 -1", "gas 1 0 1",
            "gas 1 300 0", "gas -1 303 2", "wave 0 2", "wave 5 -1",
            "uncertainty sum 1 -.2 2 .3", "uncertainty product 1 .2 5 -.1",
            "uncertainty product 0 .1 0 .1", "uncertainty ratio 1 .1 1 .1",
        ):
            with self.subTest(bad=bad):
                self.invoke(*bad.split(), invalid=True)

    def test_invalid_syntax_and_nonfinite_values(self):
        for value in ("NaN", "-Infinity", "1e101", "1e-101", "0.2s", "1_000", "3+2",
                      "1/3", "0x10", "2,000", "9" * 35, "", " 1", "1\n"):
            with self.subTest(value=value):
                self.invoke("force", value, "2", invalid=True)
        self.invoke("force", "1", invalid=True)
        self.invoke("gas", "1", "2", "3", "4", invalid=True)
        self.invoke("unknown", "1", invalid=True)


if __name__ == "__main__":
    unittest.main()
