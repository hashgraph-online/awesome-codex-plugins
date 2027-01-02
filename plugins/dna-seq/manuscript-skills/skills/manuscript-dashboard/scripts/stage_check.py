# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Check a stage's findings.json against the stage-findings contract (../references/stage-findings.md) while the
stage that wrote it can still fix it.

    uv run --script stage_check.py RUN --skill SKILL [--file FINDINGS]
    uv run --script stage_check.py RUN --handoffs        # every finding handed to another stage and not answered

collect.py reads every stage's findings.json only when the run is assembled, hours after the stage agent that
wrote it has gone; a record it cannot read then stops the whole inventory. runs.py finish runs the same check on
the stage's newest findings.json, so the stage fixes its own records, and collect runs the part it cannot do
without (`fatal`) on every stage, naming each record and field instead of failing on the first.

What is checked:

- the shape collect needs: a `findings` list; every record with its `id` and `summary`; evidence as a list of
  {path, quote}; every change with `id`, `kind`, `section`, `summary`, `status` (applied or proposed), evidence,
  a before- or after-text, and an anchor only for an addition (`fatal`);
- IDs that start with the stage's prefix and are unique in the file;
- each evidence quote verbatim in its file (a web page is a source and is not opened);
- each finding's `quote` verbatim in the manuscript or another input as the run took it, or as it is now: one
  found only once the revision marks are stripped has a mark inside it, and is shortened to a stretch without
  one;
- each proposal's before-text, or an addition's anchor, exactly once in the clean text of the file it changes,
  and a proposal for another file than the manuscript (a supplement) naming that file in `document`, by its file
  name or by its path as the project lists it (`input_named`);
- comprehension: a finding of category "Comprehension" (a term used before it is defined, a sentence a reader
  could not parse, two sentences with no link) is at least minor and needs no decision of the authors, and five
  or more in one section make one of them, or a finding on the whole section, major;
- options: a decision that offers a choice lists it in `options`, and `option_texts` gives for each option the
  passage as it stands, verbatim, and as it would read (or that it stays, or what is shown now and instead);
- hand-offs: a finding left for another stage names it in `owner`; the owner's findings.json answers it in
  `answers` (done, proposed or declined, with why for declined), and a stage that finishes while a finding is
  handed to it in a findings.json already written, with no answer, is refused. `--handoffs` lists every unanswered one in the run,
  for the coordinator before the dashboard is collected.

Prints one line per problem; exit 0 when there is none, 1 otherwise, 2 for a usage error. Stdlib only, so
runs.py and collect.py load it as it is.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

# Each stage's finding and proposal prefix (stage-findings.md, Rules).
PREFIX = {"manuscript-integrity-check": "IC", "manuscript-reference-check": "RF", "manuscript-reporting-check": "RP",
          "manuscript-peer-review": "PR", "manuscript-policy-fit": "PF", "manuscript-journal-select": "JS",
          "manuscript-journal-adapt": "JA", "manuscript-prose-edit": "PE", "manuscript-deslop": "DS",
          "manuscript-story": "ST", "manuscript-figures": "FG", "manuscript-improve": "IM", "manuscript-reviewer-response": "RR",
          "manuscript-revision-marks": "RM", "manuscript-mark-people": "MP", "manuscript-coauthors": "CA",
          "manuscript-argument-map": "AM"}
CHANGE_TEXT = ("id", "kind", "section", "summary")
FINDINGS_FILE = re.compile(r"findings(?:\.(\d{1,3}))?\.json$")  # findings.json, findings.2.json; never findings.draft.json
REV_MARKS = Path(__file__).resolve().parents[2] / "manuscript-revision-marks" / "scripts" / "rev_marks.py"
URL = re.compile(r"^[a-z][a-z0-9+.-]*://")


def text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def evidence_problems(items: Any, where: str) -> list[str]:
    if not isinstance(items, list):
        kind = "a sentence" if isinstance(items, str) else type(items).__name__
        return [f"{where}: evidence is {kind}; it must be a list of {{\"path\": FILE, \"quote\": \"a verbatim sentence "
                f"of that file\"}} (for the report's sentence, path stage-report.md)"]
    return [f"{where}: evidence item {n} must be {{\"path\": ..., \"quote\": ...}}, both non-empty"
            for n, item in enumerate(items, 1)
            if not isinstance(item, dict) or not text(item.get("path")) or not text(item.get("quote"))]


