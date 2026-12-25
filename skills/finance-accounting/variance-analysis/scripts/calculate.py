#!/usr/bin/env python3
"""Exact, offline totals for one unit at a time. Run with python3 -I -S."""
import argparse
import csv
import json
import re
from decimal import Decimal, DecimalException, Inexact, localcontext
from pathlib import Path

MAX_DIGITS = 80
AMOUNTS = {"id", "unit", "amount"}
COSTS = {"id", "unit", "quantity", "unit_cost"}


def number(text, field="amount"):
    """Reject separators, scientific notation, nonfinite values and expressions."""
    if len(text) > MAX_DIGITS + 2 or not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)", text):
        raise ValueError(f"{field} must be a plain decimal")
    if sum(c.isdigit() for c in text) > MAX_DIGITS:
        raise ValueError(f"{field} exceeds {MAX_DIGITS} digits")
    return Decimal(text)


def unit_label(text):
    if not re.fullmatch(r"[A-Za-z%][A-Za-z0-9_./%-]{0,31}", text):
        raise ValueError("expected one unit label such as USD, hours or kWh")
    return text


def cost(quantity, unit_cost):
    quantity = number(quantity, "quantity")
    unit_cost = number(unit_cost, "unit_cost")
    if quantity < 0 or unit_cost < 0:
        raise ValueError("quantity and unit_cost must be nonnegative")
    return quantity * unit_cost


def rollup(path):
    if not path.is_file():
        raise ValueError("expected a local CSV file")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, [])
        fields = set(header)
        if len(fields) != len(header) or fields not in (AMOUNTS, COSTS):
            raise ValueError("expected exactly id,unit,amount or id,unit,quantity,unit_cost")
        seen = set()
        total = Decimal(0)
        unit = None
        for values in reader:
            try:
                if len(values) != len(header):
                    raise ValueError("wrong number of columns")
                row = dict(zip(header, values))
                key = row["id"].strip()
                if not key or not key.isprintable():
                    raise ValueError("expected a nonblank, single-line id")
                if key in seen:
                    raise ValueError("duplicate id")
                seen.add(key)
                current = unit_label(row["unit"])
                if unit is not None and current != unit:
                    raise ValueError("mixed units")
                unit = current
                if fields == AMOUNTS:
                    total += number(row["amount"])
                else:
                    total += cost(row["quantity"], row["unit_cost"])
            except ValueError as exc:
                raise ValueError(f"CSV line {reader.line_num}: {exc}") from exc
        if not seen:
            raise ValueError("expected at least one data row")
        return unit, len(seen), total


def calculate(args):
    if args.operation == "csv":
        return rollup(args.file)
    unit = unit_label(args.unit)
    if args.operation == "sum":
        return unit, len(args.amounts), sum(map(number, args.amounts), Decimal(0))
    if args.operation == "cost":
        return unit, 1, cost(args.quantity, args.unit_cost)
    return unit, 1, number(args.after, "after") - number(args.before, "before")


def main():
    parser = argparse.ArgumentParser(
        description="Return JSON with unit, count and exact decimal total as text. No unit conversion.",
        epilog=f"Use plain decimals up to {MAX_DIGITS} digits. Count means amounts, CSV rows or one calculation.",
    )
    commands = parser.add_subparsers(dest="operation", required=True)
    for operation, summary, fields in (
        ("sum", "Add signed amounts in one unit.", ("amounts",)),
        ("cost", "Multiply nonnegative quantity by nonnegative unit cost.", ("quantity", "unit_cost")),
        ("delta", "Subtract before from after.", ("before", "after")),
    ):
        command = commands.add_parser(operation, help=summary, description=summary)
        command.add_argument("--unit", required=True, help="Output unit, e.g. USD or hours.")
        for field in fields:
            command.add_argument(field, nargs="+" if field == "amounts" else None)
    command = commands.add_parser(
        "csv", help="Total amounts or cost lines from a local UTF-8 CSV.",
        description="Use exactly id,unit,amount or id,unit,quantity,unit_cost in any order. "
                    "Use unique row IDs, one consistent unit label and nonnegative quantities and "
                    "unit costs. Use signed amounts for credits. Supply only the columns listed.",
    )
    command.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        with localcontext() as ctx:
            # Cover both sides of the decimal point in sums of products, plus carry digits.
            ctx.prec = 4 * MAX_DIGITS + 32
            ctx.traps[Inexact] = True
            unit, count, total = calculate(args)
    except (ValueError, csv.Error, OSError, DecimalException) as exc:
        parser.error(str(exc))
    if not total:
        total = total.copy_abs()
    print(json.dumps({"unit": unit, "count": count, "total": format(total, "f")}))


if __name__ == "__main__":
    main()
