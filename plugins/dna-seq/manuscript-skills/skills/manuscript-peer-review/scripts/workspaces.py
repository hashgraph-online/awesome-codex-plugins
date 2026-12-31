# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12", "pillow>=10", "pymupdf>=1.24,<2", "pyyaml>=6"]  # figures.py's; yaml for adjudicate
# ///
"""Build the referees' and the defender's workspaces for a simulated review, and fill in each seat's brief.

    uv run --script workspaces.py seats WORK --paper PAPER.md --supplement SUPPLEMENT.md --files SUPPLEMENTARY_DIR \\
        --venue WORK/venue.md --journal "iScience=Research Article" --journal "JAMIA Open=Application Note" \\
        --design "software-tool (main), database-resource" \\
        --seat software-methods --seat skeptic --seat practitioner --literature practitioner=WORK/literature.md \\
        --remit software-methods=@REMIT.md --module software-methods=software-and-methods \\
        --module skeptic=genomics,human-data-and-clinical
    uv run --script workspaces.py defender WORK --paper PAPER.md --supplement SUPPLEMENT.md \\
        --files SUPPLEMENTARY_DIR --findings WORK/findings.merged.json [--drop "CH-8=why it went no further"]
    uv run --script workspaces.py merge WORK evidence-statistics skeptic champion
    uv run --script workspaces.py adjudicate WORK --draft-decisions DECISIONS.yaml   # a decisions file to edit
    uv run --script workspaces.py adjudicate WORK --decisions DECISIONS.yaml [--replace]
    uv run --script workspaces.py literature WORK/literature.md --paper PAPER.md --query "QUERY" [--query ...] \\
        [--since YEAR] [--until YEAR|DATE] [--per-query 15]

WORK is this skill's folder in the run (RUN/manuscript-peer-review). Both commands put in a workspace only what
SKILL.md (step 3) and adjudication.md (the defence pass) allow:

- `manuscript.md` (`.tex`, `.txt`: the paper's own suffix), the reading copy: HTML comments, and in LaTeX `%`
  comments, removed, which removes the revision marks with them; a line that held only a comment goes too;
- `supplementary.md` for the first --supplement, `supplementary-2.md` and so on for the others, as reading copies;
- `supplementary/`: the files of --files that the paper or its supplement names (by file name or path), and
  the files those name in turn; --all-files takes every file, --file adds one. Markdown, LaTeX and HTML files
  become reading copies, any other file is copied as it is. The output lists each file left out and why;
- `figures/`: each figure as a PNG and `index.md`, from manuscript-figures' `figures.py workspace` run once on
  the paper, each supplement and each supplementary text file, merged into one index (a figure found twice
  keeps its first rendering with an image).

`literature` searches Europe PMC (journal articles and preprints) for each --query, most relevant first, from --since
up to --until (a year or a date; by default the latest date the paper states near its top, else the newest year among
its own references), so the seat never reads work published after the manuscript, and writes the hits once each (title, first author, year, venue, DOI, the abstract's opening) to a Markdown file for the
practitioner seat, which has no network. A hit whose title is the paper's own, or that reviews or comments on it, is
left out, so no seat reads this paper's reviews. Offline or with no answer it writes the file saying so.

`seats` adds, for each seat, `finding-schema.md`, `venue.md` and, with --module, `domain-questions.md`: the
named domain modules without their when-to-load sections and the section on running the authors' code, with
links shown as text, since a seat opens nothing outside its workspace. It writes the seat's brief to
WORK/briefs/SEAT.md from the template in references/seats.md ("The seat brief"), with the journals, the
design, the remit, the modules, the workspace's absolute path and the seat's prefix filled in, and a last line
naming the files in the workspace. A seat's remit is its own section of seats.md; in the default panel the main
seat (the first that is not the skeptic, the practitioner or the champion) also takes the reproducibility remit and the
skeptic claims and novelty, unless that remit has a seat of its own. --also SEAT=SECTION adds another
section; --remit SEAT=TEXT (or SEAT=@FILE) replaces the seat's own section (what --also and the default panel
add still follow it), and a seat without a section of its own
(software-methods, genomics, a custom seat) needs one. A custom seat (custom:NAME) also needs --prefix.
--literature SEAT=FILE puts FILE in that seat's workspace as `literature.md` (the practitioner's search).

`defender` adds `findings-to-answer.json`: every finding of the merged file except those dropped before the
defence (`route: dropped`, or --drop), in an order shuffled with a seed (--seed; by default one taken from the
file's contents), renumbered D1, D2 ..., with only what the defender may see: location, kind, quote,
looked_in, source (renamed to the workspace's file name), concern, claim, consequence, change_my_mind and each
prior work's citation and identifier. No seat, severity, group, criterion, route, cost or norm_source, and no
`venue.md`. WORK/defence-ids.json maps each D id to the original id and lists what was dropped. An original id
named inside a finding's text (outside its quote of the paper) is replaced with "another concern" ("this concern"
for its own), each replacement listed under `replaced_ids`; a text that still names a seat is listed under warnings
for the coordinator to look at.

A workspace that exists is never written over: the next attempt goes to SEAT.2 (with briefs/SEAT.2.md),
defender.2 and defence-ids.2.json. For the same seats on another model (manuscript-other-models), --suffix @codex
names the folders and briefs SEAT@codex; the brief still names the seat without its model. Each command prints a JSON summary; capture it with `runs.py exec`.

`adjudicate --reference RUN/manuscript-reference-check/findings.json --paper PAPER.md`, when the reference check ran
in the same run, attaches to each referee concern every reference-check finding whose quote (or an evidence quote
found in the paper) lies in the same sentence of the manuscript as the concern's quote, as `reference_evidence`
[{id, summary, quote}], and lists those concerns as `reread_with_reference`, so their verdicts are read again with
what the cited source says. Sentences are the claim guard's (manuscript-prose-edit's guard.py), whitespace normalised.
`--map RUN/manuscript-argument-map/argument-map.json --paper PAPER.md` does the same for the argument map: each
concern gets `map_flags` [{kind, why, node, quote, finding_ids or graph_only}] for the flags whose nodes quote its
sentence, and those concerns are listed as `read_with_map`.

`adjudicate` puts the defence on the merged findings and applies the coordinator's decisions (groups, and per finding
verdict, verdict_evidence, triage, a narrowed concern ...), writing WORK/findings.adjudicated.json. Before it writes, it
refuses any value check_findings.py would refuse for a field with a closed set (severity, route, verdict, triage,
stage, cost, hand_to, consequence: check_findings' ENUM_FIELDS), naming the finding or group, the field and the values
allowed. A field left blank in the decisions file is not decided yet and changes nothing. `--draft-decisions FILE`
writes, instead, a decisions file to edit: each finding still to judge with the defence's outcome and note as a
comment, `verdict` and `triage` to fill (`verdict_evidence` drafted from the defence unless replaced), and, for a
partly answered finding, the defender's open part offered as the narrowed `concern`; it never writes over a file.

Exit codes: 0 built; 1 refused (an unknown seat or module, a seat without a remit or prefix, a journal without
its article type, a template placeholder this script cannot fill, an unknown --drop id); 2 usage error.
"""

from __future__ import annotations

import contextlib
import functools
import hashlib
import importlib.util
import io
import json
import random
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Annotated, Any, Optional

import typer

app = typer.Typer(add_completion=False, no_args_is_help=True)

SKILL = Path(__file__).resolve().parents[1]
REFERENCES = SKILL / "references"
FIGURES_PY = SKILL.parent / "manuscript-figures" / "scripts" / "figures.py"

HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
LATEX_COMMENT = re.compile(r"(?<!\\)%[^\n]*")
HTML_COMMENT_SUFFIXES = {".md", ".markdown", ".qmd", ".rmd", ".txt", ".html", ".htm"}
READING_SUFFIXES = HTML_COMMENT_SUFFIXES | {".tex"}
FIGURE_SUFFIXES = {".md", ".markdown", ".qmd", ".rmd", ".tex"}  # documents figures.py reads for figures
MARK = "\x00"

DROPPED_MODULE_SECTIONS = {"Load it when", "Do not load it when", "Running the authors' code"}
DOMAIN_HEADER = ("# Your domain questions\n\nReviewer questions for your remit. They are prompts, not a checklist: "
                 "skip a question that does not apply to this paper, and raise a concern only when resolving it "
                 "could change a claim. Where a question suggests opening a link or looking up an identifier, work "
                 "from the files in your workspace instead and say what you could not check.\n")
DEFENDER_FIELDS = ("location", "kind", "quote", "looked_in", "source", "concern", "claim", "consequence",
                   "change_my_mind")
ORIGINAL_ID = re.compile(r"\b[A-Z]{2}[A-Z]?-\d+\b")
# Words that would tell the defender whose finding it is; ordinary words that name a seat ("figures",
# "reproducibility", "genomics") are left out, since concerns use them in their own sense.
# A seat as the panel names it: its id (evidence-statistics, skeptic@codex), "the skeptic", "the skeptic referee",
# "reviewer 2". A seat whose name is an ordinary noun, used as one ("a practitioner would ask", "practitioners",
# "a champion of the method"), is not named by it.
WHOSE = re.compile(r"\b(?:the\s+(?:skeptic|champion|practitioner)\b(?!s)|(?:skeptic|champion|practitioner)"
                   r"(?:\s+(?:referee|seat|reviewer)\b|:[\w-]+|@\w+)|reviewer 2\b|"
                   r"[a-z]+-(?:novelty|statistics|methods|editor|clinical|systems)\b)", re.I)


class Refused(Exception):
    """The inputs cannot make a workspace the skill's rules allow; the message says why."""


# ------------------------------------------------------------------------------------------- reading copies

def without_comments(text: str, suffix: str) -> str:
    """The text an editor sees: HTML comments (and, in LaTeX, `%` comments) removed. A line that held nothing
    but comments goes with them; revision marks are comments, so they go too."""
    pattern = LATEX_COMMENT if suffix == ".tex" else HTML_COMMENT
    marked = pattern.sub(MARK, text)
    lines = []
    for line in marked.split("\n"):
        if MARK in line and not line.replace(MARK, "").strip():
            continue
        lines.append(line.replace(MARK, ""))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines))


def read_text(path: Path) -> str:
    return path.read_bytes().decode("utf-8", errors="replace")


@dataclass
class Prepared:
    """What every workspace of one build gets: reading copies, supplementary files, figures."""
    documents: dict[str, str]  # workspace name -> reading copy
    files: dict[str, tuple[Path, Optional[str]]]  # supplementary/<rel> -> (source, reading copy or None)
    left_out: dict[str, str]  # rel -> why it is not in the workspace
    figures: Path  # a folder of PNGs and index.md
    names: dict[str, str]  # a file name a finding may give as `source` -> its name in the workspace
    warnings: list[str] = field(default_factory=list)

    def install(self, workspace: Path) -> None:
        workspace.mkdir(parents=True)
        for name, text in self.documents.items():
            (workspace / name).write_text(text, encoding="utf-8")
        for rel, (source, text) in self.files.items():
            target = workspace / "supplementary" / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            if text is None:
                shutil.copyfile(source, target)
            else:
                target.write_text(text, encoding="utf-8")
        shutil.copytree(self.figures, workspace / "figures")

    def listing(self) -> list[str]:
        return [*self.documents, *(f"supplementary/{rel}" for rel in self.files), "figures/index.md"]


def document_name(path: Path, n: int) -> str:
    suffix = path.suffix.lower() if path.suffix.lower() in READING_SUFFIXES else ".md"
    return ("manuscript" if n == 0 else "supplementary" if n == 1 else f"supplementary-{n}") + suffix


def mentioned(path: Path, folder: Path, texts: list[str]) -> bool:
    rel = path.relative_to(folder).as_posix()
    return any(path.name in text or rel in text for text in texts)