def fatal(doc: Any) -> list[str]:
    """What collect.py cannot read at all: the shape of the file and of each record."""
    if not isinstance(doc, dict) or not isinstance(doc.get("findings"), list):
        return ["no `findings` list (an empty list is valid)"]
    out = []
    for n, record in enumerate(doc["findings"], 1):
        if not isinstance(record, dict):
            out.append(f"finding {n} is not an object")
            continue
        where = f"finding {record.get('id') or n}"
        out += [f"{where}: no {field}" for field in ("id", "summary") if not text(record.get(field))]
        if record.get("evidence") is not None:
            out += evidence_problems(record["evidence"], where)
        if not record.get("evidence") and not text(record.get("quote")):
            out.append(f"{where}: neither evidence nor a quote, so nothing shows where it comes from")
    for n, change in enumerate(doc.get("changes") or [], 1):
        if not isinstance(change, dict):
            out.append(f"change {n} is not an object")
            continue
        where = f"change {change.get('id') or n}"
        out += [f"{where}: no {field}" for field in CHANGE_TEXT if not text(change.get(field))]
        if change.get("status") not in ("applied", "proposed"):
            out.append(f"{where}: status is {change.get('status')!r}; it must be \"proposed\" (or \"applied\")")
        out += evidence_problems(change.get("evidence"), where) if change.get("evidence") is not None else [
            f"{where}: no evidence; give the report's sentence that states its reason as "
            "[{\"path\": \"stage-report.md\", \"quote\": ...}]"]
        if not text(change.get("before")) and not text(change.get("after")):
            out.append(f"{where}: neither a before- nor an after-text")
        if change.get("anchor") is not None and change.get("before") is not None:
            out.append(f"{where}: an anchor belongs only to an addition (before: null)")
    for n, record in enumerate(doc.get("dismissed") or [], 1):
        if not isinstance(record, dict) or not text(record.get("summary")):
            out.append(f"dismissed {n}: no summary")
    for n, record in enumerate(doc.get("not_checked") or [], 1):
        if not isinstance(record, dict) or not text(record.get("check")) or not text(record.get("why")):
            out.append(f"not_checked {n}: it needs `check` and `why`")
    return out


def input_named(named: str, originals: list[str]) -> str | None:
    """The file name of the run's input that *named* names, or None: its file name (mitoage2.supplementary.md), its
    path as the project lists it (supplementary/mitoage2.supplementary.md, any tail of the input's path), or its
    full path. The file name is how the run keeps it: runs.py stores it in change records and collect in the
    inventory, so the project's path and the bare name are one document everywhere."""
    want = named.strip().replace("\\", "/").removeprefix("./")
    if not want:
        return None
    for original in originals:
        path = original.replace("\\", "/")
        name = path.rsplit("/", 1)[-1]
        if want in (path, name) or path.endswith("/" + want):
            return name
    return None


def rev_marks() -> Any:
    if "stage_check_rev_marks" not in sys.modules:
        spec = importlib.util.spec_from_file_location("stage_check_rev_marks", REV_MARKS)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules["stage_check_rev_marks"] = module  # dataclasses resolve their module through sys.modules
        spec.loader.exec_module(module)
    return sys.modules["stage_check_rev_marks"]


def clean(raw: str, path: Path) -> str:
    """The text without its revision marks; one whose marks do not parse is taken as it is (lint reports them)."""
    if "@rev" not in raw:
        return raw
    marks = rev_marks()
    try:
        return marks.strip_marks(raw, marks.syntax_for(path))
    except marks.MarkErrors:
        return raw


def _same_path(a: str, b: str) -> bool:
    """One file named two ways: "/" or "\\", and on Windows any case."""
    def norm(path: str) -> str:
        path = path.replace("\\", "/").rstrip("/")
        return path.casefold() if sys.platform == "win32" or re.match(r"[A-Za-z]:/", path) else path
    return norm(a) == norm(b)


def current_file(data: dict, original: str | Path) -> Path:
    """The file a run's edits to ORIGINAL went into: under versions: immutable the new version `runs.py version`
    made (run.json's `versions`, followed when a version was versioned again), else ORIGINAL itself."""
    path = str(original)
    for _ in range(len(data.get("versions") or []) + 1):
        made = next((item["new"] for item in data.get("versions") or []
                     if item.get("previous") and item.get("new") and _same_path(item["previous"], path)), None)
        if made is None or _same_path(made, path):
            break
        path = made
    return Path(path)


