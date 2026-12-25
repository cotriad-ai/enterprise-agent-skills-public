#!/usr/bin/env python3
"""Offline probability and statistics calculations. Run with python3 -I -S."""

import argparse
from collections import Counter
from fractions import Fraction
import json
import math
import re


MAX_DIGITS = 18
MAX_N = 200  # Even p with 18 decimal places has p**200 denominator at most 10**3600.
MAX_OBSERVATIONS = 1000


def decimal(text):
    if len(text) > MAX_DIGITS + 2 or not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)", text):
        raise ValueError("use signed plain decimals without exponents, expressions or separators")
    if sum(c.isdigit() for c in text) > MAX_DIGITS:
        raise ValueError(f"each decimal may contain at most {MAX_DIGITS} digits")
    return Fraction(text)


def probabilities(*values):
    result = tuple(map(decimal, values))
    if any(not 0 <= value <= 1 for value in result):
        raise ValueError("each probability must be between 0 and 1 inclusive")
    return result


def events(a, b, joint):
    a, b, joint = probabilities(a, b, joint)
    if not max(0, a + b - 1) <= joint <= min(a, b):
        raise ValueError("intersection inconsistent with the two marginal probabilities")
    union = a + b - joint
    return {"union": union, "complement_a": 1 - a, "complement_b": 1 - b, "neither": 1 - union}


def conditional(joint, b):
    joint, b = probabilities(joint, b)
    if b == 0:
        raise ValueError("conditioning event must have positive probability")
    if joint > b:
        raise ValueError("intersection exceeds conditioning probability")
    return {"probability": joint / b}


def bayes(prior, likelihood, alternative):
    prior, likelihood, alternative = probabilities(prior, likelihood, alternative)
    joint = prior * likelihood
    evidence = joint + (1 - prior) * alternative
    if not evidence:
        raise ValueError("posterior undefined for zero-probability evidence")
    return {"evidence": evidence, "posterior": joint / evidence}


def counts(n, k):
    if any(not re.fullmatch(r"[0-9]{1,3}", value) for value in (n, k)):
        raise ValueError("n and k must be unsigned integers of up to three digits")
    n, k = int(n), int(k)
    if not 0 <= k <= n <= MAX_N:
        raise ValueError(f"require 0 <= k <= n <= {MAX_N}")
    return n, k


def count(n, k):
    n, k = counts(n, k)
    # Return large integers as text to preserve their digits in JSON consumers.
    return {"combinations": str(math.comb(n, k)), "permutations": str(math.perm(n, k))}


def binomial(n, k, p):
    n, k = counts(n, k)
    p, = probabilities(p)
    return {"probability": math.comb(n, k) * p**k * (1 - p)**(n - k)}


def normal_area(lo, hi):
    """Approximate P(lo <= Z <= hi) for a standard normal Z and rational bounds."""
    if lo == hi:
        return 0.0
    if hi <= 0:
        lo, hi = -hi, -lo
    width = float(hi - lo)
    if width * max(1.0, abs(float(lo))) < 1e-4:
        # Preserve narrow intervals even when their endpoints round to one float.
        # Integrate the normal density around its midpoint through second order.
        mid = float((lo + hi) / 2)
        density = math.exp(-0.5 * mid * mid) / math.sqrt(2 * math.pi)
        return width * density * (1 + (mid * mid - 1) * width * width / 24)
    a, b = float(lo) / math.sqrt(2), float(hi) / math.sqrt(2)
    if lo >= 0:
        # Subtract survival probabilities to avoid subtracting two CDFs near 1.
        return (math.erfc(a) - math.erfc(b)) / 2
    return (math.erf(b) - math.erf(a)) / 2


