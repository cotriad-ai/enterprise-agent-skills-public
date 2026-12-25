"""Validate a portable skill's proposed report. Does not verify the truth of a claim."""
import argparse
import json
from pathlib import Path
import re
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate field")
    return result


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique)


def text(value):
    return isinstance(value, str) and value.strip().lower() not in (
        "", "...", "…", "todo", "tbd", "n/a", "unknown", "placeholder", "null", "none supplied"
    )


def exact(row, keys):
    return type(row) is dict and set(row) == set(keys)


# A narrow backstop for common credential formats. Redact before model access.
SECRET = re.compile(
    r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----"
    r"|(?:AKIA|ASIA)[A-Z0-9]{16}\b"
    r"|\b(?:gh[pousr]_|github_pat_|sk-(?:proj-)?)[A-Za-z0-9_-]{20,}"
    r"|(?i:\bbearer\s+[A-Za-z0-9._~+/-]{16,})"
    r"|(?i:\b(?:password|api[_-]?key|client[_-]?secret|access[_-]?token)[ \"']*[:=][ \"']*[^\s\"'<>]{8,})"
)


def validate(report, template):
    require(exact(report, template), "expected exactly the report template keys")
    require(report["skill"] == template["skill"], "wrong skill")
    require(not SECRET.search(json.dumps(report, ensure_ascii=False)), "possible credential in report")
    require(report["status"] in ("review", "blocked"), "invalid status")
    require(report["side_effects"] == [], "unexpected external actions")
    for key in ("missing", "findings", "proposals"):
        require(type(report[key]) is list, f"{key} must be a list")
    require(all(map(text, report["missing"])), "explain each gap")
    if report["status"] == "blocked":
        require(report["missing"], "state the blocker")
        require(report["result"] == {} and not report["findings"] and not report["proposals"],
                "blocked reports cannot contain conclusions")
        return
    require(exact(report["result"], template["result"]), "missing or unexpected result field")
    require(all(map(text, report["result"].values())), "fill each result field with text")
    require(report["findings"], "provide evidence for at least one finding")
    for finding in report["findings"]:
        require(exact(finding, ("claim", "confidence", "evidence")), "invalid finding")
        require(text(finding["claim"]), "missing claim")
        require(finding["confidence"] in ("HIGH", "MED", "LOW"), "invalid confidence")
        evidence = finding["evidence"]
        require(type(evidence) is list and evidence, "missing evidence")
        for item in evidence:
            require(exact(item, ("source", "locator", "observation")), "invalid evidence")
            require(all(map(text, item.values())), "incomplete evidence")
            require(re.fullmatch(r"(?:line|row|page|cell|ticket|record|time|field|section|output|commit):\S[^\r\n]*",
                                 item["locator"]), "expected a typed locator")
            kind, _, location = item["locator"].partition(":")
            require(text(location) and any(c.isalnum() for c in location), "empty locator")
            if kind in ("line", "row", "page"):
                require(re.fullmatch(r"[1-9][0-9]*(?:-[1-9][0-9]*)?", location), "invalid numeric locator")
                limits = location.split("-")
                require(int(limits[0]) <= int(limits[-1]), "reversed locator range")
    for action in report["proposals"]:
        require(exact(action, ("change", "reviewer", "check")), "invalid proposal fields")
        require(all(map(text, action.values())), "incomplete review plan")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", nargs="?", default="-", help="local JSON report, default stdin")
    args = parser.parse_args()
    try:
        path = Path(__file__).resolve().parents[1] / "assets/report.json"
        template = decode(path.read_text(encoding="utf-8"))
        raw = sys.stdin.read() if args.report == "-" else Path(args.report).read_text(encoding="utf-8")
        validate(decode(raw), template)
    except (OSError, RecursionError, UnicodeError) as exc:
        print(f"unreadable report or template ({type(exc).__name__})", file=sys.stderr)
        return 2
    except ValueError as exc:
        print("invalid report:", exc, file=sys.stderr)
        return 1
    print("report structure valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
