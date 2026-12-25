"""Run the packaged Terraform inventory CLI against synthetic local records only."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "tooling/helpers/plan.py"
CANARY = "PRIVATE_TEST_VALUE"


def resource(address, *actions):
    return {"address": address, "change": {"actions": list(actions), "after_unknown": {}}}


def plan(*rows):
    return {
        "format_version": "1.2", "complete": True,
        "errored": False, "resource_changes": list(rows),
    }


class PlanTests(unittest.TestCase):
    def invoke(self, data, *args, blocked=False):
        raw = data if isinstance(data, bytes) else json.dumps(data).encode()
        result = subprocess.run(
            [sys.executable, "-I", "-S", str(SCRIPT), *args],
            input=raw, capture_output=True, timeout=10,
        )
        self.assertNotIn(CANARY.encode(), result.stdout + result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.returncode, 2 if blocked else 0)
        document = json.loads(result.stdout)
        self.assertEqual(document["status"], "blocked" if blocked else "review_required")
        self.assertEqual(bool(document["blockers"]), blocked)
        return document

    def test_both_orders_and_nested_resources(self):
        changes = plan(
            resource("module.a[2].module.b.aws_instance.web[0]", "delete", "create"),
            resource("aws_instance.queue", "create", "delete"),
            resource("aws_instance.old", "delete"),
            resource("aws_instance.new", "create"),
            resource("aws_instance.api", "update"),
            resource("data.aws_ami.base", "read"),
            resource("aws_instance.idle", "no-op"),
            resource("aws_instance.unmanaged", "forget"),
        )
        result = self.invoke(changes, "-")
        labels = [
            "delete-before-create", "create-before-delete", "delete",
            "create", "update", "read", "no-op", "forget",
        ]
        self.assertEqual([row["action"] for row in result["resource_changes"]], labels)
        self.assertEqual(result["counts"], dict.fromkeys(labels, 1))
        self.assertEqual(result["destructive_addresses"],
                         [r["address"] for r in changes["resource_changes"][:3]])

    def test_file_and_stdin_agree_without_writes(self):
        data = plan(resource("aws_instance.demo", "delete"))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "saved plan.json"
            original = json.dumps(data).encode("utf-8-sig")
            path.write_bytes(original)
            self.assertEqual(self.invoke(b"", str(path)), self.invoke(data))
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(list(path.parent.iterdir()), [path])
            self.invoke(b"", str(path.parent / CANARY), blocked=True)

    def test_no_disclosure_and_nested_unknowns(self):
        item = resource(f'module.apps["{CANARY}"].aws_instance.api["app"]', "update")
        item["previous_address"] = f'aws_instance.api["{CANARY}"]'
        item["change"].update({
            "before": {"password": CANARY},
            "after": {CANARY: True},
            "after_sensitive": {CANARY: True},
            "after_unknown": {CANARY: [True, False, {"nested": True}]},
            "importing": {"id": CANARY},
            "replace_paths": [[CANARY]],
        })
        data = plan(item)
        data.update(variables={CANARY: CANARY}, output_changes={CANARY: {"after": CANARY}})
        row = self.invoke(data)["resource_changes"][0]
        self.assertEqual(row["address"], 'module.apps["redacted-1"].aws_instance.api["redacted-2"]')
        self.assertEqual(row["previous_address"], 'aws_instance.api["redacted-1"]')
        self.assertEqual(row["unknown_markers"], 2)
        self.assertTrue(row["importing"])

    def test_same_address_different_deposed_objects(self):
        current = resource("aws_instance.front", "update")
        old = dict(resource("aws_instance.front", "delete"), deposed=CANARY)
        result = self.invoke(plan(current, old))
        self.assertTrue(result["resource_changes"][1]["deposed"])
        self.assertEqual(result["destructive_addresses"], ["aws_instance.front"])
        self.invoke(plan(old, old), blocked=True)
        self.invoke(plan(current, current), blocked=True)

    def test_unverified_metadata_still_identifies_destruction(self):
        fragment = {"resource_changes": [{
            "address": "aws_instance.web", "change": {"actions": ["delete", "create"]},
        }]}
        result = self.invoke(fragment, blocked=True)
        self.assertEqual(result["destructive_addresses"], ["aws_instance.web"])
        self.assertIsNone(result["resource_changes"][0]["unknown_markers"])
        self.assertIn("missing format_version", result["blockers"])
        self.assertIn("plan completeness not confirmed", result["blockers"])

    def test_incomplete_or_failed_plans(self):
        for flags in (
            {"complete": False}, {"errored": True}, {"applyable": False},
            {"deferred_changes": [{"reason": CANARY}]}, {"action_invocations": [CANARY]},
        ):
            with self.subTest(flags=flags):
                result = self.invoke(dict(plan(resource("a.b", "delete")), **flags), blocked=True)
                self.assertEqual(result["destructive_addresses"], ["a.b"])

    def test_missing_and_invalid_unknown_masks(self):
        item = resource("aws_instance.first", "update")
        del item["change"]["after_unknown"]
        result = self.invoke(plan(item), blocked=True)
        self.assertIn("missing after_unknown", result["blockers"][0])
        for mask in ({"nested": [1]}, CANARY, {"nested": [None]}):
            item["change"]["after_unknown"] = mask
            self.invoke(plan(item), blocked=True)

    def test_unsupported_and_malformed_formats(self):
        for flags in (
            {"format_version": "2.0"}, {"format_version": 1},
            {"format_version": "1.x"}, {"complete": "true"}, {"errored": 0},
            {"applyable": None}, {"resource_changes": {}},
        ):
            with self.subTest(flags=flags):
                self.invoke(dict(plan(resource("a.b", "read")), **flags), blocked=True)

    def test_empty_or_invalid_json_and_duplicate_keys(self):
        for data in (b"", b"\xff", b"{", b"[]", b"null", {}, plan(), {"values": {}},
                     b'{"complete":true,"complete":false}', b'{"token":NaN}'):
            with self.subTest(data=data):
                result = self.invoke(data, blocked=True)
                self.assertNotIn("counts", result)

    def test_invalid_row_rejects_whole_inventory(self):
        good = resource("aws_instance.example", "update")
        for bad in (
            None, {}, resource("", "update"), resource("foo\nbar", "read"),
            resource("a.b"), resource("a.b", "update", "delete"),
            resource("a.b", CANARY), resource("a.b", {"delete": True}),
            {"address": "a.b", "change": {"actions": "delete"}},
            {"address": "a.b", "change": {}},
        ):
            with self.subTest(bad=bad):
                result = self.invoke(plan(good, bad), blocked=True)
                self.assertNotIn("resource_changes", result)


if __name__ == "__main__":
    unittest.main()
