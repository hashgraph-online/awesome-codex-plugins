"""What a compatibility pair keeps of its changes: each amendment and re-anchor in order, and those that progress lost."""

from __future__ import annotations

import re
from collections import Counter
from datetime import datetime
from typing import Any

from ..core.evidence_text import BLANK

AMENDMENT_FIELDS = frozenset({"from", "to", "finding", "amended_at"})
STEP_FIELDS = ("from", "to", "amended_at")  # What an amended event in progress keeps of its amendment.
REANCHOR_FIELDS = frozenset({"reason", "reanchored_at", "superseded", "amendments", "declaration", "base"})
BROKEN_CHAIN = ("Compatibility amendments do not link the activation contract to the current one; they cannot be "
                "repaired automatically.")
MALFORMED_REANCHORS = "Compatibility reanchors is malformed; it cannot be reset automatically."
_SAVED_AGAIN = "Saved again from the compatibility pair, which kept this {} after progress lost its event."
_PLACEHOLDER = re.compile(r"<[^<>]*>|\{[^{}]*\}")


def is_finding(text) -> bool:
    """One printable line a pair keeps for good: neither blank nor only a placeholder such as <finding>."""
    return (isinstance(text, str) and text.isprintable() and text.strip().lower() not in BLANK
            and not _PLACEHOLDER.fullmatch(text.strip()))


def instant(text) -> datetime | None:
    """A time as nicodeen writes it, ISO 8601 with its offset, or None."""
    try:
        moment = datetime.fromisoformat(text)
    except (TypeError, ValueError):
        return None
    return moment if moment.tzinfo else None


def is_digest(value) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def are_steps(amendments) -> bool:
    return isinstance(amendments, list) and all(
        isinstance(entry, dict) and set(entry) == AMENDMENT_FIELDS and is_digest(entry["from"]) and is_digest(entry["to"])
        and is_finding(entry["finding"]) and instant(entry["amended_at"]) is not None for entry in amendments)


def follow(end: str, amendments) -> str:
    """The contract digest a chain of amendments reaches from `end`, refused unless each changes the contract it
    follows."""
    if not are_steps(amendments):
        raise ValueError(BROKEN_CHAIN)
    for entry in amendments:
        if entry["from"] != end or entry["to"] == end:
            raise ValueError(BROKEN_CHAIN)
        end = entry["to"]
    return end


def superseded_amendments(pair: dict) -> list[dict]:
    """The amendments the section's re-anchors superseded, in order: its own chain starts after them."""
    entries = pair.get("reanchors", [])
    if entries != [] and not are_reanchors(entries):
        raise ValueError(MALFORMED_REANCHORS)
    return [step for entry in entries for step in entry["amendments"]]


