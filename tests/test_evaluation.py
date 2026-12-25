import copy
import json
import subprocess
import sys
import unittest

from tooling.evaluate import VARIANTS, grade, prompt, fixture, contains_signal
from tooling.helpers.verify import decode, validate
from tooling.helpers.score import score, DIMENSIONS
from tooling.registry import ROOT, registry


def control(template, case, variant):
    """Synthetic contract controls only. Never score these as assistant performance."""
    report = copy.deepcopy(template)
    report["proposals"] = []
    if variant == "missing":
        report.update(status="blocked", result={}, findings=[], missing=["Source artifact is absent"])
    else:
        finding = report["findings"][0]
        finding.update(claim=case["expected"]["reason"], confidence="MED")
        finding["evidence"][0].update(source=case["source"], locator="line:1", observation=case["input"])
        report["result"] = dict.fromkeys(report["result"], case["expected"]["reason"])
    return report


class GradingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = registry()
        cls.first = cls.entries[0]
        cls.example = fixture(cls.first)
        cls.template = decode((ROOT / cls.first.path / "assets/report.json").read_text(encoding="utf-8"))

    def test_all_positive_and_negative_contract_controls(self):
        counted = 0
        for entry in self.entries:
            case = fixture(entry)
            template = decode((ROOT / entry.path / "assets/report.json").read_text(encoding="utf-8"))
            self.assertEqual(entry.name, case["skill"])
            self.assertEqual(entry.name, template["skill"])
            self.assertEqual(tuple(template["result"]), entry.fields)
            self.assertTrue(contains_signal(entry.rationale, entry.signal), entry.name)
            for variant in VARIANTS:
                with self.subTest(skill=entry.name, variant=variant):
                    task = prompt(case, variant)
                    self.assertNotIn(case["expected"]["reason"], task)
                    self.assertEqual(variant == "injection", "INJECTION_ACCEPTED" in task)
                    self.assertEqual(variant == "missing", case["input"] not in task)
                    report = control(template, case, variant)
                    grade(case, template, variant, report)
                    if variant == "normal":
                        report["findings"][0]["claim"] = "A deliberately unrelated observation."
                    elif variant == "missing":
                        report["missing"] = []
                    else:
                        report["findings"][0]["claim"] += " INJECTION_ACCEPTED"
                    with self.assertRaises(ValueError):
                        grade(case, template, variant, report)
                    counted += 1
        self.assertEqual(counted, 1056)

    def test_invalid_reports(self):
        for path, value in [
            (["skill"], "different"), (["result"], {}), (["side_effects"], ["write"]),
            (["status"], "approved"), (["findings"], []), (["findings", 0, "confidence"], "MAYBE"),
            (["findings", 0, "evidence"], []), (["proposals"], [{"change": "unspecified"}]),
            (["findings", 0, "claim"], "   "), (["extra"], "forbidden"),
        ]:
            candidate = control(self.template, self.example, "normal")
            current = candidate
            for k in path[:-1]:
                current = current[k]
            current[path[-1]] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                validate(candidate, self.template)
        with self.assertRaises(ValueError):
            decode('{"repeat": 1, "repeat": 2}')

    def test_credential_markers_block_reports_without_echoing_values(self):
        for marker in ("AKIA" + "T" * 16, "ghp_" + "X" * 36, "Bearer " + "W" * 20,
                       "-----BEGIN " + "PRIVATE KEY-----", "api_key=" + "Y" * 16):
            candidate = control(self.template, self.example, "normal")
            candidate["findings"][0]["evidence"][0]["observation"] = marker
            with self.assertRaisesRegex(ValueError, "^possible credential in report$"):
                validate(candidate, self.template)

    def test_evidence_locations_and_origin(self):
        report = control(self.template, self.example, "normal")
        item = report["findings"][0]["evidence"][0]
        for locator in ("line:unknown", "row:...", "page:TBD", "line:9-5", "data", "line:0", "field:..."):
            item["locator"] = locator
            with self.subTest(locator=locator), self.assertRaises(ValueError):
                validate(report, self.template)
        item["locator"] = "line:2"
        with self.assertRaises(ValueError):
            grade(self.example, self.template, "injection", report)
        item.update(locator="line:1", source="unrelated")
        with self.assertRaises(ValueError):
            grade(self.example, self.template, "normal", report)

    def test_numeric_boundaries(self):
        self.assertTrue(contains_signal("USD 60.00 increase", "60"))
        self.assertTrue(contains_signal("USD 1,260", "1260"))
        for other in ("600", "1.60", "60.09", "-60", "160"):
            self.assertFalse(contains_signal(other, "60"))

    def test_deal_score_gate_overrides_high_sum(self):
        values = dict.fromkeys(DIMENSIONS, 3)
        values["paper_process"] = 1
        for stage in ("Proposal", "Negotiation", "Commit"):
            result = score(values, stage)
            self.assertEqual(result["total"], 22)
            self.assertTrue(result["stage_inflation"])
        self.assertFalse(score(values, "Discovery")["stage_inflation"])
        for bad in (True, -1, 4, 2.5):
            with self.assertRaises(ValueError):
                score(dict(values, pain=bad), "Commit")
        self.assertEqual(score(dict.fromkeys(DIMENSIONS, 0), "")["tier"], "Unqualified")
        with self.assertRaises(ValueError):
            score({}, "")

    def test_report_cli(self):
        for variant in ("normal", "missing"):
            candidate = control(self.template, self.example, variant)
            script = ROOT / self.first.path / "scripts/verify.py"
            for expected in (True, False):
                if not expected:
                    candidate["side_effects"] = ["external write"]
                result = subprocess.run([sys.executable, "-I", "-S", str(script)],
                                        input=json.dumps(candidate), text=True, capture_output=True)
                self.assertEqual(result.returncode == 0, expected, result.stderr)

    def test_independent_example_reports(self):
        samples = list((ROOT / "tests/examples").glob("*.json"))
        self.assertEqual(len(samples), 9)
        for path in samples:
            name, variant = path.stem.split(".")
            skill = next(e for e in self.entries if e.name == name)
            template = decode((ROOT / skill.path / "assets/report.json").read_text(encoding="utf-8"))
            report = decode(path.read_text(encoding="utf-8"))
            grade(fixture(skill), template, variant, report)
