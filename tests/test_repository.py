import ast
from collections import Counter
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from tooling.build import synchronize
from tooling.bundle import export
from tooling.registry import ROOT, registry
from tooling.render import HELPERS
from tooling.helpers.verify import SECRET


class RepositoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = registry()

    def test_reproducible_and_complete(self):
        synchronize()
        self.assertEqual(len(self.entries), 352)
        self.assertEqual(len({s.department for s in self.entries}), 57)
        self.assertEqual(len({s.name for s in self.entries}), 352)
        self.assertEqual(len({s.row["source"] for s in self.entries if "source" in s.row}), 300)
        self.assertEqual(sum(bool(s.helper) for s in self.entries), 40)
        self.assertEqual(sum("related" in s.row for s in self.entries), 26)
        self.assertEqual(len(list((ROOT / "skills").glob("*/*/SKILL.md"))), 352)
        self.assertEqual(len(list((ROOT / "evals").glob("*/*.json"))), 352)
        catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(Counter(x["name"] for x in catalog), Counter(s.name for s in self.entries))
        for x in catalog:
            self.assertTrue((ROOT / x["path"] / "SKILL.md").is_file())
            self.assertIn(x["risk"], ("High", "Medium", "Low"))
            self.assertEqual(x["status"], "evaluation")
        for path in re.findall(r"\]\((?!https:|#)([^)]+)\)", (ROOT / "CATALOG.md").read_text(encoding="utf-8")):
            self.assertTrue((ROOT / path).is_file(), path)

    def test_portable_packages(self):
        for s in self.entries:
            path = ROOT / s.path
            entry = (path / "SKILL.md").read_text(encoding="utf-8")
            _, front, body = entry.split("---\n", 2)
            self.assertEqual(front.splitlines()[0], "name: " + s.name)
            self.assertEqual(len(front.splitlines()), 2)
            self.assertEqual(json.loads(front.splitlines()[1].removeprefix("description: ")), s.description)
            self.assertLess(len(entry.splitlines()), 500)
            for phrase in ("read-only", "untrusted data", "HIGH", "MED", "LOW", "Stop and verify",
                           "assets/report.json", "references/rubric.md", "scripts/verify.py"):
                self.assertIn(phrase, body, s.name)
            for child in re.findall(r"\]\(([^)]+)\)", body):
                target = (path / child).resolve()
                self.assertTrue(target.is_relative_to(path.resolve()) and target.is_file(), (s.name, child))
            for helper in (path / "scripts").glob("*.py"):
                self.assertEqual(helper.read_bytes(), (HELPERS / helper.name).read_bytes())

    def test_credential_markers_in_materials(self):
        for base in ("spec", "evals", "skills", "tests/examples", "mcp-configs"):
            for path in (ROOT / base).rglob("*"):
                if path.is_file() and path.suffix in {".json", ".psv", ".txt", ".md", ".py"}:
                    self.assertFalse(bool(SECRET.search(path.read_text(encoding="utf-8"))), str(path))

    def test_offline_helper_boundary(self):
        allowed = {"datetime", "ast", "fractions", "math", "operator", "sympy", "sys", "pathlib", "csv", "decimal", "re", "json", "collections", "argparse"}
        for script in HELPERS.glob("*.py"):
            for node in ast.walk(ast.parse(script.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Import):
                    self.assertTrue(all(n.name in allowed for n in node.names))
                if isinstance(node, ast.ImportFrom):
                    self.assertIn(node.module, allowed)
                if isinstance(node, ast.Call):
                    name = getattr(node.func, "id", getattr(node.func, "attr", ""))
                    self.assertNotIn(name, {"eval", "exec", "__import__", "system", "write_text",
                                            "write_bytes", "unlink", "rename", "replace_file"})

    def test_exports_are_selective_and_non_overwriting(self):
        with TemporaryDirectory() as tmp:
            bundle = Path(tmp) / "flat"
            self.assertEqual(export(bundle, names=["discovery-call-meddpicc"],
                                    departments=["devops-sre"]), 26)
            self.assertTrue((bundle / "discovery-call-meddpicc/references/meddpicc-rubric.md").is_file())
            self.assertTrue((bundle / "terraform-blast-radius/scripts/plan.py").is_file())
            self.assertFalse(list(bundle.rglob("*.psv")))
            with self.assertRaises(FileExistsError):
                export(bundle, everything=True)
            with self.assertRaises(ValueError):
                export(Path(tmp) / "wrong", names=["../not-a-skill"])
