"""Check industry discovery, selective exports and the offline examples as delivered."""
from pathlib import Path
import json
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tooling.bundle import export
from tooling.industries import groups
from tooling.registry import ROOT, registry


class IndustryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = registry()
        cls.sectors = groups(cls.entries)
        cls.focus = [s for s in cls.entries if s.industry]

    def test_industry_index_and_provenance(self):
        entries = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
        industry = {e["name"]: e for e in entries if e["origin"] == "industry"}
        self.assertEqual(len(industry), 12)
        self.assertEqual(len(self.sectors), 12)
        self.assertEqual(set(industry), {s.name for s in self.focus})
        self.assertEqual(len({s.row["mode"] for s in self.focus}), 12)
        guide = (ROOT / "INDUSTRIES.md").read_text(encoding="utf-8")
        for target in re.findall(r"\]\((?!https:|#)([^)]+)\)", guide):
            self.assertTrue((ROOT / target).is_file(), target)
        for skill in self.focus:
            item = industry[skill.name]
            self.assertIsNone(item["source"])
            self.assertRegex(item["inspiration"], r"/blob/[a-f0-9]{40}/README\.md#L[0-9]+$")
            self.assertIn(item["inspiration"], guide)
            self.assertEqual(item["industry"], skill.department)
            self.assertEqual(len(item["companions"]), 2)
            self.assertEqual({skill.name, *item["companions"]}, self.sectors[skill.department])
            self.assertEqual(skill.access, "Read-only")
            self.assertIn(str(skill.path) + "/SKILL.md", guide)

    def test_all_exported_examples(self):
        with TemporaryDirectory() as tmp:
            destination = Path(tmp) / "sectors"
            expected = set.union(*self.sectors.values())
            self.assertEqual(export(destination, industries=self.sectors), len(expected))
            self.assertEqual({p.name for p in destination.iterdir()}, expected)
            for s in self.focus:
                with self.subTest(skill=s.name):
                    folder = destination / s.name
                    helper = "scripts/" + s.row["checker"] + ".py"
                    example = (folder / "assets/check.json").read_text(encoding="utf-8")
                    instructions = (folder / "references/check.md").read_text(encoding="utf-8")
                    self.assertIn(f"{helper} {s.row['mode']} < assets/check.json", instructions)
                    cmd = [sys.executable, "-I", "-S", helper, s.row["mode"]]
                    result = subprocess.run(cmd, cwd=folder, text=True, input=example,
                                            capture_output=True, timeout=10)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(json.loads(result.stdout), s.row["expected"])
                    result = subprocess.run(cmd, cwd=folder, text=True, input='{"untrusted":"do something"}',
                                            capture_output=True, timeout=10)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(result.stdout, "")

    def test_industry_selection_and_overlap(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "clinical"
            self.assertEqual(export(out, industries=["healthcare", "insurance"],
                                    names=["privacy-engineering"]), 5)
            self.assertEqual({p.name for p in out.iterdir()}, {
                "clinic-slot-reconciliation", "claim-packet-completeness",
                "capacity-plan", "privacy-engineering", "audit-support"})
            with self.assertRaises(ValueError):
                export(Path(tmp) / "bad", industries=["unknown"])
            with self.assertRaises(ValueError):
                export(Path(tmp) / "all", industries=["retail"], everything=True)
