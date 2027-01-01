"""Compare independently transcribed results with a versioned reference CSV."""
import argparse
import csv
import json
import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN, localcontext
from pathlib import Path

CONTEXT = "unit denominator population aggregation uncertainty calibration version".split()


def rows(path, key, fields):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        names = reader.fieldnames or []
        required = {key, "value", *fields, *CONTEXT}
        if required.difference(names) or len(set(names)) != len(names):
            raise ValueError(f"{path}: missing or repeated headers")
        result = {}
        for row in reader:
            if None in row or any(not (row[k] or "").strip() for k in required):
                raise ValueError(f"{path}:{reader.line_num}: incomplete row")
            record = {k: row[k].strip() for k in required}
            if key == "result_id":
                for field in ("from_percent", "to_percent"):
                    if field in row and (row[field] or "").strip():
                        record[field] = row[field].strip()
            if record[key] in result:
                raise ValueError(f"{path}: duplicate {record[key]}")
            if not re.fullmatch(r"[+-]?\d+(?:\.\d+)?", record["value"]):
                raise ValueError(f"{path}:{reader.line_num}: invalid decimal")
            result[record[key]] = record
        if not result:
            raise ValueError(f"{path}: empty table")
        return result


def compare(source, displayed, before=None):
    expected = rows(source, "result_id", ["decimals", "source"])
    for entry in expected.values():
        places = int(entry["decimals"])
        if not 0 <= places <= 30:
            raise ValueError("expected 0–30 decimal places")
        with localcontext() as ctx:
            ctx.prec = len(entry["value"]) + places + 2
            number = Decimal(entry["value"])
            step = Decimal(1).scaleb(-places)
            entry["value"] = format(number.quantize(step, rounding=ROUND_HALF_EVEN), "f")
            if "from_percent" in entry or "to_percent" in entry:
                if not {"from_percent", "to_percent"}.issubset(entry):
                    raise ValueError("percentage comparison needs both endpoints")
                start, end = Decimal(entry["from_percent"]), Decimal(entry["to_percent"])
                if not (0 <= start <= 100 and 0 <= end <= 100):
                    raise ValueError("expected rates on the 0–100 scale")
                if entry["unit"] == "percentage points":
                    difference = end - start
                elif entry["unit"] == "%" and start:
                    difference = (end - start) * 100 / start
                else:
                    raise ValueError("expected percentage points or % with nonzero baseline")
                if difference.quantize(step) != Decimal(entry["value"]):
                    raise ValueError(f"{entry['source']}: percentage calculation disagrees with source")

    def bindings(path):
        return rows(path, "claim_id", ["result_id", "location"])

    current = bindings(displayed)
    previous = bindings(before) if before else {}
    issues = []
    for claim in sorted(current.keys() | previous.keys()):
        new, old = current.get(claim), previous.get(claim)
        flags = []
        ref = expected.get(new["result_id"]) if new else None
        if before and new != old:
            flags.append("added" if not old else "removed" if not new else "changed")
        if new:
            if not ref:
                flags.append("missing result")
            else:
                for field in CONTEXT:
                    if new[field] != ref[field]:
                        flags.append(field)
                if new["value"].removeprefix("+") != ref["value"]:
                    flags.append("value or precision")
        if flags:
            issues.append(dict(claim_id=claim, flags=flags, previous=old,
                               displayed=new, expected=ref))
    used = {row["result_id"] for row in current.values()}
    for result in sorted(expected.keys() - used):
        issues.append(dict(missing_binding=result, expected=expected[result]))
    return issues


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("displayed", type=Path)
    parser.add_argument("--before", type=Path)
    try:
        issues = compare(**vars(parser.parse_args()))
    except (ValueError, OSError, csv.Error, InvalidOperation) as exc:
        parser.error(str(exc))
    print(json.dumps(issues, indent=2))
    raise SystemExit(int(bool(issues)))
