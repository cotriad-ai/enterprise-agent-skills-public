"""Exercise the standalone operations CLI on representative and malformed data."""
import json
from pathlib import Path
import subprocess
import sys
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "tooling/helpers/operations_check.py"


class OperationTests(unittest.TestCase):
    def invoke(self, mode, inputs, invalid=False):
        raw = inputs if isinstance(inputs, bytes) else json.dumps(inputs).encode()
        out = subprocess.run([sys.executable, "-I", "-S", str(SCRIPT), mode], input=raw,
                             capture_output=True, timeout=10)
        if invalid:
            self.assertEqual(out.returncode, 2)
            self.assertEqual(out.stdout, b"")
            self.assertNotIn(b"Traceback", out.stderr)
            self.assertNotIn(b"SENSITIVE", out.stderr)
            return
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stderr, b"")
        return json.loads(out.stdout)

    def test_lot_exact_fraction_and_extreme_counts(self):
        for failed, inspected, expected in ((2, 25, "8"), (1, 3, "100/3"), (0, 1, "0"),
                                            (999999999, 999999999, "100")):
            self.assertEqual(self.invoke("lot", dict(failed=failed, inspected=inspected)),
                             {"percent": expected})

    def test_invalid_lot(self):
        for failed, inspected in ((0, 0), (2, 1), (-1, 1), (0, 1000000000), (True, 2),
                                  (0, False), (1.0, 3), (0, "1"), ([], 1)):
            self.invoke("lot", dict(failed=failed, inspected=inspected), invalid=True)

    def test_signed_delays_after_offset_and_day_changes(self):
        for promised, actual, delay in (
            ("2026-05-08T14:20+02:00", "2026-05-08T08:02-05:00", 42),
            ("2026-01-01T00:05Z", "2025-12-31T23:55+00:00", -10),
            ("2026-05-05T00:15+05:45", "2026-05-04T18:30Z", 0),
            ("2024-02-28T23:59Z", "2024-03-01T00:00Z", 1441),
        ):
            self.assertEqual(self.invoke("shipment", dict(promised=promised, actual=actual)),
                             {"delay_minutes": delay})

    def test_unknown_invalid_or_imprecise_timestamps(self):
        for stamp in ("2026-02-29T00:00Z", "2026-11-22T24:01Z", None, True,
                      *("2026-11-22T18:30" + suffix for suffix in
                        ("", "-00:00", "+00:75", "-24:00", ":01Z", "z", "+0300"))):
            self.invoke("shipment", dict(promised=stamp, actual="2026-10-10T17:00Z"), invalid=True)

    def test_delivery_wait_and_carry_overruns(self):
        for arrival, stops, expected in (
            (550, [[570, 615, 25, 20], [600, 620, 15, 0]], [0, 10]),
            (1420, [[1410, 1430, 11, 30], [1440, 1460, 1, 0]], [1, 2]),
            (0, [[0, 0, 0, 0]] * 1000, [0] * 1000),
            (1, [[10, 11, 1, 0]], [0]),
        ):
            self.assertEqual(self.invoke("delivery", dict(arrival=arrival, stops=stops)),
                             {"overrun_minutes": expected})

    def test_invalid_delivery(self):
        for stops in ([], [[1, 2, 3]], [[1, 2, 3, 1]], [[4, 3, 1, 0]], [[1, 2, -1, 0]],
                      [[1, 2, 3, False]], [[0, 0, 0, 0]] * 1001, [None], [True], "data"):
            self.invoke("delivery", dict(arrival=0, stops=stops), invalid=True)
        self.invoke("delivery", dict(arrival=True, stops=[[0, 0, 0, 0]]), invalid=True)

    def test_exact_yields(self):
        for tonnes, hectares, expected in (
            ("8", "2", "4"), ("0.10", "0.30", "1/3"), ("0", "0.75", "0"),
            ("12345678912345678.9", "0.1", "123456789123456789"),
        ):
            self.assertEqual(self.invoke("yield", dict(tonnes=tonnes, hectares=hectares)),
                             {"tonnes_per_hectare": expected})

    def test_bad_measurements(self):
        for val in (True, -1, 1, "2/3", "2e1", ".5", "8.", " 3", "-2", "1" * 19, "NaN", None):
            self.invoke("yield", dict(tonnes=val, hectares="1"), invalid=True)
        self.invoke("yield", dict(tonnes="3", hectares="0.0"), invalid=True)

    def test_malformed_json_duplicate_and_unknown_fields(self):
        for raw in (b"", b"\xff", b"[1]", b"{", b'{"failed":1}', b'{"failed":1,"failed":0,"inspected":2}',
                    b'{"SENSITIVE":1,"failed":1,"inspected":2}', b'{"failed":NaN,"inspected":2}',
                    b'{"failed":1,"inspected":2}'+b" " * 65536, b"[" * 2000 + b"]" * 2000):
            self.invoke("lot", raw, invalid=True)
        self.invoke("unknown", {}, invalid=True)
