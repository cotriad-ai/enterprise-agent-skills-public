"""Score MEDDPICC dimensions. The evidence review remains a human judgment."""
import json
import sys

DIMENSIONS = ("metrics", "economic_buyer", "decision_criteria", "decision_process",
              "paper_process", "pain", "champion", "competition")


def score(values, stage):
    if type(values) is not dict or set(values) != set(DIMENSIONS) or not all(
        type(n) is int and 0 <= n <= 3 for n in values.values()
    ):
        raise ValueError("provide each of the eight dimensions once as an integer from 0 to 3")
    total = sum(values.values())
    risk = [d for d in ("economic_buyer", "decision_process", "paper_process") if values[d] < 2]
    tier = "Strong" if total >= 20 else "Developing" if total >= 14 else "At-Risk" if total >= 8 else "Unqualified"
    late = stage.strip().lower() in ("proposal", "negotiation", "commit")
    return {"total": total, "tier": tier, "weak_gates": risk, "stage_inflation": bool(late and risk),
            "late_stage_test_applicable": late}


if __name__ == "__main__":
    if len(sys.argv) > 2:
        sys.exit("Expected at most one stage name")
    try:
        values = json.load(sys.stdin, object_pairs_hook=lambda pairs: dict(pairs) if len(pairs) == len(dict(pairs)) else None)
        print(json.dumps(score(values, sys.argv[1] if len(sys.argv) == 2 else "")))
    except (ValueError, RecursionError):
        sys.exit("Invalid scores. Expected integer values 0-3 for " + ", ".join(DIMENSIONS))
