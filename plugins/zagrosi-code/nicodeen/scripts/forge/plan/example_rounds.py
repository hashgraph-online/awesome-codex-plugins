"""Decide by examples: one capped round of concrete examples rules ambiguous requirements.

The agent proposes 2-3 interpretations per ambiguity and candidate inputs that predict an
outcome per interpretation. The helper picks the examples the user judges, renders them
for the host, turns the rulings into acceptance journeys, requirement clarifications and
decision log rows, and lets the plan postflight check that each was added and still holds.
"""
from __future__ import annotations

from itertools import combinations
import json
import os
from pathlib import Path
import re
import tempfile
from typing import NamedTuple

from ..checks import mutable_inputs
from ..core import markdown, markdown_layout, output, storage, wording
from ..project import journeys
from . import artifacts, planning_contract

ROUND_FILE = "examples-round.json"
EDGE_KINDS = ("empty", "boundary", "error", "concurrency")
KINDS = ("ordinary", *EDGE_KINDS)
MIN_EXAMPLES, MAX_EXAMPLES, PAGE_SIZE = 5, 12, 4
MAX_OUTCOME = 80  # Outcomes become answer labels.
REJECT_ALL, REJECT_ONE = "None of these", "Not this"
# Folded answer labels of this helper and the host; no result may read as one.
RESERVED = {"none of these", "not this", "other"}
# Required and optional keys of each answer, besides "verdict".
VERDICTS = {
    "approve": (set(), {"quote"}),
    "reject": (set(), {"quote"}),
    "choose": ({"choice"}, {"quote"}),
    "edit": ({"expected"}, {"choice", "quote"}),
}
AMBIGUITY_KEYS = {"id", "requirement", "question", "interpretations", "recommended", "reason", "candidates"}
EXAMPLE_KEYS = {"id", "ambiguity", "requirement", "kind", "given", "when", "outcomes", "recommended"}
ROUND_KEYS = {"version", "round", "digest", "answers"}
# What a journey means; its check may point at whichever test proves it.
JOURNEY_KEYS = ("requirement", "actor", "starting_state", "action", "expected")
DECISION_HEADER = "| ID | REQ | Decision | Reversibility | Decided by | Rationale |"
DECISION_ROW = re.compile(r"\s*\|\s*(DEC-\d+)\s*\|([^|]*)\|([^|]*)\|[^|]*\|[^|]*\|[^|]*\|\s*$")
DECISION_TOKEN = re.compile(r"Reject ((AMB-\d+) interpretation [A-Z]|(EX-\d+) result):")
CLAIM = re.compile(r"(?<![\w-])(AMB-\d+) (?:means interpretation [A-Z]|follows the user's own results)")
EXISTS = ("This plan already has its examples round: show it again with --show, record its answers, or ask an "
          "ordinary question. To start over, delete it and every binding it produced.")
NO_ROUND = f"No {ROUND_FILE} in this plan; run examples-round first."
SAME = "Outcomes that differ only in case, spacing or a final period count as one result; spell such differences out."
ANSWER_SHAPES = ('Save answers as JSON keyed by example ID: an option label, or {"verdict": "approve"}, '
                 '{"verdict": "reject"}, {"verdict": "choose", "choice": "B"} or {"verdict": "edit", "expected": '
                 '"...", "choice": "A"} (choice optional), each with an optional "quote". Then run examples-record.')


class RoundError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def fold(text: str) -> str:
    """Case, spacing and a final period never make two outcomes disagree."""
    return " ".join(text.casefold().split()).rstrip(". ")


def _label_like(text: str) -> bool:
    folded = fold(text)
    return folded in RESERVED or folded.endswith("(recommended)")


def _text(value, where: str, problems: list[str]) -> str:
    """One line that stays one table cell and visible Markdown."""
    if (isinstance(value, str) and value.strip() and value.splitlines() == [value]
            and not any(mark in value for mark in ("|", "<!--", "-->"))):
        return value.strip()
    problems.append(f"{where} needs one non-empty line of text without '|' or HTML comment marks.")
    return ""


def _shape(value, required: set[str], optional: set[str], where: str, problems: list[str]) -> bool:
    if isinstance(value, dict) and required <= set(value) <= required | optional:
        return True
    extra = f" (optional {', '.join(sorted(optional))})" if optional else ""
    problems.append(f"{where} needs exactly the keys {', '.join(sorted(required))}{extra}.")
    return False


def _unique(pairs: list[tuple[str, object]]) -> dict:
    """JSON keeps the last of two equal keys; a second answer must not silently replace the first."""
    seen: set[str] = set()
    for key, _ in pairs:
        if key in seen:
            raise ValueError(f"the key {key!r} appears twice")
        seen.add(key)
    return dict(pairs)


def _read_json(path: Path, code: str):
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique)
    except (OSError, ValueError) as exc:  # ValueError covers decoding, syntax and repeated keys.
        raise RoundError(code, f"Cannot read {path}: {exc}") from exc


def _groups(outcomes: dict[str, str]) -> dict[str, list[str]]:
    """Interpretations that predict the same outcome, keyed by the folded outcome."""
    groups: dict[str, list[str]] = {}
    for letter in sorted(outcomes):
        groups.setdefault(fold(outcomes[letter]), []).append(letter)
    return groups


def _pairs(outcomes: dict[str, str]) -> set[tuple[str, str]]:
    return {(a, b) for a, b in combinations(sorted(outcomes), 2) if fold(outcomes[a]) != fold(outcomes[b])}


