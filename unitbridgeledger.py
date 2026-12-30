"""Convert scientific table units without mixing dimensions."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "UnitBridgeLedger"
TAGLINE = "Convert scientific table units without mixing dimensions."


def _convert(value, source, target, uncertainty):
    """Translate an absolute reading; an uncertainty uses the scale factor only."""
    if source is None or target is None:
        return {"reason": "unknown_unit"}
    dimension, factor, offset = source
    other, scale, shift = target
    if dimension != other:
        return {"reason": "incompatible_dimension"}
    if dimension == "temperature" and value * factor + offset < -1e-10:
        return {"reason": "below_absolute_zero"}
    ratio = factor / scale
    reading = value * ratio if offset == shift else (value * factor + offset - shift) / scale
    if not math.isfinite(reading):
        return {"reason": "numeric_overflow"}
    converted = {"output": reading}
    if uncertainty is not None:
        spread = uncertainty * abs(ratio)
        if not math.isfinite(spread):
            return {"reason": "numeric_overflow"}
        converted.update(input_uncertainty=uncertainty, output_uncertainty=spread)
    return converted


def analyze(data, base_dir):
    registry = {}

    def add(d, units):
        for k, f, o in units:
            registry[k] = (d, f, o)

    add("length", [("m", 1, 0), ("cm", 0.01, 0), ("mm", 0.001, 0), ("km", 1000, 0)])
    add("area", [("m2", 1, 0), ("km2", 1e6, 0), ("ha", 1e4, 0)])
    add("time", [("s", 1, 0), ("min", 60, 0), ("h", 3600, 0)])
    add("mass", [("kg", 1, 0), ("g", 0.001, 0), ("mg", 1e-6, 0)])
    add("fraction", [("fraction", 1, 0), ("percent", 0.01, 0), ("ppm", 1e-6, 0)])
    add("temperature", [("K", 1, 0), ("degC", 1, 273.15), ("degF", 5 / 9, 273.15 - 32 * 5 / 9)])
    add("temperature_interval", [("deltaK", 1, 0), ("deltaC", 1, 0), ("deltaF", 5 / 9, 0)])
    add("pressure", [("Pa", 1, 0), ("kPa", 1000, 0), ("hPa", 100, 0)])
    result = []
    seen = set()
    bad = 0
    for r in rows(data, "rows"):
        k = r["id"]
        a = r["from"]
        b = r["to"]
        v = num(r["value"])
        if (
            not isinstance(k, str)
            or not k
            or k in seen
            or not isinstance(a, str)
            or not isinstance(b, str)
        ):
            raise ValueError("invalid conversion")
        seen.add(k)
        e = {"id": k, "from": a, "to": b, "input": v}
        uncertainty = num(r["uncertainty"]) if "uncertainty" in r else None
        if uncertainty is not None and uncertainty < 0:
            raise ValueError("uncertainty must be nonnegative")
        e.update(_convert(v, registry.get(a), registry.get(b), uncertainty))
        bad += "reason" in e
        result.append(e)
    if not result:
        raise ValueError("need conversion rows")
    report_data = report(
        not bad,
        {"rows": len(result), "converted": len(result) - bad, "flagged": bad},
        {"rows": result},
    )
    if any("uncertainty" in row for row in data["rows"]):
        report_data["summary"]["converted_uncertainties"] = sum(
            "output_uncertainty" in row for row in result
        )
    return report_data


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
