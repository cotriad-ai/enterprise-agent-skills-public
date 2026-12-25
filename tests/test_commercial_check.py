"""Exercise the isolated commercial calculator with synthetic stdin only."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "tooling/helpers/commercial_check.py"


class CommercialTests(unittest.TestCase):
    def run_cli(self, mode, data, invalid=False):
        raw = data if isinstance(data, bytes) else json.dumps(data).encode()
        run = subprocess.run([sys.executable, "-I", "-S", str(SCRIPT), mode],
                             input=raw, capture_output=True, timeout=8)
        if invalid:
            self.assertEqual(run.returncode, 2, run.stderr)
            self.assertFalse(run.stdout)
            self.assertNotIn(b"Traceback", run.stderr)
            self.assertNotIn(b"opaque-identifier", run.stderr)
            return
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertFalse(run.stderr)
        return json.loads(run.stdout)

    def test_load_direction_and_pairing(self):
        self.assertEqual(self.run_cli("load", {"pairs": [["102", "100"], ["90", "98"]]}),
                         {"count": 2, "mae": "5", "bias": "-3"})
        self.assertEqual(self.run_cli("load", {"pairs": [["-.5", "+.5"], ["2", "1"], ["0", "0"]]}),
                         {"count": 3, "mae": "2/3", "bias": "0"})

    def test_sales_unit_price_median_and_ties(self):
        self.assertEqual(self.run_cli("sales", {"sales": [["320000", "80"], ["180000", "60"]]}),
                         {"count": 2, "median_unit_price": "3500"})
        self.assertEqual(self.run_cli("sales", {"sales": [["1", "3"], ["0.1", "0.3"], ["90", "2"]]}),
                         {"count": 3, "median_unit_price": "1/3"})
        self.assertEqual(self.run_cli("sales", {"sales": [["1", "3"], ["1", "4"]]}),
                         {"count": 2, "median_unit_price": "7/24"})

    def test_spend_reversals_boundary_and_empty_ledger(self):
        for amounts, limit, net, delta in [
            (["420", "130", "-30"], "500", "520", "20"),
            ([".1", ".2"], ".3", "3/10", "0"),
            (["-12.5"], "0", "-25/2", "-25/2"),
            ([], "9.25", "0", "-37/4"),
        ]:
            with self.subTest(amounts=amounts):
                self.assertEqual(self.run_cli("spend", {"amounts": amounts, "limit": limit}),
                                 {"net": net, "difference": delta})

    def test_stock_shortfall_never_exceeds_requested(self):
        for gross, available, missing in [(6, -1, 3), (7, 0, 3), (9, 2, 1), (10, 3, 0), (11, 4, 0)]:
            data = {"gross": gross, "committed": 5, "buffer": 2, "requested": 3}
            with self.subTest(gross=gross):
                self.assertEqual(self.run_cli("stock", data), {"available": available, "shortfall": missing})

    def test_reject_incomplete_or_invalid_data(self):
        for mode, data in [
            ("load", {"pairs": []}), ("load", {"pairs": ["12"]}),
            ("load", {"pairs": [["1", "2", "opaque-identifier"]]}),
            ("sales", {"sales": []}), ("sales", {"sales": [["0", "1"]]}),
            ("sales", {"sales": [["1", "0"]]}), ("sales", {"sales": [["-1", "-1"]]}),
            ("spend", {"amounts": [], "limit": "-1"}), ("spend", {"amounts": "10", "limit": "3"}),
            ("spend", {"limit": "5"}), ("spend", {"amounts": [], "limit": "4", "id": "opaque-identifier"}),
            ("stock", []), ("stock", None),
        ]:
            with self.subTest(mode=mode, data=data):
                self.run_cli(mode, data, invalid=True)

    def test_reject_nondecimal_or_oversize_amounts(self):
        for value in (None, True, 25, 25.0, [], {}, "1e-5", "1/2", "١٢", "0_5", "0.1 ", "1\n", ".",
                      "1.234567890123456789", "opaque-identifier"):
            with self.subTest(value=value):
                self.run_cli("spend", {"limit": "5", "amounts": [value]}, invalid=True)
        self.assertEqual(self.run_cli("load", {"pairs": [["+1.00000000000000001", "1"]]}),
                         {"count": 1, "mae": "1/100000000000000000", "bias": "1/100000000000000000"})

    def test_stock_strict_numbers(self):
        base = {"gross": 10**18 - 1, "committed": 0, "buffer": 0, "requested": 1}
        self.assertEqual(self.run_cli("stock", base)["available"], 10**18 - 1)
        for key, value in (("requested", 0), ("committed", True), ("gross", -1), ("buffer", 1.0),
                           ("requested", "1"), ("gross", 10**18)):
            with self.subTest(key=key, value=value):
                self.run_cli("stock", {**base, key: value}, invalid=True)

    def test_json_boundaries_and_duplicate_fields(self):
        for raw in (b'{"limit":"5","amounts":[],"limit":"7"}', b'{"limit":"5","amounts":[NaN]}',
                    b'{"limit":"5","amounts":[Infinity]}', b'{"opaque-identifier":', b'{}{}',
                    b'\xff', b'[' * 1500 + b']' * 1500):
            self.run_cli("spend", raw, invalid=True)
        data = b'{"limit":"5","amounts":[]}'.ljust(65536)
        self.assertEqual(self.run_cli("spend", data)["difference"], "-5")
        self.run_cli("spend", data + b" ", invalid=True)
        self.assertEqual(self.run_cli("spend", {"limit": "0", "amounts": [".1"] * 1000})["net"], "100")
        self.run_cli("spend", {"limit": "0", "amounts": [".1"] * 1001}, invalid=True)
