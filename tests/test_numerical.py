"""Run every documented example with its own exported calculator."""
import importlib.util
import json
import math
from pathlib import Path
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tooling.registry import ROOT, registry
from tooling.bundle import export


class CalculatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skills = [s for s in registry() if s.helper]

    def run_examples(self, entries):
        with TemporaryDirectory() as directory:
            dest = Path(directory) / "skills"
            self.assertEqual(export(dest, names=[s.name for s in entries]), len(entries))
            guide = (ROOT / "MATH.md").read_text(encoding="utf-8")
            for s in entries:
                with self.subTest(calculator=s.name):
                    folder = dest / s.name
                    self.assertIn(s.command(), (folder / "SKILL.md").read_text(encoding="utf-8"))
                    self.assertIn(s.command(s.path), guide)
                    self.assertIsNone(s.row.get("source"))
                    if s.helper == "symbolic":
                        self.assertEqual((folder / "scripts/requirements.txt").read_bytes(),
                                         (ROOT / "tooling/helpers/requirements.txt").read_bytes())
                    args = [sys.executable, *shlex.split(s.command())[1:]]
                    run = subprocess.run(args, cwd=folder, text=True, capture_output=True, timeout=20)
                    self.assertEqual(run.returncode, 0, run.stderr)
                    current = json.loads(run.stdout)
                    for key in s.row["key"].split("."):
                        current = current[key]
                    expected = s.row["answer"]
                    if isinstance(current, float):
                        self.assertTrue(math.isclose(current, float(expected), rel_tol=1e-14))
                    elif isinstance(current, list):
                        self.assertEqual(current, json.loads(expected))
                    else:
                        self.assertEqual(current, expected)

    def test_exported_standard_examples(self):
        entries = [s for s in self.skills if s.helper != "symbolic"]
        self.assertEqual(len(entries), 27)
        self.run_examples(entries)

    @unittest.skipUnless(importlib.util.find_spec("sympy"), "SymPy environment required")
    def test_exported_symbolic_examples(self):
        entries = [s for s in self.skills if s.helper == "symbolic"]
        self.assertEqual(len(entries), 13)
        self.run_examples(entries)
