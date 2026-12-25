"""Check one pre-screened commercial dataset from JSON on stdin, offline."""
import argparse
from fractions import Fraction
import json
import re
import sys

MAX_BYTES = 65_536
MAX_ROWS = 1000
MAX_DIGITS = 18
SHAPES = {
    "load": {"pairs"},
    "sales": {"sales"},
    "spend": {"limit", "amounts"},
    "stock": {"gross", "committed", "buffer", "requested"},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(fields):
    data = dict(fields)
    require(len(fields) == len(data), "duplicate field")
    return data


def whole_number(text):
    require(len(text.lstrip("-")) <= MAX_DIGITS, "integer exceeds digit limit")
    return int(text)


def reject_number(_):
    raise ValueError("use decimal strings or whole stock counts")


def decimal(value):
    require(type(value) is str and len(value) <= MAX_DIGITS + 2 and
            re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)", value),
            "expected plain decimal strings")
    require(len(value.lstrip("+-").replace(".", "")) <= MAX_DIGITS, "decimal exceeds digit limit")
    return Fraction(value)


def rows(items, minimum=1):
    require(type(items) is list and minimum <= len(items) <= MAX_ROWS,
            f"expected an array with {minimum} to {MAX_ROWS} entries")
    return items


def paired(items):
    for row in rows(items):
        require(type(row) is list and len(row) == 2, "each row must be a pair")
        yield decimal(row[0]), decimal(row[1])


def compute(mode, data):
    require(mode in SHAPES and type(data) is dict and set(data) == SHAPES[mode],
            "unexpected or missing input fields")
    if mode == "load":
        errors = [forecast - actual for forecast, actual in paired(data["pairs"])]
        n = len(errors)
        return {"count": n, "mae": str(sum(map(abs, errors)) / n), "bias": str(sum(errors) / n)}
    if mode == "sales":
        prices = []
        for price, area in paired(data["sales"]):
            require(price > 0 and area > 0, "prices and areas must be positive")
            prices.append(price / area)
        prices.sort()
        n = len(prices)
        median = (prices[(n - 1) // 2] + prices[n // 2]) / 2
        return {"count": n, "median_unit_price": str(median)}
    if mode == "spend":
        limit = decimal(data["limit"])
        require(limit >= 0, "limit must be nonnegative")
        net = sum(map(decimal, rows(data["amounts"], minimum=0)), Fraction(0))
        return {"net": str(net), "difference": str(net - limit)}
    require(all(type(value) is int and 0 <= value < 10**MAX_DIGITS for value in data.values()),
            "stock counts must be nonnegative integers of at most 18 digits")
    require(data["requested"] > 0, "requested units must be positive")
    available = data["gross"] - data["committed"] - data["buffer"]
    return {"available": available, "shortfall": max(0, data["requested"] - max(0, available))}


def main():
    cli = argparse.ArgumentParser(
        description=__doc__,
        epilog="Use UTF-8 JSON up to 65536 bytes and 1000 rows. Decimal strings or whole stock "
               "counts may have up to 18 digits. Keep IDs and other fields out of the input.",
    )
    cli.add_argument("operation", choices=SHAPES)
    args = cli.parse_args()
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        require(len(raw) <= MAX_BYTES, "input exceeds 65536 bytes")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_int=whole_number,
                          parse_constant=reject_number, parse_float=reject_number)
        result = compute(args.operation, data)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        cli.error("expected a valid, bounded UTF-8 JSON object")
    except ValueError as error:
        cli.error(str(error))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
