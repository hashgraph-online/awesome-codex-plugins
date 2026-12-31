"""KiCad 10 schematic rule areas: the dnp / in_bom / on_board / exclude_from_sim flags an area
sets on the symbols of its sheet whose bounding box touches it.

KiCad (SCH_RULE_AREA::RefreshContainedItemsAndDirectives, SCH_ITEM::ResolveDNP and its
siblings) ORs an area's flags onto a symbol when the area's polygon collides with the symbol's
GetBoundingBox(): body graphics grown by half their stroke, visible pins with the end marker of
a library pin, and the visible fields.  An area never clears a flag the symbol sets, and a sheet
symbol inside an area passes nothing to the sheet's children (SCH_SHEET_PATH::GetDNP reads the
sheet's own flag).

The box here is the body and pins part only: field text extents need KiCad's stroke-font
metrics, so a symbol whose only overlap is a field keeps its own flags (KiCad marks it).  Every
box here lies inside KiCad's, so an area never reaches a symbol KiCad leaves alone.
"""
import math

from kicad_core.coords import IU_PER_MM
from kicad_core.sexp import find_all, find_first, get_at, get_value, has_flag

# TARGET_PIN_RADIUS (15 mil): a library pin's box covers the end marker around its connection point
PIN_END_RADIUS = 0.381
_EPS = 1e-6
# KiCad's Y-down TRANSFORM (x1, y1, x2, y2) per placement angle, as schematic.reader uses it
# (sch_io_kicad_sexpr_parser.cpp parseSchematicSymbol)
_ANGLE_TRANSFORM = {0: (1, 0, 0, 1), 90: (0, 1, -1, 0), 180: (-1, 0, 0, -1), 270: (0, -1, 1, 0)}


def _points(node) -> list[tuple[float, float]]:
    pts = find_first(node or [], "pts")
    return [(float(p[1]), float(p[2])) for p in (pts or [])[1:]
            if isinstance(p, list) and len(p) >= 3 and p[0] == "xy"]


def flagged_areas(root: list) -> list[tuple[list[tuple[float, float]], dict]]:
    """(polygon, flags) of every rule area on the sheet that sets a flag."""
    areas = []
    for node in find_all(root, "rule_area"):
        flags = {}
        if get_value(node, "dnp") == "yes":
            flags["dnp"] = True
        if get_value(node, "in_bom") == "no":
            flags["in_bom"] = False
        if get_value(node, "on_board") == "no":
            flags["on_board"] = False
        if get_value(node, "exclude_from_sim") == "yes":
            flags["exclude_from_sim"] = True
        # parseSchRuleArea keeps the last polyline it reads
        polylines = find_all(node, "polyline")
        poly = _points(polylines[-1]) if polylines else []
        if flags and len(poly) >= 3:
            areas.append((poly, flags))
    return areas


def _arc_box(s, m, e):
    """Box of the circular arc start -> mid -> end."""
    (ax, ay), (bx, by), (cx, cy) = s, m, e
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        xs, ys = (ax, bx, cx), (ay, by, cy)
        return min(xs), min(ys), max(xs), max(ys)
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    r = math.hypot(ax - ux, ay - uy)

    def ang(px, py):
        return math.atan2(py - uy, px - ux) % (2 * math.pi)
    a0, am, a1 = ang(ax, ay), ang(bx, by), ang(cx, cy)
    ccw = (am - a0) % (2 * math.pi) <= (a1 - a0) % (2 * math.pi)
    lo, sweep = (a0, (a1 - a0) % (2 * math.pi)) if ccw else (a1, (a0 - a1) % (2 * math.pi))
    xs, ys = [ax, cx], [ay, cy]
    for k in range(4):
        t = k * math.pi / 2
        if (t - lo) % (2 * math.pi) <= sweep:
            xs.append(ux + r * math.cos(t))
            ys.append(uy + r * math.sin(t))
    return min(xs), min(ys), max(xs), max(ys)


