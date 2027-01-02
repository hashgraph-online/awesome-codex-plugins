# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6"]
# ///
"""A stage's findings written once: its report's list of findings and its findings.json from one items file.

    uv run --script stage_findings.py ITEMS.yaml [MORE.yaml ...] --run RUN --skill SKILL --paper PAPER.md \\
        [--head HEAD.md] [--tail TAIL.md] [--heading "## Part 2: what to fix, in order"] [--supplement SUPP.md ...]
    uv run --script stage_findings.py check ITEMS.yaml [MORE.yaml ...] --run RUN --skill SKILL --paper PAPER.md
    uv run --script stage_findings.py add ITEMS.yaml --skill SKILL --paper PAPER.md --id PR-1 --summary "..." \\
        --detail "..." --action "..." --quote "verbatim words" --severity major --stage now \\
        [--category ...] [--section ...] [--looked-in WHERE ...] [--decision --option A --option B] [--merge EV-1] \\
        [--owner manuscript-integrity-check] [--confidence ...]
    uv run --script stage_findings.py answer [ANSWERS.yaml] --run RUN --skill SKILL \
        [--id PR-8 --answer done|proposed|declined [--from manuscript-peer-review] [--record IC-2 ...] [--why "..."]]

`check` runs every refusal the write runs (quotes, before-texts, proposals, dismissed and unchecked items, the
report's evidence) on items files written whole, and writes nothing: exit 0 with the files it would write, or 1 with
every problem at once.

`answer` answers the findings other stages handed to SKILL (`owner: SKILL`) once SKILL has written its findings:
it copies the stage's newest findings.json to the next one (findings.2.json, ...) with the answers added to its
`answers` list, as stage_check.py and `runs.py finish` read them. The answers come from the flags (one) or from an
items file's `answers:` list (`{id, from, answer, records, why}`; `from` may be left out when one stage handed that
id). An answer to an id nobody handed to SKILL, an answer outside done/proposed/declined, or a declined one with no
why is refused, and nothing is written. A stage still writing its findings puts the same `answers:` list in its
items file instead.

`add` appends one finding to ITEMS.yaml (creating it) and checks that finding at once, before it is written: the
id's prefix (the stage's, with --skill) and that it is new to the file, the summary, detail and action, severity
and stage on their scales, the quote word for word in --paper, a --supplement or, with --run, any of the run's text
inputs (at least three words, no revision mark inside) or
--looked-in for an absence, options only on a decision. A long list is many short commands, each refused on the
spot, instead of one long file found wrong at the end. Exit 1 when the finding is refused (nothing written).

Write a long list as several files of about ten findings each (items-1.yaml, items-2.yaml, ...): one file written
in a single tool call can run past what an agent may write at once. The files are read in order and joined: their
findings, dismissed and not_checked lists one after another, and the first file's intro.

The stage-findings contract (../references/stage-findings.md) asks for every finding twice, in the report's prose
and in findings.json, with each record's evidence quoted verbatim from that prose. Here the stage writes
ITEMS.yaml once, so no coordinator writes a generator of its own to keep the two in step:

    intro: "One paragraph under the heading (optional)."
    findings:
      - id: PR-1                        # the stage's prefix
        summary: "The problem, at most fifteen words."
        detail: "What is wrong and why it matters."
        action: "The smallest change that fixes it."
        quote: "verbatim from the manuscript"      # or null with looked_in
        category: Claims and evidence
        section: Results
        severity: major                  # blocker | major | minor | info | unknown
        stage: now                       # now | writing | journal | final
        confidence: confirmed            # default
        decision: true
        options: ["one instruction", "another"]
        merges: [EV-1, SK-9]             # peer review: the referee concerns it joins, appended to detail
        owner: manuscript-integrity-check  # handed to another stage: listed under "Also found, belongs to other checks"
    dismissed: [{summary: ..., why: ...}]
    not_checked: [{check: ..., why: ..., leaves_open: ...}]
    answers: [{id: PR-8, from: manuscript-peer-review, answer: done, records: [IC-2], why: ...}]  # hand-offs to it
    changes: []                          # proposals, as the contract writes them
    story: {...}                         # a stage object the dashboard reads (story, figures, coauthors,
                                         # argument_map), copied into findings.json as it is; or --object NAME=FILE

Each finding's line in the report gives its summary, its severity, the quote as the manuscript reads it (or, for an
absence, where the stage looked), the detail and the action. It writes RUN/SKILL/stage-report.md (HEAD, the heading,
the findings by stage: the science and the evidence, then
the writing, then what waits on the journal, then those another check takes, then what waits until submission; what
was set aside and what was not checked; TAIL) and RUN/SKILL/findings.json, each record's evidence the report's line that
states it. When either file exists the next attempt is written (stage-report.2.md with findings.2.json), never over
a registered file. Evidence in the items file that cites the stage's report as stage-report.md (a proposal's
reason, a finding's further evidence) cites the report this call writes, whichever attempt it is, and its quote is
checked in that report as drafted. Before writing anything it refuses an id without the stage's prefix or twice, a quote not in
the manuscript or a supplement (revision marks stripped), options on no decision, a stage or severity outside the scale, and then
runs stage_check.py's own refusals on the drafted records and report (what `runs.py finish` would refuse: a quote
under three words or not word for word in the run's inputs, a comprehension finding below minor, a finding handed to
this stage with no answer, an owner that names no stage, ...), printing each problem.

Exit codes: 0 written; 1 refused (each problem printed); 2 usage error.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

STAGE_CHECK = Path(__file__).resolve().parent / "stage_check.py"
STAGES = {"now": "Fix now: the science and the evidence", "writing": "Then the writing",
          "journal": "Once you have chosen the journal", "final": "Before submission, once the code is final"}
SEVERITY = {"blocker": "Blocker", "major": "Major", "minor": "Minor", "info": "Optional", "unknown": "Could not be checked"}
STAGE_OBJECTS = ("story", "figures", "coauthors", "argument_map")  # read by the dashboard beside the findings
RECORD_FIELDS = ("id", "category", "section", "quote", "quoted_in", "looked_in", "summary", "detail", "action",
                 "severity", "stage", "confidence", "decision", "options", "option_texts", "owner")


def stage_check() -> Any:
    spec = importlib.util.spec_from_file_location("stage_findings_check", STAGE_CHECK)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["stage_findings_check"] = module
    spec.loader.exec_module(module)
    return module


def problems_of(items: dict[str, Any], skill: str, paper_text: str) -> list[str]:
    check = stage_check()
    prefix = check.PREFIX.get(skill)
    out: list[str] = []
    if prefix is None:
        return [f"{skill} writes no findings, or is no skill of the plugin."]
    findings = items.get("findings")
    if not isinstance(findings, list):
        return ["The items file needs a `findings` list (an empty list is valid)."]
    seen: set[str] = set()
    for n, f in enumerate(findings, 1):
        if not isinstance(f, dict):
            out.append(f"finding {n} is not a mapping")
            continue
        fid = str(f.get("id") or "")
        where = f"finding {fid or n}"
        if not fid.startswith(f"{prefix}-"):
            out.append(f"{where}: its id needs the prefix {prefix}-")
        if fid in seen:
            out.append(f"{where}: the id is used twice")
        seen.add(fid)
        for field in ("summary", "detail", "action"):
            if not str(f.get(field) or "").strip():
                out.append(f"{where}: no {field}")
        if f.get("severity") not in SEVERITY:
            out.append(f"{where}: severity is one of {', '.join(SEVERITY)}")
        if f.get("stage", "now") not in STAGES:
            out.append(f"{where}: stage is one of {', '.join(STAGES)}")
        quote = f.get("quote")
        if quote is None:
            if not f.get("looked_in"):
                out.append(f"{where}: an absence (quote: null) says in looked_in where the stage searched")
        elif f.get("quoted_in"):
            pass  # quoted from a text the run wrote; stage_check reads it there
        elif " ".join(str(quote).split()) not in " ".join(paper_text.split()):
            out.append(f"{where}: the quote is not in the manuscript or a supplement the run holds (--supplement "
                       f"names another): “{str(quote)[:80]}”")
        if f.get("options") and not f.get("decision"):
            out.append(f"{where}: options belong only to a decision (decision: true)")
        if f.get("options") is not None and (not isinstance(f["options"], list) or not 2 <= len(f["options"]) <= 6):
            out.append(f"{where}: options are two to six alternatives")
    return out


SEPARATOR = "\n\x00\n"  # no quote runs from one file into the next


def quotable(paper: Path, raw: str, supplements: list[Path], inputs: list[dict] | None = None) -> str:
    """The clean texts a finding may quote: the manuscript, each --supplement, and every text input of the run
    (its supplements), as the run took it and as it is now."""
    check = stage_check()
    texts = [check.clean(raw, paper)]
    for path in supplements:
        texts.append(check.clean(path.read_text(encoding="utf-8"), path))
    for item in inputs or []:
        texts += [t for t in item.get("clean") or [] if isinstance(t, str)]
    return SEPARATOR.join(texts)


def paper_inputs(path: Path, raw: str) -> list[dict]:
    """The manuscript as stage_check reads a run's inputs, for a check without the run's own record of them."""
    check = stage_check()
    return [{"name": path.name, "original": path.as_posix(), "copy": path.name, "marked": [raw],
             "clean": [check.clean(raw, path)]}]


def run_inputs(run: Path, paper: Path, raw: str) -> list[dict]:
    """The run's inputs as stage_check reads them when the run has a run.json, else the --paper text."""
    check = stage_check()
    record = run / "run.json"
    if record.is_file():
        try:
            found = check.input_texts(run, json.loads(record.read_text(encoding="utf-8")))
        except (OSError, ValueError, KeyError):
            found = []
        if found:
            return found
    return paper_inputs(paper, raw)