def _splits(example: dict) -> bool:
    return len(_groups(example["outcomes"])) > 1


def _ambiguity(item, where: str, requirements: set[str], problems: list[str]) -> dict | None:
    if not _shape(item, AMBIGUITY_KEYS, set(), where, problems):
        return None
    if isinstance(item["id"], str) and re.fullmatch(r"AMB-[1-9]\d{0,3}", item["id"]):
        where = item["id"]
    else:
        problems.append(f"{where} id must look like AMB-1.")
    if not isinstance(item["requirement"], str) or item["requirement"] not in requirements:
        problems.append(f"{where} names {item['requirement']!r}, which is not a requirement of this plan.")
    readings = item["interpretations"]
    if not (isinstance(readings, dict) and 2 <= len(readings) <= 3 and all(re.fullmatch(r"[A-Z]", key) for key in readings)):
        problems.append(f"{where} needs 2-3 interpretations keyed by capital letters such as A, B and C.")
        return None
    interpretations = {key: _text(readings[key], f"{where} interpretation {key}", problems) for key in sorted(readings)}
    if not isinstance(item["recommended"], str) or item["recommended"] not in interpretations:
        problems.append(f"{where} recommended must name one of its interpretations.")
    rows = item["candidates"] if isinstance(item["candidates"], list) else []
    if not rows:
        problems.append(f"{where} needs a list of candidates.")
    candidates, inputs = [], set()
    for number, row in enumerate(rows, 1):
        label = f"{where} candidate {number}"
        if not _shape(row, {"kind", "given", "when", "outcomes"}, set(), label, problems):
            continue
        if row["kind"] not in KINDS:
            problems.append(f"{label} kind must be one of {', '.join(KINDS)}.")
        outcomes = row["outcomes"]
        if not isinstance(outcomes, dict) or set(outcomes) != set(interpretations):
            problems.append(f"{label} needs one outcome per interpretation ({', '.join(interpretations)}).")
            continue
        candidate = {"kind": row["kind"], "given": _text(row["given"], f"{label} given", problems),
                     "when": _text(row["when"], f"{label} when", problems),
                     "outcomes": {key: _text(outcomes[key], f"{label} outcome {key}", problems) for key in interpretations}}
        for key, text in candidate["outcomes"].items():
            if _label_like(text):
                problems.append(f"{label} outcome {key} reads as an answer label ({REJECT_ALL}, {REJECT_ONE}, Other "
                                "or a recommendation).")
            elif len(text) > MAX_OUTCOME:
                problems.append(f"{label} outcome {key} is over {MAX_OUTCOME} characters; it becomes an answer label, "
                                "so keep detail in given and when.")
        if (candidate["given"], candidate["when"]) in inputs:
            problems.append(f"{label} repeats an earlier input.")
        inputs.add((candidate["given"], candidate["when"]))
        candidates.append(candidate)
    return {"id": item["id"], "requirement": item["requirement"],
            "question": _text(item["question"], f"{where} question", problems),
            "interpretations": interpretations, "recommended": item["recommended"],
            "reason": _text(item["reason"], f"{where} reason", problems), "candidates": candidates}


def _pool(data, requirements: set[str]) -> dict:
    problems: list[str] = []
    if not _shape(data, {"test", "actor", "ambiguities"}, {"waive"}, "The candidates file", problems):
        raise RoundError("invalid-candidates", problems[0])
    test = data["test"]
    argv = test.get("argv") if isinstance(test, dict) else None
    if not (isinstance(test, dict) and set(test) == {"check", "argv"} and isinstance(test["check"], str)
            and "{slug}" in test["check"] and isinstance(argv, list) and argv.count("{check}") == 1
            and all(isinstance(arg, str) and arg and (arg == "{check}" or "{check}" not in arg) for arg in argv)):
        problems.append('test needs a "check" containing {slug} and an "argv" list with one "{check}" element.')
    waive = data.get("waive", {})
    if not isinstance(waive, dict) or not set(waive) <= set(EDGE_KINDS):
        problems.append(f"waive maps edge kinds ({', '.join(EDGE_KINDS)}) to a reason.")
        waive = {}
    items = data["ambiguities"] if isinstance(data["ambiguities"], list) else []
    if not items:
        problems.append("ambiguities needs at least one ambiguity.")
    ambiguities = [_ambiguity(item, f"ambiguity {number}", requirements, problems) for number, item in enumerate(items, 1)]
    ids = [item["id"] for item in ambiguities if item]
    if len(set(map(str, ids))) != len(ids):
        problems.append("Each ambiguity needs its own id.")
    pool = {"test": test, "actor": _text(data["actor"], "actor", problems),
            "waive": {kind: _text(reason, f"waive {kind}", problems) for kind, reason in waive.items()},
            "ambiguities": [item for item in ambiguities if item]}
    if problems:
        raise RoundError("invalid-candidates", " ".join(problems))
    return pool


class _Entry(NamedTuple):
    position: int
    ambiguity: dict
    candidate: dict
    pairs: set[tuple[str, str]]

    @property
    def kind(self) -> str:
        return self.candidate["kind"]

    def gives(self, kinds: set[str]) -> set:
        """Its interpretation pairs, keyed by ambiguity, and its edge kind when the round needs one."""
        return {(self.position, pair) for pair in self.pairs} | ({self.kind} & kinds)


def _drop_redundant(gives: list[set], chosen: list[int]) -> None:
    """Later picks can cover an earlier one's pairs and edge kind; drop such picks, earliest first."""
    need = set().union(*(gives[index] for index in chosen))
    for index in list(chosen):
        if need <= set().union(*(gives[other] for other in chosen if other != index)):
            chosen.remove(index)