def input_texts(run: Path, data: dict) -> list[dict]:
    """Each text input of the run: its file name, and its text as the run took it and as it is now, marked and
    clean. The manuscript comes first."""
    out = []
    for item in data.get("inputs") or []:
        copy, original = run / item["snapshot"], Path(item["original"])
        if not copy.is_file():
            continue
        current = current_file(data, item["original"])  # the new version, under versions: immutable
        try:
            taken = copy.read_text(encoding="utf-8")
            now = current.read_text(encoding="utf-8") if current.is_file() else taken
        except UnicodeDecodeError:  # a Word or PDF input has no text to quote here
            continue
        out.append({"name": original.name, "original": original.as_posix(), "copy": copy.name, "marked": [taken, now],
                    "clean": [clean(taken, copy), clean(now, original)]})
    return out


def quoted_in_problems(record: dict, folder: Path) -> list[str]:
    """A finding about a text the run itself wrote (the corrected version an outside reader read) names that file in
    `quoted_in` (absolute, or from the stage's folder or the run's); its quote is checked there, revision marks
    stripped, instead of in the run's inputs."""
    rid, named = record.get("id"), str(record["quoted_in"])
    path = next((p for p in (Path(named), folder / named, folder.parent / named) if p.is_file()), None)
    if path is None:
        return [f"finding {rid}: quoted_in names {named}, which is not there"]
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return [f"finding {rid}: quoted_in names {named}, which has no text to quote"]
    if record["quote"] in raw or record["quote"] in clean(raw, path) or \
            " ".join(record["quote"].split()) in " ".join(clean(raw, path).split()):
        return []
    return [f"finding {rid}: its quote is not word for word in {named}: {record['quote'][:80]!r}"]


def holds(text: str, quote: str) -> bool:
    """The quote is in the text word for word, a line break in either read as a space (a quote copied from wrapped
    Markdown, or written on one line from it)."""
    return quote in text or " ".join(quote.split()) in " ".join(text.split())


def placement(doc: dict, skill: str, folder: Path, inputs: list[dict]) -> list[str]:
    """IDs, evidence quotes in their files, finding quotes in the manuscript, proposals' before-texts in theirs."""
    out, seen = [], set()
    prefix = PREFIX.get(skill)
    records = [("finding", r) for r in doc["findings"]] + [("change", c) for c in doc.get("changes") or []]
    for kind, record in records:
        rid = str(record.get("id") or "")
        if rid in seen:
            out.append(f"{kind} {rid}: the id is used twice in this file")
        seen.add(rid)
        if prefix and rid and not rid.startswith(prefix):
            out.append(f"{kind} {rid}: ids of {skill} start with {prefix} ({prefix}-1, {prefix}-C1)")
        for item in record.get("evidence") or []:
            if URL.match(item["path"]):
                continue
            path = Path(item["path"]) if Path(item["path"]).is_absolute() else folder / item["path"]
            if not path.is_file():
                out.append(f"{kind} {rid}: its evidence file {item['path']} is not there")
            elif not holds(path.read_text(encoding="utf-8", errors="replace"), item["quote"]):
                out.append(f"{kind} {rid}: its evidence quote is not word for word in {item['path']}: "
                           f"{item['quote'][:80]!r}")
    if not inputs:
        return out
    for record in doc["findings"]:
        quote = record.get("quote")
        if not text(quote):
            continue
        rid = record.get("id")
        if len(quote.split()) < 3:
            out.append(f"finding {rid}: its quote has fewer than three words; quote enough to find the passage once")
        if text(record.get("quoted_in")):  # a reading of a text the run wrote (the corrected version): quoted from it
            out += quoted_in_problems(record, folder)
            continue
        if any(holds(t, quote) for i in inputs for t in i["marked"]):
            continue
        if any(holds(t, quote) for i in inputs for t in i["clean"]):
            out.append(f"finding {rid}: a revision mark sits inside its quote; shorten it to a stretch without one: "
                       f"{quote[:80]!r}")
        else:
            out.append(f"finding {rid}: its quote is not word for word in the manuscript: {quote[:80]!r}")
    names = {i["name"] for i in inputs}
    for change in doc.get("changes") or []:
        target = change.get("before") if change.get("before") is not None else change.get("anchor")
        if change.get("status") != "proposed" or not text(target):
            if change.get("status") == "proposed" and change.get("before") is None and not text(change.get("anchor")):
                out.append(f"change {change.get('id')}: an addition names no anchor, the passage it goes after")
            continue
        field = "before-text" if change.get("before") is not None else "anchor"
        named = change.get("document")
        if named and named not in names:  # the project's path for it (supplementary/x.md) names it as well
            named = input_named(named, [i.get("original") or i["name"] for i in inputs]) or named
        if named and named not in names:
            copy_of = next((i["name"] for i in inputs if i.get("copy") == named), None)
            out.append(f"change {change.get('id')}: document {named!r} is the run's copy of {copy_of!r}; name the file "
                       f"as the project does: \"document\": \"{copy_of}\"" if copy_of else
                       f"change {change.get('id')}: document {named!r} is not one of the run's inputs "
                       f"({', '.join(sorted(names))})")
            continue
        counts = {i["name"]: max(t.count(target) for t in i["clean"]) for i in inputs}
        holding = [name for name, count in counts.items() if count]
        main = inputs[0]["name"]
        where = named or main
        if counts.get(where, 0) == 1:
            continue
        if counts.get(where, 0) > 1:
            out.append(f"change {change.get('id')}: its {field} occurs {counts[where]} times in {where}; lengthen it "
                       f"until it occurs once")
        elif not named and holding:
            out.append(f"change {change.get('id')}: its {field} is in {holding[0]}, not the manuscript; add "
                       f"\"document\": \"{holding[0]}\"")
        else:
            out.append(f"change {change.get('id')}: its {field} is not word for word in {where} (copy it from the "
                       f"clean working copy): {target[:80]!r}")
    return out