def drafted_problems(items: dict[str, Any], skill: str, folder: Path, report_name: str, report_text: str,
                     inputs: list[dict], earlier: list[str]) -> list[str]:
    """stage_check.py's refusals on the records and report as they would be written, before anything is: the
    report's own evidence read from the drafted report, every other check as `runs.py finish` runs it."""
    import tempfile
    check = stage_check()
    doc = records(items, skill, report_name)
    with tempfile.TemporaryDirectory() as tmp:
        drafted = Path(tmp) / report_name
        drafted.write_text(report_text, encoding="utf-8")
        for record in [*doc["findings"], *(doc.get("changes") or [])]:
            for item in record.get("evidence") if isinstance(record, dict) and isinstance(record.get("evidence"), list) else []:
                if isinstance(item, dict) and item.get("path") == report_name:
                    item["path"] = str(drafted)
        found = check.problems(doc, skill, folder, inputs)
    # A quote problems_of already named is not said twice.
    named = {line.split(":", 1)[0].removeprefix("finding ") for line in earlier if "quote" in line}
    return [line for line in found
            if not (line.startswith("finding ") and "its quote is not word for word" in line
                    and line.split(":", 1)[0].removeprefix("finding ") in named)]


def _detail(f: dict[str, Any]) -> str:
    detail = str(f.get("detail") or "").strip()
    merges = [str(m) for m in f.get("merges") or []]
    return f"{detail} ({', '.join(merges)})" if merges else detail


