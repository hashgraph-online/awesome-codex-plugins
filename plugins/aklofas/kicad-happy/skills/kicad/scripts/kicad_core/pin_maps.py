"""KiCad 11 pin-to-pad maps: the footprint pad each symbol pin connects to.

A library symbol may hold named pin maps (symbol pin -> pad) and associate a map with each
footprint; a placed symbol, or one design variant of it, may pick a named map, force the
identity, follow unit 1 or patch single pins.  The pad follows KiCad's
SCH_PIN::GetEffectivePadNumber (eeschema/sch_pin.cpp).
"""
from __future__ import annotations

from kicad_core.sexp import find_first, get_value


def lib_pin_maps(sym: list) -> tuple[dict, list]:
    """(maps, associations) of a library symbol node: map name -> {pin: pad}, and
    [(footprint lib id, map name or None)] in file order.  A later map of one name, or a later
    entry for one pin, replaces the earlier (PIN_MAP_SET::AddOrReplace, PIN_MAP::SetEntry)."""
    maps = {}
    for node in (find_first(sym, "pin_maps") or [])[1:]:
        if isinstance(node, list) and len(node) >= 2 and node[0] == "pin_map":
            maps[str(node[1])] = {str(e[1]): str(e[2]) for e in node[2:]
                                  if isinstance(e, list) and len(e) >= 3 and e[0] == "entry"}
    assoc = [(str(f[1]), get_value(f, "map"))
             for f in (find_first(sym, "associated_footprints") or [])[1:]
             if isinstance(f, list) and len(f) >= 2 and f[0] == "footprint"]
    return maps, assoc


def pin_map_override(node: list | None) -> dict | None:
    """A ``(pin_map_override ...)`` node as {mode, map, edits [(pin, pad)]}; None without one."""
    if not node:
        return None
    result = {"mode": "library_default", "map": None, "edits": []}
    for child in node[1:]:
        if not isinstance(child, list) or len(child) < 2:
            continue
        if child[0] == "mode":
            result["mode"] = str(child[1])
        elif child[0] == "map":
            result["map"] = str(child[1])
        elif child[0] == "edit" and len(child) >= 3:
            result["edits"].append((str(child[1]), str(child[2])))
    return result


def pad_map(maps: dict, assoc: list, override: dict | None, footprint: str) -> dict:
    """Symbol pin number -> pad text, for the pins whose pad is not their own number.

    *override* is the placed symbol's (a delegating one already replaced by unit 1's), None
    for the library default.  Identity keeps every number and ignores the edits; a named map
    that exists is used; otherwise the map of the first association whose footprint is
    *footprint*.  The first edit for a pin beats the map's entry.
    """
    mode = override["mode"] if override else "library_default"
    if mode == "identity":
        return {}
    chosen = maps.get(override["map"]) if mode == "named_map" else None
    if chosen is None:
        for fp, name in assoc:
            if fp == footprint:
                chosen = maps.get(name)
                break
    out = dict(chosen or {})
    edits = {}
    for pin, pad in (override["edits"] if override else ()):
        edits.setdefault(pin, pad)
    out.update(edits)
    return {pin: pad for pin, pad in out.items() if pin != pad}