def supplementary_files(folder: Optional[Path], texts: list[str], all_files: bool, extra: list[Path],
                        skip: set[Path]) -> tuple[dict[str, Path], dict[str, str]]:
    """The supplementary files a seat gets (rel -> source) and those it does not (rel -> why)."""
    chosen: dict[str, Path] = {}
    for path in extra:
        chosen[path.name] = path
    if folder is None:
        return chosen, {}
    candidates = sorted(p for p in folder.rglob("*")
                        if p.is_file() and not any(part.startswith(".") for part in p.relative_to(folder).parts)
                        and p.resolve() not in skip)
    if all_files:
        chosen.update({p.relative_to(folder).as_posix(): p for p in candidates})
        return chosen, {}
    searched = [*texts, *(without_comments(read_text(p), p.suffix.lower()) for p in extra
                          if p.suffix.lower() in READING_SUFFIXES)]
    while True:
        found = [p for p in candidates if p.relative_to(folder).as_posix() not in chosen
                 and mentioned(p, folder, searched)]
        if not found:
            break
        chosen.update({p.relative_to(folder).as_posix(): p for p in found})
        searched = [without_comments(read_text(p), p.suffix.lower()) for p in found
                    if p.suffix.lower() in READING_SUFFIXES]
    left = {p.relative_to(folder).as_posix(): "not named in the paper, its supplement or a file they name"
            for p in candidates if p.relative_to(folder).as_posix() not in chosen}
    return chosen, left


@functools.cache
def figures_module() -> ModuleType:
    """manuscript-figures' figures.py, whose `workspace` command renders each figure for a reader."""
    spec = importlib.util.spec_from_file_location("_peer_review_figures", FIGURES_PY)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses resolve their annotations through sys.modules
    spec.loader.exec_module(module)
    return module


INDEX_LINE = re.compile(r"^- \*\*(?P<id>.+?)\*\*: (?P<images>\(no image\)|`[^`]+`(?:, `[^`]+`)*)(?P<rest>.*)$")


def render_figures(documents: list[Path], into: Path, width: int, warnings: list[str],
                   figures_dir: Optional[list[Path]] = None) -> None:
    """figures.py workspace on each document, merged into one folder with one index.md."""
    into.mkdir(parents=True)
    header: list[str] = []
    entries: dict[str, tuple[list[str], str]] = {}  # figure id -> (images in `into`, rest of the line)
    with tempfile.TemporaryDirectory(prefix="seat-figures-") as scratch:
        for n, document in enumerate(documents):
            out = Path(scratch) / str(n)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    figures_module().workspace(paper=document, into=out, width=width, figures_dir=figures_dir)
            except Exception as exc:  # an unreadable image must not stop the other documents' figures
                warnings.append(f"The figures of {document.name} could not be rendered: {exc}")
                continue
            lines = (out / "index.md").read_text(encoding="utf-8").splitlines()
            header = header or [line for line in lines[:next((i for i, x in enumerate(lines) if x.startswith("- **")),
                                                               len(lines))]]
            for line in lines:
                match = INDEX_LINE.match(line)
                if not match:
                    continue
                images = re.findall(r"`([^`]+)`", match["images"])
                if not images:
                    warnings.append(f"{match['id']} of {document.name} has no image: its file was not found beside "
                                    f"{document.name}; give the document at its own place, beside its figures, or name the "
                                    f"folder that holds them with --figures-dir.")
                known = entries.get(match["id"])
                if known and (known[0] or not images):
                    continue
                placed = []
                for image in images:
                    name = image if not (into / image).exists() else f"{Path(document).stem}-{image}"
                    shutil.copyfile(out / image, into / name)
                    placed.append(name)
                entries[match["id"]] = (placed, match["rest"])
    lines = header or ["# Figures", ""]
    if not entries:
        lines.append("The manuscript has no figures.")
    for figure, (images, rest) in entries.items():
        lines.append(f"- **{figure}**: " + (", ".join(f"`{i}`" for i in images) or "(no image)") + rest)
    (into / "index.md").write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8")


def prepare(paper: Path, supplements: list[Path], folder: Optional[Path], extra: list[Path], all_files: bool,
            width: int, scratch: Path, figures_dir: Optional[list[Path]] = None) -> Prepared:
    warnings: list[str] = []
    documents: dict[str, str] = {}
    names: dict[str, str] = {}
    for n, path in enumerate([paper, *supplements]):
        name = document_name(path, n)
        documents[name] = without_comments(read_text(path), path.suffix.lower())
        names[path.name] = name
        names[name] = name
    skip = {p.resolve() for p in (paper, *supplements)}
    chosen, left = supplementary_files(folder, list(documents.values()), all_files, extra, skip)
    files: dict[str, tuple[Path, Optional[str]]] = {}
    for rel, source in chosen.items():
        suffix = source.suffix.lower()
        files[rel] = (source, without_comments(read_text(source), suffix) if suffix in READING_SUFFIXES else None)
        names.setdefault(source.name, f"supplementary/{rel}")
    figure_sources = [paper, *supplements, *(s for s, _ in files.values() if s.suffix.lower() in FIGURE_SUFFIXES)]
    render_figures(figure_sources, scratch / "figures", width, warnings, figures_dir)
    return Prepared(documents, files, left, scratch / "figures", names, warnings)


BUILDS = "builds.json"  # WORK's record of each workspace built: its brief and the files it was given


