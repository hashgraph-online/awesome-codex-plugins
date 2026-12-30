"""Local spherical totals for explicit CSV files. No engine call or network."""
import argparse
import csv
import io
import json
import math
import os
import sys

MAX_ROWS = 100000
MAX_COMPARISONS = 8000000


def finite(value):
    x = float(value)
    if not math.isfinite(x):
        raise ValueError("nonfinite")
    return x


def read_points(path):
    rows, ids = [], set()
    with open(path, encoding="utf-8-sig", newline="") as f:
        r = csv.reader(f, strict=True)
        header = next(r, [])
        if len(header) != 3 or set(header) != {"id", "lat", "lon"}:
            raise ValueError("header")
        for fields in r:
            if len(fields) != 3 or len(rows) >= MAX_ROWS:
                raise ValueError("rows")
            entry = dict(zip(header, fields))
            key = entry["id"]
            if not key.strip() or key in ids or len(key) > 128 or any(ord(c) < 32 for c in key):
                raise ValueError("id")
            ids.add(key)
            lat, lon = finite(entry["lat"]), finite(entry["lon"])
            if abs(lat) > 90 or abs(lon) > 180:
                raise ValueError("coordinate")
            a = math.radians(lat)
            b = math.radians(0 if abs(lat) == 90 else (180 if lon == -180 else lon))
            rows.append((key, a, b, 0.0 if abs(lat) == 90 else math.cos(a)))
    if not rows:
        raise ValueError("empty")
    return rows


def solve(points, anchors, radius_miles, earth_miles):
    """Split unit vectors by Cartesian component. Axis gaps bound chord length."""
    r = finite(radius_miles)
    earth = finite(earth_miles)
    if r < 0 or earth <= 0 or r > math.pi * earth:
        raise ValueError("distance")
    limit = 2 * math.sin(r / earth / 2)
    counts = [[0, 0] for _ in anchors]

    def vector(row):
        _, a, b, c = row
        return c * math.cos(b), c * math.sin(b), math.sin(a)

    xyz = [vector(row) for row in anchors]

    def build(indices, axis):
        if not indices:
            return None
        indices.sort(key=lambda j: xyz[j][axis])
        k = len(indices)//2
        return (indices[k], axis, build(indices[:k], (axis+1)%3),
                build(indices[k+1:], (axis+1)%3))

    tree = build(list(range(len(anchors))), 0)
    examined = 0
    for row in points:
        point = vector(row)
        _, a, b, c = row
        best, winner = math.inf, len(anchors)
        bound = math.inf

        def visit(node):
            nonlocal examined, best, winner, bound
            if node is None:
                return
            i, axis, left, right = node
            gap = point[axis] - xyz[i][axis]
            near, far = (left, right) if gap <= 0 else (right, left)
            visit(near)
            if abs(gap) > bound:
                return
            examined += 1
            if examined > MAX_COMPARISONS:
                raise ValueError("dense")
            _, u, v, w = anchors[i]
            delta = math.remainder(b-v, 2*math.pi)
            hav = math.sin((a-u)/2)**2 + c*w*math.sin(delta/2)**2
            angle = 2*math.asin(math.sqrt(min(1.0, hav)))
            if angle * earth <= r:
                counts[i][0] += 1
            if angle < best or (angle == best and i < winner):
                best, winner = angle, i
                bound = max(limit, 2*math.sin(angle/2)) + 1e-12
            if abs(gap) <= bound:
                visit(far)

        visit(tree)
        counts[winner][1] += 1
    return counts, examined


def run(visits, anchors, miles, earth, out):
    locations = read_points(anchors)
    points = read_points(visits)
    totals, checks = solve(points, locations, miles, earth)
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(("id", "in_radius", "nearest"))
    for (key, *_), row in zip(locations, totals):
        writer.writerow([key, *row])
    data = buf.getvalue().encode("utf-8")
    # Exclusive creation protects existing inputs and outputs including path aliases.
    with os.fdopen(os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                          getattr(os, "O_BINARY", 0), 0o600), "wb") as f:
        f.write(data)
    return dict(method="local_binary64_sphere", engine_used=False, visits=len(points),
                anchors=len(locations), comparisons=checks, bytes=len(data),
                earth_miles=earth, radius_miles=miles, ties="first_input")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("visits", "anchors", "out"):
        ap.add_argument("--"+name, required=True)
    ap.add_argument("--miles", required=True, type=float)
    ap.add_argument("--earth", required=True, type=float)
    try:
        print(json.dumps(run(**vars(ap.parse_args())), allow_nan=False))
    except (ValueError, OSError, OverflowError, csv.Error):
        print('{"ok":false,"error":"check_schema_limits_and_new_output","ignore_partial_output":true}')
        sys.exit(2)
