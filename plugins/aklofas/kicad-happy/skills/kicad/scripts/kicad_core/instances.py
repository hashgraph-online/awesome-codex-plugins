"""Which instance data KiCad 10 uses for a placed symbol on one sheet path.

A placed symbol carries one instance (reference, unit) per sheet path it appears on.  KiCad
looks the sheet's full path up exactly (the root sheet uuid first, then the sheet uuids); with
no instance for that path it copies the first instance of the current project, else the first
instance (``SCH_SHEET_PATH::CheckForMissingSymbolInstances``).
"""
from __future__ import annotations

from kicad_core.fields import _MANDATORY_FIELDS, MANDATORY_STRIP
from kicad_core.pin_maps import pin_map_override
from kicad_core.sexp import _iter_properties, find_first, get_at, get_value


def tilde_is_empty(file_version) -> bool:
    """True when a ``"~"`` field text means empty: files older than 20250318 (unreadable
    versions count as old)."""
    try:
        return int(file_version) < 20250318
    except (TypeError, ValueError):
        return True


def _norm_path(path: str) -> str:
    return path.rstrip("/").lower()


def resolve_instance(candidates: list[dict], instance_path: str,
                     project_name: str) -> dict | None:
    """Pick the instance KiCad uses on *instance_path*.

    *candidates* are dicts with ``path`` (full KIID path), ``project``, ``reference`` and
    ``unit``, in load order.  An exact path match wins, the last duplicate replacing earlier
    ones; otherwise the first candidate of *project_name*, else the first candidate; None when
    there are no candidates (the caller keeps the Reference field).
    """
    return resolve_indexed(index_instances(candidates), instance_path, project_name)


def index_instances(candidates: list[dict]) -> dict:
    """The lookups resolve_instance makes over *candidates*, built once: the last candidate of
    each normalized path, the first of each project, and the first candidate."""
    by_path, by_project = {}, {}
    for cand in candidates:
        by_path[_norm_path(cand.get("path") or "")] = cand
        by_project.setdefault(cand.get("project"), cand)
    return {"by_path": by_path, "by_project": by_project,
            "first": candidates[0] if candidates else None}


def resolve_indexed(index: dict, instance_path: str, project_name: str) -> dict | None:
    """resolve_instance over an index_instances *index*."""
    hit = index["by_path"].get(_norm_path(instance_path))
    if hit is not None or index["first"] is None:
        return hit
    return index["by_project"].get(project_name, index["first"])


def inline_instances(sym: list, tilde_empty: bool) -> list[dict]:
    """The ``(instances (project P (path X ...)))`` entries of a placed symbol, in file order.

    Each entry has ``project``, ``path``, ``reference`` and ``unit`` (None when absent), plus
    ``value`` / ``footprint`` when the path carries them.
    """
    out = []
    node = find_first(sym, "instances")
    if not node:
        return out
    for proj in node[1:]:
        if not isinstance(proj, list) or len(proj) < 2 or proj[0] != "project":
            continue
        for path_node in proj[2:]:
            if not isinstance(path_node, list) or not path_node or path_node[0] != "path":
                continue
            try:
                unit = int(get_value(path_node, "unit") or 0) or None
            except (TypeError, ValueError):
                unit = None
            entry = {"project": proj[1] if isinstance(proj[1], str) else "",
                     "path": path_node[1] if len(path_node) > 1 else "",
                     "reference": get_value(path_node, "reference") or "",
                     "unit": unit}
            for key in ("value", "footprint"):
                text = get_value(path_node, key)
                if text is not None:
                    entry[key] = ("" if (tilde_empty and text == "~") else text).strip(MANDATORY_STRIP)
            variants = variant_blocks(path_node)
            if variants:
                entry["variants"] = variants
            out.append(entry)
    return out


_VARIANT_FLAGS = ("dnp", "in_bom", "on_board", "exclude_from_sim")
# Before this file version KiCad stored a variant's in_bom with the inverted meaning.
_VARIANT_IN_BOM_FIXED = 20260306


def variant_blocks(path_node: list) -> dict:
    """The ``(variant (name N) ...)`` blocks of one instance path, by name (a later block of a
    name replaces an earlier one): each flag token as written ("yes" / "no"), ``fields``
    (name -> text, as written) and a KiCad 11 ``pin_map_override`` and ``symbol_override`` (the
    alternate library symbol's id) when the block has them."""
    out = {}
    for node in path_node:
        if not isinstance(node, list) or not node or node[0] != "variant":
            continue
        block = {"fields": {}}
        for child in node[1:]:
            if not isinstance(child, list) or len(child) < 2:
                continue
            if child[0] == "name":
                block["name"] = str(child[1])
            elif child[0] in _VARIANT_FLAGS:
                block[child[0]] = str(child[1])
            elif child[0] == "field":
                name = get_value(child, "name")
                if name is not None:
                    block["fields"][name] = get_value(child, "value") or ""
            elif child[0] == "pin_map_override":
                block["pin_map_override"] = pin_map_override(child)
            elif child[0] == "symbol_override":
                block["symbol_override"] = str(child[1])
        out[block.pop("name", "")] = block
    return out


