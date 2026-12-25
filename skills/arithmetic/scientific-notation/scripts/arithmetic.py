#!/usr/bin/env python3
"""Bounded real arithmetic on numeric literals. Run with python3 -I -S."""
import argparse
import json
import operator
import re
from decimal import Decimal, DecimalException, ROUND_HALF_EVEN, localcontext
from fractions import Fraction

MAX_BITS = 4096
MAX_OPERANDS = 64
MAX_LITERAL = 128
MAX_EXPONENT = 256
MAX_POWER = 128
MAX_PRECISION = 100
FOLDS = {"add": operator.add, "sub": operator.sub, "mul": operator.mul, "div": operator.truediv}
ARITY = {"percent": 2, "power": 2, "root": 2, "scientific": 1, "ratio": 2, "proportion": 3}


def integer(text, label, low, high):
    if not re.fullmatch(r"[+-]?[0-9]{1,3}", text) or not low <= int(text) <= high:
        raise ValueError(f"{label} must be an integer from {low} through {high}")
    return int(text)


def literal(text):
    if len(text) > MAX_LITERAL:
        raise ValueError(f"numeric literals are limited to {MAX_LITERAL} characters")
    if re.fullmatch(r"[+-]?[0-9]+/[0-9]+", text):
        numerator, denominator = map(int, text.split("/"))
        if not denominator:
            raise ValueError("fraction denominator cannot be zero")
        return Fraction(numerator, denominator)
    match = re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE]([+-]?[0-9]+))?", text)
    if not match:
        raise ValueError("expected a decimal, scientific literal or signed integer fraction")
    if match[1]:
        integer(match[1], "scientific exponent", -MAX_EXPONENT, MAX_EXPONENT)
    return Fraction(Decimal(text))


def bits(value):
    return max(value.numerator.bit_length(), value.denominator.bit_length())


def checked(value):
    if bits(value) > MAX_BITS:
        raise ValueError(f"exact result exceeds {MAX_BITS} bits per numerator or denominator")
    return value


def decimal_value(value):
    return Decimal(value.numerator) / Decimal(value.denominator)


