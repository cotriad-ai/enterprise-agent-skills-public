"""Negative and positive fixtures for the offline profile checker."""

import json
import subprocess
import sys
import unittest
from copy import deepcopy
from pathlib import Path

from tooling import mcp_policy as policy


def encode(value):
    return json.dumps(value).encode("utf-8")


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads(policy.MANIFEST.read_bytes())

    def test_checked_in_profiles_and_every_grouping(self):
        policy.check_manifest()
        profiles = self.manifest["profiles"]
        self.assertEqual(set(profiles), {"salesforce", "zendesk", "aws", "azure", "gcp", "kubernetes"})
        for name, profile in profiles.items():
            self.assertIs(profile["enabled"], False)
            for dimension in profile["group_by"]:
                with self.subTest(profile=name, dimension=dimension):
                    request = {
                        "profile": name,
                        "operation": profile["operation"],
                        "arguments": {"group_by": dimension},
                    }
                    self.assertIsNone(policy.check_request(encode(request)))

    def test_policy_is_closed_and_offline(self):
        for changes in (
            {"version": True},
            {"version": 1.0},
            {"mode": "live"},
            {"profiles": {}},
            {"profiles": {**self.manifest["profiles"], "custom": {}}},
            {"command": "run"},
        ):
            with self.subTest(changes=changes), self.assertRaises(policy.PolicyError):
                policy.validate_policy({**self.manifest, **changes})

    def test_config_edits_cannot_expand_the_reviewed_operations(self):
        for changes in (
            {"enabled": True},
            {"enabled": 0},
            {"enabled": "false"},
            {"operation": "update_ticket"},
            {"group_by": ["status", "priority", "requester_email"]},
            {"url": "https://example.invalid"},
            {"env": {}},
        ):
            manifest = deepcopy(self.manifest)
            manifest["profiles"]["zendesk"].update(changes)
            with self.subTest(changes=changes), self.assertRaises(policy.PolicyError):
                policy.validate_policy(manifest)


class RequestTests(unittest.TestCase):
    example = {
        "profile": "aws",
        "operation": "count_ec2_instances",
        "arguments": {"group_by": "state"},
    }

    def test_wrong_operation_scope_or_arguments(self):
        for changes in (
            {"profile": "unknown"},
            {"profile": "AWS"},
            {"profile": ["aws"]},
            {"profile": "gcp"},
            {"operation": "count_tickets"},
            {"operation": "count_ec2_instances "},
            {"operation": "delete_instance"},
            {"operation": "list_*"},
            {"command": "echo hello"},
            {"arguments": None},
            {"arguments": {}},
            {"arguments": {"group_by": True}},
            {"arguments": {"group_by": ["state"]}},
            {"arguments": {"group_by": "machine_type"}},
            {"arguments": {"group_by": "state\n"}},
            {"arguments": {"group_by": "https://example.invalid"}},
            {"arguments": {"group_by": "$(echo hello)"}},
            {"arguments": {"group_by": "SELECT * FROM instances"}},
        ):
            with self.subTest(changes=changes), self.assertRaises(policy.PolicyError):
                policy.check_request(encode({**self.example, **changes}))

    def test_no_extra_fields_even_with_valid_grouping(self):
        for key in ("scope", "account", "query", "url", "shell", "headers", "fields", "limit"):
            request = deepcopy(self.example)
            request["arguments"][key] = "unexpected"
            with self.subTest(key=key), self.assertRaises(policy.PolicyError):
                policy.check_request(encode(request))

    def test_strict_json_boundary(self):
        valid = encode(self.example)
        for data in (
            b"null",
            b"[]",
            b"{}",
            b"\xff",
            b"NaN",
            valid + valid,
            valid + b" " * policy.MAX_REQUEST_BYTES,
            valid.replace(b'"aws"', b'"azure", "profile": "aws"'),
            valid.replace(b'"state"', b'"query", "group_by": "state"'),
        ):
            with self.subTest(data=data[:60]), self.assertRaises(policy.PolicyError):
                policy.check_request(data)

    def test_cli_never_grants_access_or_echoes_invalid_values(self):
        for request, expected in ((self.example, 0), ({**self.example, "profile": "PRIVATE_VALUE"}, 1)):
            result = subprocess.run(
                [sys.executable, "-B", str(Path(policy.__file__)), "--check-request"],
                input=encode(request),
                capture_output=True,
                timeout=10,
            )
            self.assertEqual(result.returncode, expected)
            self.assertNotIn(b"PRIVATE_VALUE", result.stdout + result.stderr)
            if expected == 0:
                self.assertIn(b"No access granted", result.stdout)
