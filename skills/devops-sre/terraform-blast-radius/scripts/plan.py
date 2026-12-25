#!/usr/bin/env python3
"""Inventory resource changes from redacted saved Terraform plan JSON, offline.

Usage: python3 -I -S plan.py [REDACTED_PLAN.json|-]  (default: stdin)
Exit 0 means the inventory needs human review. Exit 2 means blocked.
Resource and module names must already be sanitized. String keys are masked.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path


ACTIONS = {
    ("create",): "create",
    ("update",): "update",
    ("delete",): "delete",
    ("read",): "read",
    ("no-op",): "no-op",
    ("forget",): "forget",
    ("delete", "create"): "delete-before-create",
    ("create", "delete"): "create-before-delete",
}

# Accept ordinary managed and data resource addresses, including indexed modules.
_STRING_KEY = re.compile(r'\["(?:[^"\\\x00-\x1f]|\\.)*"\]')
_NAME = r"[^\W\d][\w-]*"
_INSTANCE = _NAME + r"(?:\[[0-9]+\])?"
_ADDRESS = re.compile(rf"(?:module\.{_INSTANCE}\.)*(?:data\.)?{_NAME}\.{_INSTANCE}")


class PlanError(ValueError):
    """Validation errors must contain only fixed labels and row numbers."""


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise PlanError("duplicate JSON key")
        result[key] = value
    return result


def invalid_constant(_):
    raise PlanError("non-finite JSON number")


def mask_address(value, keys):
    if not isinstance(value, str) or not _ADDRESS.fullmatch(_STRING_KEY.sub("[0]", value)):
        raise PlanError("invalid resource address")

    def alias(match):
        index = keys.setdefault(match[0], len(keys) + 1)
        return f'["redacted-{index}"]'

    return _STRING_KEY.sub(alias, value)


def unknown_count(mask):
    """Count true markers, never attribute names, paths or underlying values."""
    if isinstance(mask, bool):
        return int(mask)
    if isinstance(mask, dict):
        return sum(unknown_count(v) for v in mask.values())
    if isinstance(mask, list):
        return sum(unknown_count(v) for v in mask)
    raise PlanError("invalid after_unknown mask")


def metadata_blockers(plan):
    blockers = []
    if "format_version" not in plan:
        blockers.append("missing format_version")
    elif not isinstance(plan["format_version"], str) or not re.fullmatch(
        r"1\.[0-9]+", plan["format_version"]
    ):
        raise PlanError("unsupported format_version")
    for flag in ("complete", "errored", "applyable"):
        if flag in plan and not isinstance(plan[flag], bool):
            raise PlanError(f"invalid {flag} flag")
    if plan.get("complete") is not True:
        blockers.append("plan completeness not confirmed")
    if plan.get("errored"):
        blockers.append("planning failed")
    if plan.get("applyable") is False:
        blockers.append("plan marked non-applyable")
    for section in ("deferred_changes", "action_invocations"):
        if plan.get(section, []) != []:
            blockers.append(f"unsupported or incomplete {section}")
    return blockers


def summarize(plan):
    if not isinstance(plan, dict):
        raise PlanError("expected a plan object")
    blockers = metadata_blockers(plan)
    changes = plan.get("resource_changes")
    if not isinstance(changes, list) or not changes:
        raise PlanError("expected a nonempty resource_changes array")

    rows, destructive, keys, seen = [], [], {}, set()
    counts = Counter()
    for index, item in enumerate(changes):
        label = f"resource_changes[{index}]"
        if not isinstance(item, dict) or not isinstance(item.get("change"), dict):
            raise PlanError(f"{label} missing change object")
        address = mask_address(item.get("address"), keys)
        deposed = item.get("deposed")
        if "deposed" in item and (not isinstance(deposed, str) or not deposed):
            raise PlanError(f"{label} invalid deposed key")
        identity = (address, deposed)
        if identity in seen:
            raise PlanError(f"{label} duplicate resource instance")
        seen.add(identity)

        change = item["change"]
        actions = change.get("actions")
        if not isinstance(actions, list) or not all(isinstance(a, str) for a in actions):
            raise PlanError(f"{label} invalid actions array")
        kind = ACTIONS.get(tuple(actions))
        if kind is None:
            raise PlanError(f"{label} unsupported action sequence")
        counts[kind] += 1
        if "delete" in actions:
            destructive.append(address)

        unknowns = None
        if change.get("after_unknown") is not None:
            unknowns = unknown_count(change["after_unknown"])
        elif kind not in ("delete", "forget", "no-op"):
            blockers.append(f"{label} missing after_unknown mask")

        row = {"index": index, "address": address, "action": kind, "unknown_markers": unknowns}
        if deposed is not None:
            row["deposed"] = True
        if "previous_address" in item:
            row["previous_address"] = mask_address(item["previous_address"], keys)
        if change.get("importing") is not None:
            row["importing"] = True
        rows.append(row)

    return {
        "status": "blocked" if blockers else "review_required",
        "blockers": blockers,
        "counts": dict(counts),
        "destructive_addresses": list(dict.fromkeys(destructive)),
        "resource_changes": rows,
    }


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if args in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    try:
        if len(args) > 1:
            raise PlanError("expected one file path or stdin")
        if not args or args == ["-"]:
            raw = sys.stdin.buffer.read().decode("utf-8-sig")
        else:
            path = Path(args[0])
            if not path.is_file():
                raise PlanError("expected a local JSON file")
            raw = path.read_text(encoding="utf-8-sig")
        plan = json.loads(raw, object_pairs_hook=unique_object, parse_constant=invalid_constant)
        result = summarize(plan)
    except PlanError as exc:
        result = {"status": "blocked", "blockers": [str(exc)]}
    except (OSError, ValueError, RecursionError):
        # Parser and I/O exceptions may contain plan data or private paths.
        result = {"status": "blocked", "blockers": ["unreadable or malformed plan JSON"]}
    print(json.dumps(result, indent=2))
    return 2 if result["status"] == "blocked" else 0


if __name__ == "__main__":
    raise SystemExit(main())
