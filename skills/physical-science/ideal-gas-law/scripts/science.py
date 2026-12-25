#!/usr/bin/env python3
"""Offline calculations for introductory science exercises. Python 3.10+."""
import argparse
import json
import re
from decimal import Decimal, DecimalException, localcontext


DIGITS = 34
MAX_EXPONENT = 100
GAS_CONSTANT = Decimal("8.31446261815324")  # J/(mol K)
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE]([+-]?[0-9]{1,3}))?")

# Integer ratios within each group keep conversions exact until the final division.
SCALES = (
    {"m": 1000, "cm": 10, "mm": 1, "km": 1_000_000},
    {"s": 1000, "ms": 1, "min": 60_000, "h": 3_600_000},
    {"kg": 1_000_000, "g": 1000, "mg": 1},
    {"m/s": 18, "km/h": 5},
    {"m3": 1_000_000, "L": 1000, "mL": 1},
    {"Pa": 1, "kPa": 1000, "atm": 101_325},
    {"N": 1, "kN": 1000},
    {"J": 1, "kJ": 1000},
    {"Hz": 1, "kHz": 1000, "MHz": 1_000_000},
    {"A": 1000, "mA": 1},
    {"V": 1000, "mV": 1},
    {"ohm": 1, "kohm": 1000},
    {"W": 1, "kW": 1000},
)
# (offset from absolute zero, multiplier) converts readings to ninths of a kelvin.
TEMPERATURES = {"C": (Decimal("273.15"), 9), "F": (Decimal("459.67"), 5), "K": (0, 9)}


def number(text):
    match = NUMBER.fullmatch(text) if len(text) <= DIGITS + 7 else None
    if not match:
        raise ValueError("expected a finite decimal, optionally in scientific notation")
    if abs(int(match[1] or 0)) > MAX_EXPONENT:
        raise ValueError(f"exponent must be between -{MAX_EXPONENT} and {MAX_EXPONENT}")
    value = Decimal(text)
    if len(value.as_tuple().digits) > DIGITS:
        raise ValueError(f"at most {DIGITS} significant digits per input")
    return value


def render(value):
    """Round once for reporting and suppress negative zero."""
    with localcontext() as ctx:
        ctx.prec = DIGITS
        return format(value.normalize(), "f") if value else "0"


def quantity(value, unit):
    return {"value": render(value), "unit": unit}


def convert(text, source, target):
    value = number(text)
    if source in TEMPERATURES and target in TEMPERATURES:
        offset, scale = TEMPERATURES[source]
        target_offset, target_scale = TEMPERATURES[target]
        absolute = (value + offset) * scale
        if absolute < 0:
            raise ValueError("temperature cannot be below absolute zero")
        return quantity((absolute - target_offset * target_scale) / target_scale, target)
    for group in SCALES:
        if source in group and target in group:
            return quantity(value * group[source] / group[target], target)
    raise ValueError("unsupported or incompatible units. See --help for case-sensitive groups")


def kinematics(v0, acceleration, time):
    if time < 0:
        raise ValueError("elapsed time must be nonnegative")
    velocity = v0 + acceleration * time
    return {
        "final_velocity": quantity(velocity, "m/s"),
        "displacement": quantity((v0 + velocity) * time / 2, "m"),
    }


def force(mass, acceleration):
    if mass <= 0:
        raise ValueError("mass must be positive")
    return quantity(mass * acceleration, "N")


def kinetic(mass, speed):
    if mass <= 0 or speed < 0:
        raise ValueError("mass must be positive and speed nonnegative")
    return quantity(mass * speed**2 / 2, "J")


def ohm(current, resistance):
    if resistance < 0:
        raise ValueError("passive resistance must be nonnegative")
    return quantity(current * resistance, "V")


def gas(moles, kelvin, volume):
    if min(moles, kelvin, volume) <= 0:
        raise ValueError("amount, kelvin temperature and volume must be positive")
    return quantity(moles * GAS_CONSTANT * kelvin / volume, "Pa")


def wave(frequency, wavelength):
    if frequency <= 0 or wavelength <= 0:
        raise ValueError("frequency and wavelength must be positive")
    return quantity(frequency * wavelength, "m/s")


def uncertainty(mode, x, ux, y, uy):
    """First-order propagation for independent measurements in metres."""
    if ux < 0 or uy < 0:
        raise ValueError("standard uncertainties must be nonnegative")
    if mode == "sum":
        result = quantity(x + y, "m")
        variance = ux**2 + uy**2
    elif mode == "product":
        result = quantity(x * y, "m^2")
        # Absolute derivatives avoid dividing by either measured value.
        variance = (y * ux)**2 + (x * uy)**2
        if not variance and ux and uy:
            raise ValueError("first-order product propagation fails at two uncertain zero estimates")
    else:
        raise ValueError("choose sum or product for independent measurements")
    result["standard_uncertainty"] = render(variance.sqrt())
    result["method"] = "first-order, independent"
    return result


# Each signature also defines the expected argument count and the public unit convention.
COMMANDS = {
    "convert": (convert, "value from_unit to_unit", "Compatible units or absolute temperature"),
    "kinematics": (kinematics, "v0_m/s a_m/s^2 t_s", "Final velocity and signed displacement"),
    "force": (force, "mass_kg a_m/s^2", "Signed net force in N"),
    "kinetic": (kinetic, "mass_kg speed_m/s", "Classical kinetic energy in J"),
    "ohm": (ohm, "current_A resistance_ohm", "Signed voltage in V for a passive resistor"),
    "gas": (gas, "amount_mol temperature_K volume_m3", "Ideal gas pressure in Pa"),
    "wave": (wave, "frequency_Hz wavelength_m", "Wave speed in m/s"),
    "uncertainty": (uncertainty, "sum|product x_m ux_m y_m uy_m",
                    "Independent standard uncertainties, first order, in m or m^2"),
}


def main():
    signatures = "\n".join(f"  {name} {args}  ({desc})" for name, (_, args, desc) in COMMANDS.items())
    groups = ", ".join(" ".join(group) for group in (*SCALES, TEMPERATURES))
    cli = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"{signatures}\n\nConversion groups (case sensitive)\n  {groups}\n\n"
               f"Decimal strings, up to {DIGITS} significant digits, input exponent ±{MAX_EXPONENT}.",
    )
    cli.add_argument("operation", choices=COMMANDS)
    # Keep negative scientific notation such as -2e-3 as positional values.
    cli.add_argument("values", nargs=argparse.REMAINDER)
    args = cli.parse_args()
    fn, signature, _ = COMMANDS[args.operation]
    values = args.values
    if len(values) != len(signature.split()):
        cli.error(f"expected {args.operation} {signature}")
    try:
        with localcontext() as ctx:
            # Bound cancellation across the input range, including squared products.
            ctx.prec = 8 * (DIGITS + MAX_EXPONENT + 8)
            if fn is convert:
                result = convert(*values)
            elif fn is uncertainty:
                result = uncertainty(values[0], *map(number, values[1:]))
            else:
                result = fn(*map(number, values))
    except (ValueError, DecimalException) as exc:
        cli.error(str(exc))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
