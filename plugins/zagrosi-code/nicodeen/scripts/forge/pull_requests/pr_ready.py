"""Check a branch and its pull request text before a reviewer sees them.

Everything here reads the local repository: the project's own rules at the base, what the change holds, and whether the text
says what the change does. The person decides, writes what only they can say, and sends it.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Iterator
from pathlib import Path, PurePosixPath
import re
from typing import Any

from ..changes import change_range as _change_range
from ..changes import change_snapshot as _change_snapshot
from ..changes import changed_file as _changed_file
from ..changes import integrity as _integrity
from ..changes import leftover_files as _leftover_files
from ..changes import leftovers as _leftovers
from ..changes import path_kinds as _path_kinds
from ..changes import provenance as _provenance
from ..changes import whose_files as _whose_files
from ..core import output as _output
from ..core import wording as _wording
from ..hooks import finish_check as _finish_check
from ..review import doc_check as _doc_check
from ..security import security_scan as _security_scan
from . import merge_trial as _merge_trial

LONG_TEXT = 3000
LARGE = 400  # Changed lines of code beyond which reviewers miss more and wait longer.
MAX_RULES = 40
MAX_LEADS = 40
SECRET = ("Replace a real one where it was issued: a push gives it to everyone who can read the branch. Build a made-up one from parts in the "
          "code, since GitHub warns the owner by its form alone.")
RULE_FILE = re.compile(r"^(?:(?:\.github|docs|\.gitlab)/)?(?:contributing|ai[-_ ]?(?:policy|usage|guidelines)|review|agents|claude|"
                       r"code[-_]?review|pull[-_]?requests?|developing|development)(?:\.(?:md|rst|txt|adoc|markdown))?$", re.IGNORECASE)
TEMPLATE = re.compile(r"^(?:(?:\.github|docs)/)?pull_request_template(?:\.(?:md|txt)|/[^/]+\.md)$", re.IGNORECASE)
# What a guide may ask of whoever sends a change, by topic, as a sentence that asks says it. The first four are held against the change.
_LOG = r"(?:(?i:change[- ]?logs?|changesets?|news ?fragments?|release notes?|towncrier)|CHANGES)\b"
_ISSUE = r"(?:issues?|tickets?|discussions?|proposals?|RFCs?)\b"
_MAKER = r"(?:an? |any |the )?(?:generative |automated |autonomous )*(?:AI|LLMs?|(?i:artificial intelligence|copilot|chatgpt|coding agents?|automated agents?|generative models?))\b"
_BOUND = r"\b(?i:must|shall|should|needs?(?: to)?|ha(?:ve|s) to|require[sd]?|expect(?:s|ed)?|please|make sure|ensure|be sure|always|don'?t forget|remember|we ask)\b"
_DO = (r"^\W*(?i:(?:please|also|always|and|then|finally|kindly)\W+)*(?i:add|avoid|break|build|check(?! out)|commit(?! messages?\b| logs?\b)|cover|create|describe|do|don'?t|document|explain|extend|fill|follow|format(?! of)|"
       r"give|include|install|keep|label|limit|link|lint|list|make|name|open|prefix|provide|push|put|rebase|reference|run|send|separate|sign|split|squash|start|"
       r"state|submit|target|test|update|use|verify|wrap|write)\b")
TOPICS = {
    "ai": re.compile(rf"\A(?=.*(?:\b(?i:polic(?:y|ies)|disclos\w+|welcome|allow\w*|accept\w*|permit\w*|authori[sz]ed|prohibit\w*|forbid\w*|banned?|reject\w*|closed|must|should|shall|"
                     rf"required?|responsib\w+|label\w*|declare|please|never|do not|don'?t)\b))(?:.*(?:{_MAKER}[- ](?i:generated|assisted|written|authored|aided|tools?|assistan\w+|help|polic\w+|"
                     rf"usage|use|contributions?|content|code|slop|systems?|agents?)|\b(?i:us(?:e|age|ing)|help|assist\w*|aid|generated|written|produced|created)\b(?: \w+)? {_MAKER})"
                     r"|(?!.*\b(?i:secur|vulnerab)).*\b(?i:disclos\w+)\b.*\b(?i:tools?|assist\w*|generat\w*)\b)"),
    "changelog": re.compile(rf"\b(?i:add|update|include|create|write|record|document|mention|describe|append|provide|put|run)\b[^.;]{{0,60}}\b{_LOG}"
                            rf"|\b(?i:(?:must|should) be|needs? to be) (?i:recorded|added|documented|mentioned|listed|described|noted)\b[^.;]{{0,40}}\b{_LOG}"
                            rf"|\b(?i:needs?|requires?|(?:must|should) (?:have|include|come with|contain))\b[^.;]{{0,40}}\b{_LOG}"
                            rf"|\b{_LOG}[^.;]{{0,30}}\b(?i:is|are) (?i:required|mandatory|expected)\b"),
    "issue": re.compile(rf"\b(?i:link|reference|refer|mention|include|note|cite|associate|attach|tie|quote)\b[^.;]{{0,60}}\b(?i:{_ISSUE})"
                        rf"|\b(?i:(?:must|should|needs? to|has to) be (?:linked|tied|associated|attached)|(?:corresponding|existing|linked|associated) issue)\b"
                        rf"|\b(?i:open|file|raise|create|submit|start|write|propose|discuss)\b[^.;]{{0,60}}\b(?i:{_ISSUE})[^.;]*\b(?i:first|beforehand|before)\b"
                        rf"|\b(?i:first|before)\b[^.;]*\b(?i:open|file|raise|create|submit|start|discuss\w*|look for)\b[^.;]{{0,60}}\b(?i:{_ISSUE})"
                        r"|\b(?i:be sure|make sure|ensure)\b[^.;]{0,20}\b(?i:an? (?:open |existing |corresponding )?issue (?:describes|exists|is))\b", re.DOTALL),
    "sign-off": re.compile(rf"{_BOUND}[^.;]*\b(?:(?i:sign(?:ed)?[- ]?off|developer certificate)|DCO|CLA|(?i:contributor licen[cs]e))\b"
                           r"|\b(?:(?i:sign(?:ed)?[- ]?off|developer certificate[^.;]*)|DCO|CLA)\b[^.;]*\b(?i:is|are) (?i:required|mandatory)\b"
                           r"|^\W*(?i:please )?(?i:sign (?:off )?(?:your|our|all|every|each|the))\b[^.;]*\b(?i:commits?|work|patch(?:es)?|agreement|CLA)\b"),
    "commits": re.compile(rf"\A(?=.*\b(?i:commit messages?|commit titles?|(?:conventional|logical|atomic|separate|one|single|fixup|merge) commits?|commits? (?:together|directly|to `?(?:main|master))|"
                          rf"squash\w*|rebas\w+|force[- ]?push\w*|titles?|branch(?:es)? names?|separate branch\w*)\b)(?:.*{_BOUND}|{_DO})"),
    "tests": re.compile(rf"\A(?=.*\b(?:(?i:tests?|coverage|lint(?:er|ing|s)?|format(?:ter|ting|ted)?|type[- ]?checks?)|CI)\b)(?:.*{_BOUND}|{_DO})"),
    "scope": re.compile(r"\A(?=.*\b(?i:descriptions?|screenshots?|focused|(?:small|separate|individual|draft) (?:pull requests?|merge requests?|PRs?|patches|changes)|unrelated|documentation|docs|templates?|"
                        rf"(?:one|single) (?:thing|feature|change|concern|bug|issue|topic)|(?:pull requests?|PRs?|patch(?:es)?) (?:small|short|focused))\b)(?:.*{_BOUND}|{_DO})"),
}
# What asks nothing of them after all: it holds only sometimes, is somebody else's part, frees them of a duty or is only advice. A guide's
# rule is quoted at them, so a sentence that may be one of these is left out.
SENDING = r"(?:you(?:'re| are)? )?(?:submit|open|send|creat|mak|contribut|propos)\w*(?: an?| your| the)?(?: new)? (?:pull|merge|PR|patch|change|contribution)"
EXCUSED = re.compile(rf"\bif\b(?! (?:none|there (?:is no|isn'?t)|you have(?:n'?t| not) (?:already|yet|signed)))|\b(?:when(?:ever)?|once)\b(?! {SENDING})|\b(?:unless|whether|depending|in case|optional(?:ly)?|"
                     r"(?:as|where|when) (?:needed|necessary|applicable|appropriate|possible)|for (?:an? |any |the )?(?:\W*)(?:\w+ )?(?:large\w*|big\w*|major|significant|substantial|complex|breaking|"
                     r"new features?|features?|bug ?fix\w*))\b"
                     r"|\b(?:take|requires?) (?:an? )?(?:significant|considerable|lot|large)\b|\bbest practice\b|^(?:\W*\b\w+\b){1,5} (?:can|may|might|could)\b"
                     r"|\b(?:discuss|propos\w+) (?:large\w*|big\w*|major|significant|substantial|non-?trivial)\b"
                     r"|\b(?:maintainers?|reviewers?|committers?|approvers?|triagers?|the (?:bot|team|release)|release managers?|a bot|core team)\b|\bwe(?:'ll| will|'ve| have|'re| are| do| can| may| also| then| use| follow| run| try| attempt)\b"
                     r"|(?:\bno|\bnot|n'?t) (?:need(?:ed)?|required?|necessary|have to|worry|be (?:required|needed))\b|\bneed(?:n'?t|s? no)\b|\bno (?:\w+ ){1,4}(?:needed|required|necessary)\b"
                     r"|\b(?:you|it) (?:can|may|might|could)\b|\bfeel free\b|\bconsider\b|\b(?:is|'s) (?:\w+ )?(?:best|helpful|recommended|encouraged|nice|good)\b|\bwe (?:recommend|encourage|suggest|prefer)\b"
                     r"|^\W*(?:\(?[a-d]\)|I\b|(?:in order )?to (?:run|test|build|lint)\b)|:\W*$|^\W*\[[^\]]*\][(\[][^)\]]*[)\]]\W*$"
                     r"|^\W*(?:please )?(?:see|refer|consult|visit|check our|for (?:more|tips|details|further))\b|\bbug reports?\b|\bfor the issue\b|\bsuggestions?\b|\bthat (?:close|fix|resolve)(?:s|es)? (?:an? |the )?(?:\w+ )?issues?\b", re.IGNORECASE)
# A guide that says not to do it, which for these topics means that nothing is owed.
WAIVED = re.compile(r"\b(?:do not|don'?t(?! forget)|never|only|avoid|prefer not|without|rather than|no longer|instead of)\b", re.IGNORECASE)
# Where the issue is itself what gets written.
REPORTING = re.compile(r"\bin (?:the|your|this) (?:issue|ticket)\b|\b(?:before|when) (?:you )?(?:fil|open|creat|submit|ask|report|post)\w* (?:an? |any |new |another )*(?:issue|question|bug|ticket|report)", re.IGNORECASE)
SIGNED = re.compile(r"\bsign(?:ed)?[- ]?off|\bDCO\b|\bdeveloper certificate\b|\bsign your work\b", re.IGNORECASE)
CLAIM = re.compile(r"\b(?:(?:all )?(?:the )?(?:unit |existing |new |integration )?(?:tests?|checks|CI|suite) (?:all )?(?:are |is )?(?:now )?"
                   r"(?:pass(?:es|ed|ing)?|green)|tested (?:locally|manually|on|with|against|in)|(?:manually |locally )?verified|"
                   r"no (?:breaking|behaviou?r(?:al)?|functional) changes?|backwards?[- ]compatible|fully (?:tested|covered)|"
                   r"production[- ]ready|100% (?:test )?coverage|no regressions?)\b", re.IGNORECASE)
TESTS_PASS = re.compile(r"\b(?:tests?|checks|CI|suite)\b.*\b(?:pass|green)", re.IGNORECASE)
VAGUE = re.compile(r"\b(?:comprehensive(?:ly)?|robust(?:ness)?|seamless(?:ly)?|enhanc(?:e|es|ed|ing) (?:the )?(?:overall |user )?(?:experience|"
                   r"quality|maintainability|performance|readability)|improv(?:e|es|ed|ing) (?:the )?(?:overall |code )?(?:quality|"
                   r"maintainability|readability|robustness)|various (?:improvements|fixes)|best practices|leverag(?:e|es|ing)|"
                   r"streamlin(?:e|es|ed|ing)|cutting[- ]edge|state[- ]of[- ]the[- ]art|and more)\b", re.IGNORECASE)
SIGNATURE = re.compile(r"^\s*(?:signed-off-by|co-authored-by):.*|generated (?:with|by) .*(?:claude|codex|copilot|cursor|chatgpt|gemini)",
                       re.IGNORECASE)
QUOTED = re.compile(r"`([^`\n]{2,200})`")
PATH = re.compile(r"^(?:[\w@.-]+/)*[\w@.-]+\.[A-Za-z]\w{0,9}$")
IDENTIFIER = re.compile(r"^[A-Za-z_$][\w$]*(?:(?:\.|::)[A-Za-z_$][\w$]*)*(?:\(\))?$")
# A test inside the file it tests, or under a name that no path tells.
INLINE_TEST = re.compile(r"^\s*(?:#\[(?:\w+::)*(?:test|rstest|test_case|bench)\b|(?:it|test|describe)(?:\.\w+)*\(\s*[\"'`]|func (?:Test|Benchmark|Fuzz|Example)\w*\(|@(?:Test|ParameterizedTest)\b"
                         r"|\[(?:Fact|Theory|Test|TestMethod|TestCase)\b|(?:async )?def test_\w+\(|test \"|unittest\b|>>> |import\.meta\.vitest|Scenario(?: Outline)?:)")
ISSUE = re.compile(r"(?<![\w/])#\d+\b|\b[A-Z][A-Z0-9]+-\d+\b|/issues/\d+")
# What a reviewer should hear about even when the text is short.
NOTABLE = (("database migration", re.compile(r"(?:^|/)migrations?/|(?:^|/)schema\.(?:sql|prisma|rb)$"), r"migrat|schema|database|table|column"),
           ("CI workflow", re.compile(r"^\.github/workflows/|^\.gitlab-ci|^\.circleci/|(?:^|/)Jenkinsfile$"), r"\bCI\b|workflow|pipeline|action"),
           ("container or deployment file", re.compile(r"(?:^|/)(?:Dockerfile|docker-compose[^/]*|[^/]+\.tf|vercel\.json|fly\.toml|netlify\.toml)$"),
            r"docker|deploy|container|terraform|infra"),
           ("licence", re.compile(r"(?:^|/)LICEN[CS]E[^/]*$"), r"licen[cs]e"))


def _git(root: Path, *args: str) -> str:
    return _provenance.git(root, *args, check=False) or ""


def _names(root: Path, revision: str) -> list[str]:
    return [name for name in _git(root, "ls-tree", "-rz", "--name-only", revision).split("\0") if name]


def _sentences(text: str) -> Iterator[tuple[int, str]]:
    """A Markdown page's sentences with the line each starts on; wrapped lines are joined and code blocks left out."""
    unit: list[tuple[int, str]] = []
    fenced = False
    for number, line in enumerate([*_integrity._lines(text), ""], 1):
        fence = line.lstrip().startswith(("```", "~~~"))
        fenced ^= fence
        if unit and (fence or fenced or not line.strip() or re.match(r"\s*(?:[-*+]|\d+[.)]|#+|\|)\s", line)):
            joined = " ".join(part for _, part in unit)
            starts = [0, *(match.end() for match in re.finditer(r"[.!?:](?:\*\*|\)|`)?\s+(?=[A-Z`*\[(])", joined))]
            for at, end in zip(starts, [*starts[1:], len(joined)], strict=True):
                behind = 0
                for place, part in unit:
                    behind += len(part) + 1
                    if at < behind:
                        yield place, joined[at:end].strip()
                        break
            unit = []
        if line.strip() and not fence and not fenced:
            unit.append((number, re.sub(r"^\s*(?:[-*+>]|\d+[.)]|#+)\s+", "", line).strip()))