ANSWERS = ("done", "proposed", "declined")
COMPREHENSION = re.compile(r"\bcomprehension\b", re.IGNORECASE)
CROWDED = 5  # comprehension findings in one section that make the section's problem major


def comprehension_problems(doc: Any) -> list[str]:
    """A reader who cannot follow a passage is not a style preference: at least minor, fixed without the authors'
    decision, and a section full of them is written for a narrower reader than the recorded audience."""
    out, by_section = [], {}
    for record in doc.get("findings") or []:
        if not COMPREHENSION.search(str(record.get("category") or "")):
            continue
        by_section.setdefault(str(record.get("section") or "Whole manuscript"), []).append(record)
        if record.get("severity") not in ("blocker", "major", "minor"):
            out.append(f"finding {record.get('id')}: a comprehension finding is at least minor (a reader of the "
                       f"recorded audience stops there), not {record.get('severity')!r}")
        if record.get("decision") is True and not text(record.get("action")):
            out.append(f"finding {record.get('id')}: a comprehension finding is fixed, not decided: give the action "
                       f"(define the term at first use, add the link, split the sentence) or a question")
    for section, records in by_section.items():
        if len(records) >= CROWDED and not any(r.get("severity") in ("blocker", "major") for r in records):
            out.append(f"section {section!r}: {len(records)} comprehension findings; make the section's own finding "
                       f"(\"written for a narrower reader than the recorded audience\") major")
    return out


def handoffs(run: Path) -> list[dict]:
    """Every finding a stage handed to another (`owner`), with the owner's answer when its newest findings.json
    has one (`answers`: {"id", "answer": done | proposed | declined, "why", "records"})."""
    docs: dict[str, dict] = {}
    for folder in sorted(run.glob("manuscript-*")):
        path = newest(folder) if folder.is_dir() else None
        try:
            docs[folder.name] = json.loads(path.read_text(encoding="utf-8")) if path else {}
        except (OSError, json.JSONDecodeError):
            docs[folder.name] = {}
    out = []
    for skill, doc in docs.items():
        for record in doc.get("findings") or [] if isinstance(doc, dict) else []:
            owner = record.get("owner") if isinstance(record, dict) else None
            if not text(owner) or owner == skill:  # a stage cannot hand a finding to itself (its own check says so)
                continue
            answers = docs.get(owner, {}).get("answers") or [] if isinstance(docs.get(owner), dict) else []
            answer = next((a for a in answers if isinstance(a, dict) and a.get("id") == record.get("id")
                           and a.get("from", skill) == skill), None)
            out.append({"id": record.get("id"), "from": skill, "owner": owner, "summary": record.get("summary", ""),
                        "answer": answer})
    return out