def record_build(work: Path, workspace: Path, brief: Path, files: list[str], **extra: Any) -> None:
    """Append one workspace to WORK/builds.json, names relative to WORK, so `again` can rebuild it."""
    path = work / BUILDS
    builds = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []
    builds.append({"workspace": workspace.relative_to(work).as_posix(), "brief": brief.relative_to(work).as_posix(),
                   "files": files, **extra})
    path.write_text(json.dumps(builds, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def next_free(path: Path) -> Path:
    """`path`, or path.2, path.3 ... when an earlier attempt is there: a workspace is never written over."""
    if not path.exists():
        return path
    n = 2
    while path.with_name(f"{path.name}.{n}").exists():
        n += 1
    return path.with_name(f"{path.name}.{n}")


# ------------------------------------------------------------------------------------------- the seats' briefs

def delink(text: str) -> str:
    """Markdown links as their text: a seat opens nothing outside its workspace."""
    return re.sub(r"\[([^\]\n]+)\]\([^)\n]+\)", r"\1", text)


@functools.cache
def seat_remits() -> dict[str, str]:
    """Each seat's remit as references/seats.md gives it: a section of its own, or a one-seat bullet."""
    text = (REFERENCES / "seats.md").read_text(encoding="utf-8")
    remits = {m["seat"]: delink(m["body"]).strip()
              for m in re.finditer(r"^### (?P<seat>[a-z-]+)[^\n]*\n(?P<body>.*?)(?=^#{2,3} |\Z)", text, re.S | re.M)}
    optional = re.search(r"^## Optional seats\n(?P<body>.*?)(?=^## |\Z)", text, re.S | re.M)
    for m in re.finditer(r"^- \*\*(?P<seat>[a-z-]+)\*\*: (?P<body>.*?)(?=^- |\Z)", optional["body"] if optional else "",
                         re.S | re.M):
        remits.setdefault(m["seat"], " ".join(delink(m["body"]).split()))
    return remits


@functools.cache
def seat_prefixes() -> dict[str, str]:
    text = (REFERENCES / "finding-schema.md").read_text(encoding="utf-8")
    table = re.search(r"^\| Seat \| Prefix \|.*?(?=\n\n)", text, re.S | re.M)
    return dict(re.findall(r"\| ([a-z-]+) \| ([A-Z]{2}) ", table.group(0) if table else ""))


def brief_template() -> list[str]:
    """The seat brief of references/seats.md as paragraphs and list items, without the quote markers."""
    text = (REFERENCES / "seats.md").read_text(encoding="utf-8")
    section = re.search(r"^## The seat brief\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    quoted = re.search(r"(?:^>.*\n?)+", section.group(1) if section else "", re.M)
    if not quoted:
        raise Refused("references/seats.md has no quoted seat brief under \"The seat brief\".")
    blocks: list[str] = []
    for line in quoted.group(0).splitlines():
        line = re.sub(r"^> ?", "", line)
        if not line.strip():
            blocks.append("")
        elif re.match(r"\d+\. ", line) or not blocks or not blocks[-1]:
            blocks.append(line)
        else:
            blocks[-1] += " " + line.strip()
    return blocks


def article(journals: list[tuple[str, Optional[str]]]) -> tuple[str, Optional[str], str]:
    """The two journal sentences of the template: one journal, or several."""
    one = journals[0]
    several = ", ".join(f"{name} ({kind})" if kind else name for name, kind in journals)
    several = re.sub(r", ([^,]+)$", r" and \1", several) if len(journals) > 1 else several
    return one[0], one[1] or "", several


def fill_brief(seat: str, prefix: str, remit: str, modules: bool, workspace: Path, journals: list[tuple[str, Optional[str]]],
               design: str, files: list[str]) -> str:
    blocks = brief_template()
    name, kind, several = article(journals)

    def journal(m: re.Match[str]) -> str:
        if len(journals) == 1:
            if not kind:
                raise Refused(f"Give the article type with the journal: --journal \"{name}=Research Article\".")
            return m["one"].replace("<journal>", name).replace("<article type>", kind)
        return re.sub(r"<journal 1>, <journal 2> and <journal 3>", several, m["several"])

    out = []
    for block in blocks:
        block = block.replace("<seat>", seat).replace("<prefix>", prefix).replace("<keys>", design)
        block = re.sub(r'<One journal: "(?P<one>.+?)" Several: "(?P<several>.+?)">', journal, block)
        block = block.replace("<absolute path of your workspace>", str(workspace.resolve()))
        block = re.sub(r'\s*<If a module is loaded: "(?P<sentence>.+?)">',
                       lambda m: " " + m["sentence"] if modules else "", block)
        if "<remit from seats.md>" in block:
            head, tail = block.split("<remit from seats.md>", 1)
            if "\n" in remit:
                block = head.rstrip() + "\n\n" + remit + ("\n\n" + tail.lstrip(". ").strip() if tail.strip(". ") else "")
            else:
                block = head + remit.rstrip(".") + tail
        out.append(block)
    text = "\n".join(out).strip() + "\n"
    if left := re.findall(r"<[A-Za-z][^<>\n]*>", text):
        raise Refused(f"The seat brief in references/seats.md has a placeholder this script does not fill: {left[0]}")
    listing = ", ".join(f"`{f}`" for f in files)
    return text + f"\nThe files in your workspace: {listing}.\n"


def base_seat(seat: str) -> str:
    """The seat a journal's own panel seat stands for: skeptic for skeptic:nar; a custom seat is its own."""
    name, _, journal = seat.partition(":")
    return seat if name == "custom" or not re.fullmatch(r"[\w-]+", journal) else name


def remit_for(seat: str, seats: list[str], given: dict[str, str], also: dict[str, list[str]]) -> str:
    remits = seat_remits()
    full, seat = seat, base_seat(seat)
    given = {seat: given[full]} if full in given else {}
    also = {seat: also.get(full, [])}
    seats = [base_seat(s) for s in seats]
    if seat not in remits and seat not in given:
        raise Refused(f"The seat {full} has no remit of its own in references/seats.md; give one with "
                      f"--remit {full}=TEXT (or {full}=@FILE).")
    extra = list(also.get(seat, []))
    main = next((s for s in seats if s not in {"skeptic", "champion", "practitioner"}), None)
    if seat == main and "reproducibility" not in seats and seat != "reproducibility":
        extra.append("reproducibility")
    if seat == "skeptic" and "claims-novelty" not in seats:
        extra.append("claims-novelty")
    parts = [given.get(seat) or remits[seat]]  # a given remit replaces the seat's own section, never what --also adds
    for other in dict.fromkeys(extra):
        if other not in remits:
            raise Refused(f"--also names {other}, which has no remit in references/seats.md.")
        parts.append(f"You also take the {other} remit:\n\n{remits[other]}")
    return "\n\n".join(parts)


def domain_questions(modules: list[str]) -> str:
    folder = REFERENCES / "domains"
    known = sorted(p.stem for p in folder.glob("*.md"))
    parts = [DOMAIN_HEADER]
    for module in modules:
        if module not in known:
            raise Refused(f"No domain module {module}; the modules are {', '.join(known)}.")
        kept, skipping = [], False
        for line in (folder / f"{module}.md").read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                skipping = line[3:].strip() in DROPPED_MODULE_SECTIONS
            if skipping or line.startswith("Record in the output why the module was loaded"):
                continue
            kept.append(line)
        parts.append(re.sub(r"\n{3,}", "\n\n", delink("\n".join(kept))).strip() + "\n")
    return "\n".join(parts)


# ------------------------------------------------------------------------------------------- the defender's findings

UNSPOKEN_FIELDS = ("quote", "source")  # the paper's words and a file name: never rewritten


def unname_ids(answer: dict[str, Any], ids: set[str], own: str) -> list[str]:
    """Replace each original finding id named in the answer's own words with "another concern" ("this concern" for
    its own id), so the defender cannot tell whose finding it is; the ids replaced, in order."""
    replaced: list[str] = []

    def swap(text: str) -> str:
        def one(m: re.Match[str]) -> str:
            if m.group() not in ids:
                return m.group()
            replaced.append(m.group())
            return "this concern" if m.group() == own else "another concern"
        text = ORIGINAL_ID.sub(one, text)
        return re.sub(r"another concern(?:(?:,\s*|\s+and\s+|\s*/\s*)another concern)+", "other concerns", text)

    def walk(value: Any) -> Any:
        if isinstance(value, str):
            return swap(value)
        if isinstance(value, list):
            return [walk(v) for v in value]
        if isinstance(value, dict):
            return {k: walk(v) for k, v in value.items()}
        return value

    for key in list(answer):
        if key not in UNSPOKEN_FIELDS and key != "id":
            answer[key] = walk(answer[key])
    return list(dict.fromkeys(replaced))


def defence_packet(merged: dict[str, Any], drops: dict[str, str], seed: int,
                   names: dict[str, str], replaced: Optional[list[dict[str, Any]]] = None
                   ) -> tuple[list[dict[str, Any]], dict[str, str], dict[str, str], list[str]]:
    """The defender's findings, shuffled and renumbered; `replaced`, when given, collects each original id
    replaced inside a finding's text ({id, original, named})."""
    findings = [f for f in merged.get("findings", []) if isinstance(f, dict)]
    ids = {str(f.get("id")) for f in findings}
    if unknown := sorted(set(drops) - ids):
        raise Refused(f"--drop names {', '.join(unknown)}, which the findings file does not have.")
    dropped = dict(drops)
    for f in findings:
        if f.get("route") == "dropped" and str(f.get("id")) not in dropped:
            dropped[str(f["id"])] = f.get("drop_reason") or "route: dropped"
    keep = [f for f in findings if str(f.get("id")) not in dropped]
    random.Random(seed).shuffle(keep)
    packet, mapping, warnings = [], {}, []
    for n, finding in enumerate(keep, 1):
        answer: dict[str, Any] = {"id": f"D{n}"}
        for key in DEFENDER_FIELDS:
            if finding.get(key) not in (None, "", []):
                answer[key] = finding[key]
        if "source" in answer:
            given = Path(str(answer["source"])).name  # the run's snapshot of a file is inputs/02-NAME
            answer["source"] = names.get(given) or names.get(re.sub(r"^\d+-", "", given)) or answer["source"]
            if answer["source"] not in names.values():
                warnings.append(f"D{n} quotes {answer['source']}, which is not in the defender's workspace.")
        if works := finding.get("prior_work"):
            answer["prior_work"] = [{k: w[k] for k in ("citation", "identifier") if isinstance(w, dict) and w.get(k)}
                                    for w in works]
        mapping[f"D{n}"] = str(finding.get("id"))
        named_ids = unname_ids(answer, ids, mapping[f"D{n}"])
        if named_ids and replaced is not None:
            replaced.append({"id": f"D{n}", "original": mapping[f"D{n}"], "named": named_ids})
        text = json.dumps({k: v for k, v in answer.items() if k not in UNSPOKEN_FIELDS}, ensure_ascii=False)
        named = sorted({m for m in ORIGINAL_ID.findall(text) if m in ids} | set(WHOSE.findall(text)))
        if named:
            warnings.append(f"D{n} ({mapping[f'D{n}']}) names {', '.join(named)}: the defender should not learn "
                            "whose finding it is.")
        packet.append(answer)
    return packet, mapping, dropped, warnings


# ------------------------------------------------------------------------------------------- commands

def pairs(values: Optional[list[str]], option: str) -> dict[str, str]:
    out = {}
    for value in values or []:
        key, sep, rest = value.partition("=")
        if not sep or not key.strip():
            raise typer.BadParameter(f"{option} takes KEY=VALUE, not {value!r}.")
        out[key.strip()] = rest.strip()
    return out


def folder_name(seat: str) -> str:
    return seat.replace(":", "-")


ATTEMPT_OR_MODEL = re.compile(r"(?:\.\d+|@[a-z][\w-]*)+$", re.IGNORECASE)


def seat_of(name: str) -> str:
    """The seat a workspace folder (or a name a seat wrote) stands for: a retry's attempt suffix (skeptic.2) and a
    model suffix (skeptic@codex, skeptic@codex.2) taken off, so a retried seat's report and findings name one seat."""
    return ATTEMPT_OR_MODEL.sub("", name.strip()) or name.strip()


def refuse(message: str) -> None:
    typer.echo(message, err=True)
    raise typer.Exit(1)


Paper = Annotated[Path, typer.Option("--paper", exists=True, dir_okay=False, help="The manuscript as Markdown, LaTeX or text")]
Supplement = Annotated[Optional[list[Path]], typer.Option("--supplement", exists=True, dir_okay=False,
                                                          help="A supplement document; repeat for several")]
Files = Annotated[Optional[Path], typer.Option("--files", exists=True, file_okay=False,
                                               help="The folder of supplementary files")]
File = Annotated[Optional[list[Path]], typer.Option("--file", exists=True, dir_okay=False,
                                                    help="A supplementary file to include whatever names it")]
FiguresDir = Annotated[Optional[list[Path]], typer.Option(
    "--figures-dir", exists=True, file_okay=False,
    help="A folder of figure images the text does not link, named by number (figure-3.png); repeatable")]
AllFiles = Annotated[bool, typer.Option("--all-files", help="Every file of --files, named in the text or not")]
Width = Annotated[int, typer.Option(help="Width of each figure image, pixels")]


@app.command()
def seats(
    work: Annotated[Path, typer.Argument(file_okay=False, help="This skill's folder in the run")],
    paper: Paper,
    venue: Annotated[Path, typer.Option("--venue", exists=True, dir_okay=False, help="The referees' venue.md")],
    journal: Annotated[list[str], typer.Option("--journal", help="NAME=ARTICLE TYPE; repeat for each journal")],
    design: Annotated[str, typer.Option("--design", help="The study design keys, as the brief should give them")],
    seat: Annotated[list[str], typer.Option("--seat", help="A seat of the panel; repeat for each")],
    supplement: Supplement = None,
    files: Files = None,
    file: File = None,
    all_files: AllFiles = False,
    module: Annotated[Optional[list[str]], typer.Option("--module", help="SEAT=MODULE[,MODULE]")] = None,
    remit: Annotated[Optional[list[str]], typer.Option("--remit", help="SEAT=TEXT or SEAT=@FILE")] = None,
    also: Annotated[Optional[list[str]], typer.Option("--also", help="SEAT=SECTION of seats.md to add")] = None,
    prefix: Annotated[Optional[list[str]], typer.Option("--prefix", help="SEAT=XY for a custom seat")] = None,
    literature: Annotated[Optional[list[str]], typer.Option("--literature", help="SEAT=FILE: the literature search "
                                                            "for that seat, as literature.md")] = None,
    suffix: Annotated[str, typer.Option("--suffix", help="Added to folder and brief names: @codex")] = "",
    width: Width = 1600,
    figures_dir: FiguresDir = None,
) -> None:
    """Each seat's workspace (WORK/seats/SEAT) and its filled-in brief (WORK/briefs/SEAT.md)."""
    try:
        panel = list(dict.fromkeys(seat))
        modules = {k: [m.strip() for m in v.split(",") if m.strip()] for k, v in pairs(module, "--module").items()}
        given = {k: (Path(v[1:]).read_text(encoding="utf-8").strip() if v.startswith("@") else v)
                 for k, v in pairs(remit, "--remit").items()}
        extra: dict[str, list[str]] = {}
        for k, v in pairs(also, "--also").items():
            extra.setdefault(k, []).extend(s.strip() for s in v.split(",") if s.strip())
        own = seat_prefixes()
        prefixes = {**own, **{s: own[base_seat(s)] for s in panel if base_seat(s) in own}, **pairs(prefix, "--prefix")}
        reading = {k: Path(v) for k, v in pairs(literature, "--literature").items()}
        if missing := [str(v) for v in reading.values() if not v.is_file()]:
            raise Refused(f"--literature names no file: {', '.join(missing)}")
        for option, named in (("--module", modules), ("--remit", given), ("--also", extra), ("--literature", reading)):
            if stray := sorted(set(named) - set(panel)):
                raise Refused(f"{option} names {', '.join(stray)}, which is not a --seat.")
        for s in panel:
            if s not in prefixes:
                raise Refused(f"No prefix for the seat {s}: a custom seat is custom:NAME with --prefix {s}=XY, and the "
                              f"seats are {', '.join(sorted(own))}, each also for one journal's own panel "
                              "(skeptic:nar).")
        journals = [(k.strip(), (v.strip() or None) if sep else None)
                    for k, sep, v in (j.partition("=") for j in journal)]
        remits = {s: remit_for(s, panel, given, extra) for s in panel}
        questions = {s: domain_questions(modules[s]) for s in panel if modules.get(s)}
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="seat-workspaces-") as scratch:
            prepared = prepare(paper, supplement or [], files, file or [], all_files, width, Path(scratch), figures_dir)
            built = []
            for s in panel:
                workspace = next_free(work / "seats" / (folder_name(s) + folder_name(suffix)))
                prepared.install(workspace)
                shutil.copyfile(REFERENCES / "finding-schema.md", workspace / "finding-schema.md")
                shutil.copyfile(venue, workspace / "venue.md")
                listing = [*prepared.listing(), "venue.md", "finding-schema.md"]
                if s in questions:
                    (workspace / "domain-questions.md").write_text(questions[s], encoding="utf-8")
                    listing.append("domain-questions.md")
                if s in reading:
                    shutil.copyfile(reading[s], workspace / "literature.md")
                    listing.append("literature.md")
                brief = work / "briefs" / f"{workspace.name}.md"
                brief.parent.mkdir(parents=True, exist_ok=True)
                brief.write_text(fill_brief(s, prefixes[s], remits[s], s in questions, workspace, journals, design,
                                            listing), encoding="utf-8")
                record_build(work, workspace, brief, listing, seat=s)
                built.append({"seat": s, "workspace": str(workspace.resolve()), "brief": str(brief.resolve()),
                              "modules": modules.get(s, []), "files": listing})
            figures = len(re.findall(r"^- \*\*", (prepared.figures / "index.md").read_text(encoding="utf-8"), re.M))
    except Refused as exc:
        refuse(str(exc))
        return
    typer.echo(json.dumps({"seats": built, "figures": figures, "left_out": prepared.left_out,
                           "warnings": prepared.warnings}, indent=2, ensure_ascii=False))


EUROPE_PMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
ABOUT_IT = re.compile(r"\b(?:review(?:er)?s? of|assessment of|comments? on|response to|reply to|correction to|"
                      r"erratum|retraction of|expression of concern)\b", re.IGNORECASE)


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 3}


def same_title(a: str, b: str) -> bool:
    """One work under two spellings: most of the shorter title's longer words are the other's."""
    wa, wb = _words(a), _words(b)
    small = min(len(wa), len(wb))
    return bool(small) and len(wa & wb) / small >= 0.7


def literature_hits(results: list[dict], title: str) -> list[dict]:
    """The search's records worth a referee's reading: never the paper itself nor a text about it."""
    out, seen = [], set()
    for r in results:
        import html as html_module
        name = re.sub(r"<[^>]+>", "", html_module.unescape(r.get("title") or "")).strip().rstrip(".")
        key = (r.get("doi") or name).lower()
        if not name or key in seen or (title and same_title(name, title)):
            continue
        if title and ABOUT_IT.search(name) and len(_words(name) & _words(title)) >= 3:
            continue
        seen.add(key)
        abstract = re.sub(r"\s+([.,;:)])", r"\1", " ".join(
            re.sub(r"<[^>]+>", " ", html_module.unescape(r.get("abstractText") or "")).split()))
        journal = ((r.get("journalInfo") or {}).get("journal") or {}).get("title") or r.get("journalTitle")
        words = abstract.split()
        out.append({"title": name, "author": (r.get("authorString") or "").split(",")[0].strip(),
                    "year": r.get("pubYear") or "", "venue": "preprint" if r.get("source") == "PPR" else journal or "",
                    "doi": r.get("doi") or "", "pmid": r.get("pmid") or "",
                    "abstract": " ".join(words[:120]) + (" ..." if len(words) > 120 else "")})
    return out  # each query's most relevant first, as Europe PMC ranked them


MONTHS = {m: i for i, m in enumerate(("january", "february", "march", "april", "may", "june", "july", "august",
                                       "september", "october", "november", "december"), start=1)}
_MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
# A date the paper states for itself, near its top: "Received: 3 May 2024", "Accepted June 12, 2024", "date: 2024-05-03".
_DATE_LABEL = re.compile(r"\b(?:received|revised|accepted|submitted|posted|published(?: online)?|first published|"
                         r"version|dated?)\b[^0-9a-z\n]{0,12}(?=[0-9a-z])", re.IGNORECASE)
_REFERENCES_HEADING = re.compile(r"^(?:#{1,6}\s*|\\section\*?\{|\*\*)\s*(?:references|bibliography|literature cited|"
                                 r"works cited|reference list|cited literature)\s*(?:\}|\*\*)?\s*:?\s*$",
                                 re.IGNORECASE | re.MULTILINE)
# A year in a reference entry, never part of a longer number, a page range or a DOI's numbering.
_ENTRY_YEAR = re.compile(r"(?<![\d./:–-])((?:19|20)\d{2})(?![\d])(?!\s*[–-]\s*\d)")


def _parse_date(text: str) -> Optional[str]:
    """A date at the start of `text` ('3 May 2024', 'May 3, 2024', 'May 2024', '2024-05-03') as YYYY-MM-DD, the
    first of the month for a month alone; else None."""
    text = text.strip().lower()
    if m := re.match(r"\b((?:19|20)\d{2})-(\d{1,2})-(\d{1,2})\b", text):
        return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    if m := re.match(rf"\b(\d{{1,2}})\s+({_MONTH}),?\s+((?:19|20)\d{{2}})\b", text):
        day, month, year = m.group(1), m.group(2), m.group(3)
    elif m := re.match(rf"\b({_MONTH})\s+(?:(\d{{1,2}}),?\s+)?((?:19|20)\d{{2}})\b", text):
        month, day, year = m.group(1), m.group(2) or "1", m.group(3)
    else:
        return None
    number = next((n for name, n in MONTHS.items() if name.startswith(month.rstrip(".")[:3])), None)
    return f"{year}-{number:02d}-{int(day):02d}" if number and 1 <= int(day) <= 31 else None


def stated_date(text: str) -> Optional[str]:
    """The latest date the paper states for itself (received, revised, accepted, posted, a front-matter date) in its
    first 80 lines, as YYYY-MM-DD; None when it states none."""
    head = "\n".join(text.splitlines()[:80])
    dates = [d for m in _DATE_LABEL.finditer(head) if (d := _parse_date(head[m.end():m.end() + 40]))]
    return max(dates) if dates else None


def newest_cited_year(text: str) -> Optional[int]:
    """The newest year among the paper's own reference entries (its references section), or None without one."""
    heading = None
    for heading in _REFERENCES_HEADING.finditer(text):
        pass  # the last such heading: a "References" earlier in the text is rarely the list
    if heading is None:
        return None
    entries = re.split(r"\n#{1,6}\s|\\section", text[heading.end():], maxsplit=1)[0]
    years = [int(y) for y in _ENTRY_YEAR.findall(entries)]
    return max(years) if years else None


def upper_date(text: str) -> tuple[Optional[str], str]:
    """The newest work the paper could have cited: a date it states, else the newest year it cites; with how."""
    if date := stated_date(text):
        return date, "the date the paper states"
    if year := newest_cited_year(text):
        return str(year), "the newest year among the paper's references"
    return None, ""


def _until(value: str) -> str:
    """--until as given: a year or a date (YYYY-MM-DD, '3 May 2024')."""
    if re.fullmatch(r"(?:19|20)\d{2}", value.strip()):
        return value.strip()
    date = _parse_date(value)
    if date is None:
        raise Refused(f"--until takes a year (2023) or a date (2023-05-31), not {value!r}.")
    return date


def literature_markdown(hits: list[dict], queries: list[str], since: Optional[int], failed: list[str],
                        until: Optional[str] = None, until_how: str = "") -> str:
    span = (f", from {since} to {until}" if since and until else f", from {since} on" if since else
            f", up to {until}" if until else "")
    bound = (f" Nothing published after {until} ({until_how}) is listed, since the authors could not have cited it."
             if until else "")
    lines = ["# Recent literature on this paper's topic", "",
             "Found by searching Europe PMC (journal articles and preprints) for: "
             + "; ".join(f"\"{q}\"" for q in queries) + span + "." + bound + " "
             "These are leads, not a review of the field: read a record before you rely on it, cite it by its DOI, "
             "and say when the work you have in mind is not among them.", ""]
    if failed:
        lines += [f"Not searched (no answer): {'; '.join(failed)}.", ""]
    if not hits:
        lines.append("Nothing was found.")
    for h in hits:
        ident = f"doi:{h['doi']}" if h["doi"] else (f"PMID {h['pmid']}" if h["pmid"] else "no identifier")
        lines += [f"- **{h['title']}** {h['author']} et al., {h['venue']} {h['year']}, {ident}.",
                  f"  {h['abstract']}" if h["abstract"] else "  (no abstract)"]
    return "\n".join(lines).rstrip() + "\n"


def pub_year_query(query: str, since: Optional[int], until: Optional[str]) -> str:
    """The Europe PMC query with its PUB_YEAR range: from `since`, up to the year of `until`."""
    if not since and not until:
        return f"({query})"
    return f"({query}) AND PUB_YEAR:[{since or 1800} TO {until[:4] if until else 3000}]"


def after_until(record: dict, until: Optional[str]) -> bool:
    """A record first published after `until` (a full date; a year is the query's own bound)."""
    if not until or len(until) < 10:
        return False
    first = record.get("firstPublicationDate") or record.get("electronicPublicationDate") or ""
    return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", first)) and first > until


def europe_pmc(query: str, since: Optional[int], size: int, until: Optional[str] = None) -> list[dict]:
    import urllib.parse
    import urllib.request
    q = pub_year_query(query, since, until)
    url = EUROPE_PMC + "?" + urllib.parse.urlencode({"query": q, "format": "json", "resultType": "core",
                                                     "pageSize": str(size)})  # Europe PMC's relevance order
    req = urllib.request.Request(url, headers={"User-Agent": "manuscript-skills (referee literature search)"})
    for attempt in range(2):  # a search answers in seconds or not at all: two short tries, never minutes per query
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.load(r).get("resultList", {}).get("result", [])
        except (OSError, ValueError):
            if attempt == 1:
                raise
    return []


@app.command()
def literature(
    out: Annotated[Path, typer.Argument(dir_okay=False, help="The file to write, e.g. WORK/literature.md")],
    paper: Paper,
    query: Annotated[list[str], typer.Option("--query", help="A search on the paper's topic; repeat for each")],
    since: Annotated[Optional[int], typer.Option(help="The first publication year to search")] = None,
    until: Annotated[Optional[str], typer.Option(help="The last year (2023) or date (2023-05-31) to search; by "
                                                      "default the date the paper states, else the newest year "
                                                      "among its references")] = None,
    per_query: Annotated[int, typer.Option("--per-query", help="Records per query")] = 15,
) -> None:
    """Recent literature on the paper's topic for the practitioner seat, never the paper itself, texts about it, or
    work published after the manuscript."""
    text = paper.read_text(encoding="utf-8")
    title = next((line.lstrip("# ").strip() for line in text.splitlines() if line.startswith("# ")), "")
    try:
        bound, how = (_until(until), "given with --until") if until else upper_date(text)
    except Refused as e:
        typer.echo(str(e), err=True)
        raise typer.Exit(2)
    results, failed = [], []
    for q in query:
        try:
            results += europe_pmc(q, since, per_query, bound)
        except (OSError, ValueError):
            failed.append(q)
    later = [r for r in results if after_until(r, bound)]
    hits = literature_hits([r for r in results if not after_until(r, bound)], title)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(literature_markdown(hits, query, since, failed, bound, how), encoding="utf-8")
    typer.echo(json.dumps({"out": str(out), "records": len(hits), "not_searched": failed, "until": bound,
                           "until_from": how or None, "left_out_as_later": len(later)}, indent=2))
    if bound is None:
        typer.echo("The paper states no date and its references give no year, so the search has no upper date: "
                   "give --until with the manuscript's date, so no seat reads work the authors could not cite.",
                   err=True)


def defender_brief(workspace: Path, files: list[str]) -> str:
    """The defender brief of references/adjudication.md ("The defender brief"), filled with the workspace and its files,
    so the coordinator never writes one by hand."""
    text = (Path(__file__).resolve().parents[1] / "references" / "adjudication.md").read_text(encoding="utf-8")
    section = re.search(r"^### The defender brief\n(.*?)(?=^#|^[^>\n])", text, re.S | re.M)
    if not section:
        raise Refused("references/adjudication.md has no quoted brief under \"The defender brief\".")
    quoted = [line[2:] if line.startswith("> ") else line.lstrip(">") for line in section.group(1).splitlines()]
    body = "\n".join(quoted).strip()
    paragraphs = [" ".join(l.strip() for l in p.splitlines()) if not re.match(r"\s*\d+\.", p) else
                  re.sub(r"\n\s+", " ", p) for p in body.split("\n\n")]
    named = ", ".join(f"`{f}`" for f in files)
    out = "\n\n".join(paragraphs).replace("{workspace}", workspace.resolve().as_posix()).replace("{files}", named)
    left = re.findall(r"\{[a-z_]+\}", out)
    if left:
        raise Refused(f"The defender brief in references/adjudication.md has a placeholder this script does not fill: {left[0]}")
    return out + "\n"


@app.command()
def defender(
    work: Annotated[Path, typer.Argument(file_okay=False, help="This skill's folder in the run")],
    paper: Paper,
    findings: Annotated[Path, typer.Option("--findings", exists=True, dir_okay=False,
                                           help="The merged findings (findings.merged.json)")],
    supplement: Supplement = None,
    files: Files = None,
    file: File = None,
    all_files: AllFiles = False,
    drop: Annotated[Optional[list[str]], typer.Option("--drop", help="ID=REASON for a finding dropped before the defence")] = None,
    seed: Annotated[Optional[int], typer.Option(help="Seed of the order; by default one from the file's contents")] = None,
    width: Width = 1600,
    figures_dir: FiguresDir = None,
) -> None:
    """The defender's workspace (WORK/defender) with the findings stripped of who raised them, and the id map."""
    try:
        raw = findings.read_bytes()
        try:
            merged = json.loads(raw.decode("utf-8"))
        except ValueError as exc:
            raise Refused(f"{findings.name} is not JSON: {exc}") from exc
        seed = seed if seed is not None else int.from_bytes(hashlib.sha256(raw).digest()[:4], "big")
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="defender-workspace-") as scratch:
            prepared = prepare(paper, supplement or [], files, file or [], all_files, width, Path(scratch), figures_dir)
            replaced: list[dict[str, Any]] = []
            packet, mapping, dropped, warnings = defence_packet(merged, pairs(drop, "--drop"), seed, prepared.names,
                                                                replaced)
            workspace = next_free(work / "defender")
            prepared.install(workspace)
            (workspace / "findings-to-answer.json").write_text(
                json.dumps({"findings": packet}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            attempt = workspace.name.removeprefix("defender")
            brief = work / "briefs" / f"defender{attempt}.md"
            brief.parent.mkdir(parents=True, exist_ok=True)
            brief.write_text(defender_brief(workspace, [*prepared.listing(), "findings-to-answer.json"]), encoding="utf-8")
            ids = work / f"defence-ids{attempt}.json"
            record_build(work, workspace, brief, [*prepared.listing(), "findings-to-answer.json"], seat="defender",
                         ids=ids.name)
            ids.write_text(json.dumps({"seed": seed, "findings": findings.name, "map": mapping,
                                       "dropped_before_defence": dropped, "replaced_ids": replaced},
                                      indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    except Refused as exc:
        refuse(str(exc))
        return
    typer.echo(json.dumps({"workspace": str(workspace.resolve()), "brief": str(brief.resolve()), "findings_to_answer": len(packet),
                           "ids": str(ids.resolve()), "dropped_before_defence": dropped,
                           "files": [*prepared.listing(), "findings-to-answer.json"], "left_out": prepared.left_out,
                           "replaced_ids": [f"{r['id']} ({r['original']}): {', '.join(r['named'])} → another concern"
                                            for r in replaced],
                           "warnings": prepared.warnings + warnings}, indent=2, ensure_ascii=False))


def complete_answers(folder: Path, asked: set[str]) -> list[dict[str, Any]]:
    """Each complete answer a stopped defender left in FOLDER, to a concern it was asked, once: from its defence.json
    or the copy a stalled session left, read object by object, since a file cut off in the middle does not parse."""
    outcomes = check_findings().DEFENCE_OUTCOMES
    best: dict[str, dict[str, Any]] = {}
    for path in (folder / "defence.json", folder / "seat-partial" / "defence.json"):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        found: dict[str, dict[str, Any]] = {}
        at = text.find("[")
        while (at := text.find("{", at + 1)) >= 0:
            try:
                answer, end = json.JSONDecoder().raw_decode(text, at)
            except ValueError:
                continue
            at = end - 1
            if str(answer.get("id")) in asked and answer.get("outcome") in outcomes:
                found[str(answer["id"])] = answer
        best = max(best, found, key=len)
    return list(best.values())


def kept_answers(work: Path, attempt: str) -> list[dict[str, Any]]:
    """The answers `again --keep-answers` carried into this attempt of the defender from the ones before it."""
    path = work / f"defence-kept{attempt}.json"
    return json.loads(path.read_text(encoding="utf-8"))["answers"] if path.is_file() else []


@app.command()
def again(
    work: Annotated[Path, typer.Argument(exists=True, file_okay=False, help="This skill's folder in the run")],
    name: Annotated[str, typer.Argument(help="The workspace to build again: a seat's folder under WORK/seats "
                                             "(skeptic, skeptic@codex, skeptic.2) or defender, defender.2")],
    keep_answers: Annotated[bool, typer.Option("--keep-answers", help="The defender only: keep each complete answer "
                                               "the stopped attempt wrote (a cut-off file too) and give the new one "
                                               "the concerns still open")] = False,
) -> None:
    """One seat's or the defender's workspace again, as SEAT.N, after a run that stopped (a usage limit): the files
    the first build gave it, none the seat wrote, and its brief with the new folder; the defender's id map too, and
    with --keep-answers only the concerns it had not answered."""
    try:
        source = work / name if name.startswith("defender") else work / "seats" / name
        if not source.is_dir():
            raise Refused(f"No workspace {source.relative_to(work).as_posix()} in {work}.")
        builds = json.loads((work / BUILDS).read_text(encoding="utf-8")) if (work / BUILDS).is_file() else []
        rel = source.relative_to(work).as_posix()
        record = next((b for b in reversed(builds) if b["workspace"] == rel), None)
        brief = work / (record["brief"] if record else f"briefs/{source.name}.md")
        if not brief.is_file():
            raise Refused(f"No brief for {rel}: expected {brief.relative_to(work).as_posix()}.")
        warnings = []
        if record:
            given = [f for f in record["files"] if not f.startswith("figures/")]
            given += ["figures"] if any(f.startswith("figures/") for f in record["files"]) else []
        else:  # built before the record: what was there when its brief was written, nothing the seat wrote later
            written = brief.stat().st_mtime + 1
            given = sorted({p.relative_to(source).parts[0] if p.relative_to(source).parts[0] == "figures"
                            else p.relative_to(source).as_posix()
                            for p in source.rglob("*") if p.is_file() and p.stat().st_mtime <= written})
            warnings.append(f"{rel} was built before builds.json: its files were taken as those older than its brief; "
                            "check the list.")
        missing = [f for f in given if not (source / f).exists()]
        if missing:
            raise Refused(f"{rel} lacks files its build gave it: {', '.join(missing)}; build it with the first command.")
        base = re.sub(r"\.\d+$", "", source.name)
        kept: list[dict[str, Any]] = []
        asked: dict[str, Any] = {}
        if keep_answers:
            if base != "defender":
                raise Refused("--keep-answers is for the defender: a referee's reading starts again whole.")
            asked = json.loads((source / "findings-to-answer.json").read_text(encoding="utf-8"))
            written = complete_answers(source, {str(f["id"]) for f in asked["findings"]})
            if not written:
                raise Refused(f"{rel} holds no complete answer to keep; build it again without --keep-answers.")
            asked["findings"] = [f for f in asked["findings"] if str(f["id"]) not in {str(a["id"]) for a in written}]
            if not asked["findings"]:
                raise Refused(f"{rel} answers every concern it was given: adjudicate it as it is.")
            earlier = kept_answers(work, source.name.removeprefix("defender"))
            kept = earlier + written
        target = next_free(source.with_name(base))
        target.mkdir(parents=True)
        for f in given:
            if (source / f).is_dir():
                shutil.copytree(source / f, target / f)
            else:
                (target / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source / f, target / f)
        text = brief.read_text(encoding="utf-8")
        forms = {str(source.resolve()): str(target.resolve()),  # as fill_brief and defender_brief write them
                 source.resolve().as_posix(): target.resolve().as_posix()}
        named = re.compile("|".join(re.escape(old) for old in sorted(forms, key=len, reverse=True)) + r"(?![\w.@-])")
        if not named.search(text):
            shutil.rmtree(target)
            raise Refused(f"{brief.name} does not name {rel}'s folder, so its brief cannot be moved to the new one.")
        text = named.sub(lambda m: forms[m.group(0)], text)  # one pass: the new name holds the old one
        new_brief = brief.with_name(f"{target.name}.md")
        new_brief.write_text(text, encoding="utf-8")
        files = record["files"] if record else given
        extra: dict[str, Any] = {"seat": record.get("seat") if record else seat_of(base), "again_from": rel}
        out: dict[str, Any] = {}
        if base == "defender":
            ids_old = work / (record.get("ids") if record and record.get("ids") else
                              f"defence-ids{source.name.removeprefix('defender')}.json")
            if not ids_old.is_file():
                raise Refused(f"No id map {ids_old.name} for {rel}: the defender's answers could not be read back.")
            ids_new = work / f"defence-ids{target.name.removeprefix('defender')}.json"
            shutil.copyfile(ids_old, ids_new)
            extra["ids"] = ids_new.name
            out["ids"] = str(ids_new.resolve())
        if kept:
            (target / "findings-to-answer.json").write_text(json.dumps(asked, indent=2, ensure_ascii=False) + "\n",
                                                            encoding="utf-8")
            (work / f"defence-kept{target.name.removeprefix('defender')}.json").write_text(
                json.dumps({"answers": kept}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            out |= {"answers_kept": len(kept), "findings_to_answer": len(asked["findings"])}
        record_build(work, target, new_brief, files, **extra)
    except Refused as exc:
        refuse(str(exc))
        return
    typer.echo(json.dumps({"workspace": str(target.resolve()), "brief": str(new_brief.resolve()), "from": rel,
                           "files": files, **out, "warnings": warnings}, indent=2, ensure_ascii=False))


def json_trouble(text: str, exc: ValueError) -> str:
    """Why a seat's JSON does not parse, said so the fix is plain: a complete document followed by stray text (a
    closing brace too many) is named with the stray text and where it starts."""
    stripped = text.lstrip()
    try:
        _, end = json.JSONDecoder().raw_decode(stripped)
    except ValueError:
        return str(exc)
    after = stripped[end:]
    rest = after.strip()
    line = text.count("\n", 0, len(text) - len(stripped) + end + len(after) - len(after.lstrip())) + 1
    return (f"one complete JSON document, then stray text from line {line}: {rest[:40]!r}. Keep the seat's file as "
            f"it is; save the document before the stray text as a copy in a seat folder of its own (with a note "
            f"that says what was cut), and merge that.")


@app.command()
def merge(
    work: Annotated[Path, typer.Argument(file_okay=False, exists=True, help="This skill's folder in the run")],
    seats: Annotated[list[str], typer.Argument(help="The seats' workspace names under WORK/seats (evidence-statistics, skeptic@codex, ...)")],
    replace: Annotated[bool, typer.Option("--replace", help="Write over an existing findings.merged.json")] = False,
) -> None:
    """The seats' findings.json files as one, WORK/findings.merged.json: each finding and strength with its `seat`,
    each seat's `report` in `reports`. A retry's attempt suffix comes off (the folder skeptic.2 is the seat skeptic);
    a model suffix stays, as manuscript-other-models asks: skeptic@codex's records name the seat skeptic@codex, and
    its ids take the CLI's letter (C Claude Code, X Codex, G Gemini, A Antigravity; another CLI its first letter), SK-1 becoming
    SKX-1. An id an earlier seat in the list already used takes its prefix's next free number. Either way the record
    keeps `original_id` and `from_workspace`, and that seat's own references to it are rewritten. One without its
    seat's prefix is listed, to renumber."""
    out = work / "findings.merged.json"
    if out.exists() and not replace:
        refuse(f"{out} exists; pass --replace to write over it.")
        return
    merged: dict = {"findings": [], "strengths": [], "reports": []}
    summary, unprefixed, missing, renumbered = {}, [], [], []
    taken: set[str] = set()
    # A folder's name has no colon (skeptic-nar): the build's record says which seat it is (skeptic:nar).
    built = {Path(b["workspace"]).name: str(b["seat"]) for b in
             (json.loads((work / BUILDS).read_text(encoding="utf-8")) if (work / BUILDS).is_file() else []) if b.get("seat")}
    for name in seats:
        path = work / "seats" / name / "findings.json"
        if not path.is_file():
            missing.append(name)
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as exc:
            refuse(f"{path} is not JSON: {json_trouble(path.read_text(encoding='utf-8', errors='replace'), exc)}")
            return
        data = {"findings": data} if isinstance(data, list) else data
        seat, model = seat_and_model(name)
        seat = built.get(name, seat)
        moved = model_ids(data, model, name) if model else {}
        renamed = free_ids(data, taken, name)
        moved = {old: renamed.get(new, new) for old, new in moved.items()} | {
            old: new for old, new in renamed.items() if old not in moved.values()}
        renumbered += [{"workspace": name, "from": old, "to": new} for old, new in moved.items()]
        if ":" in seat:  # the seat of one journal's panel, or a custom one: the build knows it, whatever it called itself
            named = lambda given, own=seat: f"{own}@{model}" if model else own
        else:
            named = (lambda given: f"{seat_of(given)}@{model}") if model else seat_of
        for f in data.get("findings") or []:
            f["seat"] = named(str(f.get("seat") or seat))
            if not re.match(r"[A-Z]{2}[A-Z]?-\d+$", str(f.get("id") or "")):
                unprefixed.append(f"{name}: {f.get('id')}")
            merged["findings"].append(f)
        for st in data.get("strengths") or []:
            st["seat"] = named(str(st.get("seat") or seat))
            merged["strengths"].append(st)
        report = data.get("report")
        if report:
            merged["reports"].append({**report, "seat": named(str(report.get("seat") or seat))})
        summary[name] = {"findings": len(data.get("findings") or []), "strengths": len(data.get("strengths") or []),
                         "report": bool(report)}
    if missing:
        refuse(f"No findings.json for: {', '.join(missing)} (looked in {work / 'seats'}).")
        return
    out.write_text(json.dumps(merged, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    typer.echo(json.dumps({"merged": str(out.resolve()), "seats": summary, "ids_without_prefix": unprefixed,
                           "renumbered": renumbered}, indent=2, ensure_ascii=False))


CLI_LETTER = {"claude": "C", "codex": "X", "gemini": "G", "agy": "A"}
ATTEMPT = re.compile(r"(?:\.\d+)+$")


def seat_and_model(workspace: str) -> tuple[str, str]:
    """A workspace's seat without its model or attempt, and the model it ran on ('' for the host):
    skeptic@codex.2 gives ("skeptic", "codex")."""
    bare = ATTEMPT.sub("", workspace.strip())
    seat, _, model = bare.partition("@")
    return seat_of(seat), model.lower()


def model_ids(data: dict, model: str, workspace: str) -> dict[str, str]:
    """Add the CLI's letter to each id of a seat run on another model, in place (SK-1 becomes SKX-1), rewriting the
    seat's own references; returns old id to new id."""
    letter = CLI_LETTER.get(model, model[:1].upper())
    records = [r for key in ("findings", "strengths") for r in data.get(key) or [] if isinstance(r, dict)]
    moved = {}
    for r in records:
        m = re.match(r"([A-Z]{2})-(\d+)$", str(r.get("id") or ""))
        if m:
            moved[m.group(0)] = f"{m.group(1)}{letter}-{m.group(2)}"
    rewrite(data, records, moved, workspace)
    return moved


def rewrite(data: dict, records: list[dict], moved: dict[str, str], workspace: str) -> None:
    """Rename ids as `moved` says in one seat's records and in every field that names one, its report's included."""
    def swap(value: Any) -> Any:
        if isinstance(value, str):
            return moved.get(value, value)
        if isinstance(value, list):
            return [swap(v) for v in value]
        if isinstance(value, dict):
            return {k: swap(v) for k, v in value.items()}
        return value
    if moved and isinstance(data.get("report"), dict):
        data["report"] = swap(data["report"])
    for r in records:
        old = str(r.get("id") or "")
        for key, value in list(r.items()):
            if key != "id":
                r[key] = swap(value)
        if old in moved:
            r.update({"id": moved[old], "from_workspace": workspace})
            r.setdefault("original_id", old)


def free_ids(data: dict, taken: set[str], workspace: str) -> dict[str, str]:
    """Give each finding or strength of one seat whose id an earlier seat took the next free number of its prefix,
    in place, and rewrite the seat's own references to it (any field of its findings, strengths or report naming the
    old id exactly). Adds the seat's ids to `taken`; returns old id to new id."""
    records = [r for key in ("findings", "strengths") for r in data.get(key) or [] if isinstance(r, dict)]
    own = {str(r.get("id")) for r in records if r.get("id")}
    moved: dict[str, str] = {}
    for r in records:
        old = str(r.get("id") or "")
        if not old or old not in taken or old in moved:
            continue
        m = re.match(r"(.*?)(\d+)$", old)
        stem, n = (m.group(1), int(m.group(2))) if m else (old + "-", 1)
        while f"{stem}{n}" in taken or f"{stem}{n}" in own:
            n += 1
        moved[old] = f"{stem}{n}"
        taken.add(moved[old])
    rewrite(data, records, moved, workspace)
    taken.update(str(r.get("id")) for r in records if r.get("id"))
    return moved


CHECK_FINDINGS_PY = Path(__file__).resolve().parent / "check_findings.py"
GUARD_PY = SKILL.parent / "manuscript-prose-edit" / "scripts" / "guard.py"


@functools.cache
def guard() -> ModuleType:
    """The claim guard beside this skill: its sentence segmentation is the one the skills share."""
    spec = importlib.util.spec_from_file_location("workspaces_guard", GUARD_PY)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["workspaces_guard"] = module  # dataclasses resolve their module through sys.modules
    spec.loader.exec_module(module)
    return module


def _flat(text: str) -> str:
    """Whitespace collapsed and emphasis marks set aside, so a quote copied from the paper meets its sentence."""
    return " ".join(re.sub(r"[*_`]+", "", str(text)).split())


class Sentences:
    """The paper's sentences, to say which ones a quote lies in."""

    def __init__(self, paper_text: str) -> None:
        self.texts = [_flat(s.text) for s in guard().segment(paper_text)]
        self.joined, self.starts, at = "", [], 0
        for text in self.texts:
            self.starts.append(at)
            self.joined += text + " "
            at += len(text) + 1

    def of(self, quote: Any) -> set[int]:
        """The sentences a quote lies in (all it spans), or none when the paper does not hold it."""
        flat = _flat(quote or "")
        if len(flat) < 3:
            return set()
        found: set[int] = set()
        start = self.joined.find(flat)
        while start != -1:
            end = start + len(flat)
            found |= {i for i, s0 in enumerate(self.starts) if s0 < end and start < s0 + len(self.texts[i])}
            start = self.joined.find(flat, start + 1)
        return found


def reference_links(findings: list[dict[str, Any]], reference: list[dict[str, Any]], sentences: Sentences
                    ) -> dict[str, list[dict[str, Any]]]:
    """For each referee concern, the reference-check findings whose quote shares a sentence of the paper with it."""
    placed = []
    for r in reference:
        if not isinstance(r, dict):
            continue
        quotes = [r.get("quote")] + [e.get("quote") for e in r.get("evidence") or [] if isinstance(e, dict)]
        where = set().union(*(sentences.of(q) for q in quotes if q)) if quotes else set()
        quote = next((q for q in quotes if q and sentences.of(q)), r.get("quote"))
        if where:
            placed.append((where, {"id": r.get("id"), "summary": r.get("summary"), "quote": quote}))
    out: dict[str, list[dict[str, Any]]] = {}
    for f in findings:
        if not isinstance(f, dict) or f.get("route") == "dropped":
            continue
        mine = sentences.of(f.get("quote"))
        linked = [item for where, item in placed if where & mine]
        if linked:
            out[str(f.get("id"))] = linked
    return out


def map_links(findings: list[dict[str, Any]], argument_map: dict[str, Any], sentences: Sentences
              ) -> dict[str, list[dict[str, Any]]]:
    """For each referee concern, the argument map's flags whose nodes quote a sentence of the paper the concern
    quotes: its findings (finding_ids) and the flags a second reading kept on the graph alone (graph_only)."""
    quotes = {str(n.get("id")): n.get("quote") for n in argument_map.get("nodes") or [] if isinstance(n, dict)}
    placed = []
    for flag in argument_map.get("flags") or []:
        if not isinstance(flag, dict):
            continue
        node_quotes = [quotes.get(str(x)) for x in [flag.get("node"), *(flag.get("nodes") or [])] if quotes.get(str(x))]
        where = set().union(*(sentences.of(q) for q in node_quotes)) if node_quotes else set()
        if where:
            item = {"kind": flag.get("kind"), "why": flag.get("why"), "node": flag.get("node"),
                    "quote": quotes.get(str(flag.get("node"))) or node_quotes[0]}
            item |= {"finding_ids": flag["finding_ids"]} if flag.get("finding_ids") else {}
            item |= {"graph_only": flag["graph_only"]} if flag.get("graph_only") else {}
            placed.append((where, item))
    out: dict[str, list[dict[str, Any]]] = {}
    for f in findings:
        if not isinstance(f, dict) or f.get("route") == "dropped":
            continue
        mine = sentences.of(f.get("quote"))
        linked = [item for where, item in placed if where & mine]
        if linked:
            out[str(f.get("id"))] = linked
    return out


@functools.cache
def check_findings() -> ModuleType:
    """check_findings.py beside this script: its tables of allowed values are the ones adjudicate checks against."""
    spec = importlib.util.spec_from_file_location("workspaces_check_findings", CHECK_FINDINGS_PY)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["workspaces_check_findings"] = module
    spec.loader.exec_module(module)
    return module


def replaced_asks(findings: list[dict]) -> list[str]:
    """Members of one group whose own ask (`change_my_mind`) was replaced by a text another member of the group also
    got: a group's general action written over each referee's specific one, which loses what the referee asked."""
    shared: dict[tuple[str, str], list[dict]] = {}
    for f in findings:
        if f.get("group") and f.get("original_change_my_mind"):
            shared.setdefault((str(f["group"]), " ".join(str(f.get("change_my_mind") or "").split())), []).append(f)
    out = []
    for (group, _), members in shared.items():
        if len(members) > 1:
            out += [f"{f.get('id')} (group {group}): its own ask \"{str(f['original_change_my_mind'])[:120]}\" was "
                    "replaced by the text its group's other members got; keep the specific ask under the group's action"
                    for f in members]
    return out


GROUP_FIELDS = ("severity", "triage", "stage", "route", "hand_to", "placement", "cost")
# A report item's severity (stage-findings.md) in the adjudicated findings' terms (check_findings.py).
ITEM_SEVERITY = {"blocker": "blocker", "major": "major", "minor": "optional", "info": "optional",
                 "optional": "optional", "uncertain": "uncertain", "unknown": "uncertain"}
def item_groups(items: list[Any], given: dict[str, Any], findings: dict[str, dict]
                ) -> tuple[dict[str, Any], dict[str, str], list[str]]:
    """The report's items (the stage_findings.py items file: each root cause with `merges`) as decision groups: one
    group per item, its fields read from the item (severity, stage, route, author-required for a decision, hand_to
    from `owner`, triage, placement, cost). A group the coordinator already wrote for the same findings keeps its name
    and its fields; the item fills only what it lacks. Never a member's `concern` or `change_my_mind`: the item's
    action is the group's, the asks stay each referee's. Returns the groups, each finding's item, and problems."""
    groups = {name: dict(spec or {}) for name, spec in given.items()}
    by_set = {frozenset(map(str, spec.get("findings") or [])): name for name, spec in groups.items()}
    item_of: dict[str, str] = {}
    problems: list[str] = []
    for item in items:
        if not isinstance(item, dict) or not item.get("merges"):
            continue
        iid, merges = str(item.get("id") or "?"), [str(m) for m in item["merges"]]
        bad = False
        for fid in merges:
            if fid not in findings:
                problems.append(f"Item {iid} merges {fid}, which the findings file does not have.")
                bad = True
            elif fid in item_of:
                problems.append(f"{fid} is merged by two items, {item_of[fid]} and {iid}; a concern belongs to one "
                                "root cause.")
                bad = True
            else:
                item_of[fid] = iid
        if bad:
            continue
        spec: dict[str, Any] = {"findings": merges}
        if item.get("severity") is not None:
            spec["severity"] = ITEM_SEVERITY.get(str(item["severity"]), item["severity"])
        for key in ("stage", "route", "hand_to", "triage", "placement", "cost"):
            if item.get(key) is not None:
                spec[key] = item[key]
        if "route" not in spec and item.get("decision"):
            spec["route"] = "author-required"
        if "hand_to" not in spec and item.get("owner") in check_findings().HAND_TO:
            spec["hand_to"] = item["owner"]
        name = by_set.get(frozenset(merges))
        if name is not None:
            groups[name] = {**spec, **{k: v for k, v in groups[name].items() if v is not None}}
        else:
            groups[iid if iid not in groups else f"{iid} (item)"] = spec
    return groups, item_of, problems


# Capitalised words that name no specific: a paper's parts and display items, identifiers in general.
_GENERIC_TERMS = {"table", "tables", "figure", "figures", "fig", "results", "methods", "abstract", "discussion",
                  "introduction", "supplementary", "supplement", "id", "ids"}


_NOT_NAMED = re.compile(
    r"\b(?:https?://|doi:\s*|10\.\d{4,9}/)\S+"                     # a link or a DOI
    r"|\b[A-Z][A-Za-z'-]+(?:\s+(?:and|&)\s+[A-Z][A-Za-z'-]+)?\s+et\s+al\.?(?:,?\s*\(?\d{4}[a-z]?\)?)?"  # Chen et al. (2021)
    r"|\([A-Z][A-Za-z'-]+(?:\s+(?:and|&)\s+[A-Z][A-Za-z'-]+)?,?\s+\d{4}[a-z]?\)")  # (Chen, 2021)


def named_terms(text: str) -> list[str]:
    """The named specifics of an ask: a word with a digit (3D, U-Net2) or a capital after a sentence's first word
    (Cellpose, StarDist, FRN), the ones a general action drops. A compound counts by its named part
    (Zernike-parameterized is Zernike); a citation, a DOI, a link and a lone capital (I) name nothing to keep."""
    out: list[str] = []
    for sentence in re.split(r"(?<=[.;:!?])\s+", _NOT_NAMED.sub(" ", str(text))):
        for n, word in enumerate(re.findall(r"[A-Za-z0-9][A-Za-z0-9/-]*", sentence)):
            whole = any(c.isdigit() for c in word) and any(c.isalpha() for c in word)  # ResNet-50, U-Net2: one name
            for part in [word] if whole else [p for p in re.split(r"[-/]", word) if p]:
                if len(part) < 2:
                    continue
                if (any(c.isdigit() for c in part) and any(c.isalpha() for c in part)) or (
                        n and any(c.isupper() for c in part)):
                    if part.lower() not in _GENERIC_TERMS and part.lower() not in (w.lower() for w in out):
                        out.append(part)
    return out


_STOP = {"the", "and", "that", "this", "with", "from", "which", "their", "there", "would", "should", "could", "about",
         "into", "than", "then", "them", "they", "what", "when", "where", "whether", "also", "each", "only", "such",
         "these", "those", "have", "been", "were", "will", "more", "most", "some", "other", "show", "shows", "please",
         "authors", "paper", "manuscript"}


def covered(ask: str, said: str) -> float:
    """The share of an ask's content words (four letters or more, not common words) that the item's text holds."""
    words = {w for w in re.findall(r"[a-z][a-z0-9-]{3,}", str(ask).lower()) if w not in _STOP}
    return sum(1 for w in words if w in said) / len(words) if words else 1.0


OFTEN = 10  # a paper's own abbreviation, used this often, is its vocabulary and names no specific


def _reference_split(paper: str) -> tuple[str, str]:
    m = re.search(r"(?im)^#{1,6}\s*(?:\d+\.?\s*)?(?:references|bibliography|literature cited|works cited)\s*$"
                  r"|\\begin\{thebibliography\}", paper)
    return (paper[:m.start()], paper[m.start():]) if m else (paper, "")


def context_term(term: str, body: str, references: str) -> bool:
    """A named term that is no specific to keep: an abbreviation the paper uses throughout (RNAi, TL, WT), or an
    author of its reference list, whom a referee names for context."""
    stem = term[:-1] if len(term) > 2 and term.endswith("s") else term
    capitals = sum(c.isupper() for c in stem)
    if capitals >= 2 and len(stem) <= 6 and not any(c.isdigit() for c in stem):
        return len(re.findall(rf"(?<![\w-]){re.escape(stem)}s?(?![\w])", body)) >= OFTEN
    if capitals == 1 and stem[0].isupper() and stem.isalpha():  # "Ross JM", "Ross, J.", "Ivanova, Petrov (2021)"
        author = re.search(rf"(?<![\w-]){re.escape(term)}(?:,?\s+[A-Z]{{1,3}}\b\.?|,\s+(?:et\b|[A-Z][\w'’-]+)[^.\n]{{0,80}}?"
                           rf"\(?(?:19|20)\d{{2}}|\s*\((?:19|20)\d{{2}})", references)
        prose = re.sub(r"\([^()]*\b(?:19|20)\d{2}[^()]*\)", " ", body)
        return bool(author) and not re.search(rf"(?<![\w-]){re.escape(term)}(?!\s+(?:et\b|and\b|&)|['’]s)\b", prose)
    return False


def quote_problems(items: list[Any], paper: str) -> list[str]:
    """The report's own rules for an item's quote, before the adjudication's last round: three words, in the paper."""
    held = " ".join(paper.split())
    out = []
    for item in items:
        quote = str(item.get("quote") or "").strip() if isinstance(item, dict) else ""
        if not quote:
            continue
        if len(quote.split()) < 3:
            out.append(f"Item {item.get('id')}: its quote has fewer than three words (“{quote}”); quote enough to find "
                       "the passage once.")
        elif " ".join(quote.split()) not in held:
            out.append(f"Item {item.get('id')}: its quote is not word for word in the manuscript: “{quote[:80]}”.")
    return out


def run_paper(work: Path) -> str:
    """The manuscript's text, marks aside, from the run WORK belongs to; empty when WORK is in no run."""
    try:
        path = Path(__file__).resolve().parents[2] / "manuscript-dashboard" / "scripts" / "stage_check.py"
        spec = importlib.util.spec_from_file_location("workspaces_stage_check", path)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        run = work.resolve().parent
        inputs = module.input_texts(run, json.loads((run / "run.json").read_text(encoding="utf-8")))
        return "\n".join(t for i in inputs for t in [*i["clean"], *i["marked"]])
    except (OSError, ValueError, KeyError, IndexError):
        return ""


def asks_left_out(items: list[Any], findings: dict[str, dict], paper: str = "") -> list[str]:
    """Members whose own ask names a specific (a mode, a tool, a dataset, a table) that the item merging them never
    names, in its summary, detail or action: keep that ask under the item's action. With the paper's text, its
    everyday abbreviations and its references' authors are context, not specifics."""
    out = []
    body, references = _reference_split(paper)
    for item in items:
        if not isinstance(item, dict):
            continue
        said = " ".join([*(str(item.get(k) or "") for k in ("summary", "detail", "action", "quote")),
                         *map(str, item.get("options") or [])]).lower()
        for fid in map(str, item.get("merges") or []):
            f = findings.get(fid)
            if not f or f.get("route") == "dropped":
                continue
            ask = f.get("original_change_my_mind") or f.get("change_my_mind") or ""
            missing = [t for t in named_terms(ask) if not re.search(  # singular and plural are one name
                r"(?<![a-z0-9])" + re.escape(t.lower().removesuffix("s") or t.lower()) + r"s?(?![a-z0-9])", said)
                and not (paper and context_term(t, body, references))]
            if missing and covered(ask, said) < 0.6:  # an ask whose content the item mostly says is not left out
                action = " ".join(str(item.get("action") or "").split())[:160]
                out.append(f"{fid} (item {item.get('id')}): its own ask names {', '.join(missing)}, which the item "
                           f"does not. Ask: \"{' '.join(str(ask).split())[:160]}\" Item's action: \"{action}\"; "
                           "keep the ask under the action, or say why it is covered")
    return out


def drafted_evidence(answer: dict[str, Any]) -> str:
    """The defender's answer in the words verdict_evidence takes (adjudication.md, section 6): the coordinator keeps,
    shortens or replaces it."""
    note = str(answer.get("note") or "").strip()
    quote, where = answer.get("quote"), answer.get("location")
    cited = f" Answering text: “{quote}” ({where})." if quote else ""
    looked = answer.get("looked_in") or []
    if answer.get("outcome") == "partly answered":
        return f"Partly answered: {note}{cited} Open part: {answer.get('open_part') or '(not stated)'}".strip()
    if answer.get("outcome") == "not answered":
        return (note + (f" The defender looked in: {'; '.join(map(str, looked))}." if looked else "")).strip()
    return (note + cited).strip()


def value_problems(where: str, fields: dict[str, Any]) -> list[str]:
    """Each value of a closed field check_findings.py would refuse, said where it was set."""
    out = []
    checks = check_findings()
    meanings = {"cost": {**checks.COST_WORDS, "unknown": "not known yet"}}
    for key, allowed in checks.ENUM_FIELDS:
        value = fields.get(key)
        if value is not None and value not in allowed:
            words = meanings.get(key, {})
            listed = ", ".join(f"{v} ({words[v]})" if v in words else str(v) for v in allowed)
            out.append(f"{where} sets {key} to '{value}', which check_findings.py refuses: {key} is one of "
                       f"{listed}." + (" Say the cost in plain words in the report; the field takes one of these."
                                       if key == "cost" else ""))
    return out


def adjudicated(merged: dict[str, Any], mapping: dict[str, str], dropped: dict[str, str], answers: list[dict[str, Any]],
                decisions: dict[str, Any], items: Optional[list[Any]] = None,
                paper: str = "") -> tuple[dict[str, Any], dict[str, Any]]:
    """The merged findings with the defence on each, through the id map, and the coordinator's decisions applied:
    `groups` (NAME: {findings: [ids], severity, triage, stage, route, hand_to, placement, cost}) and `findings` (ID:
    any fields, `verdict` and `verdict_evidence` among them; a new `concern` on a partly answered finding keeps the
    referee's words as `original_concern` and sets `narrowed`). With the report's `items`, each item is a group
    (`item_groups`) and its members carry `report_item`. Returns the file and what is left to judge."""
    DEFENCE_OUTCOMES = check_findings().DEFENCE_OUTCOMES
    out = json.loads(json.dumps(merged))
    findings = {str(f.get("id")): f for f in out.get("findings", []) if isinstance(f, dict)}
    problems: list[str] = []
    by_original: dict[str, dict[str, Any]] = {}
    for a in answers:
        did = str(a.get("id"))
        if did not in mapping:
            problems.append(f"The defence answers {did}, which the id map does not have.")
            continue
        if a.get("outcome") not in DEFENCE_OUTCOMES:
            problems.append(f"{did} ({mapping[did]}): the outcome '{a.get('outcome')}' is none of "
                            f"{', '.join(DEFENCE_OUTCOMES)}.")
            continue
        by_original[mapping[did]] = a
    unanswered = sorted(d for d, fid in mapping.items() if fid not in by_original)
    for fid, f in findings.items():
        if fid in dropped:  # dropped before the defence: final, whatever route the seat proposed
            if f.get("route") not in (None, "dropped"):
                f.setdefault("route_proposed_by_seat", f["route"])
            f["route"], f["drop_reason"] = "dropped", dropped[fid] or f.get("drop_reason") or "dropped before the defence"
            continue
        a = by_original.get(fid)
        if a is None:
            continue
        f["defence_outcome"] = a["outcome"]
        if a.get("quote") and a["outcome"] != "not answered":
            f.setdefault("defence_quote", a["quote"])
        f.setdefault("verdict_evidence", drafted_evidence(a))
    groups = decisions.get("groups") or {}
    item_of: dict[str, str] = {}
    if items:
        groups, item_of, item_problems = item_groups(items, groups, findings)
        problems += item_problems + (quote_problems(items, paper) if paper else [])
        for fid, iid in item_of.items():
            findings[fid]["report_item"] = iid
    for name, spec in groups.items():
        problems += value_problems(f"Group {name}", spec or {})
        for fid in spec.get("findings") or []:
            if str(fid) not in findings:
                problems.append(f"Group {name} names {fid}, which the findings file does not have.")
                continue
            f = findings[str(fid)]
            f["group"] = name
            for key in GROUP_FIELDS:
                if spec.get(key) is not None:
                    f[key] = spec[key]
    for fid, fields in (decisions.get("findings") or {}).items():
        f = findings.get(str(fid))
        if f is None:
            problems.append(f"The decisions name {fid}, which the findings file does not have.")
            continue
        fields = {k: v for k, v in (fields or {}).items() if v is not None and v != ""}  # blank: not decided yet
        problems += value_problems(f"The decision on {fid}", fields)
        if "change_my_mind" in fields and f.get("change_my_mind") and fields["change_my_mind"] != f["change_my_mind"]:
            f.setdefault("original_change_my_mind", f["change_my_mind"])
        if "concern" in fields and fields["concern"] != f.get("concern"):
            f.setdefault("original_concern", f.get("concern"))
            if f.get("defence_outcome") == "partly answered":
                f["narrowed"] = True
        f.update(fields)
    kept_dropped = []
    for fid in dropped:  # no group or decision brings a finding dropped before the defence back
        if fid in findings and findings[fid].get("route") != "dropped":
            kept_dropped.append(f"{fid} was dropped before the defence ({dropped[fid]}); the route "
                                f"'{findings[fid].get('route')}' a group or decision gave it is not taken.")
            findings[fid]["route"] = "dropped"
    live = [f for fid, f in findings.items() if f.get("route") != "dropped"]
    left = {"replaced_asks": replaced_asks(live), "asks_left_out": asks_left_out(items or [], findings, paper),
            "to_judge": [fid for fid, f in findings.items() if f.get("route") != "dropped" and not f.get("verdict")],
            "to_narrow": [str(f.get("id")) for f in live if f.get("defence_outcome") == "partly answered"
                          and f.get("verdict") == "confirmed" and not f.get("narrowed")],
            "ungrouped": [str(f.get("id")) for f in live if not f.get("group")],
            "unanswered": unanswered, "problems": problems, "dropped_before_defence": sorted(dropped),
            "kept_dropped": kept_dropped,
            "defence": {o: sum(f.get("defence_outcome") == o for f in live) for o in DEFENCE_OUTCOMES}}
    return out, left


def draft_decisions(result: dict[str, Any], left: dict[str, Any], given: dict[str, Any]) -> str:
    """A decisions file to edit, in the form --decisions reads: the groups given so far, then each finding still to
    judge with the defence's outcome and note, the fields to fill, and a partly answered finding's open part offered
    as its narrowed concern."""
    import yaml  # only the decisions file needs it

    def scalar(value: Any) -> str:
        return yaml.safe_dump(value, default_flow_style=True, allow_unicode=True, width=10_000).strip().removesuffix("...").strip()

    findings = {str(f.get("id")): f for f in result.get("findings", []) if isinstance(f, dict)}
    checks = check_findings()
    lines = ["# Decisions for workspaces.py adjudicate --decisions. Fill each blank field; a blank field is not decided",
             "# yet. verdict: " + " | ".join(checks.VERDICTS) + "; triage: " + " | ".join(checks.TRIAGE) + ".",
             "# verdict_evidence is drafted from the defence when left out; write your own to replace it.",
             "# A partly answered finding is confirmed only narrowed: keep the offered concern (the defender's open",
             "# part, edited as you see fit) or downgrade it.",
             "# groups: NAME: {findings: [ids], severity: " + " | ".join(checks.SEVERITIES) + ", triage, stage: "
             + " | ".join(checks.STAGE_KEYS) + ", route: " + " | ".join(checks.ROUTES) + ", hand_to, placement, cost: "
             + " | ".join(checks.COSTS) + "}"]
    lines.append("groups:" + ("" if given.get("groups") else " {}"))
    for name, spec in (given.get("groups") or {}).items():
        lines.append(f"  {scalar(name)}: {scalar(spec)}")
    lines.append("findings:")
    todo = left["to_judge"] + [fid for fid in left["to_narrow"] if fid not in left["to_judge"]]
    decided = {str(k): v or {} for k, v in (given.get("findings") or {}).items()}
    for fid, fields in decided.items():
        if fid not in todo:
            lines.append(f"  {scalar(fid)}: {scalar(fields)}")
    for fid in todo:
        f = findings.get(fid, {})
        outcome = f.get("defence_outcome") or "no answer from the defence"
        lines.append(f"  {scalar(fid)}:")
        lines.append(f"    # {f.get('seat') or 'referee'}, {f.get('severity') or f.get('severity_proposed') or 'no severity'}: "
                     + " ".join(str(f.get("concern") or "").split()))
        lines.append(f"    # defence: {outcome}. Drafted evidence: " + " ".join(str(f.get("verdict_evidence") or "").split()))
        for r in f.get("reference_evidence") or []:
            lines.append(f"    # reference check {r.get('id')}: " + " ".join(str(r.get("summary") or "").split()))
        lines.append(f"    verdict: {scalar(f['verdict']) if f.get('verdict') else ''}".rstrip())
        lines.append(f"    triage: {scalar(f['triage']) if f.get('triage') else ''}".rstrip())
        for key, value in decided.get(fid, {}).items():
            if key not in ("verdict", "triage", "concern") and value not in (None, ""):
                lines.append(f"    {scalar(key)}: {scalar(value)}")
        open_part = _open_part(f)
        if "concern" in decided.get(fid, {}):
            lines.append(f"    concern: {scalar(f.get('concern'))}")
        elif f.get("defence_outcome") == "partly answered" and open_part and not f.get("narrowed"):
            if f.get("defence_quote"):
                lines.append("    # the defence's answer: " + " ".join(str(f["defence_quote"]).split()))
                lines.append("    # if it only states the position the concern disputes, it answers nothing: replace the")
                lines.append("    # offered concern with the referee's own (above) and judge it as raised")
            lines.append(f"    concern: {scalar(open_part)}  # the open part, offered as the narrowed concern")
    return "\n".join(lines) + "\n"


def _open_part(f: dict[str, Any]) -> Optional[str]:
    evidence = str(f.get("verdict_evidence") or "")
    marker = "Open part: "
    if marker in evidence:
        part = evidence.split(marker, 1)[1].strip()
        return part if part and part != "(not stated)" else None
    return None


@app.command()
def adjudicate(
    work: Annotated[Path, typer.Argument(file_okay=False, exists=True, help="This skill's folder in the run")],
    decisions: Annotated[Optional[Path], typer.Option(help="The coordinator's groups and per-finding fields (YAML or JSON)")] = None,
    ids: Annotated[Optional[Path], typer.Option(help="The id map (default: the newest WORK/defence-ids*.json)")] = None,
    defence: Annotated[Optional[Path], typer.Option(help="The defender's answers (default: defence.json in the "
                                                         "defender workspace the id map belongs to)")] = None,
    replace: Annotated[bool, typer.Option("--replace", help="Write over an existing findings.adjudicated.json")] = False,
    reference: Annotated[Optional[Path], typer.Option(help="The reference check's findings.json from the same run: "
                                                      "attach its findings on a concern's sentence (needs --paper)")] = None,
    paper: Annotated[Optional[Path], typer.Option(help="The manuscript the quotes come from (with --reference or "
                                                       "--map)")] = None,
    argument_map: Annotated[Optional[Path], typer.Option("--map", help="The argument map's argument-map.json from the "
                                                         "same run: its flags on each concern's sentence")] = None,
    items_file: Annotated[Optional[Path], typer.Option("--items", help="The report's items file (the one "
                                                       "stage_findings.py takes): each item's `merges` become a group "
                                                       "with the item's fields; members keep their own asks")] = None,
    draft: Annotated[Optional[Path], typer.Option("--draft-decisions", help="Write a decisions file to edit (every "
                                                  "finding to judge, its defence outcome, the fields to fill) "
                                                  "and nothing else")] = None,
) -> None:
    """WORK/findings.merged.json with the defence and the decisions on it, as WORK/findings.adjudicated.json: each
    answer's outcome as `defence_outcome` through the id map, its answering text as `defence_quote`, a drafted
    `verdict_evidence`; findings dropped before the defence carry `route: dropped`. Lists what is still to judge (no
    verdict), to narrow (partly answered, confirmed, not narrowed) and to group. Run it again with --replace as the
    decisions file grows."""
    out = work / "findings.adjudicated.json"
    if draft is not None and draft.exists():
        refuse(f"{draft} exists; edit it, or draft the next one under a new name.")
        return
    if draft is None and out.exists() and not replace:
        refuse(f"{out} exists; pass --replace to write over it.")
        return
    if ids is None:
        found = sorted(work.glob("defence-ids*.json"), key=lambda p: (len(p.name), p.name))
        if not found:
            refuse(f"No defence-ids*.json in {work}: run `workspaces.py defender` first, or give --ids.")
            return
        ids = found[-1]
    attempt = ids.name[len("defence-ids"):-len(".json")]
    defence = defence or work / f"defender{attempt}" / "defence.json"
    try:
        idmap = json.loads(ids.read_text(encoding="utf-8"))
        merged = json.loads((work / str(idmap.get("findings") or "findings.merged.json")).read_text(encoding="utf-8"))
        answers = json.loads(defence.read_text(encoding="utf-8"))
        items: list[Any] = []
        if items_file is not None:
            import yaml  # YAML is a superset of JSON: one reader for both
            loaded = yaml.safe_load(items_file.read_text(encoding="utf-8")) or {}
            items = loaded.get("findings") or [] if isinstance(loaded, dict) else loaded
        given: dict[str, Any] = {}
        if decisions is not None:
            text = decisions.read_text(encoding="utf-8")
            if decisions.suffix.lower() == ".json":
                given = json.loads(text)
            else:
                import yaml  # only a YAML decisions file needs it
                given = yaml.safe_load(text) or {}
    except (OSError, ValueError) as exc:
        refuse(str(exc))
        return
    answers = answers.get("answers", []) if isinstance(answers, dict) else answers
    answers = kept_answers(work, attempt) + answers
    result, left = adjudicated(merged, idmap.get("map") or {}, idmap.get("dropped_before_defence") or {}, answers, given,
                                items, (paper.read_text(encoding="utf-8") if paper else run_paper(work)) if items else "")
    if reference is not None:
        if paper is None:
            refuse("--reference needs --paper, the manuscript both checks quote.")
            return
        try:
            ref_doc = json.loads(reference.read_text(encoding="utf-8"))
            paper_text = paper.read_text(encoding="utf-8")
        except (OSError, ValueError) as exc:
            refuse(str(exc))
            return
        ref_findings = ref_doc.get("findings", []) if isinstance(ref_doc, dict) else ref_doc
        links = reference_links(result.get("findings", []), ref_findings or [], Sentences(paper_text))
        for f in result.get("findings", []):
            if str(f.get("id")) in links:
                f["reference_evidence"] = links[str(f.get("id"))]
        left["reread_with_reference"] = sorted(links)
    if argument_map is not None:
        if paper is None:
            refuse("--map needs --paper, the manuscript both the map and the referees quote.")
            return
        try:
            map_doc = json.loads(argument_map.read_text(encoding="utf-8"))
            paper_text = paper.read_text(encoding="utf-8")
        except (OSError, ValueError) as exc:
            refuse(str(exc))
            return
        flags = map_links(result.get("findings", []), map_doc if isinstance(map_doc, dict) else {}, Sentences(paper_text))
        for f in result.get("findings", []):
            if str(f.get("id")) in flags:
                f["map_flags"] = flags[str(f.get("id"))]
        left["read_with_map"] = sorted(flags)
    if left["problems"]:
        refuse("\n".join(left["problems"]))
        return
    if draft is not None:
        draft.parent.mkdir(parents=True, exist_ok=True)
        draft.write_text(draft_decisions(result, left, given), encoding="utf-8")
        typer.echo(json.dumps({"draft": str(draft.resolve()), "to_judge": left["to_judge"], "to_narrow": left["to_narrow"]},
                              indent=2, ensure_ascii=False))
        return
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    typer.echo(json.dumps({"adjudicated": str(out.resolve()), "ids": str(ids), "defence_file": str(defence), **left},
                          indent=2, ensure_ascii=False))


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):  # UTF-8 on every platform, a Windows console included
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    app()