def _cover(gives: list[set], kinds: set[str]) -> list[int] | None:
    """At most MAX_EXAMPLES entries that together give all that any entry gives, or None when none do.

    Exact depth-first search: branch on the uncovered item the fewest usable entries give, skip an
    entry whose gain another one there contains, and leave each tried entry out of later branches,
    since its own branch searched every cover that holds it. Prune once a branch cannot fit the cap.
    """
    order = sorted(set().union(*gives), key=lambda item: (isinstance(item, str), item))

    def least(left: set, usable: list[int]) -> int:
        """A floor on the entries still needed: each splits pairs of one ambiguity and shows one edge kind at most."""
        pairs, shown = left - kinds, left & kinds
        # A kind that no usable entry shows beside an uncovered pair takes an entry of its own.
        count = sum(not any(gives[index] & pairs for index in usable if kind in gives[index]) for kind in shown)
        for position in {position for position, _ in pairs}:
            own = {item for item in pairs if item[0] == position}
            most = max((len(gives[index] & own) for index in usable), default=0)
            count += -(-len(own) // most) if most else MAX_EXAMPLES + 1
        return max(count, len(shown))

    def search(chosen: list[int], left: set, usable: list[int]) -> list[int] | None:
        if not left:
            return chosen
        if len(chosen) + least(left, usable) > MAX_EXAMPLES:
            return None
        need = min((item for item in order if item in left),
                   key=lambda item: sum(item in gives[index] for index in usable))
        gains = {index: gives[index] & left for index in usable if need in gives[index]}
        for index, gain in gains.items():
            if any(gain < other or gain == other and rival < index for rival, other in gains.items()):
                continue
            usable = [rival for rival in usable if rival != index]
            if (found := search([*chosen, index], left - gain, usable)) is not None:
                return found
        return None

    return search([], set(order), list(range(len(gives))))


def _select(pool: dict, start: int) -> list[dict]:
    """Cover every interpretation pair, then every unwaived edge kind, then fill to the minimum; IDs from `start`."""
    entries = [_Entry(position, ambiguity, candidate, _pairs(candidate["outcomes"]))
               for position, ambiguity in enumerate(pool["ambiguities"]) for candidate in ambiguity["candidates"]]
    needed = {kind for kind in EDGE_KINDS if kind not in pool["waive"]}
    chosen: list[int] = []

    def kinds() -> set[str]:
        return {entries[index].kind for index in chosen}

    def free() -> list[int]:
        return [index for index in range(len(entries)) if index not in chosen]

    for position, ambiguity in enumerate(pool["ambiguities"]):
        own = [index for index, entry in enumerate(entries) if entry.position == position]
        uncovered = set(combinations(sorted(ambiguity["interpretations"]), 2))
        missing = uncovered.difference(*(entries[index].pairs for index in own))
        if missing:
            first, second = min(missing)
            raise RoundError("indistinguishable-interpretations",
                             f"{ambiguity['id']}: no candidate separates interpretations {first} and {second}; "
                             f"add an input where they disagree, or merge them. {SAME}")
        while uncovered:
            edges = needed - kinds()
            best = max((index for index in own if index not in chosen), key=lambda index: (
                len(entries[index].pairs & uncovered), entries[index].kind in edges, len(entries[index].pairs), -index))
            chosen.append(best)
            uncovered -= entries[best].pairs
    missing_kinds = []
    for kind in EDGE_KINDS:
        if kind in pool["waive"] or kind in kinds():
            continue
        options = [index for index in free() if entries[index].kind == kind]
        if options:
            chosen.append(max(options, key=lambda index: (len(entries[index].pairs), -index)))
        else:
            missing_kinds.append(kind)
    if missing_kinds:
        raise RoundError("missing-edge-case", f"No candidate covers the {', '.join(missing_kinds)} edge case; "
                         "add one, or waive it with a reason.")
    if len(chosen) > MAX_EXAMPLES:
        gives = [entry.gives(needed) for entry in entries]
        _drop_redundant(gives, chosen)
        # A fitting round can need a pick the greedy passes over; only search when it is too long.
        if len(chosen) > MAX_EXAMPLES and (cover := _cover(gives, needed)) is not None:
            chosen[:] = sorted(cover)
    if len(chosen) > MAX_EXAMPLES:
        raise RoundError("round-over-cap", f"Separating every interpretation and covering the edge cases needs "
                         f"{len(chosen)} examples; one round holds at most {MAX_EXAMPLES}. Split the plan, or rule "
                         "some ambiguities with direct questions first.")
    while len(chosen) < MIN_EXAMPLES:
        if not free():
            raise RoundError("too-few-examples", f"The candidates yield {wording.plural(len(chosen), 'example')}; "
                             f"a round needs {MIN_EXAMPLES}. Add candidates.")
        have = kinds()
        chosen.append(max(free(), key=lambda index: (len(entries[index].pairs), entries[index].kind not in have, -index)))
    # Group by ambiguity; within one, examples that split interpretations come first.
    ordered = sorted(chosen, key=lambda index: (entries[index].position, not entries[index].pairs))
    examples = []
    for number, index in enumerate(ordered, start):
        ambiguity, candidate = entries[index].ambiguity, entries[index].candidate
        examples.append({"id": f"EX-{number:02d}", "ambiguity": ambiguity["id"], "requirement": ambiguity["requirement"],
                         "kind": candidate["kind"], "given": candidate["given"], "when": candidate["when"],
                         "outcomes": candidate["outcomes"], "recommended": candidate["outcomes"][ambiguity["recommended"]]})
    return examples


def journey_row(round_: dict, example: dict, expected: str) -> dict:
    check = round_["test"]["check"].replace("{slug}", example["id"].lower().replace("-", "_"))
    return {"id": example["id"].lower(), "requirement": example["requirement"], "actor": round_["actor"],
            "starting_state": example["given"], "action": example["when"], "expected": expected,
            "check": check, "argv": [check if arg == "{check}" else arg for arg in round_["test"]["argv"]]}


def _validate_journeys(rows: list[dict]) -> None:
    """Acceptance journeys own the row rules; check rows the way a section declares them."""
    owners = " ".join(sorted({row["requirement"] for row in rows}))
    journeys.declarations(f"{owners}\n\n## Acceptance journeys\n```json\n{json.dumps(rows)}\n```\n")


def _check_journeys(round_: dict) -> None:
    """Every result the user can pick must make a valid acceptance journey."""
    _validate_journeys([journey_row(round_, example, example["recommended"]) for example in round_["examples"]])
    for example in round_["examples"]:
        for outcome in example["outcomes"].values():
            _validate_journeys([journey_row(round_, example, outcome)])


def _options(example: dict, ambiguity: dict) -> list[tuple[str, str, dict]]:
    groups = _groups(example["outcomes"])

    def describe(letters: list[str]) -> str:
        return "; ".join(f"{letter}: {ambiguity['interpretations'][letter].rstrip('.')}" for letter in letters)

    options = [(f"{example['recommended']} (Recommended)",
                f"{describe(groups[fold(example['recommended'])])}. Why: {ambiguity['reason']}", {"verdict": "approve"})]
    options += [(example["outcomes"][letters[0]], f"{describe(letters)}.", {"verdict": "choose", "choice": letters[0]})
                for letters in groups.values() if ambiguity["recommended"] not in letters]
    if len(groups) > 1:
        options.append((REJECT_ALL, "None of the shown results is right. Pick Other to give the right one.",
                        {"verdict": "reject"}))
    else:
        options.append((REJECT_ONE, "This result is wrong. Pick Other to give the right one.", {"verdict": "reject"}))
    return options


def _host_shapes(round_: dict) -> tuple[list[dict], dict, str]:
    """Claude Code question pages with their answer map, and a Markdown checklist for Codex."""
    ambiguities = {item["id"]: item for item in round_["ambiguities"]}
    questions, answer_map = [], {}
    for example in round_["examples"]:
        ambiguity = ambiguities[example["ambiguity"]]
        options = _options(example, ambiguity)
        questions.append({
            "question": f"{ambiguity['question']} Given {example['given']}, when {example['when']}, which result is right?",
            "header": example["id"], "multiSelect": False,
            "options": [{"label": label, "description": description} for label, description, _ in options]})
        answer_map[example["id"]] = {label: answer for label, _, answer in options}
    pages = [{"questions": questions[start:start + PAGE_SIZE]} for start in range(0, len(questions), PAGE_SIZE)]
    lines = ["# Decide by examples", "",
             ("Keep [x] to accept the recommended result. To pick an alternative, put its letter in the box, as in "
              "[B]. To give the right result, replace the text after →. Clear the box when no shown result is right.")]
    for ambiguity in round_["ambiguities"]:
        lines += ["", f"## {ambiguity['id']} · {ambiguity['requirement']}: {ambiguity['question']}", ""]
        lines += [f"- {letter}{' (recommended)' if letter == ambiguity['recommended'] else ''}: {text}"
                  for letter, text in ambiguity["interpretations"].items()]
        lines += ["", f"Why recommended: {ambiguity['reason']}", ""]
        for example in round_["examples"]:
            if example["ambiguity"] != ambiguity["id"]:
                continue
            lines.append(f"- [x] {example['id']} given {example['given']}, when {example['when']} → {example['recommended']}")
            others = [f"{', '.join(letters)}: {example['outcomes'][letters[0]]}"
                      for letters in _groups(example["outcomes"]).values() if ambiguity["recommended"] not in letters]
            if others:
                lines.append(f"  Alternatives: {'; '.join(others)}")
    return pages, answer_map, "\n".join(lines) + "\n"


def _create(path: Path, payload: dict) -> None:
    """Publish the round once: a complete file appears, or the existing round stays untouched."""
    descriptor, name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.link(temporary, path)
    except FileExistsError as exc:
        raise RoundError("examples-round-exists", EXISTS) from exc
    finally:
        temporary.unlink(missing_ok=True)


def _strings(*values) -> bool:
    return all(isinstance(value, str) for value in values)


def _well_formed(round_: dict) -> bool:
    """A digest shows the round is unedited, but anyone can recompute one; check the shape it promises."""
    test = round_.get("test")
    if not (set(round_) == {"actor", "test", "waive", "ambiguities", "examples"} and isinstance(test, dict)
            and _strings(round_["actor"], test.get("check")) and isinstance(test.get("argv"), list)
            and _strings(*test["argv"]) and isinstance(round_["waive"], dict)
            and isinstance(round_["ambiguities"], list) and isinstance(round_["examples"], list)
            and MIN_EXAMPLES <= len(round_["examples"]) <= MAX_EXAMPLES):
        return False
    readings: dict[str, dict] = {}
    for item in round_["ambiguities"]:
        if not (isinstance(item, dict) and set(item) == AMBIGUITY_KEYS - {"candidates"}
                and _strings(item["id"], item["requirement"], item["question"], item["reason"], item["recommended"])
                and isinstance(item["interpretations"], dict) and _strings(*item["interpretations"].values())
                and item["recommended"] in item["interpretations"] and item["id"] not in readings):
            return False
        readings[item["id"]] = item
    last = 0
    for example in round_["examples"]:
        if not (isinstance(example, dict) and set(example) == EXAMPLE_KEYS
                and _strings(example["ambiguity"], example["id"]) and re.fullmatch(r"EX-\d{2,10}", example["id"])):
            return False
        item, number = readings.get(example["ambiguity"]), int(example["id"][3:])
        if not (item and last < number and example["id"] == f"EX-{number:02d}"
                and example["requirement"] == item["requirement"] and example["kind"] in KINDS
                and _strings(example["given"], example["when"]) and isinstance(example["outcomes"], dict)
                and set(example["outcomes"]) == set(item["interpretations"]) and _strings(*example["outcomes"].values())
                and example["recommended"] == example["outcomes"][item["recommended"]]):
            return False
        last = number
    return {example["ambiguity"] for example in round_["examples"]} == set(readings)


def load_round(planning: Path) -> dict | None:
    """The saved round, or None without one; an unreadable or edited round raises RoundError."""
    path = planning / ROUND_FILE
    try:
        if not storage.has_record(path):
            return None
        saved = storage.load_json(path)
    except (OSError, ValueError) as exc:
        raise RoundError("invalid-examples-round", f"Cannot read the round: {exc}") from exc
    if (not isinstance(saved, dict) or set(saved) != ROUND_KEYS or saved["version"] != 1
            or not isinstance(saved["round"], dict) or saved["digest"] != mutable_inputs.digest(saved["round"])
            or not _well_formed(saved["round"])
            or not (saved["answers"] is None or isinstance(saved["answers"], dict))):
        raise RoundError("invalid-examples-round", f"{ROUND_FILE} no longer matches the round the user saw; "
                         "restore it, or delete it and every binding it produced to run a new round.")
    return saved


def _new_round(planning: Path, candidates: Path) -> dict:
    if not planning.is_dir():
        raise RoundError("no-planning-dir", f"{planning} is not a planning directory.")
    path = planning / ROUND_FILE
    if path.exists():
        raise RoundError("examples-round-exists", EXISTS)
    requirements, _ = planning_contract.requirements(planning)
    pool = _pool(_read_json(candidates, "invalid-candidates"), set(requirements))
    round_ = {"actor": pool["actor"], "test": pool["test"], "waive": pool["waive"],
              "ambiguities": [{key: value for key, value in item.items() if key != "candidates"}
                              for item in pool["ambiguities"]],
              # Number past earlier example IDs and the journey IDs made from them, so no binding collides.
              "examples": _select(pool, _highest(planning, "EX", "ex") + 1)}
    try:
        _check_journeys(round_)
    except ValueError as exc:
        raise RoundError("invalid-candidates", f"The examples would not make valid acceptance journeys: {exc}") from exc
    _create(path, {"version": 1, "round": round_, "digest": mutable_inputs.digest(round_), "answers": None})
    return round_


def _example_answer(example: dict, ambiguity: dict, value, problems: list[str]) -> dict | None:
    key, outcomes = example["id"], example["outcomes"]
    if isinstance(value, str):
        answer = {label: answer for label, _, answer in _options(example, ambiguity)}.get(value)
        if answer is None:
            problems.append(f"{key}: {value!r} is not one of its answer labels.")
        return answer
    verdict = value.get("verdict") if isinstance(value, dict) else None
    if not isinstance(verdict, str) or verdict not in VERDICTS:
        problems.append(f"{key}: verdict must be approve, reject, choose or edit.")
        return None
    required, optional = VERDICTS[verdict]
    if not _shape(value, {"verdict", *required}, optional, f"{key} ({verdict})", problems):
        return None
    answer = {"verdict": verdict}
    if "choice" in value:
        choice = value["choice"]
        if not isinstance(choice, str) or choice not in outcomes:
            problems.append(f"{key}: choice must be one of {', '.join(sorted(outcomes))}.")
            return None
        if verdict == "choose" and fold(outcomes[choice]) == fold(example["recommended"]):
            problems.append(f"{key}: interpretation {choice} predicts the recommended result; approve it instead.")
            return None
        answer["choice"] = choice
    if verdict == "edit":
        answer["expected"] = expected = _text(value["expected"], f"{key} expected", problems)
        if expected and _label_like(expected):
            problems.append(f"{key}: the edited result reads as an answer label; give the right result itself.")
        matches = sorted(letter for letter, text in outcomes.items() if expected and fold(text) == fold(expected))
        if matches and answer.get("choice", matches[0]) not in matches:
            problems.append(f"{key}: the edited result is interpretation {matches[0]}'s, not {answer['choice']}'s.")
    if "quote" in value:
        answer["quote"] = _text(value["quote"], f"{key} quote", problems)
    return answer


def _kept(example: dict, answer: dict) -> set[str]:
    outcomes = example["outcomes"]
    if not _splits(example):
        return set(outcomes)  # Agreeing examples check shared behavior; they never rule out an interpretation.
    if answer["verdict"] == "reject":
        return set()
    target = outcomes[answer["choice"]] if "choice" in answer else answer.get("expected", example["recommended"])
    return {letter for letter, text in outcomes.items() if fold(text) == fold(target)}


def unresolved(round_: dict, answers: dict) -> dict[str, list[str]]:
    """Per open ambiguity, its examples rejected without the right result."""
    found: dict[str, list[str]] = {}
    for example in round_["examples"]:
        if answers[example["id"]]["verdict"] == "reject":
            found.setdefault(example["ambiguity"], []).append(example["id"])
    return found


def rulings(round_: dict, answers: dict) -> dict:
    """Interpretations each ambiguity keeps; the first answer that contradicts one rejects it.

    An ambiguity is ruled once no example of it is rejected without the right result. Every
    pair of interpretations disagrees on some shown example, so at most one survives; none
    survives when the user's own results fit no interpretation, which still rules it.
    """
    open_ = unresolved(round_, answers)
    result = {}
    for ambiguity in round_["ambiguities"]:
        letters = sorted(ambiguity["interpretations"])
        rejected: dict[str, str] = {}
        for example in round_["examples"]:
            if example["ambiguity"] == ambiguity["id"]:
                kept = _kept(example, answers[example["id"]])
                for letter in letters:
                    if letter not in kept:
                        rejected.setdefault(letter, example["id"])
        result[ambiguity["id"]] = {"requirement": ambiguity["requirement"], "ruled": ambiguity["id"] not in open_,
                                   "survivors": [letter for letter in letters if letter not in rejected],
                                   "rejected": rejected}
    return result


def validate_answers(round_: dict, raw) -> tuple[dict, dict]:
    """Normalized answers and rulings; every example needs exactly one valid answer."""
    if not isinstance(raw, dict):
        raise RoundError("invalid-answers", "Answers must be a JSON object keyed by example ID.")
    examples = {example["id"]: example for example in round_["examples"]}
    ambiguities = {item["id"]: item for item in round_["ambiguities"]}
    problems = [f"{key} is not an example of this round." for key in raw if key not in examples]
    answers = {}
    for key, example in examples.items():
        if key not in raw:
            problems.append(f"{key} has no answer.")
        elif (answer := _example_answer(example, ambiguities[example["ambiguity"]], raw[key], problems)) is not None:
            answers[key] = answer
    if problems:
        raise RoundError("invalid-answers", " ".join(problems))
    return answers, rulings(round_, answers)


def _record_paths(planning: Path) -> list[Path]:
    """The spec, plan and sections: records that own requirements and decisions, never generated reports."""
    paths = [artifacts.requirement_source_spec(planning), artifacts.implementation_plan_path(planning),
             *sorted((planning / "sections").glob("section-*.md"))]
    return list(dict.fromkeys(path.resolve() for path in paths if path is not None and path.is_file()))


def _lines(paths: list[Path]) -> list[str]:
    """Visible, unfenced Markdown lines."""
    lines: list[str] = []
    for path in paths:
        lines += markdown.split_markdown_fences_with_closure(markdown_layout.visible_markdown(storage.read_text(path)))[1]
    return lines


def _highest(planning: Path, *prefixes: str) -> int:
    """The highest `<prefix>-<n>` any planning Markdown mentions, so a new ID never collides."""
    paths = [*_record_paths(planning),
             *(path.resolve() for path in storage.entries(planning, "*.md") if path.is_file())]
    texts = [storage.read_text(path) for path in dict.fromkeys(paths)]
    mention = re.compile(rf"\b(?:{'|'.join(prefixes)})-(\d{{1,9}})\b")
    return max([0, *(int(number) for text in texts for number in mention.findall(text))])


def _decision_rows(lines: list[str]) -> list[tuple[str, str, str]]:
    """(ID, REQ, Decision) of each decision log row."""
    return [(match.group(1), match.group(2).strip(), match.group(3).strip())
            for line in lines if (match := DECISION_ROW.match(line))]


def _reason(source: str, answer: dict, example: dict) -> str:
    if "quote" in answer:
        return f'{source} answer: "{answer["quote"]}"'
    if answer["verdict"] == "choose":
        return f"{source} answer: chose {example['outcomes'][answer['choice']]}"
    if answer["verdict"] == "edit":
        return f'{source} answer: edited to "{answer["expected"]}"'
    return f"{source} answer: ✓ {example['recommended']}"  # A ruled ambiguity has no rejected example.


class _Decision(NamedTuple):
    requirement: str
    token: str
    decision: str
    reason: str

    def row(self, number: str) -> str:
        return f"| {number} | {self.requirement} | {self.decision} | costly | user | {self.reason} |"


def _decisions(round_: dict, answers: dict, ruling_map: dict) -> list[_Decision]:
    """Per ruled ambiguity: each rejected interpretation, then each shared result the user corrected."""
    examples = {example["id"]: example for example in round_["examples"]}
    wanted = []
    for ambiguity in round_["ambiguities"]:
        amb, requirement = ambiguity["id"], ambiguity["requirement"]
        if not ruling_map[amb]["ruled"]:
            continue
        for letter, source in sorted(ruling_map[amb]["rejected"].items()):
            token = f"{amb} interpretation {letter}"
            wanted.append(_Decision(requirement, token, f"Reject {token}: {ambiguity['interpretations'][letter]}",
                                    _reason(source, answers[source], examples[source])))
        for example in round_["examples"]:
            answer = answers[example["id"]]
            if (example["ambiguity"] == amb and not _splits(example) and answer["verdict"] == "edit"
                    and fold(answer["expected"]) != fold(example["recommended"])):
                token = f"{example['id']} result"
                shown = f"{example['recommended']} (given {example['given']}, when {example['when']})"
                wanted.append(_Decision(requirement, token, f"Reject {token}: {shown}",
                                        _reason(example["id"], answer, example)))
    return wanted


def _expected(example: dict, answer: dict) -> str:
    if answer["verdict"] == "edit":
        return answer["expected"]
    return example["outcomes"][answer["choice"]] if answer["verdict"] == "choose" else example["recommended"]


def _journeys(round_: dict, answers: dict, ruling_map: dict) -> list[dict]:
    return [journey_row(round_, example, _expected(example, answers[example["id"]])) for example in round_["examples"]
            if ruling_map[example["ambiguity"]]["ruled"]]


def _clarification_parts(round_: dict, ruling_map: dict) -> list[tuple[str, str, str]]:
    """(requirement, ambiguity, text) per ruled ambiguity: what it means and which examples show it."""
    parts = []
    for ambiguity in round_["ambiguities"]:
        amb, ruling = ambiguity["id"], ruling_map[ambiguity["id"]]
        if not ruling["ruled"]:
            continue
        if ruling["survivors"]:
            letter = ruling["survivors"][0]
            meaning = f"{amb} means interpretation {letter}: {ambiguity['interpretations'][letter]}"
        else:
            meaning = f"{amb} follows the user's own results, not a listed interpretation"
        shown = [example["id"] for example in round_["examples"] if example["ambiguity"] == amb]
        parts.append((ambiguity["requirement"], amb, f"{meaning} ({', '.join(shown)})"))
    return parts


def _clarifications(parts: list[tuple[str, str, str]]) -> dict[str, str]:
    """One self-identifying line per requirement, to add under it."""
    lines: dict[str, list[str]] = {}
    for requirement, _, text in parts:
        lines.setdefault(requirement, []).append(text)
    return {requirement: f"{requirement} clarified by examples: {'; '.join(items)}." for requirement, items in lines.items()}


def _clarification_lines(lines: list[str], requirement: str) -> list[str]:
    """Lines that open with '<REQ> clarified by examples:', after an optional list marker."""
    lead = re.compile(rf"\s*(?:(?:[-*+]|\d+[.)])\s+)?{re.escape(requirement)} clarified by examples:")
    return [line for line in lines if lead.match(line)]


def _clarification_findings(round_: dict, ruling_map: dict, open_: dict, lines: list[str], path: Path) -> list:
    parts = _clarification_parts(round_, ruling_map)
    current = {amb: (requirement, text) for requirement, amb, text in parts}
    known = {item["id"] for item in round_["ambiguities"]}
    findings = [("example-clarification-gap", f"Add under {requirement}: {requirement} clarified by examples: {text}.", path)
                for requirement, _, text in parts
                if not any(text in line for line in _clarification_lines(lines, requirement))]
    for requirement in sorted({item["requirement"] for item in round_["ambiguities"]}):
        for line in _clarification_lines(lines, requirement):
            for match in CLAIM.finditer(line):
                owner, text = current.get(match.group(1), (None, ""))
                if (match.group(1) in known and match.group(1) not in open_
                        and (owner != requirement or not line.startswith(text, match.start()))):
                    findings.append(("example-clarification-stale", (
                        f"A {requirement} clarification says {match.group(0)!r}, which the recorded answers no longer "
                        "support; remove it."), path))
    return findings


def _journey_findings(round_: dict, answers: dict, ruling_map: dict, coverage: dict, path: Path) -> list:
    declared: dict[str, list[dict]] = {}
    for item in coverage.values():
        for case in item.get("journeys", []):
            declared.setdefault(case["id"], []).append(case)
    wanted = _journeys(round_, answers, ruling_map)
    findings = []
    for row in wanted:
        copies = declared.get(row["id"], [])
        meaning = (f"{row['requirement']}, given {row['starting_state']}, when {row['action']}, "
                   f"expect {row['expected']}")
        if not copies:
            findings.append(("example-test-gap", f"Declare acceptance journey {row['id']} for {meaning}.", path))
        elif len(copies) > 1:
            findings.append(("example-test-gap", (f"Declare acceptance journey {row['id']} once; "
                                                  f"{', '.join(sorted(case['section'] for case in copies))} all declare it."), path))
        elif any(copies[0][key] != row[key] for key in JOURNEY_KEYS):
            findings.append(("example-test-gap",
                             f"Update acceptance journey {row['id']} in {copies[0]['section']}: {meaning}.", path))
    return findings


def _decision_findings(round_: dict, answers: dict, ruling_map: dict, open_: dict, lines: list[str], path: Path) -> list:
    rows = _decision_rows(lines)
    wanted = _decisions(round_, answers, ruling_map)
    current = {(item.requirement, item.decision) for item in wanted}
    bound = {(requirement, decision) for _, requirement, decision in rows}
    findings = [("example-decision-gap", (f"Add the {item.token} row examples-record returned to the decision log: "
                                          f"{item.row('DEC-<n>')}"), path)
                for item in wanted if (item.requirement, item.decision) not in bound]
    ambiguity_of = {example["id"]: example["ambiguity"] for example in round_["examples"]}
    known = {item["id"] for item in round_["ambiguities"]}
    for dec, requirement, decision in rows:
        match = DECISION_TOKEN.match(decision)
        if not match:
            continue
        amb = match.group(2) or ambiguity_of.get(match.group(3))
        if amb in known and amb not in open_ and (requirement, decision) not in current:
            findings.append(("example-decision-stale", (f"{dec} records {match.group(1)}, which the recorded answers no "
                                                        "longer reject; remove the row."), path))
    return findings


def ruling_findings(planning: Path, coverage: dict) -> list[tuple[str, str, Path]]:
    """Plan admission: the round is answered, every ambiguity ruled, every ruling bound and nothing stale.

    `coverage` is traceability's per-requirement record with declared acceptance journeys.
    Plans without an examples round get no findings.
    """
    path = planning / ROUND_FILE
    try:
        saved = load_round(planning)
        if saved is None:
            return []
        if saved["answers"] is None:
            return [("examples-unanswered", "Ask the examples round and save the answers with examples-record.", path)]
        round_ = saved["round"]
        answers, ruling_map = validate_answers(round_, saved["answers"])
    except RoundError as exc:
        return [("invalid-examples-round", str(exc), path)]
    unknown = sorted({item["requirement"] for item in round_["ambiguities"]} - set(coverage))
    if unknown:
        return [("invalid-examples-round", f"The round rules {', '.join(unknown)}, which the plan no longer has.", path)]
    open_ = unresolved(round_, answers)
    lines = _lines(_record_paths(planning))
    return [*(("ambiguity-unruled", (f"{ruling_map[amb]['requirement']} {amb} is unruled: {', '.join(ids)} rejected "
                                     "the shown result without the right one; ask for it and record it as an edit."), path)
              for amb, ids in open_.items()),
            *_clarification_findings(round_, ruling_map, open_, lines, path),
            *_journey_findings(round_, answers, ruling_map, coverage, path),
            *_decision_findings(round_, answers, ruling_map, open_, lines, path)]


def _fail(exc: Exception) -> int:
    code = exc.code if isinstance(exc, RoundError) else "examples-io-error"
    return output.print_json({"success": False, "error_code": code, "error": str(exc)}, 1)


def examples_round(args) -> int:
    planning = storage.resolve_path(args.planning_dir)
    try:
        if args.show:
            saved = load_round(planning)
            if saved is None:
                raise RoundError("no-examples-round", NO_ROUND)
            round_ = saved["round"]
        else:
            round_ = _new_round(planning, Path(args.candidates))
    except (RoundError, OSError, UnicodeDecodeError) as exc:
        return _fail(exc)
    pages, answer_map, checklist = _host_shapes(round_)
    return output.print_json({
        "success": True, "path": str(planning / ROUND_FILE), "examples": len(round_["examples"]),
        "pages": pages, "answer_map": answer_map, "content": checklist,
        "next": (f"Ask the pages in order with the host's structured question tool, one call per page, or show the "
                 f"content checklist. {ANSWER_SHAPES}")})


def _binding_content(journeys_: list[dict], clarifications: dict, rows: list[str], steps: list[str]) -> str:
    """The bindings as Markdown, for --pretty."""
    lines = ["# Example bindings"]
    if clarifications:
        lines += ["", "## Clarifications", "", *clarifications.values()]
    if rows:
        lines += ["", "## Decision rows", "", DECISION_HEADER, "|---|---|---|---|---|---|", *rows]
    if journeys_:
        lines += ["", "## Acceptance journeys", "", "```json", json.dumps(journeys_, indent=2, ensure_ascii=False), "```"]
    return "\n".join([*lines, "", "## Next", "", *(f"- {step}" for step in steps)]) + "\n"


def examples_record(args) -> int:
    planning = storage.resolve_path(args.planning_dir)
    try:
        saved = load_round(planning)
        if saved is None:
            raise RoundError("no-examples-round", NO_ROUND)
        round_ = saved["round"]
        answers, ruling_map = validate_answers(round_, _read_json(Path(args.answers), "invalid-answers"))
        journeys_ = _journeys(round_, answers, ruling_map)
        try:
            if journeys_:
                _validate_journeys(journeys_)
        except ValueError as exc:
            raise RoundError("invalid-answers", f"The rulings would not make valid acceptance journeys: {exc}") from exc
        highest, existing = _highest(planning, "DEC"), _decision_rows(_lines(_record_paths(planning)))
        rows = []
        for item in _decisions(round_, answers, ruling_map):
            number = next((dec for dec, requirement, decision in existing
                           if requirement == item.requirement and decision.startswith(f"Reject {item.token}:")), None)
            if number is None:
                highest += 1
                number = f"DEC-{highest:03d}"
            rows.append(item.row(number))
        storage.write_json(planning / ROUND_FILE, {**saved, "answers": answers})
    except (RoundError, OSError, UnicodeDecodeError) as exc:
        return _fail(exc)
    open_ = unresolved(round_, answers)
    clarifications = _clarifications(_clarification_parts(round_, ruling_map))
    steps = [step for step, needed in (
        ("Add the journeys to the owning section's Acceptance journeys JSON array.", journeys_),
        (("Add each clarification line under its requirement in the plan or a section; leave the spec as the user "
          "wrote it."), clarifications),
        ((f"Add the decision rows to the decision log table in the plan or a section ({DECISION_HEADER}), "
          "replacing any row with the same ID."), rows)) if needed]
    steps += [f"{amb} is unruled: ask again for the right result of {', '.join(ids)}, record it as an edit, then add "
              "its bindings." for amb, ids in open_.items()]
    return output.print_json({
        "success": True, "journeys": journeys_, "clarifications": clarifications, "decisions": rows,
        "rulings": ruling_map, "unruled": open_, "content": _binding_content(journeys_, clarifications, rows, steps),
        "next": steps})
