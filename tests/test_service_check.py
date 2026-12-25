"""Exercise all four packaged service operations through isolated CLI calls."""
import json
from pathlib import Path
import subprocess
import sys
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "tooling/helpers/service_check.py"


class ServiceCheckTests(unittest.TestCase):
    def run_cli(self, mode, record, *, reject=False):
        raw = record if isinstance(record, bytes) else json.dumps(record).encode()
        run = subprocess.run([sys.executable, "-I", "-S", str(SCRIPT), mode], input=raw,
                             capture_output=True, timeout=5)
        if reject:
            self.assertEqual(run.returncode, 2, run.stdout)
            self.assertEqual(run.stdout, b"")
            self.assertNotIn(b"Traceback", run.stderr)
            self.assertNotIn(b"PRIVATE_DATA", run.stderr)
        else:
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(run.stderr, b"")
            return json.loads(run.stdout)

    def test_clinic_examples_and_half_open_intervals(self):
        self.assertEqual(self.run_cli("clinic", {"capacity": 1, "active": [
            [540, 570], [560, 600], [600, 630]]}), {"over_capacity": [[560, 570, 1]]})
        self.assertEqual(self.run_cli("clinic", {"capacity": 0, "active": []}), {"over_capacity": []})
        self.assertEqual(self.run_cli("clinic", {"capacity": 0, "active": [
            [20, 30], [10, 20], [15, 24], [25, 27]]}),
            {"over_capacity": [[10, 15, 1], [15, 24, 2], [24, 25, 1], [25, 27, 2], [27, 30, 1]]})

    def test_clinic_same_times_are_distinct_prefiltered_bookings(self):
        self.assertEqual(self.run_cli("clinic", {"capacity": 1, "active": [[0, 7], [0, 7]]}),
                         {"over_capacity": [[0, 7, 1]]})

    def test_clinic_bad_boundaries(self):
        for active in ([[7, 7]], [[9, 0]], [[1, 2, 3]], [[0, True]], [None], {}, "PRIVATE_DATA"):
            self.run_cli("clinic", {"capacity": 1, "active": active}, reject=True)

    def test_claim_retains_checklist_order_and_ignores_unrelated_evidence(self):
        self.assertEqual(self.run_cli("claim", {"required": ["F1", "I2"], "qualifying": ["F1"]}),
                         {"missing": ["I2"]})
        self.assertEqual(self.run_cli("claim", {"required": ["Z", "A"], "qualifying": ["X", "a"]}),
                         {"missing": ["Z", "A"]})
        self.assertEqual(self.run_cli("claim", {"required": ["A"], "qualifying": []}), {"missing": ["A"]})

    def test_claim_bad_codes_and_duplicates(self):
        for invalid in (["Z", "Z"], ["A" * 65], [""], ["../PRIVATE_DATA"], ["BAD NAME"], [[]], [1], {}):
            for field in ("required", "qualifying"):
                self.run_cli("claim", {"required": ["Z"], "qualifying": [], field: invalid}, reject=True)
        self.run_cli("claim", {"required": [], "qualifying": []}, reject=True)

    def test_admissions_inclusive_deadline_and_empty_records(self):
        self.assertEqual(self.run_cli("admissions", {"deadline": 1020, "received": {"T4": 1020, "P9": 1023}}),
                         {"late_by": {"P9": 3}})
        self.assertEqual(self.run_cli("admissions", {"deadline": 0, "received": {}}), {"late_by": {}})
        self.run_cli("admissions", {"deadline": 0, "received": {"bad id": 10}}, reject=True)
        self.run_cli("admissions", {"deadline": 0, "received": {"T4": False}}, reject=True)

    def test_hotel_shortfall_is_per_night(self):
        self.assertEqual(self.run_cli("hotel", {"rooms": [3, 3, 3], "blocked": [0, 1, 0], "booked": [2, 3, 3]}),
                         {"shortfall": [0, 1, 0]})
        self.assertEqual(self.run_cli("hotel", {"rooms": [0, 4], "blocked": [0, 4], "booked": [1, 2]}),
                         {"shortfall": [1, 2]})

    def test_hotel_impossible_inventory_or_missing_nights(self):
        for rooms, blocked, booked in [([], [], []), ([1], [2], [0]), ([1, 1], [1], [2]), ([1], [0], [True])]:
            self.run_cli("hotel", dict(rooms=rooms, blocked=blocked, booked=booked), reject=True)

    def test_non_integer_and_out_of_range_values(self):
        for capacity in (True, 0.5, 1.0, None, "1", -1, 10**9 + 1, float("inf"), float("nan")):
            self.run_cli("clinic", {"capacity": capacity, "active": []}, reject=True)

    def test_rejects_unknown_fields_and_bad_json_without_echo(self):
        for data in (b'{"deadline":2,"deadline":1,"received":{}}',
                     b'{"deadline":2,"received":{"PRIVATE_DATA":5,"PRIVATE_DATA":3}}',
                     b'{"deadline":1,"received":{},"other":"PRIVATE_DATA"}',
                     b'{"deadline":1}', b"[]", b"PRIVATE_DATA", b"{}{}", b"\xff",
                     b"[" * 2000 + b"]" * 2000, b" " * 262145):
            self.run_cli("admissions", data, reject=True)

    def test_count_and_size_limits(self):
        self.run_cli("clinic", {"capacity": 1, "active": [[0, 1]] * 4097}, reject=True)
        self.run_cli("admissions", {"deadline": 0, "received": {str(i): i for i in range(4097)}}, reject=True)
        self.assertEqual(self.run_cli("clinic", {"capacity": 0, "active": [[0, 10**9]]}),
                         {"over_capacity": [[0, 10**9, 1]]})