def _where(f: dict[str, Any]) -> str:
    """The finding's passage as the manuscript has it, or for an absence where the stage looked, so the report
    quotes it and nobody types it twice."""
    quote = " ".join(str(f.get("quote") or "").split())
    section = " ".join(str(f.get("section") or "").split())
    at = f" ({section})" if section else ""
    if quote:
        stop = "" if quote[-1] in ".?!" and not at else "."
        return f"The manuscript reads “{quote}”{at}{stop} "
    if section and not f.get("looked_in"):
        return f"In {section}. "
    looked = [str(x).strip() for x in f.get("looked_in") or [] if str(x).strip()]
    return f"Looked for in: {'; '.join(looked)}. " if looked else ""


def _passage(one: dict[str, Any]) -> str:
    """One passage an option changes, as the report shows it: where, its text now and as it would read."""
    def said(key: str) -> str:
        return " ".join(str(one.get(key) or "").split())
    where = said("section")
    if one.get("unchanged"):
        return f"{where}, no text changes: “{said('before')}”"
    parts = [f"shown now: {said('now')}; instead: {said('instead')}"] if said("now") else []
    if said("before"):
        parts.append(f"now: “{said('before')}”")
    if said("after"):
        parts.append((f"added after “{said('anchor')}”" if not said("before") else "it would read") + f": “{said('after')}”")
    elif said("before") and not said("now"):
        parts.append("this text would go")
    return f"{where}, {'; '.join(parts)}"