def normal(mean, sd, lower, upper):
    mean, sd, lower, upper = map(decimal, (mean, sd, lower, upper))
    if sd <= 0:
        raise ValueError("standard deviation must be positive")
    if lower > upper:
        raise ValueError("lower bound must not exceed upper bound")
    probability = normal_area((lower - mean) / sd, (upper - mean) / sd)
    result = {"probability": probability}
    if lower < upper and probability in (0.0, 1.0):
        result["warning"] = "Finite interval rounded to a boundary of floating-point precision."
    return result


def sample(values, minimum=1):
    if not minimum <= len(values) <= MAX_OBSERVATIONS:
        raise ValueError(f"expected {minimum} to {MAX_OBSERVATIONS} observations")
    return [decimal(value) for value in values]


def mean(values):
    return sum(values) / len(values)


def describe(*values):
    data = sorted(sample(values))
    n = len(data)
    frequencies = Counter(data)
    highest = max(frequencies.values())
    modes = [value for value, freq in frequencies.items() if freq == highest] if highest > 1 else []
    return {
        "count": n, "mean": mean(data), "median": (data[(n - 1) // 2] + data[n // 2]) / 2,
        "modes": modes, "minimum": data[0], "maximum": data[-1], "range": data[-1] - data[0],
    }


def variance(*values):
    data = sample(values, minimum=2)
    center = mean(data)
    squares = sum((x - center)**2 for x in data)
    return {"count": len(data), "mean": center, "sample_variance": squares / (len(data) - 1)}


def regression(*values):
    if len(values) % 2:
        raise ValueError("supply complete x y pairs")
    x = sample(values[::2], minimum=2)
    y = sample(values[1::2], minimum=2)
    mx, my = mean(x), mean(y)
    xx = sum((v - mx)**2 for v in x)
    if not xx:
        raise ValueError("slope undefined for constant x")
    yy = sum((v - my)**2 for v in y)
    xy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    slope = xy / xx
    return {
        "count": len(x), "slope": slope, "intercept": my - slope * mx,
        "r_squared": xy**2 / (xx * yy) if yy else None,
    }


# Fixed arities prevent partially supplied arguments being mistaken for data.
OPERATIONS = {
    "events": (events, 3, "P(A) P(B) P(intersection)  -> union, both complements and neither"),
    "conditional": (conditional, 2, "P(intersection) P(B)  -> P(A given B)"),
    "bayes": (bayes, 3, "P(H) P(E given H) P(E given not H)  -> evidence and posterior"),
    "count": (count, 2, "n k  -> combinations and permutations without replacement"),
    "binomial": (binomial, 3, "n k p  -> exactly k successes in n independent trials"),
    "normal": (normal, 4, "mean sd lower upper  -> approximate interval probability"),
    "describe": (describe, None, "value ...  -> summary with all tied modes, [] if no repeats"),
    "variance": (variance, None, "value ...  -> sample variance using n - 1"),
    "regression": (regression, None, "x1 y1 x2 y2 ...  -> least squares with intercept, R² null for constant y"),
}


def main():
    parser = argparse.ArgumentParser(
        description=f"Use plain decimals up to {MAX_DIGITS} digits. Use 0 <= k <= n <= {MAX_N} "
                    f"and at most {MAX_OBSERVATIONS} observations. Exact answers are reduced "
                    "fractions or integer strings. Normal probabilities use floating point.",
        epilog="\n".join(f"{key} {spec[2]}" for key, spec in OPERATIONS.items()),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        allow_abbrev=False,
    )
    parser.add_argument("operation", choices=OPERATIONS)
    parser.add_argument("values", nargs="+")
    args = parser.parse_args()
    function, arity, help_text = OPERATIONS[args.operation]
    if arity is not None and len(args.values) != arity:
        parser.error(f"expected {args.operation} {help_text}")
    if len(args.values) > 2 * MAX_OBSERVATIONS:
        parser.error("too many input values")
    try:
        result = function(*args.values)
        output = {"operation": args.operation, "exact": function is not normal, **result}
        print(json.dumps(output, default=str, allow_nan=False))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
