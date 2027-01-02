"""Validate JSON values against the small JSON Schema subset Forge's own schemas use."""

from __future__ import annotations

import re
from typing import Any

from ..core import wording

_TYPES = {
    "object": lambda value: isinstance(value, dict),
    "array": lambda value: isinstance(value, list),
    "string": lambda value: isinstance(value, str),
    "integer": lambda value: type(value) is int,
    "boolean": lambda value: type(value) is bool,
    "null": lambda value: value is None,
}
# Unsupported keywords fail loudly instead of being silently ignored.
KEYWORDS = frozenset({
    "$schema", "$id", "$defs", "$ref", "title", "description", "type", "required", "properties",
    "additionalProperties", "propertyNames", "items", "enum", "const", "pattern", "minLength", "minItems", "oneOf",
})


def pointer(path: str, name: str | int) -> str:
    return f"{path}/{str(name).replace('~', '~0').replace('/', '~1')}"


def _equal(left: Any, right: Any) -> bool:
    return type(left) is type(right) and left == right


def _search(pattern: str, value: str) -> bool:
    """ECMA-262 semantics for the subset used: ASCII classes, and `$` only at the very end of input."""
    translated, escaped, in_class = [], False, False
    for char in pattern:
        if escaped:
            escaped = False
        elif char == "\\":
            escaped = True
        elif char in "[]":
            in_class = char == "["
        elif char == "$" and not in_class:
            char = r"\Z"
        translated.append(char)
    return re.search("".join(translated), value, re.ASCII) is not None


def _check(schema: dict) -> None:
    """Reject keywords this validator does not implement anywhere in `schema`, reached or not."""
    if unknown := schema.keys() - KEYWORDS:
        raise ValueError(f"Unsupported schema keywords: {', '.join(sorted(unknown))}")
    children = [*schema.get("$defs", {}).values(), *schema.get("properties", {}).values(), *schema.get("oneOf", [])]
    children += [schema[key] for key in ("items", "propertyNames", "additionalProperties")
                 if isinstance(schema.get(key), dict)]
    for child in children:
        _check(child)


def errors(value: Any, schema: dict, root: dict | None = None, path: str = "") -> list[str]:
    """Return `pointer: problem` messages; an empty list means the value is valid."""
    if root is None:
        _check(schema)
        root = schema
    where = path or "/"
    if "$ref" in schema:
        match = re.fullmatch(r"#/\$defs/([A-Za-z0-9_-]+)", schema["$ref"])
        if not match or match[1] not in root.get("$defs", {}):
            raise ValueError(f"Unsupported schema reference: {schema['$ref']}")
        if found := errors(value, root["$defs"][match[1]], root, path):
            return found
    if "type" in schema:
        kinds = [schema["type"]] if isinstance(schema["type"], str) else schema["type"]
        if not any(_TYPES[kind](value) for kind in kinds):
            return [f"{where}: expected {' or '.join(kinds)}"]
    found = []
    if "const" in schema and not _equal(value, schema["const"]):
        found.append(f"{where}: must equal {schema['const']!r}")
    if "enum" in schema and not any(_equal(value, option) for option in schema["enum"]):
        found.append(f"{where}: must be one of {', '.join(map(repr, schema['enum']))}")
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            found.append(f"{where}: shorter than {wording.plural(schema['minLength'], 'character')}")
        if "pattern" in schema and not _search(schema["pattern"], value):
            found.append(f"{where}: does not match {schema['pattern']}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            found.append(f"{where}: fewer than {wording.plural(schema['minItems'], 'item')}")
        for index, item in enumerate(value):
            if "items" in schema:
                found.extend(errors(item, schema["items"], root, pointer(path, index)))
    if isinstance(value, dict):
        found.extend(f"{where}: missing {name}" for name in schema.get("required", []) if name not in value)
        properties, extra = schema.get("properties", {}), schema.get("additionalProperties", True)
        for name, item in value.items():
            at = pointer(path, name)
            if "propertyNames" in schema:
                found.extend(f"{at}: invalid name" for _ in errors(name, schema["propertyNames"], root, at)[:1])
            if name in properties:
                found.extend(errors(item, properties[name], root, at))
            elif extra is False:
                found.append(f"{at}: unexpected property")
            elif isinstance(extra, dict):
                found.extend(errors(item, extra, root, at))
    if "oneOf" in schema and sum(not errors(value, option, root, path) for option in schema["oneOf"]) != 1:
        found.append(f"{where}: must match exactly one allowed shape")
    return found