def _line(f: dict[str, Any], bullet: str) -> list[str]:
    text = (f"{bullet} **{f['summary'].strip()}** ({SEVERITY[f['severity']]}{'; your choice' if f.get('decision') else ''}) {_where(f)}{_detail(f)} "
            f"{str(f.get('action') or '').strip()}")  # a missing action is refused with the rest, never a crash
    if f.get("owner"):
        text += f" ({f['owner']} takes it.)"
    lines = [text]
    for k, option in enumerate(f.get("options") or [], 1):
        lines.append(f"   {k}. {option}")
        lines += [f"      - {_passage(t)}" for t in f.get("option_texts") or [] if isinstance(t, dict) and t.get("option") == k]
    return lines


def report(items: dict[str, Any], head: str, tail: str, heading: str) -> str:
    findings = items.get("findings") or []
    own = [f for f in findings if not f.get("owner")]
    out = [head.rstrip(), ""] if head.strip() else []
    out += [heading, ""]
    if items.get("intro"):
        out += [str(items["intro"]).strip(), ""]
    if not findings:
        out += ["Nothing found that needs a change.", ""]
    n = 0
    others = [f for f in findings if f.get("owner")]
    # The order of the author priorities and of the peer review's Part 2: the end stage after the other checks.
    for stage in ("now", "writing", "journal", "others", "final"):
        if stage == "others":
            if others:
                out += ["### Also found, belongs to other checks", ""]
                for f in others:
                    out += _line(f, "-")
                out.append("")
            continue
        group = [f for f in own if f.get("stage", "now") == stage]
        if not group:
            continue
        out += [f"### {STAGES[stage]}", ""]
        for f in group:
            n += 1
            out += _line(f, f"{n}.")
        out.append("")
    if items.get("dismissed"):
        out += ["### Looked at and set aside", ""]
        out += [f"- {d['summary']}: {d.get('why', '')}".rstrip(": ") for d in items["dismissed"]]
        out.append("")
    if items.get("not_checked"):
        out += ["### Not checked", ""]
        for c in items["not_checked"]:
            leaves = f" It leaves open: {c['leaves_open']}" if c.get("leaves_open") else ""
            why = str(c["why"]).rstrip()
            out.append(f"- {c['check']}: {why}{'' if why.endswith(('.', '!', '?')) else '.'}{leaves}")
        out.append("")
    if tail.strip():
        out += [tail.strip(), ""]
    return "\n".join(out).rstrip("\n") + "\n"


REPORT_FILE = re.compile(r"stage-report(?:\.\d+)?\.md")


def _to_report(evidence: Any, report_name: str) -> Any:
    """Evidence that cites the stage's report by its plain name (stage-report.md, as the briefs say) cites the
    report this call writes, whichever attempt that is: the report does not exist until this call writes it."""
    if not isinstance(evidence, list):
        return evidence
    return [{**item, "path": report_name} if isinstance(item, dict) and REPORT_FILE.fullmatch(str(item.get("path") or ""))
            else item for item in evidence]