def variant_overrides(variants: dict | None, name: str | None, file_version) -> dict:
    """What design variant *name* changes on one symbol or sheet instance, as KiCad 10 reads it:
    each of dnp / in_bom / on_board / exclude_from_sim the variant sets (a bool), ``fields``
    (name -> text), ``pin_map_override`` when the variant sets one (without one KiCad starts
    the variant from the symbol's own, SCH_SYMBOL_VARIANT::InitializeAttributes) and
    ``symbol_override`` when it names an alternate library symbol.  Empty when
    *name* is None or the instance has no such variant (the default variant: the symbol's own
    attributes and fields)."""
    block = (variants or {}).get(name) if name is not None else None
    if not block:
        return {}
    out = {flag: block[flag] == "yes" for flag in _VARIANT_FLAGS if flag in block}
    if "in_bom" in out:
        try:
            fixed = int(file_version) >= _VARIANT_IN_BOM_FIXED
        except (TypeError, ValueError):
            fixed = False
        if not fixed:
            out["in_bom"] = not out["in_bom"]
    if block["fields"]:
        out["fields"] = dict(block["fields"])
    if block.get("pin_map_override"):
        out["pin_map_override"] = block["pin_map_override"]
    if block.get("symbol_override"):
        out["symbol_override"] = block["symbol_override"]
    return out


def _pin_slots(node: list) -> tuple[list, int]:
    """Each pin of library symbol *node* as (body style, unit, number, x, y, electrical type),
    sorted, with x and y in KiCad's schematic units (100 nm), and the symbol's unit count (the
    highest unit of its "<name>_<unit>_<body style>" sub-symbols)."""
    slots, units = [], 1
    for sub in node:
        if not (isinstance(sub, list) and len(sub) > 1 and sub[0] == "symbol" and isinstance(sub[1], str)):
            continue
        parts = sub[1].rsplit("_", 2)
        if len(parts) < 3 or not (parts[1].isdigit() and parts[2].isdigit()):
            continue
        unit, body = int(parts[1]), int(parts[2])
        units = max(units, unit)
        for pin in sub:
            if isinstance(pin, list) and len(pin) >= 3 and pin[0] == "pin":
                x, y, _angle = get_at(pin) or (0, 0, 0)
                slots.append((body, unit, get_value(pin, "number") or "", round(x * 10000),
                              round(y * 10000), str(pin[1])))
    return sorted(slots), units


def _body_styles(node: list) -> int:
    """Library symbol *node*'s body style count as LIB_SYMBOL::GetBodyStyleCount reads a file
    that declares it: 2 for ``(body_styles demorgan)``, else the number of names, else 1."""
    names = [str(token) for token in (find_first(node, "body_styles") or [])[1:]]
    return 2 if "demorgan" in names else max(1, len(names))


def alternate_symbol_fields(lib_nodes: dict, lib_id: str, alt_id: str, tilde_empty: bool, *,
                            lib_name: str = "") -> dict:
    """The fields a design variant's alternate library symbol *alt_id* (a KiCad 11
    ``symbol_override``) supplies to a placed symbol of *lib_id*: name -> text of each non-empty
    field of the alternate, Reference left out.

    *lib_nodes* maps names to the schematic's ``lib_symbols`` nodes; the placed symbol's own
    node is its *lib_name* when it has one, else *lib_id*.  Empty when the alternate is the
    symbol itself or is not in *lib_nodes* (KiCad would then try the symbol libraries), and when
    KiCad refuses it: its pins must match the symbol's (number, unit, body style, position,
    electrical type; no extra pins), it needs at least as many units and, when the symbol has
    more than one body style, at least as many body styles (SCH_SYMBOL::GetVariantLibSymbol,
    variant_symbol_utils.cpp validateCompatibility).  Value, Footprint, Datasheet
    and Description match in any case and the last one counts; another name keeps its first
    field (SCH_IO_KICAD_SEXPR_PARSER::parseProperty).
    """
    base = (lib_nodes.get(lib_name) if lib_name else None) or lib_nodes.get(lib_id)
    alt = lib_nodes.get(alt_id)
    if alt_id == lib_id or base is None or alt is None:
        return {}
    (base_pins, base_units), (alt_pins, alt_units) = _pin_slots(base), _pin_slots(alt)
    if alt_pins != base_pins or alt_units < base_units:
        return {}
    base_bodies = _body_styles(base)
    if base_bodies > 1 and _body_styles(alt) < base_bodies:
        return {}
    canonical = {name.casefold(): name for name in _MANDATORY_FIELDS}
    fields = {}
    for name, text in _iter_properties(alt):
        name, text = str(name), str(text)
        if tilde_empty and text == "~":
            text = ""
        if name.casefold() in canonical:
            fields[canonical[name.casefold()]] = text.strip(MANDATORY_STRIP)
        elif name.casefold() != "reference" and not name.startswith("ki_"):
            # ki_keywords, ki_fp_filters, ki_locked are library attributes, not fields
            fields.setdefault(name, text)
    return {name: text for name, text in fields.items() if text}


def instance_variants(node: list, path: str) -> dict | None:
    """The variant blocks of the instance of a sheet (or symbol) *node* whose path is exactly
    *path*; the last such instance wins.  None when there is none."""
    want = _norm_path(path)
    hit = None
    for entry in inline_instances(node, False):
        if _norm_path(entry["path"]) == want:
            hit = entry
    return hit.get("variants") if hit else None
