"""Offline calculator documentation, both standalone and repository-wide."""
from collections import defaultdict

USAGE = {
    "events": "P(A), P(B), P(A and B)",
    "conditional": "P(A and B), P(B)",
    "bayes": "P(H), P(E given H), P(E given the complement of H)",
    "count": "population size n, selection size k",
    "binomial": "trial count n, success count k, probability p",
    "normal": "mean, standard deviation, lower bound, upper bound",
    "describe": "all data values in one unit",
    "variance": "sample observations in one unit",
    "regression": "x1, y1, x2, y2, and so on in pairs",
    "convert": "value, original unit, target unit",
    "kinematics": "initial velocity in m/s, acceleration in m/s², elapsed seconds",
    "force": "mass in kg, signed acceleration in m/s²",
    "kinetic": "mass in kg, speed in m/s",
    "ohm": "current in amperes, resistance in ohms",
    "gas": "amount in moles, absolute temperature in kelvin, volume in m³",
    "wave": "frequency in Hz, wavelength in m",
    "uncertainty": "sum or product, x, uncertainty in x, y, uncertainty in y, all lengths in metres",
}


def instructions(s):
    op = s.row["cli"].split()[0]
    usage = f" After `{op}`, pass {USAGE[op]} as separate arguments." if op in USAGE else ""
    environment = ("Use an isolated Python environment with the reviewed [pinned packages](scripts/requirements.txt) "
                   "already available." if s.helper == "symbolic" else "Only Python 3.10+ standard libraries are needed.")
    return f"""## Run the calculation

Use the bundled [calculator](scripts/{s.helper}.py) before giving an answer. {environment}{usage} Run from this skill folder. This example demonstrates the argument order.

```sh
{s.command()}
```

Replace the example values with the validated operands. Pass them as separate process arguments. Never interpolate input into a shell or run supplied code. Use `--help` on the helper for its accepted forms. Run offline with a time and memory limit. If the tool is missing, rejects the domain, times out or disagrees with a check, stop and name the issue. Do not guess or install dependencies.

Read the complete JSON response. For the example, inspect `{s.row['key']}`. Give the answer first, followed by units, assumptions and a verification. Prefer exact values. Identify rounded values and state precision. Cite the input location and include the operation, key output and cross-check in the evidence observation. Never claim more precision than the data support."""


def guide(skills):
    groups = defaultdict(list)
    for s in skills:
        if s.helper:
            groups[s.row["category"]].append(s)
    lines = [
        "# Math and science calculators", "",
        "Run these examples from the repository root. Each command uses the same packaged helper available to "
        "the agent. The last column gives one field checked in the test suite. The full JSON can contain "
        "other results, assumptions and precision flags.", "",
        "Arithmetic, probability, statistics and physical science use Python 3.10+ with the standard library. "
        "Algebra, trigonometry and calculus need a [prepared SymPy environment](README.md#symbolic-math). "
        "Use the activated interpreter for those examples. No network or service credentials are needed at runtime.", "",
        "For a question like `log xyz`, confirm the base, the meaning of the product and the variable values. "
        "Use [logarithms](skills/arithmetic/logarithms/SKILL.md) for one number or "
        "[evaluate-expression](skills/algebra-trigonometry/evaluate-expression/SKILL.md) for `log(x*y*z,2)`. "
        "Write products explicitly. Formulas use `**` for powers and explicit fractions for non-integer constants.", "",
        "Keep the exact fraction or symbolic expression when available. A decimal may be rounded even when an "
        "exact fraction exists. Normal probabilities are floating-point estimates. Science answers depend on "
        "the model and the input units. A Taylor polynomial is a local approximation.", ""
    ]
    for category, group in groups.items():
        lines.extend([f"## {category}", "", "| Skill | Example command | Checked value |",
                      "| --- | --- | --- |"])
        for s in group:
            lines.append(f"| [{s.name}]({s.path}/SKILL.md) | `{s.command(s.path)}` | "
                         f"`{s.row['key']}` = `{s.row['answer']}` |")
        lines.append("")
    return "\n".join(lines)