def records(items: dict[str, Any], skill: str, report_name: str) -> dict[str, Any]:
    doc: dict[str, Any] = {"skill": skill, "findings": []}
    for f in items.get("findings") or []:
        record = {k: f[k] for k in RECORD_FIELDS if f.get(k) is not None}
        record.setdefault("quote", None)
        record.setdefault("stage", "now")
        record.setdefault("confidence", "confirmed")
        record.setdefault("decision", False)
        record["detail"] = _detail(f)
        record["evidence"] = [{"path": report_name, "quote": f["summary"].strip()},
                              *_to_report(f.get("evidence") or [], report_name)]
        doc["findings"].append(record)
    for key in ("changes", "dismissed", "not_checked", "answers", *STAGE_OBJECTS):
        if items.get(key) is not None:
            doc[key] = items[key]
    doc["changes"] = [{**c, "evidence": _to_report(c["evidence"], report_name)}
                      if isinstance(c, dict) and "evidence" in c else c for c in doc.get("changes") or []]
    doc.setdefault("changes", [])
    return doc


def free_attempt(folder: Path) -> str:
    """'' for the first attempt, '.2', '.3' ... while either file of that attempt exists."""
    n = 1
    while True:
        suffix = "" if n == 1 else f".{n}"
        if not (folder / f"stage-report{suffix}.md").exists() and not (folder / f"findings{suffix}.json").exists():
            return suffix
        n += 1


def joined(parts: list[dict]) -> dict:
    """Several items files as one: the lists one after another, the first intro given."""
    out: dict = {}
    for part in parts:
        for key, value in part.items():
            if isinstance(value, list):
                out.setdefault(key, []).extend(value)
            else:
                out.setdefault(key, value)
    return out


