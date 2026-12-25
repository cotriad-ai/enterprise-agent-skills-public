"""Reconcile prefiltered, de-identified service records from JSON on stdin."""
import argparse
from collections import Counter
import json
import re
import sys


MAX_BYTES = 256 * 1024
MAX_ITEMS = 4096
MAX_VALUE = 1_000_000_000
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def number(value):
    require(type(value) is int and 0 <= value <= MAX_VALUE, "invalid count or minute offset")
    return value


def parse_number(token):
    require(len(token) <= 10, "integer outside supported range")
    return number(int(token))


def unsupported(token):
    raise ValueError("only nonnegative integers are supported")


def unique_object(pairs):
    require(len(pairs) <= MAX_ITEMS, "too many fields")
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON key")
    return result


def fields(record, *expected):
    require(type(record) is dict and set(record) == set(expected), "missing or unexpected fields")
    return [record[key] for key in expected]


def sequence(values):
    require(type(values) is list and len(values) <= MAX_ITEMS, "expected a bounded list")
    return values


def check_ids(keys):
    require(all(type(key) is str and ID.fullmatch(key) for key in keys), "invalid record ID")
    require(len(keys) == len(set(keys)), "duplicate record ID")


def clinic(record):
    capacity, active = fields(record, "capacity", "active")
    number(capacity)
    events = Counter()
    for interval in sequence(active):
        require(type(interval) is list and len(interval) == 2, "expected start and end minutes")
        start, end = map(number, interval)
        require(start < end, "requires start before end")
        events[start] += 1
        events[end] -= 1
    # Aggregate simultaneous starts and ends before measuring the next interval.
    # A zero net change preserves a contiguous segment of equal excess.
    segments = []
    load = 0
    previous = 0
    for minute, change in sorted(events.items()):
        if change:
            if load > capacity:
                segments.append([previous, minute, load - capacity])
            load += change
            previous = minute
    return {"over_capacity": segments}


def claim(record):
    required, qualifying = fields(record, "required", "qualifying")
    check_ids(sequence(required))
    check_ids(sequence(qualifying))
    require(required, "provide an applicable checklist")
    current = set(qualifying)
    return {"missing": [key for key in required if key not in current]}


def admissions(record):
    deadline, received = fields(record, "deadline", "received")
    number(deadline)
    require(type(received) is dict, "expected a map of receipt offsets")
    check_ids(received)
    return {"late_by": {key: minute - deadline for key, minute in received.items()
                        if number(minute) > deadline}}


def hotel(record):
    arrays = [sequence(values) for values in fields(record, "rooms", "blocked", "booked")]
    rooms, blocked, booked = arrays
    require(0 < len(rooms) == len(blocked) == len(booked), "night counts must match and be nonempty")
    shortfall = []
    for total, closed, demand in zip(*arrays):
        require(number(closed) <= number(total), "blocks exceed gross room count")
        shortfall.append(max(0, number(demand) - (total - closed)))
    return {"shortfall": shortfall}


OPERATIONS = {"clinic": clinic, "claim": claim, "admissions": admissions, "hotel": hotel}


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, epilog="""Use one UTF-8 JSON object up to 256 KiB with at most
4096 items per list or map. Use integers from 0 to 1000000000 and case-sensitive
IDs matching [A-Za-z0-9][A-Za-z0-9._-]{0,63}. Remove duplicate records by ID first.

clinic      One resource at fixed capacity. Give one [start,end) minute pair per
            distinct active booking. Equal times count as concurrent bookings.
claim       Give unique required and currently qualifying requirement codes.
admissions  Give one inclusive deadline and receipt times in minutes from one origin.
            Only recorded receipts are checked.
hotel       Give aligned nightly gross rooms, unique blocked counts and active
            bookings in rooms. Exclude checkout nights before input.""",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("operation", choices=OPERATIONS)
    args = parser.parse_args()
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        require(len(raw) <= MAX_BYTES, "input exceeds 256 KiB")
        record = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                            parse_int=parse_number, parse_float=unsupported, parse_constant=unsupported)
        result = OPERATIONS[args.operation](record)
    except (UnicodeError, json.JSONDecodeError, RecursionError, OSError):
        parser.error("provide one readable, bounded UTF-8 JSON object")
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