def _bezier_box(pts):
    """Box of points along the cubic curve (KiCad boxes the curve's points, not its controls)."""
    xs, ys = [], []
    for k in range(33):
        t = k / 32
        c = ((1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3)
        xs.append(sum(w * p[0] for w, p in zip(c, pts)))
        ys.append(sum(w * p[1] for w, p in zip(c, pts)))
    return min(xs), min(ys), max(xs), max(ys)


def _xy(node, key):
    n = find_first(node, key)
    return (float(n[1]), float(n[2])) if n and len(n) >= 3 else None


def _item_box(item):
    """Library-frame box of one body graphic grown by half its stroke (EDA_SHAPE::getBoundingBox);
    None for text and other items."""
    kind = item[0]
    stroke = find_first(item, "stroke")
    width = get_value(stroke, "width") if stroke else None
    half = max(0.0, float(width)) / 2 if width else 0.0
    box = None
    if kind == "rectangle":
        s, e = _xy(item, "start"), _xy(item, "end")
        if s and e:
            box = min(s[0], e[0]), min(s[1], e[1]), max(s[0], e[0]), max(s[1], e[1])
    elif kind in ("polyline", "bezier"):
        pts = _points(item)
        if kind == "bezier" and len(pts) == 4:
            box = _bezier_box(pts)
        elif pts:
            box = (min(p[0] for p in pts), min(p[1] for p in pts),
                   max(p[0] for p in pts), max(p[1] for p in pts))
    elif kind == "circle":
        c, r = _xy(item, "center"), get_value(item, "radius")
        if c and r is not None:
            r = float(r)
            box = c[0] - r, c[1] - r, c[0] + r, c[1] + r
    elif kind == "arc":
        s, m, e = _xy(item, "start"), _xy(item, "mid"), _xy(item, "end")
        if s and m and e:
            box = _arc_box(s, m, e)
    if box is None:
        return None
    return box[0] - half, box[1] - half, box[2] + half, box[3] + half


def _pin_box(pin):
    """Library-frame box of a visible pin (PIN_LAYOUT_CACHE::GetPinBoundingBox without its
    texts): the pin line, the end marker around the connection point of a pin that can connect
    (SCH_PIN::IsDangling is false for no_connect and free pins), grown by 1 IU."""
    if has_flag(pin, "hide"):
        return None
    at = get_at(pin)
    if not at:
        return None
    length = float(get_value(pin, "length") or 0)
    a = math.radians(at[2])
    ex, ey = at[0] + length * math.cos(a), at[1] + length * math.sin(a)
    r = 0.0 if len(pin) > 1 and pin[1] in ("no_connect", "free") else PIN_END_RADIUS
    grow = 1 / IU_PER_MM
    return (min(at[0] - r, ex) - grow, min(at[1] - r, ey) - grow,
            max(at[0] + r, ex) + grow, max(at[1] + r, ey) + grow)


def _merge(a, b):
    if a is None:
        return b
    if b is None:
        return a
    return min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])


def body_box(lib_sym: list, unit: int, body_style: int):
    """Library-frame (Y up) box of the unit's body graphics and visible pins for the placed body
    style (LIB_SYMBOL::GetBodyBoundingBox with pins, private items left out); None when the unit
    draws nothing."""
    box = None
    parts = [(0, 0, lib_sym)]
    for child in lib_sym:
        if isinstance(child, list) and len(child) >= 2 and child[0] == "symbol" and isinstance(child[1], str):
            bits = child[1].rsplit("_", 2)
            if len(bits) == 3 and bits[1].isdigit() and bits[2].isdigit():
                parts.append((int(bits[1]), int(bits[2]), child))
    for u, b, node in parts:
        if (u and unit and u != unit) or (b and body_style and b != body_style):
            continue
        for item in node:
            if not isinstance(item, list) or not item or "private" in item[1:2]:
                continue
            if item[0] == "pin":
                box = _merge(box, _pin_box(item))
            elif item[0] in ("rectangle", "polyline", "bezier", "circle", "arc"):
                box = _merge(box, _item_box(item))
    return box


def placed_box(box, x, y, angle, mirror_x, mirror_y):
    """Sheet-frame box of a library box under the symbol's placement (the pin transform of
    schematic.reader.compute_pin_positions applied to the four corners)."""
    x1, y1, x2, y2 = _ANGLE_TRANSFORM.get(int(angle) % 360, (1, 0, 0, 1))
    if mirror_x:
        x1, y1, x2, y2 = x1, y1, -x2, -y2
    if mirror_y:
        x1, y1, x2, y2 = -x1, -y1, x2, y2
    xs, ys = [], []
    for px, py in ((box[0], box[1]), (box[0], box[3]), (box[2], box[1]), (box[2], box[3])):
        xs.append(x + (x1 * px - y1 * py))
        ys.append(y - (-x2 * px + y2 * py))
    return min(xs), min(ys), max(xs), max(ys)


def _on_segment(ax, ay, bx, by, px, py):
    cross = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
    return (abs(cross) <= _EPS * max(1.0, math.hypot(bx - ax, by - ay))
            and min(ax, bx) - _EPS <= px <= max(ax, bx) + _EPS
            and min(ay, by) - _EPS <= py <= max(ay, by) + _EPS)


def _inside(poly, px, py):
    """Point in polygon (even-odd), the boundary counting as inside."""
    n, hit = len(poly), False
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        if _on_segment(ax, ay, bx, by, px, py):
            return True
        if (ay > py) != (by > py) and px < ax + (py - ay) * (bx - ax) / (by - ay):
            hit = not hit
    return hit


def _seg_hits_box(ax, ay, bx, by, box):
    """Segment touches the closed box (Liang-Barsky clip)."""
    x0, y0, x1, y1 = box
    t0, t1, dx, dy = 0.0, 1.0, bx - ax, by - ay
    for p, q in ((-dx, ax - x0 + _EPS), (dx, x1 - ax + _EPS), (-dy, ay - y0 + _EPS), (dy, y1 - ay + _EPS)):
        if p == 0:
            if q < 0:
                return False
            continue
        t = q / p
        if p < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return False
    return True


def touches(poly, box) -> bool:
    """The closed polygon and the closed box share a point (KiCad counts touching)."""
    n = len(poly)
    if any(_seg_hits_box(*poly[i], *poly[(i + 1) % n], box) for i in range(n)):
        return True
    # No edge meets the box, so the box lies wholly inside or wholly outside
    return _inside(poly, (box[0] + box[2]) / 2, (box[1] + box[3]) / 2)


def symbol_flags(areas, box) -> dict:
    """The flags the areas a placed box touches set: {"dnp": True, "in_bom": False, ...}."""
    out = {}
    if box is None:
        return out
    for poly, flags in areas:
        if touches(poly, box):
            out.update(flags)
    return out