def add(argv: list[str]) -> int:
    """`add ITEMS.yaml --id ... ...`: one finding appended to the items file, checked first."""
    ap = argparse.ArgumentParser(prog="stage_findings.py add", description="Append one finding to an items file, "
                                 "checked before it is written")
    ap.add_argument("items", type=Path)
    ap.add_argument("--paper", type=Path, required=True, help="The manuscript the quote comes from")
    ap.add_argument("--supplement", type=Path, action="append", default=[],
                    help="A supplement the quote may come from instead (repeatable)")
    ap.add_argument("--run", type=Path, help="The run: its text inputs (the supplements) may be quoted too")
    ap.add_argument("--skill", help="The stage; its prefix is checked (default: any stage's prefix)")
    ap.add_argument("--id", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--detail", required=True)
    ap.add_argument("--action", required=True)
    ap.add_argument("--quote", help="Verbatim from the manuscript; leave out for an absence and give --looked-in")
    ap.add_argument("--looked-in", action="append", dest="looked_in", help="Where the stage searched (repeatable)")
    ap.add_argument("--severity", required=True, choices=list(SEVERITY))
    ap.add_argument("--stage", default="now", choices=list(STAGES))
    ap.add_argument("--category")
    ap.add_argument("--section")
    ap.add_argument("--confidence")
    ap.add_argument("--decision", action="store_true")
    ap.add_argument("--option", action="append", dest="options", help="An alternative of a decision (repeatable)")
    ap.add_argument("--option-texts", type=Path, dest="option_texts", help="A YAML or JSON list with each option's "
                    "passage as it stands and as it would read ({option: 1, section, before, after}; stage-findings.md)")
    ap.add_argument("--merge", action="append", dest="merges", help="A referee concern it joins (repeatable)")
    ap.add_argument("--owner", help="The stage it is handed to")
    args = ap.parse_args(argv)
    check = stage_check()
    try:
        items = (yaml.safe_load(args.items.read_text(encoding="utf-8")) or {}) if args.items.exists() else {}
        raw = args.paper.read_text(encoding="utf-8")
        inputs = run_inputs(args.run, args.paper, raw) if args.run else paper_inputs(args.paper, raw)
        inputs += [i for path in args.supplement for i in paper_inputs(path, path.read_text(encoding="utf-8"))]
        texts = quotable(args.paper, raw, [], inputs)
        option_texts = yaml.safe_load(args.option_texts.read_text(encoding="utf-8")) if args.option_texts else None
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
        print(exc, file=sys.stderr)
        return 2
    if not isinstance(items, dict) or not isinstance(items.setdefault("findings", []), list):
        print(f"{args.items}: not an items file (a mapping with a `findings` list)", file=sys.stderr)
        return 2
    finding: dict[str, Any] = {"id": args.id, "summary": args.summary, "detail": args.detail, "action": args.action,
                               "quote": args.quote, "severity": args.severity, "stage": args.stage}
    for key in ("looked_in", "category", "section", "confidence", "options", "merges", "owner"):
        if getattr(args, key):
            finding[key] = getattr(args, key)
    if args.decision:
        finding["decision"] = True
    if option_texts is not None:
        finding["option_texts"] = option_texts
    problems: list[str] = []
    prefixes = sorted(set(check.PREFIX.values()))
    prefix = args.id.split("-", 1)[0]
    skill = args.skill or next((k for k, v in check.PREFIX.items() if v == prefix), None)
    if args.skill and args.skill not in check.PREFIX:
        problems.append(f"{args.skill} writes no findings, or is no skill of the plugin.")
    elif skill is None:
        problems.append(f"finding {args.id}: its id needs a stage's prefix ({', '.join(prefixes)}), then a hyphen")
    others = [str(f.get("id")) for f in items["findings"] if isinstance(f, dict)]
    if others and skill and not others[0].startswith(f"{check.PREFIX[skill]}-"):
        problems.append(f"finding {args.id}: the file's findings start with {others[0].split('-', 1)[0]}-, another "
                        f"stage's prefix")
    if skill in check.PREFIX:
        problems += problems_of({"findings": [finding]}, skill, texts)
        if args.id in others:
            problems.append(f"finding {args.id}: the id is already in {args.items.name}")
        doc = {"findings": [{k: v for k, v in finding.items() if v is not None}]}  # its evidence is written later
        earlier = list(problems)
        problems += [line for line in check.placement(doc, skill, args.items.parent, inputs)
                     + check.comprehension_problems(doc) + check.option_problems(doc, inputs)
                     if not (line.startswith(f"finding {args.id}: its quote is not word for word")
                             and any("quote" in e for e in earlier))]
        if args.owner and (args.owner not in check.PREFIX or args.owner == skill):
            problems.append(f"finding {args.id}: owner {args.owner!r} must name another stage (manuscript-story, ...)")
    if problems:
        print("\n".join(dict.fromkeys(problems)))
        return 1
    items["findings"].append(finding)
    args.items.parent.mkdir(parents=True, exist_ok=True)
    args.items.write_text(yaml.safe_dump(items, sort_keys=False, allow_unicode=True, width=120), encoding="utf-8")
    print(json.dumps({"items": str(args.items), "added": args.id, "findings": len(items["findings"])}, ensure_ascii=False))
    return 0


def _reused(run: Path, skill: str) -> str | None:
    """The reason (the reused source) the run records for a stage it marked reused, else None."""
    try:
        entry = json.loads((run / "run.json").read_text(encoding="utf-8")).get("skills", {}).get(skill) or {}
    except (OSError, ValueError):
        return None
    return (entry.get("reason") or "reused from an earlier run") if entry.get("status") == "reused" else None


def answer(argv: list[str]) -> int:
    """`answer [ANSWERS.yaml] --run RUN --skill SKILL [--id ... --answer ...]`: hand-off answers written into the
    stage's next findings.json, beside its findings as they stand."""
    ap = argparse.ArgumentParser(prog="stage_findings.py answer", description="Answer the findings handed to a "
                                 "stage that has already written its findings")
    ap.add_argument("items", type=Path, nargs="*", help="Items files whose `answers:` lists are written")
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--skill", required=True, help="The stage that answers (the hand-offs' owner)")
    ap.add_argument("--id", help="The finding handed to this stage")
    ap.add_argument("--from", dest="source", help="The stage that handed it (default: the one that did)")
    ap.add_argument("--answer", choices=["done", "proposed", "declined"])
    ap.add_argument("--record", action="append", dest="records", help="This stage's record that carries it (repeatable)")
    ap.add_argument("--why")
    args = ap.parse_args(argv)
    check = stage_check()
    folder = args.run / args.skill
    current = check.newest(folder) if folder.is_dir() else None
    reused = _reused(args.run, args.skill)
    if current is None and reused is None:
        print(f"{args.skill} has written no findings.json in {args.run}: put the answers in its items file "
              f"(`answers:`) when it writes them.", file=sys.stderr)
        return 2
    try:
        # A stage reused from an earlier run has no findings here: its answers go into a findings.json of its own
        # in this run, with no findings, that names the reused source.
        doc = (json.loads(current.read_text(encoding="utf-8")) if current is not None else
               {"skill": args.skill, "findings": [], "reused_from": reused})
        given: list[Any] = []
        for path in args.items:
            loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            given += loaded.get("answers") or [] if isinstance(loaded, dict) else []
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(exc, file=sys.stderr)
        return 2
    if args.id or args.answer:
        if not (args.id and args.answer):
            print("--id and --answer go together", file=sys.stderr)
            return 2
        given.append({"id": args.id, "from": args.source, "answer": args.answer, "records": args.records,
                      "why": args.why})
    if not given:
        print("No answer given: pass --id and --answer, or an items file with an `answers:` list.", file=sys.stderr)
        return 2
    handed = [h for h in check.handoffs(args.run) if h["owner"] == args.skill and h["from"] != args.skill]
    # an answer's records are this stage's findings or its proposals (RP-C1), whichever carries the answer
    own = {str(r.get("id")) for key in ("findings", "changes") for r in doc.get(key) or [] if isinstance(r, dict)}
    problems: list[str] = []
    answers = [a for a in doc.get("answers") or [] if isinstance(a, dict)]
    for n, item in enumerate(given, 1):
        if not isinstance(item, dict):
            problems.append(f"answer {n} is not a mapping")
            continue
        item = {k: v for k, v in item.items() if v not in (None, "", [])}
        fid, source = str(item.get("id") or ""), item.get("from")
        sources = sorted({h["from"] for h in handed if h["id"] == fid})
        if not sources:
            problems.append(f"answer {fid or n}: no stage handed {fid or 'this id'} to {args.skill}"
                            + (f" (handed to it: {', '.join(sorted({h['id'] for h in handed}))})" if handed else ""))
            continue
        if source is None:
            if len(sources) > 1:
                problems.append(f"answer {fid}: {', '.join(sources)} each handed {fid}; say which in from")
                continue
            item["from"] = sources[0]
        elif source not in sources:
            problems.append(f"answer {fid}: {source} did not hand it to {args.skill} ({', '.join(sources)} did)")
            continue
        for record in item.get("records") or []:
            if str(record) not in own:
                problems.append(f"answer {fid}: {record} is no finding or proposal of {args.skill}'s "
                                f"{current.name if current else 'findings'}")
        ordered = {k: item[k] for k in ("id", "from", "answer", "records", "why") if k in item}
        ordered.update({k: v for k, v in item.items() if k not in ordered})
        answers = [a for a in answers if not (a.get("id") == fid and a.get("from", item["from"]) == item["from"])]
        answers.append(ordered)
    doc["answers"] = answers
    problems += [line for line in check.handoff_problems(doc, args.skill, folder) if line.startswith("answers[")]
    if problems:
        print("\n".join(dict.fromkeys(problems)))
        return 1
    if current is None:
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / "findings.json"
    else:
        m = check.FINDINGS_FILE.fullmatch(current.name)
        target = folder / f"findings.{int(m.group(1) or 1) + 1}.json"
    target.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    still = [f"{h['from']} handed {h['id']}" for h in handed
             if not any(a.get("id") == h["id"] and a.get("from") == h["from"] for a in answers)]
    print(json.dumps({"findings": str(target), "from": current.name if current else "reused stage", "answers": len(answers), "not_answered": still,
                      "check": f"uv run --script {STAGE_CHECK} {args.run} --skill {args.skill} --file {target}"},
                     indent=2, ensure_ascii=False))
    return 0


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # UTF-8 on every platform, a Windows console included
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "add":
        return add(argv[1:])
    if argv and argv[0] == "answer":
        return answer(argv[1:])
    dry = bool(argv) and argv[0] == "check"  # every refusal, nothing written
    if dry:
        argv = argv[1:]
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("items", type=Path, nargs="+")
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--skill", required=True)
    ap.add_argument("--paper", type=Path, required=True, help="The manuscript the quotes come from")
    ap.add_argument("--head", type=Path, help="The report's text before the findings")
    ap.add_argument("--tail", type=Path, help="The report's text after them")
    ap.add_argument("--heading", default="## What to fix, in order")
    ap.add_argument("--supplement", type=Path, action="append", default=[],
                    help="A supplement findings may quote, when the run does not hold it as an input (repeatable)")
    ap.add_argument("--object", action="append", default=[], metavar="NAME=FILE",
                    help=f"A stage object the dashboard reads ({', '.join(STAGE_OBJECTS)}) from a JSON or YAML file, "
                         "written into findings.json as it is (repeatable)")
    args = ap.parse_args(argv)
    try:
        items = joined([yaml.safe_load(path.read_text(encoding="utf-8")) or {} for path in args.items])
        for given in args.object:
            name, sep, file = given.partition("=")
            if not sep or name not in STAGE_OBJECTS:
                print(f"--object takes NAME=FILE, NAME one of {', '.join(STAGE_OBJECTS)}: {given!r}", file=sys.stderr)
                return 2
            if name in items:
                print(f"{name} is given twice: in an items file and with --object", file=sys.stderr)
                return 2
            items[name] = yaml.safe_load(Path(file).read_text(encoding="utf-8"))  # YAML reads JSON too
        if bad := [n for n in STAGE_OBJECTS if n in items and not isinstance(items[n], (dict, list))]:
            print(f"{', '.join(bad)}: a stage object is a mapping or a list", file=sys.stderr)
            return 2
        paper = args.paper.read_text(encoding="utf-8")
        head = args.head.read_text(encoding="utf-8") if args.head else ""
        tail = args.tail.read_text(encoding="utf-8") if args.tail else ""
    except (OSError, yaml.YAMLError) as exc:
        print(exc, file=sys.stderr)
        return 2
    raw = paper
    try:
        inputs = run_inputs(args.run, args.paper, raw)
        texts = quotable(args.paper, raw, args.supplement, inputs)
    except (OSError, UnicodeDecodeError) as exc:
        print(exc, file=sys.stderr)
        return 2
    found = problems_of(items, args.skill, texts)
    held = "\n".join([texts, stage_check().quoted_elsewhere(args.run)]) if head or tail else ""
    for given, part in ((args.head, head), (args.tail, tail)):  # a report's hand-written parts: listed, never refused
        for line in stage_check().quotes_missing(part, held) if given else []:
            print(f"{given.name}: {line}", file=sys.stderr)
    folder = args.run / args.skill
    suffix = free_attempt(folder) if folder.is_dir() else ""
    report_path, findings_path = folder / f"stage-report{suffix}.md", folder / f"findings{suffix}.json"
    buildable = stage_check().PREFIX.get(args.skill) and isinstance(items.get("findings"), list) and all(
        isinstance(f, dict) and str(f.get("summary") or "").strip() and f.get("severity") in SEVERITY
        for f in items["findings"])
    if buildable:
        text = report(items, head, tail, args.heading)
        supplements = [i for path in args.supplement
                       for i in paper_inputs(path, path.read_text(encoding="utf-8"))
                       if not any(Path(x.get("original") or "").name == path.name for x in inputs)]
        found += drafted_problems(items, args.skill, folder, report_path.name, text, [*inputs, *supplements], found)
    if found:
        print("\n".join(dict.fromkeys(found)))
        return 1
    if dry:
        print(json.dumps({"checked": [str(p) for p in args.items], "problems": 0,
                          "would_write": [str(report_path), str(findings_path)], "note": "nothing was written"},
                         indent=2, ensure_ascii=False))
        return 0
    folder.mkdir(parents=True, exist_ok=True)
    report_path.write_text(text, encoding="utf-8")
    doc = records(items, args.skill, report_path.name)
    findings_path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"report": str(report_path), "findings": str(findings_path), "records": len(doc["findings"]),
                      "check": f"uv run --script {STAGE_CHECK} {args.run} --skill {args.skill} --file {findings_path}"},
                     indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
