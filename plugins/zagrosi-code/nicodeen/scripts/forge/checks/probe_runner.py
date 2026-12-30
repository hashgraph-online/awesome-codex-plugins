"""Call one Python probe inside a target copy for the differential check.

Forge passes this file's source to the copy's Python with -c, so imports resolve in the copy
first. It reads a request file and writes a result file named on the command line. A callable
whose module or code lies outside the copy is refused before it is imported or called. Standard
library only, and nothing here imports Forge.

Inputs and the request use tagged JSON: a one-key object $tuple, $set, $frozenset, $bytes (hex),
$float (repr) or $dict (key-value pairs) stands for that Python value.
"""

from __future__ import annotations

import collections.abc
import contextlib
import dataclasses
import enum
import importlib
import importlib.util
import inspect
import io
import json
import math
import os
import random
import re
import string
import sys
import types
import typing

SAMPLES: dict[type, tuple] = {
    int: (0, 1, -1, 2, 7, -42, 255, 2 ** 31),
    float: (0.0, 1.0, -1.5, 0.1, 0.0025, 1e9),
    bool: (False, True),
    str: ("", " ", "  padded  ", "a", "Hello World", "MiXeD_case-01", "ünïcödé ✓", "line\nbreak", "42"),
    bytes: (b"", b"a", b"\x00\xff", b"hello world"),
    type(None): (None,),
}
ALPHABET = string.ascii_letters + string.digits + " _-.,:/"
SEQUENCES = {list, collections.abc.Sequence, collections.abc.MutableSequence, collections.abc.Iterable,
             collections.abc.Collection}
SETS = {set, frozenset, collections.abc.Set, collections.abc.MutableSet}
MAPPINGS = {dict, collections.abc.Mapping, collections.abc.MutableMapping}
MAX_LENGTH, MAX_DEPTH, MAX_NESTING, MAX_TEXT, MAX_ITEMS = 3, 3, 30, 10_000, 1000
TAGS = ("$tuple", "$set", "$frozenset", "$bytes", "$float", "$dict")
ADDRESS = re.compile(r"\b0x[0-9a-fA-F]{6,}\b")


class Unsupported(TypeError):
    """A type hint this generator cannot fill."""


class Opaque(TypeError):
    """A result whose only state is its identity: an address in its repr and no attributes or slots to compare."""


class Outside(Exception):
    """Probe code that does not come from the copy, with the file it comes from."""


def _primitive(kind: type, rng: random.Random, index: int | None):
    """Each edge sample in turn for a top-level parameter's first inputs, then a mix of samples and random values."""
    if index is not None and index < len(SAMPLES[kind]):
        return SAMPLES[kind][index]
    if rng.random() < 0.6 or kind in (bool, type(None)):
        return rng.choice(SAMPLES[kind])
    if kind is int:
        return rng.randint(-1000, 1000)
    if kind is float:
        return round(rng.uniform(-1000, 1000), 3)
    if kind is str:
        return "".join(rng.choice(ALPHABET) for _ in range(rng.randint(0, 12)))
    return bytes(rng.randrange(256) for _ in range(rng.randint(0, 8)))


def generate(hint, rng: random.Random, depth: int = 0, index: int | None = None):
    """One value for a primitive or container type hint; Unsupported for anything else."""
    try:
        primitive = hint in SAMPLES
    except TypeError:  # an unhashable annotation
        primitive = False
    if primitive:
        return _primitive(hint, rng, index)
    origin, args = typing.get_origin(hint), typing.get_args(hint)
    if origin is typing.Literal:
        return rng.choice(args)
    if origin in (typing.Union, types.UnionType):
        return generate(rng.choice(args), rng, depth, index)
    if depth >= MAX_DEPTH or not args:
        raise Unsupported(f"cannot generate {hint!r}")
    size = rng.randint(0, MAX_LENGTH)
    if origin is tuple:
        if len(args) == 2 and args[1] is Ellipsis:
            return tuple(generate(args[0], rng, depth + 1) for _ in range(size))
        return tuple(generate(arg, rng, depth + 1) for arg in args)
    if origin in SEQUENCES:
        return [generate(args[0], rng, depth + 1) for _ in range(size)]
    if origin in SETS:
        items = {generate(args[0], rng, depth + 1) for _ in range(size)}
        return frozenset(items) if origin is frozenset else items
    if origin in MAPPINGS and len(args) == 2:
        return {generate(args[0], rng, depth + 1): generate(args[1], rng, depth + 1) for _ in range(size)}
    raise Unsupported(f"cannot generate {hint!r}")


