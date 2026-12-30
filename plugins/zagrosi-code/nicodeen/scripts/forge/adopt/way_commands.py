"""Find the commands and jobs of a program: what its manifests install, what decorators declare and what Rust's clap reads."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import PurePosixPath
import re

from ..security import python_routes as _python_routes
from ..security import scanned_code as _scanned_code
from . import way_patterns as _patterns
from .way import Project, Way, called, first_name, kebab, name_part, some
from .way_groups import CLICK, Clicked

SCRIPT = re.compile(r"\bArgumentParser\(")
STARTED = re.compile(r"^if\s+__name__\s*==\s*[\"']__main__[\"']", re.MULTILINE)
_MARKS = r"(?:\s*#\[(?:[^\[\]]|\[[^\[\]]*\])*\])*\s*"  # Rust's attributes, over several lines.
SUBCOMMANDS = re.compile(rf"#\[derive\([^\]]*\b(?:Subcommand|Parser|StructOpt|Clap)\b[^\]]*\)\]{_MARKS}(?:pub(?:\([^)]*\))?\s+)?enum\s+(?P<name>\w+)\s*(?P<open>\{{)")
VARIANT = re.compile(rf"{_MARKS}(?P<name>[A-Z]\w*)(?:\((?:\w+::)*(?P<holds>\w+)\))?")
HOLDS = re.compile(rf"\bstruct\s+(?P<name>\w+)[^{{;]*\{{(?:(?!\n\}})[\s\S])*?\bsubcommand\b[^\n]*\]{_MARKS}(?:pub(?:\([^)]*\))?\s+)?\w+\s*:\s*(?P<may>Option<)?(?:\w+::)*(?P<holds>\w+)")
HELD = re.compile(r"^\s*[A-Z]\w*\((?:\w+::)*(\w+)\),?", re.MULTILINE)

IMPL = re.compile(r"^[ \t]*(?:unsafe[ \t]+)?impl\b(?:\s*<[^{;]*?>)?\s+(?:[\w:]+(?:<[^{;]*?>)?\s+for\s+)?(?:\w+::)*(?P<type>[A-Z]\w*)\b[^{;]*(?P<open>\{)", re.MULTILINE)
RUNS = re.compile(r"\bfn\s+(?:run|exec|execute|call|handle|process|invoke|start|main|apply)\w*\s*[<(]")
ARM = re.compile(r"\b(?P<enum>\w+)::(?P<name>[A-Z]\w*)\b\s*(?:\{[^{}]*\}|\([^()]*\))?\s*(?:if\b[^=\n]*)?=>\s*(?P<does>\{?\s*(?:(?P<calls>(?:\w+::)+[a-z_]\w*|[a-z_]\w*)\s*(?:::<[^>]*>\s*)?\()?)")
STEP = re.compile(r"[(\[{,\n}]")
ALONE = re.compile(r"(?:^|/)(?:management/commands|src/bin)/|(?:^|/)cmd/[^/]+/main\.go$|\.rake$|(?:^|/)Rakefile$")  # Programs of their own, no part of another.
NAMES = ("name", "id", "dag_id", "actor_name")  # By which a decorator says what its command or job is called.
GIVEN = re.compile(r"[a-zA-Z]{0,2}[\"']")
MADE = re.compile(r"(?<![\w.@])(?:\w+\.)*(?P<on>\w+)\.command\s*(?P<open>\()")
FUNCTION = re.compile(r"\s*\(\s*(?:\w+\.)*(?P<own>\w+)\s*\)")
BLUEPRINT = r"^[ \t]*{0}\s*(?::[^=\n]+)?=\s*(?:\w+\.)*Blueprint\s*(?P<open>\()"
GROUP = re.compile(r"\bcli_group\s*=\s*(?:[\"'](?P<name>[^\"'\n]*)[\"'])?")


def _blueprint(project: Project, file: str, on: str) -> str:
    """Under which name Flask puts the commands of a blueprint: `@students.cli.command("import")`."""
    if not (part := re.fullmatch(r"(\w+)\.cli\.", on)):
        return ""
    other, own = project.origin(file, part[1])
    code = project.sources.read(other)
    if not (made := re.compile(BLUEPRINT.format(re.escape(own)), re.MULTILINE).search(code.bare)):
        return ""
    said = GROUP.search(code.text, made.end(), code.end(made.start("open")))
    return f"{said['name'] or ''} ".lstrip() if said else f"{first_name(code, made.start('open'))} "


def decorated(project: Project) -> Iterator[Way]:
    """Python functions that a decorator turns into a command or a job."""
    names, clicked = "|".join(_patterns.DECORATED), Clicked(project)
    if lost := [place for place in clicked.lost if not project.aside(place)]:
        project.gaps.append(f"Which commands {some(lost)} adds is only known when it runs: they show here without the group in front of them.")
    for name, text in project.sources.code.items():
        if not name.endswith(".py") or not re.search(rf"^[ \t]*@(?:\w+\.)*(?:{names})\b", text, re.MULTILINE) and not (CLICK.search(text) and MADE.search(text)):
            continue
        code = project.sources.read(name)
        for made in MADE.finditer(code.bare) if CLICK.search(text) else ():  # `app.command("purge")(purge_orders)`
            if given := FUNCTION.match(code.bare, code.end(made.start("open")) + 1):
                own = first_name(code, made.start("open")) or kebab(given["own"])
                yield Way("command", f"command {clicked.name(name, made['on'], '', own)}", name, code.line(made.start()), code.block(made.start()))
        for marks, written in _python_routes.decorated(code):
            seen = set()
            for mark in marks if written["kind"] == "def" else ():
                kind, needs = _patterns.DECORATED.get(mark["verb"], (None, None))
                if kind is None or kind in seen or not (needs.search(text) or needs.search(project.packages)):
                    continue
                seen.add(kind)
                place = name_part(code, mark.start("open"), keys=NAMES) if mark["open"] else None
                if place and "=" not in code.bare[mark.start("open"):place[0]] and (mark["verb"] == "scheduled_job" or kind != "command" and not GIVEN.match(code.bare, place[0])):
                    place = None  # What a job is given first may be when it runs.
                own = place and called(code, *place) or (kebab(written["name"]) if kind == "command" else written["name"])
                group = mark["on"].rstrip(".").rpartition(".")[2]
                own = _blueprint(project, name, mark["on"]) + clicked.name(name, group, written["name"], own) if kind == "command" else own
                yield Way(kind, f"{kind} {own}", name, code.line(mark.start("verb")), code.block(mark.start()))


def programs(project: Project, parts: list[str]) -> Iterator[Way]:
    """The programs a project installs or starts. One whose own commands stand in the files `parts` is no further way in unless it does something without them."""
    parts = [file for file in parts if not ALONE.search(file)]
    clap = [text for name, text in project.sources.code.items() if name.endswith(".rs") and "subcommand" in text.lower()]
    held = {own for text in clap for own in HELD.findall(text)}
    bare = any(one["may"] and one["name"] not in held for text in clap for one in HOLDS.finditer(text))
    installed: dict[str, list[Way]] = {}
    for folder, way in _installed(project):
        installed.setdefault(folder, []).append(way)
    for folder, own in installed.items():
        within = "" if folder == "." else f"{folder}/"
        if len(own) > 1 or bare or not any(file.startswith(within) for file in parts):
            yield from own
    for name, text in project.sources.code.items():
        if name.endswith(".py") and SCRIPT.search(text) and STARTED.search(text) and ".add_parser(" not in text:
            path = PurePosixPath(name)
            yield _program(project, path.parent.name if path.stem == "__main__" else path.stem, name, text.count("\n", 0, SCRIPT.search(text).start()) + 1)


def _program(project: Project, own: str, file: str, line: int = 1) -> Way:
    return Way("command", f"command {own}", file, line, project.sources.code.get(file, "")[:_scanned_code.BODY_CHARS])


def _installed(project: Project) -> Iterator[tuple[str, Way]]:
    """The programs that manifests name, each with the folder of its manifest."""
    code = project.sources.code
    for name in project.manifests:
        held, base = project.table(name) if name.endswith((".toml", ".json")) else {}, PurePosixPath(name)
        folder = str(base.parent)
        if base.name == "package.json" and (given := held.get("bin")):
            own = str(held.get("name", "")).rpartition("/")[2]
            for command in given if isinstance(given, dict) else [own]:
                yield folder, _program(project, str(command), name)
        elif base.name == "pyproject.toml":
            tools = held.get("tool") if isinstance(held.get("tool"), dict) else {}
            for part in (held.get("project"), tools.get("poetry")):
                scripts = part.get("scripts") if isinstance(part, dict) else None
                for command in scripts if isinstance(scripts, dict) else ():
                    yield folder, _program(project, str(command), name)
        elif base.name == "Cargo.toml":
            package = held.get("package") if isinstance(held.get("package"), dict) else {}
            mains = {str(base.parent / "src/main.rs"): package.get("name", base.parent.name)}
            for one in held["bin"] if isinstance(held.get("bin"), list) else ():
                if isinstance(one, dict) and one.get("name"):
                    mains[str(base.parent / str(one.get("path", "src/main.rs")))] = one["name"]
            for main, own in mains.items():
                if main in code:
                    yield folder, _program(project, str(own), main)
        elif base.name in ("setup.py", "setup.cfg"):
            for found in re.finditer(r"^\s*[\"']?(?P<name>[\w.-]+)\s*=\s*[\w.]+:\w+", project.manifests[name].partition("console_scripts")[2], re.MULTILINE):
                yield folder, _program(project, found["name"], name)
        elif base.name == "go.mod":
            module = re.search(r"^module\s+(\S+)", project.manifests[name], re.MULTILINE)
            for file, text in code.items():
                if module and file.endswith(".go") and PurePosixPath(file).parent == base.parent and (found := re.search(r"^func main\(", text, re.MULTILINE)):
                    yield folder, _program(project, re.sub(r"/v\d+$", "", module[1]).rpartition("/")[2], file, text.count("\n", 0, found.start()) + 1)


def _handlers(project: Project) -> Callable[[str, str, str | None], tuple[str, int, str] | None]:
    """Where the code stands that runs a Rust subcommand, and that code: the type it holds runs itself, or a `match` says what to do."""
    runs: dict[str, tuple[str, int]] = {}
    arms: dict[tuple[str, str], tuple[str, re.Match[str]]] = {}
    for name in project.sources.code:
        if not name.endswith(".rs"):
            continue
        code = project.sources.read(name)
        blocks = [(match["type"], match.start("open"), code.end(match.start("open"))) for match in IMPL.finditer(code.bare)]
        for own, start, end in blocks:
            if found := RUNS.search(code.bare, start, end):
                runs.setdefault(own, (name, found.start()))
        for match in ARM.finditer(code.bare):
            own = next((own for own, start, end in blocks if start < match.start() < end), "") if match["enum"] == "Self" else match["enum"]
            arms.setdefault((own, match["name"]), (name, match))

    def handler(enum: str, variant: str, holds: str | None) -> tuple[str, int, str] | None:
        if holds in runs:
            place = runs[holds]
        elif found := arms.get((enum, variant)):
            name, arm = found
            place = project.sources.place(arm["calls"], name) if arm["calls"] else None
            if not place or place[0] == name:
                code, at = project.sources.read(name), arm.start("does")
                while (step := STEP.search(code.bare, at)) and step[0] in "([{":
                    at = code.end(step.start()) + 1
                return name, code.line(arm.start()), code.text[arm.start():step.start() if step else at]
        else:
            return None
        code = project.sources.read(place[0])
        return place[0], code.line(place[1]), code.block(place[1])

    return handler


def subcommands(project: Project) -> Iterator[Way]:
    """The commands that Rust's clap reads from an enum, each with the command it belongs to in front."""
    found: list[tuple[str, str, Way]] = []
    above: dict[str, str] = {}  # The command that a type holds the arguments of.
    handler = None
    for name in project.sources.code:
        if not name.endswith(".rs") or not SUBCOMMANDS.search((code := project.sources.read(name)).text):
            continue
        handler = handler or _handlers(project)
        for match in SUBCOMMANDS.finditer(code.text):
            for start, end in code.parts(match.start("open")):
                if variant := VARIANT.match(code.text, start, end):
                    named = re.search(r"\bname\s*=\s*\"([^\"]+)", code.text[start:variant.start("name")])
                    own = named[1] if named else kebab(variant["name"])
                    if variant["holds"]:
                        above[variant["holds"]] = own
                    file, line, text = handler(match["name"], variant["name"], variant["holds"]) or (name, 0, "")
                    found.append((match["name"], own, Way("command", "", name, code.line(variant.start("name")), f"{code.text[start:end]}\n{text}", f"{file}:{line}" if file != name else "")))
        for held in HOLDS.finditer(code.text):
            if held["name"] in above:
                above[held["holds"]] = above[held["name"]]
    for enum, own, way in found:
        yield way._replace(name=" ".join(filter(None, ("command", above.get(enum), own))))