def are_reanchors(entries) -> bool:
    """Re-anchors in order, each with its finding, time, superseded receipt's SHA-256, the amendments it superseded
    (those the receipt bound, then any a stopped run left unbound), the declaration it replaced and the base commit
    that proved new source paths, if any."""
    return isinstance(entries, list) and bool(entries) and all(
        isinstance(entry, dict) and set(entry) == REANCHOR_FIELDS and is_finding(entry["reason"])
        and instant(entry["reanchored_at"]) is not None and is_digest(entry["superseded"])
        and are_steps(entry["amendments"]) and is_declaration(entry["declaration"])
        and (entry["base"] is None or (isinstance(entry["base"], str)
                                       and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", entry["base"]) is not None))
        for entry in entries)


def is_declaration(value) -> bool:
    return isinstance(value, dict) and all(
        isinstance(value.get(field), list) and all(isinstance(name, str) for name in value[field])
        for field in ("source_paths", "check_paths"))


def reanchor_changes(pair) -> list[dict]:
    """Each re-anchor a pair records, with what it changed in the declaration: the source and check paths it added and
    dropped, and any other field it changed, such as the checks' provenance. Copied records are read as saved, so a
    malformed one fails."""
    if not isinstance(pair, dict):
        raise ValueError(MALFORMED_REANCHORS)
    entries = pair.get("reanchors", [])
    if entries == []:
        return []
    if not are_reanchors(entries) or not is_declaration(pair.get("declaration")):
        raise ValueError(MALFORMED_REANCHORS)
    shown = []
    for entry, after in zip(entries, [*(item["declaration"] for item in entries[1:]), pair["declaration"]]):
        before = entry["declaration"]
        shown.append({"reason": entry["reason"], "reanchored_at": entry["reanchored_at"], "base": entry["base"],
                      **{f"{kind}_{change}": [name for name in new[field] if name not in old[field]]
                         for kind, field in (("source", "source_paths"), ("checks", "check_paths"))
                         for change, old, new in (("added", before, after), ("dropped", after, before))},
                      "other_changes": sorted(key for key in {*before, *after} - {"source_paths", "check_paths"}
                                              if before.get(key) != after.get(key))})
    return shown


def is_step(event, section: str) -> bool:
    """An amended event of the section that carries a compatibility step."""
    return (isinstance(event, dict) and event.get("section") == section and event.get("stage") == "amended"
            and isinstance(event.get("compatibility"), dict))


def step_events(section: str, events: list) -> list[dict]:
    """The section's amended events that carry a compatibility step, in the order progress saved them."""
    return [event for event in events if is_step(event, section)]


def amended_events(section: str, steps: list[dict]) -> list[dict[str, Any]]:
    """Amended events for steps the compatibility pair kept after progress lost their events."""
    return [{"timestamp": entry["amended_at"], "section": section, "stage": "amended", "command": None,
             "result": None, "notes": _SAVED_AGAIN.format("amendment"), "reason": entry["finding"],
             "compatibility": {key: entry[key] for key in STEP_FIELDS}} for entry in steps]


def lost_amendments(section: str, events: list, pair: dict) -> list[dict[str, Any]]:
    """Events for the amendment steps `pair` keeps, those its re-anchors superseded first, that no saved event names. A
    step matches one amended event of the section with the same `from`, `to` and `amended_at` as text, so an event lost
    anywhere in the chain shows, and one a hand edit left without them names none."""
    saved = Counter(step for event in events if (step := _named_step(event, section)) is not None)
    lost = []
    for entry in [*superseded_amendments(pair), *pair.get("amendments", [])]:
        if saved[step := tuple(entry[key] for key in STEP_FIELDS)]:
            saved[step] -= 1
        else:
            lost.append(entry)
    return amended_events(section, lost)


def lost_reanchors(section: str, events: list, pair: dict) -> list[dict[str, Any]]:
    """Events for the re-anchors `pair` keeps that progress lacks, each with the finding and time the pair keeps. Only
    a hand edit saves a superseded receipt that is not text; it names none."""
    saved = {receipt for event in events if (receipt := _named_receipt(event, section)) is not None}
    return [{"timestamp": entry["reanchored_at"], "section": section, "stage": "reanchored", "command": None,
             "result": None, "notes": _SAVED_AGAIN.format("re-anchor"), "reason": entry["reason"],
             "compatibility": {"superseded": entry["superseded"]}}
            for entry in pair.get("reanchors", []) if entry["superseded"] not in saved]


def names_nothing(event, section: str) -> bool:
    """Whether `event` is an amended or reanchored event of the section that names no step or superseded receipt, as a
    hand edit leaves one, or an amendment saved before the section kept a pair, so `lost_amendments` and
    `lost_reanchors` match no change the pair keeps to it."""
    return isinstance(event, dict) and event.get("section") == section and (
        event.get("stage") == "amended" and _named_step(event, section) is None
        or event.get("stage") == "reanchored" and _named_receipt(event, section) is None)


def saved_again(event) -> bool:
    """Whether a run saved `event` again from the compatibility pair, as the copy of a change progress had lost. Only a
    hand edit saves notes that are not text; they name no copy."""
    notes = event.get("notes") if isinstance(event, dict) else None
    return isinstance(notes, str) and notes in {_SAVED_AGAIN.format(change) for change in ("amendment", "re-anchor")}


def _named_step(event, section: str) -> tuple[str, ...] | None:
    """The `from`, `to` and `amended_at` an amended event of the section names, when all are text."""
    if not is_step(event, section):
        return None
    step = tuple(event["compatibility"].get(key) for key in STEP_FIELDS)
    return step if all(isinstance(value, str) for value in step) else None


def _named_receipt(event, section: str) -> str | None:
    """The superseded receipt a reanchored event of the section names, when it is text."""
    if (isinstance(event, dict) and event.get("section") == section and event.get("stage") == "reanchored"
            and isinstance(event.get("compatibility"), dict)
            and isinstance(superseded := event["compatibility"].get("superseded"), str)):
        return superseded
    return None
