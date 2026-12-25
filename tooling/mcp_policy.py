"""Offline conformance checks only. No dispatch, credentials or runtime grants."""

import argparse
import json
import sys
from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[1] / "mcp-configs" / "read-profiles.json"
MAX_REQUEST_BYTES = 1024
MAX_MANIFEST_BYTES = 8192

# Keep the reviewed ceiling independent of changes made to a profile file.
# A new operation or dimension requires an explicit change in both places.
_ALLOWED = {
    "salesforce": ("count_opportunities", ("stage", "forecast_category")),
    "zendesk": ("count_tickets", ("status", "priority")),
    "aws": ("count_ec2_instances", ("state", "instance_type")),
    "azure": ("count_virtual_machines", ("power_state", "vm_size")),
    "gcp": ("count_compute_instances", ("status", "machine_type")),
    "kubernetes": ("count_deployments", ("readiness", "replica_band")),
}


class PolicyError(ValueError):
    """An offline profile or request is outside the reviewed vocabulary."""


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise PolicyError("Duplicate JSON key.")
        result[key] = value
    return result


def _reject_constant(_value):
    raise PolicyError("Nonfinite JSON number.")


def _decode(data: bytes, limit: int):
    if len(data) > limit:
        raise PolicyError("JSON input exceeds size limit.")
    try:
        return json.loads(
            data.decode("utf-8"),
            object_pairs_hook=_unique_keys,
            parse_constant=_reject_constant,
        )
    except (ValueError, RecursionError):
        # Avoid echoing user-controlled values, including possible secrets.
        raise PolicyError("Expected a single valid UTF-8 JSON value with unique keys.") from None


def _fields(value, *names):
    if type(value) is not dict or set(value) != set(names):
        raise PolicyError("Missing or unexpected fields.")


def validate_policy(policy: object) -> None:
    """Reject enabled profiles, executable configuration and vocabulary drift."""
    _fields(policy, "version", "mode", "profiles")
    if type(policy["version"]) is not int or policy["version"] != 1:
        raise PolicyError("Unsupported policy version.")
    if policy["mode"] != "offline":
        raise PolicyError("Profiles must remain offline.")
    profiles = policy["profiles"]
    _fields(profiles, *_ALLOWED)
    for name, (operation, dimensions) in _ALLOWED.items():
        profile = profiles[name]
        _fields(profile, "enabled", "operation", "group_by")
        if profile["enabled"] is not False:
            raise PolicyError("Every profile must be disabled.")
        if profile["operation"] != operation or profile["group_by"] != list(dimensions):
            raise PolicyError("Operation or dimensions differ from the reviewed profile.")


def check_manifest() -> None:
    """Read and check the repository's offline manifest."""
    with MANIFEST.open("rb") as source:
        validate_policy(_decode(source.read(MAX_MANIFEST_BYTES + 1), MAX_MANIFEST_BYTES))


def check_request(data: bytes) -> None:
    """Lint one JSON example. Success never authorizes or executes the operation."""
    request = _decode(data, MAX_REQUEST_BYTES)
    _fields(request, "profile", "operation", "arguments")
    name = request["profile"]
    if type(name) is not str or name not in _ALLOWED:
        raise PolicyError("Unknown profile.")
    operation, dimensions = _ALLOWED[name]
    if request["operation"] != operation:
        raise PolicyError("Operation outside profile.")
    arguments = request["arguments"]
    _fields(arguments, "group_by")
    if arguments["group_by"] not in dimensions:
        raise PolicyError("Unsupported grouping.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument(
        "--check-request",
        action="store_true",
        help="Also lint one example JSON request from standard input.",
    )
    args = parser.parse_args()
    try:
        check_manifest()
        if args.check_request:
            check_request(sys.stdin.buffer.read(MAX_REQUEST_BYTES + 1))
    except PolicyError as exc:
        print(f"Offline check failed. {exc}", file=sys.stderr)
        return 1
    except OSError:
        print("Offline check failed. Could not read input.", file=sys.stderr)
        return 1

    subject = "Manifest and request shape" if args.check_request else "Manifest"
    print(f"{subject} verified offline. All profiles disabled. No access granted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
