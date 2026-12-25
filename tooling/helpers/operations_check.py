#!/usr/bin/env python3
"""Check prefiltered operational measurements using a single JSON object on stdin."""
import argparse
from datetime import datetime, timedelta
from fractions import Fraction
import json
import re
import sys


MAX_BYTES = 65_536
MAX_STOPS = 1_000
TIMESTAMP = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}"
    r"(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate field")
    return result


def reject_number(_):
    raise ValueError("expected an unsigned integer or a quoted decimal")


def integer(token):
    require(re.fullmatch(r"[0-9]{1,9}", token), "expected up to nine unsigned digits")
    return int(token)


def lot(failed, inspected):
    require(type(failed) is int and type(inspected) is int and 0 <= failed <= inspected
            and inspected > 0, "expected counts with 0 <= failed <= inspected and inspected > 0")
    return {"percent": str(Fraction(100 * failed, inspected))}


def instant(value):
    require(type(value) is str and TIMESTAMP.fullmatch(value) and not value.endswith("-00:00"),
            "expected a minute timestamp with a known UTC offset")
    # Normalize Z for Python 3.10. The regex also rejects invalid offset minutes
    # that datetime.fromisoformat would silently carry into the next hour.
    return datetime.fromisoformat(value.removesuffix("Z") + "+00:00" if value.endswith("Z") else value)


def shipment(promised, actual):
    return {"delay_minutes": (instant(actual) - instant(promised)) // timedelta(minutes=1)}


def delivery(arrival, stops):
    require(type(arrival) is int and type(stops) is list and 1 <= len(stops) <= MAX_STOPS,
            "expected a first arrival and 1 to 1000 stops")
    overruns = []
    for stop in stops:
        require(type(stop) is list and len(stop) == 4 and all(type(n) is int for n in stop),
                "each stop requires four unsigned whole minutes")
        opening, closing, service, travel = stop
        require(opening <= closing, "reversed window")
        finish = max(arrival, opening) + service
        overruns.append(max(0, finish - closing))
        arrival = finish + travel
    require(stops[-1][-1] == 0, "last stop must have zero onward travel")
    return {"overrun_minutes": overruns}


def measure(value):
    require(type(value) is str and len(value) <= 19 and len(value.replace(".", "")) <= 18
            and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value),
            "expected an unsigned decimal string with up to eighteen digits")
    return Fraction(value)


def field_yield(tonnes, hectares):
    area = measure(hectares)
    require(area > 0, "harvested area must be positive")
    return {"tonnes_per_hectare": str(measure(tonnes) / area)}


MODES = {
    "lot": (lot, {"failed", "inspected"}),
    "shipment": (shipment, {"promised", "actual"}),
    "delivery": (delivery, {"arrival", "stops"}),
    "yield": (field_yield, {"tonnes", "hectares"}),
}


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter,
        epilog="""lot       failed and inspected unit counts
shipment  promised and actual timestamps, YYYY-MM-DDTHH:MM with Z or known signed HH:MM offset
delivery  first arrival and stops as [open, close, service, travel_to_next] in whole minutes
yield     tonnes and hectares as unsigned decimal strings, at most 18 digits

Limit input to 65536 bytes, integer operands to nine unsigned digits and delivery to 1000 stops.
Delivery assumes waiting is permitted and service must finish by closing. Last travel must be zero.""")
    cli.add_argument("operation", choices=MODES)
    function, fields = MODES[cli.parse_args().operation]
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        require(len(raw) <= MAX_BYTES, "input too large")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                          parse_constant=reject_number, parse_int=integer, parse_float=reject_number)
        require(type(data) is dict and data.keys() == fields, "incorrect input fields")
        result = function(**data)
    except (ValueError, RecursionError, OverflowError, OSError):
        # Omit supplied values and field names from errors.
        cli.error("invalid input, fields, domain or size. See --help for the input contract")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