def handoff_problems(doc: Any, skill: str, folder: Path) -> list[str]:
    """This stage's hand-offs and answers: an owner that names a stage, answers that say what was done, and every
    finding handed to this stage by a stage already finished, answered."""
    out = []
    for record in doc.get("findings") or []:
        owner = record.get("owner")
        if owner is not None and (not text(owner) or owner not in PREFIX or owner == skill):
            out.append(f"finding {record.get('id')}: owner {owner!r} must name another stage (manuscript-story, ...)")
    for n, answer in enumerate(doc.get("answers") or []):
        if not isinstance(answer, dict) or not text(answer.get("id")) or answer.get("answer") not in ANSWERS:
            out.append(f"answers[{n}]: needs id and answer ({', '.join(ANSWERS)})")
        elif answer["answer"] == "declined" and not text(answer.get("why")):
            out.append(f"answers[{n}] ({answer['id']}): declined needs why")
    run = folder.parent
    if (run / "run.json").is_file():
        for handed in handoffs(run):
            if handed["owner"] == skill and handed["from"] != skill and not handed["answer"] \
                    and not any(isinstance(a, dict) and a.get("id") == handed["id"] for a in doc.get("answers") or []):
                out.append(f"{handed['from']} handed {handed['id']} to this stage ({handed['summary'][:80]!r}); answer it"
                           f" in answers: done, proposed (with the records) or declined (with why)")
    return out


# "Choose: a, or b", "Either a, or b": an action that holds the alternatives `options` should list
OFFERS = re.compile(r"(?:^|[.!?]\s+)(?:(?:choose|pick|decide)(?:\s+(?:between|among)\b|\s*:)|either\b[^.]*\bor\b)", re.I)
STAND_IN = re.compile(r"\[(?:AUTHORS|TODO|TO FILL|TBD)\b|\[\s*(?:\.\.\.|…)\s*\]", re.I)
TEXT_FIELDS = ("option", "section", "before", "after", "anchor", "unchanged", "now", "instead")


def option_text_problems(texts: Any, where: str, count: int | None, inputs: list[dict] | None = None) -> list[str]:
    """What the authors must see beside each option: the passage as it stands and as it would read, in full. COUNT is
    the number of options each of which needs at least one record; None for texts that belong to one option (a story
    direction's). INPUTS, as input_texts gives them, hold the passages quoted as they stand."""
    if not isinstance(texts, list) or not texts or not all(isinstance(t, dict) for t in texts):
        return [f"{where}: option_texts lists, for each option, the passage it changes: {{option: 1, section, before, "
                f"after}} with both texts in full ({{before, unchanged: true}} where it stays; {{now, instead}} for a "
                f"figure, a move or new work)"]
    out, covered = [], set()
    sources = [t for item in inputs or [] for key in ("marked", "clean") for t in item.get(key) or []]
    for n, one in enumerate(texts, 1):
        at = f"{where}: option_texts {n}"
        if unknown := [k for k in one if k not in TEXT_FIELDS]:
            out.append(f"{at}: unknown field {', '.join(unknown)}; it takes {', '.join(TEXT_FIELDS)}")
        if count is not None:
            number = one.get("option")
            if not isinstance(number, int) or isinstance(number, bool) or not 1 <= number <= count:
                out.append(f"{at}: option is the option's number, 1 to {count}")
            else:
                covered.add(number)
        if not text(one.get("section")):
            out.append(f"{at}: no section, so the authors cannot tell where the passage stands")
        before, after = text(one.get("before")), text(one.get("after"))
        shown = text(one.get("now")) and text(one.get("instead"))
        if (text(one.get("now")) or text(one.get("instead"))) and not shown:
            out.append(f"{at}: now and instead go together: what is shown now, and what would replace it")
        if one.get("unchanged") is True:
            if not before or after or shown:
                out.append(f"{at}: an option that changes no text quotes the passage it leaves in before, and has no after")
        elif not (before or after or shown):
            out.append(f"{at}: give before and after (after alone with an anchor for an addition, before alone for a "
                       f"deletion), before with unchanged: true, or now and instead")
        if before and after and " ".join(one["before"].split()) == " ".join(one["after"].split()):
            out.append(f"{at}: before and after are the same text; say unchanged: true and leave after out")
        if after and not before and not text(one.get("anchor")):
            out.append(f"{at}: an addition names its anchor, the verbatim passage it goes after")
        if before and text(one.get("anchor")):
            out.append(f"{at}: an anchor belongs only to an addition (no before)")
        if after and (STAND_IN.search(one["after"]) or (one["after"].rstrip().endswith(("...", "…"))
                                                        and not str(one.get("before") or "").rstrip().endswith(("...", "…")))):
            out.append(f"{at}: after is cut short or holds a stand-in; write the whole passage as it would read, or, "
                       f"where the text waits on new work, name it with now and instead")
        for field in ("before", "anchor"):
            if inputs and text(one.get(field)) and not any(holds(t, one[field]) for t in sources):
                out.append(f"{at}: its {field} is not word for word in the manuscript or another input of the run: "
                           f"{one[field][:80]!r}")
    if count is not None and (missing := [str(n) for n in range(1, count + 1) if n not in covered]):
        out.append(f"{where}: option {', '.join(missing)} {'has' if len(missing) == 1 else 'have'} no option_texts record; "
                   f"the authors choose from the texts, so give each option its own")
    return out