def inputs(function, count: int, seed: int) -> list[dict]:
    """Up to count distinct encoded inputs for the required parameters, from their type hints and a fixed seed;
    parameters with defaults keep them."""
    signature = inspect.signature(function)
    hints = typing.get_type_hints(function.__init__ if inspect.isclass(function) else function)
    required = [parameter for parameter in signature.parameters.values() if parameter.default is parameter.empty
                and parameter.kind not in (parameter.VAR_POSITIONAL, parameter.VAR_KEYWORD)]
    if missing := [parameter.name for parameter in required if parameter.name not in hints]:
        raise Unsupported(f"no type hint for {', '.join(missing)}")
    rng, seen, found = random.Random(seed), set(), []
    for attempt in range(count * 10):
        if len(found) >= count:
            break
        args, kwargs = [], {}
        for parameter in required:
            value = generate(hints[parameter.name], rng, index=attempt)
            if parameter.kind is parameter.KEYWORD_ONLY:
                kwargs[parameter.name] = value
            else:
                args.append(value)
        item = {"args": encode(args), "kwargs": {name: encode(value) for name, value in kwargs.items()}}
        if (key := json.dumps(item, sort_keys=True)) not in seen:
            seen.add(key)
            found.append(item)
    return found


def _key(value) -> str:
    return json.dumps(value, sort_keys=True)


def encode(value):
    """Tagged JSON for a generated input."""
    kind = type(value)
    if value is None or kind in (bool, int, str):
        return value
    if kind is float:
        return value if math.isfinite(value) else {"$float": repr(value)}
    if kind is list:
        return [encode(item) for item in value]
    if kind is tuple:
        return {"$tuple": [encode(item) for item in value]}
    if kind in (set, frozenset):
        return {f"${kind.__name__}": sorted((encode(item) for item in value), key=_key)}
    if kind is bytes:
        return {"$bytes": value.hex()}
    if kind is dict:
        if all(type(name) is str for name in value) and not (len(value) == 1 and next(iter(value)) in TAGS):
            return {name: encode(item) for name, item in value.items()}
        return {"$dict": [[encode(name), encode(item)] for name, item in value.items()]}
    raise Unsupported(f"cannot encode {kind.__name__}")


def decode(value):
    """The Python value of tagged JSON."""
    if isinstance(value, list):
        return [decode(item) for item in value]
    if not isinstance(value, dict):
        return value
    if len(value) == 1 and (tag := next(iter(value))) in TAGS:
        item = value[tag]
        if tag == "$tuple":
            return tuple(decode(part) for part in item)
        if tag == "$set":
            return {decode(part) for part in item}
        if tag == "$frozenset":
            return frozenset(decode(part) for part in item)
        if tag == "$bytes":
            return bytes.fromhex(item)
        if tag == "$float":
            return float(item)
        return {decode(name): decode(part) for name, part in item}
    return {name: decode(item) for name, item in value.items()}


def _text(value: str) -> str:
    return value if len(value) <= MAX_TEXT else value[:MAX_TEXT] + f"... ({len(value)} characters)"


def _raised(exc: BaseException) -> dict:
    return {"type": f"{type(exc).__module__}.{type(exc).__qualname__}", "message": _text(str(exc))}


def _items(iterator, depth: int) -> dict:
    """An iterator's items, each read in full before the next, up to MAX_ITEMS, and anything it raised."""
    items = []
    while True:
        try:
            item = next(iterator)
        except StopIteration:
            return {"items": items, "truncated": False}
        except (Exception, SystemExit) as exc:
            return {"items": items, "truncated": False, "raised": _raised(exc)}
        if len(items) == MAX_ITEMS:
            return {"items": items, "truncated": True}
        items.append(canonical(item, depth + 1))