def _topic(sentence: str) -> str | None:
    """What a sentence clearly asks of whoever sends a change, or None; a missed rule still stands in the file, which the report names."""
    plain = re.sub(r"(?<!\w)[_*]+|[_*]+(?!\w)", "", re.sub(r"`[^`]*\s[^`]*`", "``", sentence))  # A command in the text asks for nothing by its words.
    if not 12 < len(plain) <= 600 or EXCUSED.search(plain):
        return None
    for topic, asks in TOPICS.items():
        if asks.search(plain):
            waived = topic in ("changelog", "issue", "sign-off") and (WAIVED.search(plain) or REPORTING.search(plain))
            return None if waived else topic
    return None


def rules(root: Path, base: str) -> dict[str, Any]:
    """What the project asks of a pull request, quoted with its place, and its template."""
    names = _names(root, base)
    found: list[dict[str, Any]] = []
    for name in (name for name in names if RULE_FILE.match(name)):
        for number, text in _sentences(_git(root, "show", f"{base}:{name}")):
            if topic := _topic(text):
                found.append({"path": name, "line": number, "about": topic, "text": _wording.brief(text, 300)})
    order = list(TOPICS)
    found.sort(key=lambda rule: order.index(rule["about"]))
    templates = [name for name in names if TEMPLATE.match(name)]
    return {"files": [name for name in names if RULE_FILE.match(name)], "rules": found[:MAX_RULES], "more": max(0, len(found) - MAX_RULES),
            "templates": templates, "code_owners": next((name for name in names if name.rsplit("/", 1)[-1] == "CODEOWNERS"), None)}