def integer_root(number, degree):
    """Return an exact nonnegative integer root or None, without using floats."""
    if number < 2 or degree == 1:
        return number
    if degree >= number.bit_length():
        return None
    low, high = 1, 1 << ((number.bit_length() + degree - 1) // degree)
    while low <= high:
        middle = (low + high) // 2
        power = middle ** degree
        if power == number:
            return middle
        if power < number:
            low = middle + 1
        else:
            high = middle - 1
    return None


def rational_root(value, degree):
    top = integer_root(abs(value.numerator), degree)
    bottom = integer_root(value.denominator, degree)
    if top is None or bottom is None:
        return None
    return Fraction(-top if value < 0 else top, bottom)


def root(value, degree, precision):
    if value < 0 and degree % 2 == 0:
        raise ValueError("an even root requires a nonnegative value")
    exact = rational_root(value, degree)
    if exact is not None:
        return exact
    with localcontext() as ctx:
        ctx.prec = precision + 20
        estimate = (decimal_value(abs(value)).ln() / degree).exp()
        # The estimate can land on a rounding boundary. Compare the exact input
        # with the midpoint raised to the degree. Exact ties were rational roots.
        step = Decimal(1).scaleb(estimate.adjusted() - precision + 1)
        lower = (estimate // step) * step
        midpoint = Fraction(lower + step / 2)
        magnitude = lower if midpoint ** degree > abs(value) else lower + step
        return -magnitude if value < 0 else magnitude


def logarithm(value, base, precision):
    if value <= 0 or (base is not None and (base <= 0 or base == 1)):
        raise ValueError("logarithms need a positive value and a positive base other than 1")
    if value == 1:
        return Fraction(0)
    with localcontext() as ctx:
        # Guard against rounding an input very close to 1 down to 1 before taking ln.
        ctx.prec = precision + MAX_LITERAL + 20
        estimate = decimal_value(value).ln()
        if base is None:
            return estimate
        estimate /= decimal_value(base).ln()
    # If log_base(value) = p/q in lowest terms, base has a rational qth root.
    # A small decimal error must never be mistaken for proof of an exact logarithm.
    candidate = Fraction(estimate).limit_denominator(bits(base))
    factor = rational_root(base, candidate.denominator)
    if factor is not None and (bits(factor) - 1) * abs(candidate.numerator) < bits(value):
        if factor ** candidate.numerator == value:
            return candidate
    return estimate


def calculate(op, operands, precision):
    if op in FOLDS:
        if not 2 <= len(operands) <= MAX_OPERANDS:
            raise ValueError(f"{op} expects 2 to {MAX_OPERANDS} operands")
        result = literal(operands[0])
        for token in operands[1:]:
            other = literal(token)
            if op == "div" and not other:
                raise ValueError("division by zero")
            result = checked(FOLDS[op](result, other))
        return result
    if op == "log":
        if not 1 <= len(operands) <= 2:
            raise ValueError("log expects a value and an optional base")
        base = None if len(operands) == 1 or operands[1] == "e" else literal(operands[1])
        return logarithm(literal(operands[0]), base, precision)
    if len(operands) != ARITY[op]:
        raise ValueError(f"{op} expects {ARITY[op]} operands")
    first = literal(operands[0])
    if op == "scientific":
        return first
    if op == "root":
        return root(first, integer(operands[1], "degree", 1, MAX_POWER), precision)
    if op == "power":
        exponent = integer(operands[1], "power", -MAX_POWER, MAX_POWER)
        if not first and exponent <= 0:
            raise ValueError("zero needs a positive exponent")
        if (bits(first) - 1) * abs(exponent) >= MAX_BITS:
            raise ValueError("power exceeds the exact result limit")
        return checked(first ** exponent)
    second = literal(operands[1])
    if op == "percent":
        if first <= 0:
            raise ValueError("percentage change requires a positive starting value")
        return checked((second - first) * 100 / first)
    if op == "ratio":
        if not second:
            raise ValueError("a ratio requires a nonzero second term")
        return checked(first / second)
    third = literal(operands[2])
    if not (first and second and third):
        raise ValueError("a unique proportion a:b = c:x requires three nonzero terms")
    return checked(second * third / first)


def report(op, value, precision):
    exact = isinstance(value, Fraction)
    with localcontext() as ctx:
        ctx.prec = precision
        ctx.rounding = ROUND_HALF_EVEN
        rounded = (decimal_value(value) if exact else +value).normalize()
        data = {
            "operation": op,
            "precision": precision,
            "exact": str(value) if exact else None,
            "decimal": format(rounded, "f"),
            "approximate": not exact or Fraction(rounded) != value,
        }
        if op == "ratio":
            data["ratio"] = f"{value.numerator}:{value.denominator}"
        if op == "scientific":
            data["scientific"] = format(rounded, "e")
        return data


def main():
    parser = argparse.ArgumentParser(
        usage="%(prog)s OPERATION VALUE [VALUE ...] [--precision DIGITS]",
        description="Offline arithmetic on plain decimals, scientific literals and fractions such as -2/3.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        allow_abbrev=False,
        epilog="""Operations
  add/sub/mul/div  Two to 64 operands, processed left to right.
  percent OLD NEW  Signed percent change from a positive starting value.
  power BASE N     Integer N from -128 through 128.
  root VALUE N     Real root of degree 1 through 128.
  log VALUE [BASE] Natural log by default. Use e or a positive numeric base other than 1.
  scientific X     Return normalized base-ten notation.
  ratio A B        Reduce A:B with a positive denominator.
  proportion A B C Solve A:B = C:X for X using three nonzero inputs.

Each number is at most 128 characters. Scientific exponents range from -256 to 256.
Each reduced numerator and denominator is limited to 4096 bits.
JSON exact is a reduced fraction or null. approximate applies to the decimal display.""",
    )
    parser.add_argument("operation", choices=[*FOLDS, *ARITY, "log"])
    parser.add_argument("--precision", default="28", help="Significant digits, 1 to 100. Default 28, ties to even.")
    # Keep negative fractions and scientific literals as operands, then validate every token.
    args, operands = parser.parse_known_args()
    try:
        precision = integer(args.precision, "precision", 1, MAX_PRECISION)
        value = calculate(args.operation, operands, precision)
        print(json.dumps(report(args.operation, value, precision)))
    except (ValueError, DecimalException, ZeroDivisionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