def option_problems(doc: Any, inputs: list[dict] | None = None) -> list[str]:
    """A decision's `options`: two to six different alternatives, each a sentence that stands alone, on a decision only,
    each with its `option_texts`; the Decisions pane and the To-do tab show each as its own choice."""
    out = []
    story = doc.get("story")
    for n, option in enumerate((story.get("options") if isinstance(story, dict) else None) or [], 1):
        if isinstance(option, dict):  # a direction the story stage offers is a choice between texts too
            out += option_text_problems(option.get("option_texts"), f"story option {n}", None, inputs)
    for record in doc.get("findings") or []:
        if "options" not in record:
            if "option_texts" in record:
                out.append(f"finding {record.get('id')}: option_texts belong to options; list the options too")
            elif record.get("decision") is True and OFFERS.search(str(record.get("action") or "")):
                out.append(f"finding {record.get('id')}: its action offers alternatives; list them in options, each "
                           f"with its option_texts, so the authors see the text each one gives")
            continue
        options, where = record["options"], f"finding {record.get('id')}"
        if not isinstance(options, list) or not all(text(o) for o in options):
            out.append(f"{where}: options is a list of sentences, one per alternative")
        elif record.get("decision") is not True:
            out.append(f"{where}: options belong to a decision (decision: true); a fix the evidence settles is the action")
        elif len(options) == 1 or len(options) > 6:
            out.append(f"{where}: options lists {len(options)}; give 2 to 6 alternatives, or put a single change in action")
        elif len({" ".join(o.split()).casefold() for o in options}) < len(options):
            out.append(f"{where}: options lists the same alternative twice")
        else:
            out += option_text_problems(record.get("option_texts"), where, len(options), inputs)
    return out


def problems(doc: Any, skill: str, folder: Path, inputs: list[dict]) -> list[str]:
    """Every problem in one stage's findings.json; the shape first, since nothing else can be read without it."""
    return fatal(doc) or (placement(doc, skill, folder, inputs) + comprehension_problems(doc) + option_problems(doc, inputs)
                          + handoff_problems(doc, skill, folder))


def newest(folder: Path) -> Path | None:
    found = [(int(m.group(1) or 1), p) for p in folder.glob("findings*.json") if (m := FINDINGS_FILE.fullmatch(p.name))]
    return max(found)[1] if found else None


QUOTED = re.compile(r"“([^“”]+)”|(?<![\w\"])\"([^\"\n]+)\"(?![\w\"])")
SUGGESTED = re.compile(r"\b(?:write|say|reword\w*|replace\w*|rename\w*|call|change|to|as|for example|such as|e\.g\.|"
                       r"add|suggested|wording|instead|title)\b[^.;“”\"]{0,40}$", re.IGNORECASE)


def _loose(value: str) -> str:
    """Text for finding a quotation: markup, case and end punctuation aside, so only its words can differ."""
    value = value.translate(str.maketrans("‘’“”–—−‐‑", "''\"\"-----"))
    return " ".join(re.sub(r"[*_`^~\\]", "", value).casefold().split()).strip(" .,;:!?")