def canonical(value, depth: int = 0):
    """A JSON form of a result that keeps types, dict order and object state, and sorts sets."""
    kind = type(value)
    if value is None or kind in (bool, int, str):
        return value
    if depth > MAX_NESTING:
        return {"repr": _text(repr(value))}
    if kind is float:
        return {"float": repr(value)}
    if kind is list:
        return [canonical(item, depth + 1) for item in value]
    if kind is tuple:
        return {"tuple": [canonical(item, depth + 1) for item in value]}
    if kind is dict:
        return {"dict": [[canonical(name, depth + 1), canonical(item, depth + 1)] for name, item in value.items()]}
    if kind in (set, frozenset):
        return {kind.__name__: sorted((canonical(item, depth + 1) for item in value), key=_key)}
    if kind in (bytes, bytearray):
        return {kind.__name__: value.hex()}
    name = f"{kind.__module__}.{kind.__qualname__}"
    if isinstance(value, enum.Enum):
        return {"type": name, "enum": value.name}
    if dataclasses.is_dataclass(value):
        return {"type": name, "fields": [[field.name, canonical(getattr(value, field.name), depth + 1)]
                                         for field in dataclasses.fields(value)]}
    for builtin in (int, float, str, bytes, tuple, list, dict, frozenset, set):  # subclasses such as namedtuple
        if isinstance(value, builtin):
            return {"type": name, "value": canonical(builtin(value), depth + 1)}
    if isinstance(value, collections.abc.Iterator):  # generators, map and the like: their items, bounded
        return {"type": name, **_items(value, depth)}
    text = repr(value)
    if ADDRESS.search(text):  # identity is no result: compare the state instead
        slots = [slot for cls in kind.__mro__ for slot in getattr(cls, "__slots__", ())
                 if isinstance(slot, str) and slot not in ("__dict__", "__weakref__") and hasattr(value, slot)]
        state = {**{slot: getattr(value, slot) for slot in slots}, **getattr(value, "__dict__", {})}
        if not state:
            raise Opaque(name)
        return {"type": name, "attrs": canonical(state, depth + 1)}
    return {"type": name, "repr": _text(text)}


def call(function, item: dict) -> dict:
    """The return value, read in full, or the exception type and message, plus anything printed meanwhile."""
    args, kwargs = decode(item["args"]), {name: decode(value) for name, value in item["kwargs"].items()}
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):  # a lazy result prints as it is read
        try:
            value = function(*args, **kwargs)
        except (Exception, SystemExit) as exc:
            outcome = {"raised": _raised(exc)}
        else:
            try:
                outcome = {"returned": canonical(value)}
            except Opaque:
                raise
            except Exception as exc:  # a __repr__ or attribute that raises is recorded, the same way on both sides
                outcome = {"unrepresentable": _raised(exc)}
    if text := printed.getvalue():
        outcome["stdout"] = _text(text)
    return outcome


def _inside(path, root: str) -> bool:
    """Whether path is absolute and under root once links and case are resolved."""
    if not (isinstance(path, str) and os.path.isabs(path)):
        return False
    try:
        return os.path.commonpath([os.path.normcase(os.path.realpath(path)), root]) == root
    except ValueError:  # another drive
        return False


def _code_file(function):
    """The file holding a callable's code, through decorators; for compiled callables, their module's file."""
    try:
        return inspect.getfile(inspect.unwrap(function))
    except (TypeError, ValueError):  # built in, compiled or a callable object; ValueError for a __wrapped__ cycle
        name = getattr(function, "__module__", None)
        return getattr(sys.modules.get(name) if isinstance(name, str) else None, "__file__", None)


def _load(name: str, root: str):
    """The probe's callable, once its module and its code are found inside the copy."""
    module_name, _, attribute = name.partition(":")
    spec = importlib.util.find_spec(module_name)
    if spec is None:
        raise ModuleNotFoundError(f"No module named {module_name!r}")
    if not _inside(spec.origin, root):  # before the import, so nothing from outside the copy runs
        raise Outside(spec.origin)
    function = importlib.import_module(module_name)
    for part in attribute.split("."):
        function = getattr(function, part)
    if not _inside(where := _code_file(function), root):  # such as a standard library function the module imports
        raise Outside(where)
    return function


def run(request: dict) -> dict:
    name = request["callable"]
    try:
        function = _load(name, os.path.normcase(os.path.realpath(request["root"])))
    except Outside as exc:
        return {"error": f"{name} is not code from the copy ({exc.args[0] or 'no source file'}); probe the copy's own "
                         "source, not the standard library or an installed package, so the change is what runs"}
    except (Exception, SystemExit) as exc:
        return {"error": f"cannot load {name}: {type(exc).__name__}: {exc}"}
    items = request["inputs"]
    if items is None:
        try:
            items = inputs(function, request["count"], request["seed"])
        except (TypeError, ValueError, NameError) as exc:  # Unsupported is a TypeError
            return {"error": f"cannot generate inputs for {name}: {exc}; give examples"}
    try:
        cases = [call(function, item) for item in items]
    except Opaque as exc:
        return {"error": f"{name} returned a {exc} with no state to compare, only an address; probe something that "
                         "returns data"}
    except (TypeError, ValueError, KeyError) as exc:  # a malformed tagged input, before any call
        return {"error": f"unreadable input for {name}: {exc}"}
    return {"inputs": items, "cases": cases}


def main(argv: list[str]) -> int:
    request_path, result_path = argv[1:3]
    with open(request_path, encoding="utf-8") as handle:
        request = json.load(handle)
    result = run(request)
    with open(result_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