def _headings(text: str) -> list[str]:
    lines = _integrity._lines(_doc_check.uncommented(text))
    return [match[1].rstrip(" \t\r#").strip().lower() for line in lines if (match := re.match(r"#{1,6}\s+(.+)", line))]


def _problem(kind: str, text: str, fix: str, where: str | None = None) -> dict[str, Any]:
    return {"kind": kind, "text": _wording.brief(text, 300), "fix": fix} | ({"where": where} if where else {})


def _text_problems(root: Path, body: str, title: str, files: list[_changed_file.Changed], present: _change_snapshot.Look, base: str,
                   about: dict[str, Any], packages: list[str], proof: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Where the text and the change disagree."""
    found = []
    said = f"{title}\n{body}"
    changed = {file.path for file in files}
    old = set(_names(root, base))
    source = "\n".join(line for file in files for line in (file.path, *file.removed, *(file.line(number) for number in file.added)))
    quotes = [quoted.strip() for quoted in dict.fromkeys(QUOTED.findall(body))]
    paths = {quoted: quoted.removeprefix("./").split(":", 1)[0] for quoted in quotes}
    ignored = _doc_check.ignored(root, sorted(name for name in paths.values() if PATH.match(name)))  # Built files, which Git leaves out.
    refs = set(_git(root, "for-each-ref", "--format=%(refname:lstrip=2)%0a%(refname:lstrip=3)").split())
    endings = _integrity.CODE_SUFFIXES | _doc_check.DATA | {PurePosixPath(name).suffix.lower() for name in present.names}
    imported = {package for path, data in present.texts.items() for package in _leftover_files.dependencies(path, data.decode("utf-8", "replace"))}
    everything: str | None = None
    for quoted, name in paths.items():
        if quoted in refs or name.split("/", 1)[0] in imported or any(pattern.search(name) for pattern in (_doc_check.MADE_UP, _doc_check.HOST, _doc_check.NO_PATH)):
            continue
        if PATH.match(name) and ("/" in name or name in present.names or name in old):
            ends = [path for path in {*present.names, *old} if path == name or path.endswith("/" + name)]
            if not ends and name not in ignored and PurePosixPath(name).suffix.lower() in endings:
                found.append(_problem("no-such-file", f"The text names `{name}`, which is not in the project.", "Correct or drop it."))
            elif ends and not changed & set(ends):
                found.append(_problem("untouched-file", f"The text names `{name}`, which this change does not touch.",
                                      "Drop it, unless it explains something."))
        elif IDENTIFIER.match(quoted) and re.search(r"[a-z][A-Z]|_|\(\)|\.", quoted) and not _doc_check.PLATFORM.match(quoted):
            word = re.split(r"\.|::", quoted.removesuffix("()"))[-1]
            if not re.search(rf"\b{re.escape(word)}\b", source):
                if everything is None:
                    everything = "\n".join(data.decode("utf-8", "replace") for data in present.texts.values())
                if word not in everything:
                    found.append(_problem("no-such-name", f"The text names `{quoted}`, which is nowhere in the project.", "Correct or drop it."))
    for package in packages:
        if not re.search(rf"(?<![\w-]){re.escape(package)}(?![\w-])", said):
            found.append(_problem("unsaid", f"The change adds the dependency {package}, and the text doesn't say so.", "Say what it is for."))
    for what, pattern, words in NOTABLE:
        touched = sorted(path for path in changed if pattern.search(path))
        if touched and not re.search(words, said, re.IGNORECASE):
            found.append(_problem("unsaid", f"The change touches a {what}, and the text doesn't say so.", "Say what changes there.", touched[0]))
    gone = sorted(file.path for file in files if file.status == "D" and file.code)
    if gone and not re.search(r"\b(?:remov|delet|drop|replac|mov|merg|clean)", said, re.IGNORECASE):
        found.append(_problem("unsaid", f"The change deletes {len(gone)} file{'s' * (len(gone) > 1)}, and the text doesn't say so.", "Say why.", gone[0]))
    for number, line in enumerate(_integrity._lines(body), 1):
        where = f"text line {number}"
        if CLAIM.search(line) and not (proof and TESTS_PASS.search(line)):
            found.append(_problem("claim", f"\u201c{_wording.brief(line, 200)}\u201d", "Name the command and its result, or drop the claim.", where))
        if VAGUE.search(line):
            found.append(_problem("vague", f"\u201c{_wording.brief(line, 200)}\u201d", "Say what changes for whom, or drop it.", where))
        if SIGNATURE.search(line):
            found.append(_problem("signature", line, "Only the person may sign; keep it if the project's rules and the person want it.", where))
        if re.match(r"\s*[-*]\s+\[[xX]\]", line):
            found.append(_problem("ticked-box", line, "Tick it only once the person confirms it is true.", where))
    if len(body) > LONG_TEXT:
        found.append(_problem("long", f"The text has {len(body):,} characters.", "Lead with why and what to check; cut what the diff shows."))
    if about["templates"]:
        wanted = [heading for heading in _headings(_git(root, "show", f"{base}:{about['templates'][0]}")) if heading]
        missing = [heading for heading in wanted if heading not in _headings(body)]
        if missing and len(about["templates"]) == 1:
            found.append(_problem("template", f"Missing from the project's template: {', '.join(missing)}.", "Add these headings.", about["templates"][0]))
    elif not body.strip():
        found.append(_problem("no-text", "The text is empty.", "Say why the change exists and how it was checked."))
    if any(rule["about"] == "issue" for rule in about["rules"]) and not ISSUE.search(said):
        rule = next(rule for rule in about["rules"] if rule["about"] == "issue")
        found.append(_problem("no-issue", f"No issue is linked, and the project says: {rule['text']}", "Link it, or ask whether one is needed.",
                              f"{rule['path']}:{rule['line']}"))
    return found


def _weaker(root: Path, base: str, head: str) -> list[dict[str, Any]]:
    return _integrity.weakened(_change_range.commit_diff(root, base, head))


def _held(path: str, text: str, others: _whose_files.Others) -> list[tuple[int, str, str]]:
    """The secrets in a file, or in the lines added to it: the line, what it is, and its text."""
    if _security_scan.ENV_FILE.search(path) and _security_scan.holds_secrets(text):
        return [(1, "the secrets of a settings file", "")]
    return _security_scan.secrets_in(path, text, code=_path_kinds.kind(path, others) in ("code", "tests"))


def _secrets(root: Path, base: str, files: list[_changed_file.Changed], gaps: list[str], others: _whose_files.Others) -> list[dict[str, Any]]:
    """The files that would give a secret away. Every commit of the branch counts, as its history keeps what a later one took out."""
    try:
        log = _provenance.git(root, "-c", "core.quotePath=true", "-c", f"core.bigFileThreshold={_change_snapshot.MAX_TEXT}", "log", "--format=%x00%h", "--patch", "--unified=0",
                              "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames", "--src-prefix=a/", "--dst-prefix=b/", "--submodule=short", f"{base}..HEAD", "--") or ""
    except ValueError as exc:
        gaps.append(f"Secrets that a commit of this branch added and a later one took out: {exc}")
        log = ""
    parts = iter(re.split(r"^\0(\w+)\n", log, flags=re.MULTILINE)[1:])
    added = [(commit, change.path, [line for hunk in change.hunks for _, line in hunk.added]) for commit, patch in zip(parts, parts) for change in _integrity.parse_diff(patch)]
    added += [("HEAD", file.path, [file.line(number) for number in sorted(file.added)]) for file in files if not file.unread]  # A merge can bring one too.
    found: dict[str, dict[str, tuple[str, str]]] = {}  # By file each secret, with what it is and the newest commit that added it.
    for commit, path, lines in added:
        for _, what, secret in _held(path, "\n".join(lines), others):
            found.setdefault(path, {}).setdefault(secret, (what, commit))
    problems = []
    for path, secrets in sorted(found.items()):
        now = _provenance.git(root, "show", f"HEAD:{path}", check=False)
        here = next(((line, what) for line, what, secret in _held(path, now or "", others) if secret in secrets), None)
        what, commit = next(iter(secrets.values()))
        said = f"It holds {here[1]}" if here else f"Commit {commit} holds {what}, which the history keeps although a later commit took it out"
        more = len(secrets) - 1
        problems.append(_problem("secret", said + (f", and {more} more" if more else "") + ".", SECRET, f"{path}:{here[0]}" if here else path))
    return problems


def _uncommitted(root: Path, body_file: Path | None) -> list[str]:
    """The files that differ from the last commit, without the one that holds the text."""
    found, rows = [], iter(_git(root, "status", "--porcelain", "-z", "--untracked-files=all").split("\0"))
    for row in filter(None, rows):
        if set(row[:2]) & {"R", "C"}:
            next(rows, None)  # The name it had before.
        if body_file is None or (root / row[3:]).resolve() != body_file.resolve():
            found.append(row[3:])
    return found


def _branch_problems(root: Path, start: _change_range.Start, tip: str, files: list[_changed_file.Changed], about: dict[str, Any], dirty: list[str],
                     gaps: list[str]) -> list[dict[str, Any]]:
    found = []
    try:
        if names := _merge_trial.ahead(root, tip, start.ref or tip):
            where = "" if names == ["."] else f" in {_wording.some(names)}"
            found.append(_problem("conflict", f"It conflicts with the base{where}.", "Merge the base in and settle it."))
    except ValueError:
        gaps.append("Conflicts with the base: Git could not try the merge, which takes version 2.38 or later and a shared history.")
    if dirty:
        found.append(_problem("uncommitted", f"{_wording.plural(len(dirty), 'uncommitted file')}: {_wording.some(dirty)}.", "Commit them, or leave them out on purpose."))
    found += [_problem("weaker-tests", f"{flag['kind']}: {flag['text']}", "Undo it, or tell reviewers why.", f"{flag['path']}:{flag['line']}")
              for flag in _weaker(root, start.commit, "HEAD")]
    paths = [file.path for file in files]
    tested = any(file.test or file.path.endswith(".feature") or any(number > file.shipped or INLINE_TEST.match(file.line(number)) for number in file.added)
                 for file in files)
    if not tested and any(file.code and file.suffix not in _changed_file.STYLES and file.added and not file.unread for file in files):
        found.append(_problem("no-tests", "Code changes without a test.", "Add one that fails without the change, or say why none is needed."))
    if (rule := next((rule for rule in about["rules"] if rule["about"] == "changelog"), None)) and not any(
            re.search(_LOG, re.sub(r"[-_./]", " ", path)) or re.search(r"(?:^|/)\.?change(?:sets?|logs?)/|(?:^|/)news(?:fragments)?/", path, re.IGNORECASE) for path in paths):
        found.append(_problem("no-changelog", f"No changelog entry, and the project says: {rule['text']}", "Add one if this change needs it.",
                              f"{rule['path']}:{rule['line']}"))
    if rule := next((rule for rule in about["rules"] if rule["about"] == "sign-off" and SIGNED.search(rule["text"])), None):
        # A merge has no author's work of its own, and the checks that ask for sign-offs pass over it.
        unsigned = [line.strip() for line in _git(root, "log", "-z", "--no-merges", "--no-show-signature", "--format=%h %(trailers:key=Signed-off-by,valueonly,separator=%x2C)",
                                                  f"{start.commit}..HEAD").split("\0") if line.strip() and " " not in line.strip()]
        if unsigned:
            found.append(_problem("no-sign-off", f"{_wording.plural(len(unsigned), 'commit')} without a sign-off: {_wording.some(unsigned)}",
                                  "The person signs off, never an agent.", f"{rule['path']}:{rule['line']}"))
    return found


def _since(root: Path, seen: str, base: str) -> list[dict[str, Any]]:
    """What a round of fixes must not do: rewrite what reviewers saw, drop what the change had added, or weaken its own tests."""
    if (commit := _provenance.commit_id(root, seen)) is None:
        raise ValueError(f"{seen} names no commit here.")
    if not _provenance.is_ancestor(root, commit, "HEAD"):
        return [_problem("rewritten", f"The history no longer holds {seen[:12]}, which reviewers saw.", "Add commits instead of rewriting them.")]
    # The base may have moved into the branch since, and what came from there is not this round's.
    before = _git(root, "merge-base", base, commit).strip() or base
    asked = ("diff", "-z", "--ignore-submodules=none")
    added = {name for name in _git(root, *asked, "--name-only", "--no-renames", "--diff-filter=A", before, commit).split("\0") if name}
    # Each renamed file is three parts: how alike the two are, the old name and the new.
    moved = _git(root, *asked, "--name-status", "--find-renames", "--diff-filter=R", commit, "HEAD").split("\0")[1::3]
    now = set(_names(root, "HEAD"))
    lost = [name for name in sorted(added) if name not in now and name not in moved]
    lost += [name for name in sorted(added & now) if not _git(root, "show", f"HEAD:{name}").strip() and _git(root, "show", f"{commit}:{name}").strip()]
    theirs = {(flag["kind"], flag["path"], flag["text"]) for flag in _weaker(root, before, base)} if before != base else set()
    return [_problem("lost", f"{name} was part of the change when reviewers saw it, and is gone or empty now.",
                     "Restore it, unless a reviewer asked for that.", name) for name in lost] + [
        _problem("weaker-tests", f"{flag['kind']}: {flag['text']}", "It changed after reviewers looked: undo it, or tell them why.", f"{flag['path']}:{flag['line']}")
        for flag in _weaker(root, commit, "HEAD") if (flag["kind"], flag["path"], flag["text"]) not in theirs]


def check(root: Path, base: str | None, body: str | None, title: str, since: str | None, body_file: Path | None = None) -> dict[str, Any]:
    if _provenance.commit_id(root, "HEAD") is None:
        raise ValueError("Nothing is committed here yet. Commit the change first.")
    start = _change_range.start_of(root, base)
    files, present = _change_range.changed_files(root, start.commit, "HEAD")
    if not files:
        raise ValueError(start.note if start.note and not start.ref else f"Nothing is committed here that {start.ref or 'the last commit'} does not have. "
                         "Commit the change first, or name the branch it goes into with --base.")
    leads = _leftovers.judge(files, present)
    packages = [lead.text.partition(",")[0] for lead in leads if lead.kind == "dependency"]
    tip = start.tip or start.commit
    about, gaps = rules(root, tip), list(present.gaps)
    dirty = _uncommitted(root, body_file)
    # A check that ran on code which the commit lacks proves nothing about the commit.
    proof = _finish_check.proof(root) if all(PurePosixPath(name).suffix.lower() in _finish_check.IDLE or _finish_check.OURS.search(name) for name in dirty) else None
    others = _whose_files.Others({*present.names, *(file.path for file in files)})
    problems = _secrets(root, start.commit, files, gaps, others) + _branch_problems(root, start, tip, files, about, dirty, gaps)
    if since:
        told = {(problem["kind"], problem["text"]) for problem in problems}
        problems += [problem for problem in _since(root, since, start.commit) if (problem["kind"], problem["text"]) not in told]
    if body is not None:
        problems += _text_problems(root, body, title, files, present, start.commit, about, packages, proof)
    sizes: Counter[str] = Counter()
    for file in files:
        sizes[_path_kinds.kind(file.path, others, file.unread == "generated")] += len(file.added) + len(file.removed)
    if sizes["code"] > LARGE:
        problems.append(_problem("large", f"{sizes['code']:,} changed lines of code.", "Split it into steps that each work, or say where to look first."))
    left = [lead for lead in leads if lead.kind != "dependency"]
    return {"success": True, "base": start.commit, "compared_with": start.ref, "note": start.note, "head": _provenance.commit_id(root, "HEAD"),
            "files": len(files), "lines": dict(sizes), "problems": problems,
            "leftovers": [lead.as_dict() for lead in _leftovers.fair(left, MAX_LEADS)], "more_leftovers": max(0, len(left) - MAX_LEADS),
            "dependencies": packages, "rules": about, "checked": proof, "unread": _leftovers.unread(files), "gaps": _leftovers.few(gaps)}


def _text(report: dict[str, Any]) -> list[str]:
    if not report["success"]:
        return [report["error"]]
    about = report["rules"]
    lines = [f"{_wording.plural(report['files'], 'file')} since {report['base'][:12]}" + (f" on {report['compared_with']}" if report["compared_with"] else "") + ": "
             + ", ".join(f"{count:,} line{'s' * (count != 1)} of {kind}" for kind, count in report["lines"].items()),
             f"Finish check: {' and '.join(report['checked']['commands'])} passed at {report['checked']['passed']} on these files."
             if report["checked"] else "No check is on record for these files."]
    lines += [report["note"]] if report["note"] else []
    if report["problems"]:
        lines += ["", "To settle", *(f"  [{item['kind']}] {item.get('where', '')}{': ' if item.get('where') else ''}{item['text']} {item['fix']}"
                                     for item in report["problems"])]
    if report["leftovers"]:
        lines += ["", "Left behind", *(f"  [{item['kind']}] {item['path']}{':' + str(item['line']) if item['line'] else ''} {item['text']}"
                                       for item in report["leftovers"])]
        lines += [f"  {report['more_leftovers']} more: run `leftovers`."] if report["more_leftovers"] else []
    if about["rules"]:
        lines += ["", "What the project asks", *(f"  {rule['path']}:{rule['line']} ({rule['about']}) {rule['text']}" for rule in about["rules"])]
        lines += [f"  {about['more']} more in these files."] if about["more"] else []
    closing = [f"Read these too, since only clear requests are quoted here: {', '.join(about['files'])}"] if about["files"] else []
    closing += [f"Template: {', '.join(about['templates'])}"] if about["templates"] else []
    closing += _leftovers.unread_line(report["unread"]) + [f"Not covered: {gap}" for gap in report["gaps"]]
    return lines + (["", *closing] if closing else [])


def run(args: argparse.Namespace) -> int:
    try:
        root = _provenance.repo_root(Path(args.target_dir).resolve())
        body_file = Path(args.body_file) if args.body_file else None
        report = check(root, args.base, body_file.read_text(encoding="utf-8-sig") if body_file else None, args.title, args.since, body_file)
    except (OSError, ValueError, _integrity.IntegrityError) as exc:
        report = {"success": False, "error": str(exc)}
    return _output.print_json(_wording.shown(report), 0 if report["success"] else 1, text=_text)