def quotes_missing(report: str, sources: str) -> list[str]:
    """Each quotation of three words or more in a report that no source holds word for word, with the nearest passage;
    one that a source holds but for a capital, markup or a stop moved inside the marks is not listed, and one that
    reads as suggested wording is said to be so."""
    held = _loose(sources)
    words = held.split()
    out = []
    for m in QUOTED.finditer(report):
        quote = m.group(1) or m.group(2)
        parts = [p for p in (_loose(x) for x in re.split(r"\[?(?:\.\.\.|…)\]?", quote)) if p]
        if len(quote.split()) < 3 or all(p in held for p in parts):
            continue
        line = report.count("\n", 0, m.start()) + 1
        if SUGGESTED.search(report[max(0, m.start() - 60):m.start()]):
            out.append(f"line {line}: “{quote[:120]}” is in no source; it reads as suggested wording.")
            continue
        wanted = _loose(quote).split()
        near = ""
        for size in range(len(wanted) - 1, 2, -1):  # the longest run of the quote's words a source holds
            hit = next((" ".join(wanted[i:i + size]) for i in range(len(wanted) - size + 1)
                        if " ".join(wanted[i:i + size]) in held), None)
            if hit:
                at = len(held[:held.index(hit)].split())
                near = " Nearest passage: “" + " ".join(words[max(0, at - 6):at + size + 10]) + "”."
                break
        out.append(f"line {line}: “{quote[:120]}” is in no source word for word.{near}")
    return out


VENUES = Path(__file__).resolve().parents[2] / "manuscript-integrity-check" / "references" / "venues.yaml"


def quoted_elsewhere(run: Path | None) -> str:
    """What a report quotes besides the manuscript: the sources the run fetched, the passages its claims files copied
    from them, and the venue catalogue's words."""
    paths = [VENUES] if VENUES.is_file() else []
    if run is not None:
        stage = run / "manuscript-reference-check"
        paths += [p for p in sorted([*stage.glob("claims*.yaml"), *stage.glob("sources/**/*")])
                  if p.is_file() and p.suffix.lower() in (".txt", ".md", ".yaml", ".json")]
    return "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in paths)


def quotes(argv: list[str]) -> int:
    """stage_check.py quotes FILE --run RUN [--source FILE ...]: the quotations of any Markdown report that neither the
    run's inputs nor the sources given hold. Exit 1 while one is listed that is no suggested wording."""
    parser = argparse.ArgumentParser(prog="stage_check.py quotes", description=quotes.__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--source", type=Path, action="append", default=[],
                        help="A further text the report quotes: venue facts, a literature list, a referee's report")
    args = parser.parse_args(argv)
    if args.run is None and not args.source:
        parser.error("give --run, --source or both: the texts the quotations come from")
    try:
        texts = [path.read_text(encoding="utf-8") for path in args.source]
        if args.run is not None:
            data = json.loads((args.run / "run.json").read_text(encoding="utf-8"))
            texts += [t for i in input_texts(args.run, data) for t in (*i["clean"], *i["marked"])]
        found = quotes_missing(args.file.read_text(encoding="utf-8"), "\n".join([*texts, quoted_elsewhere(args.run)]))
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 2
    print("\n".join(found) if found else f"Every quotation of {args.file.name} is in its sources.")
    return 1 if any("suggested wording" not in x for x in found) else 0


def main(argv: list[str] | None = None) -> int:
    given = sys.argv[1:] if argv is None else argv
    if given[:1] == ["quotes"]:
        return quotes(given[1:])
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("run", type=Path)
    parser.add_argument("--skill")
    parser.add_argument("--file", type=Path, help="default: the stage's newest findings.json")
    parser.add_argument("--handoffs", action="store_true", help="list every finding handed on and not answered")
    args = parser.parse_args(argv)
    if args.handoffs:
        open_ = [h for h in handoffs(args.run.resolve()) if not h["answer"]]
        for h in open_:
            print(f"{h['from']} handed {h['id']} to {h['owner']}, not answered: {h['summary']}")
        print(f"{len(open_)} hand-off(s) not answered." if open_ else "Every hand-off is answered.")
        return 1 if open_ else 0
    if not args.skill:
        parser.error("--skill is required (or --handoffs)")
    run, folder = args.run.resolve(), args.run.resolve() / args.skill
    path = args.file or newest(folder)
    if path is None or not path.is_file():
        print(f"No findings.json in {folder}.", file=sys.stderr)
        return 2
    data = json.loads((run / "run.json").read_text(encoding="utf-8"))
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"{path.name}: not valid JSON ({exc})")
        return 1
    found = problems(doc, args.skill, path.parent, input_texts(run, data))
    for line in found:
        print(f"{path.name}: {line}")
    print(f"{len(found)} problem(s) in {path.name}" if found else f"{path.name} meets the stage-findings contract.")
    return 1 if found else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):  # UTF-8 on every platform, a Windows console included
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
