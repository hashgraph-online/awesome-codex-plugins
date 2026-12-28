#!/usr/bin/env python3
"""What the year was spent on, in names anyone would use: by project, company and kind of
work, month by month. Wrapped draws it, and it is what a person takes to a yearly review.

    python3 standup_year.py                  # the year as text, and what still needs a name
    python3 standup_year.py --since 2026-03-01 --unit work
    python3 standup_year.py --save FILE      # save names and highlights (JSON; - for stdin)

Work is found in folders, and a folder's name ("mx-shop-frontend") means little to most
people. So it goes in three steps:

1. `ledger()` counts each folder by month (days, commits, conversations, topics) and reads
   what it says about itself: its README's title and first line, who owns its git remote.
2. `names()` turns folders into projects. ~/.claude/standup/projects.json says what each
   folder is: the project's name, the company it was for, the initiative it belongs to and
   the type of work. Several folders can be one project. An agent writes that file once,
   from this script's text, and the user can correct it. A folder not in it yet gets the
   best name its README or its own name gives.
3. `work()` adds the folders up by project, for the posters and for `as_text()`.

Everything is counted from files on disk; this script calls no model.
"""

from __future__ import annotations

import collections
import datetime as dt
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import standup  # noqa: E402
import standup_week  # noqa: E402

MONTHS = 12          # the most months shown: the latest twelve of a longer window
PROJECTS = 6         # projects listed in a month
DONE = 12            # things done listed in a month
TIMELINE = 16        # projects in the year's timeline
FEW = 3              # with fewer projects than this, a month or a year is shown by the parts of its largest one
LISTED = 60          # folders without a name listed for the agent
CLOUD = 30           # topics in the year's cloud
LINE = 84            # characters in a quoted commit
FIELDS = {"name": 40, "company": 40, "initiative": 40, "type": 24}  # what a folder can be given, and how long
NOWHERE = "(no folder)"          # conversations in no folder
OTHERWISE = "Everything else"   # what has no company, or no type, yet
OWN = "Own projects"             # the company of what the user does for themselves

# "feat(checkout): pay by card" -> ("feat", "checkout", "pay by card")
_CONVENTIONAL = re.compile(r"^(\w+)(?:\(([^)]*)\))?!?:\s*(.+)$")
# What a commit is called in the counts, by its conventional type.
KINDS = {"feat": "feature", "feature": "feature", "fix": "fix", "bugfix": "fix", "hotfix": "fix",
         "perf": "improvement", "refactor": "improvement", "style": "improvement", "docs": "doc"}
KIND_NAMES = {"feature": "New features", "improvement": "Improvements", "fix": "Fixes", "doc": "Docs", "change": "Other changes"}
# Housekeeping: counted as commits, never quoted and never a topic.
_CHORES = {"chore", "ci", "build", "test", "tests", "merge", "revert", "wip", "release", "bump", "deps"}
_NOT_WORK = re.compile(r"^(?:merge\b|revert\b|commit\b|initial(?:ize| commit)|first commit|wip\b|bump\b|update readme|create task\b|fixup!|squash!)", re.I)
# What tools put round a subject: "[ok-to-commit]", "(#12)", "(E-077)", "SLOP-017:".
_TAGS = re.compile(r"\s*(?:\[[^\]]*\]|\((?:#\d+|[A-Z]+-\d+)[^)]*\))")
_WORD = re.compile(r"[^\W\d_]{4,}")
_NOT_PROSE = re.compile(r"\S*(?:[/\\@<>{}=`]|\w\.\w)\S*")  # a path, a link, a file name, code

# Words that are never what the work was about: function words, the verbs commits and
# prompts open with, and the words of the tools themselves.
_STOP = set("""
about above across actually after again against ahead almost along already also always among another anything around
away back because been before behind being below best better between both bring came cannot case come could current
different does doesn doing done down during each either else enough entire even ever every everything exactly extra
feel find first from full further give goes going gone good great half hard have having here high hope however
idea instead into issue itself just keep kind know large last later least left less like list little long look
looking lots made main make makes making many maybe mean might more most move much must need needed needs never
next nice none nothing number once only onto open option options order other otherwise over part parts past perhaps
please point possible pretty properly rather real really right same second seems seen shall should show shows side
similar simple since single small some someone something soon sort start still stop such sure take than that thats
their them then there these they thing things think this those though three through thus time times together told
took tried true trying turn twice type under until upon used user users uses using very want wants well were what
whatever when where whether which while whole whose will with within without work worked working works would wrong
year years your yours able aren didn don isn wasn won shouldn let lets bit got get gets put says say said see
add added adding adds allow apply build building built call change changed changes check checked clean cleanup close
code commit commits copy correct create created creating delete deleted drop edit ensure error errors existing
export fail fallback file files fixed fixes folder generate handle handling implement implemented import improve
improved improvements include initial install introduce issues line lines load local logic merge merged missing
moved name named names note notes obvious pass pasted phase plan plans polish prevent project projects pull push read
reduce refactor refine remove removed rename replace repo report request requests restore result results review
revert round rule rules save script scripts section sections send sets setting settings setup ship shipped simplify
skip split state states step steps stuff style support switch sync task tasks test tests text tool tools track
tweak update updated updates updating upgrade value values verify version view wire wrap write written
actual actually automatically based bottom clear closer commit component components deploy development everywhere getting
locally ones package system tracked watch
agent agents answer assistant branch chat claude codex context cursor default details docs english feature features
feedback grok grouped image images input item items keeps latest level model model models opus output prompt prompts
question questions screenshot session skill skills subagent worktree page pages button buttons
bigger smaller continue super quick mode modes pnpm port remote redesign effect effects elements public places looks
generated size okay visible subtle running help helps draft drafts easier harder shorter longer warmer
acest aceasta acestea acum adica aici alte altele asta astea atunci avem avea bine cand care catre ceea ceva chiar
cred cumva daca deci despre dintre doar dupa este exemplu face facem facut fara fiecare foarte fost hai iar inca lucru
lucruri mai mult multe nevoie nici niste numai orice pentru peste poate putem prin sunt spre toate trebuie unde unei
unele vreau vrea zice când după dacă fără încă către niște adică
alle alles also auch aber beim bitte dann dass dein diese dieser doch eine einen einer habe haben hier jetzt kann
kein keine mehr mein mich mit muss nach nicht noch nur oder ohne schon sein sich sind soll uber viel weil wenn werden wird
wurde zwischen avec aussi autre bien cela cette comme dans deux donc elle encore etre être fait faire leur mais meme
même notre nous parce pour pourquoi quand quel sans sont sous tout tous toute tres très vous votre
algo antes aqui como cual cuando desde donde ella ellos entre esta este esto estos hacer hasta hola muy nada para
pero porque puede quiero sobre solo también tambien tiene todo todos tudo você voce isso mais muito pode quando
""".split())


def _tidy(text: str) -> str:
    """A commit's subject as a line to read: no tags, its first clause when it runs long."""
    text = " ".join(_TAGS.sub("", text).split()).strip(" .-–—:")
    for cut in (" — ", " – ", " - ", "; ", ": ", ", "):
        head = text.split(cut, 1)[0]
        if len(text) > LINE - 14 and cut in text and 24 <= len(head) <= LINE:
            text = head
            break
    if len(text) > LINE:
        text = text[: LINE - 1].rsplit(" ", 1)[0].rstrip(" ,;:-") + "…"
    return text[:1].upper() + text[1:]


def read_subject(subject: str) -> tuple:
    """(kind, scope, line) of a commit: kind is a KINDS value, "change", or None for housekeeping."""
    match = _CONVENTIONAL.match(subject)
    if match:
        word, scope, rest = match.group(1).lower(), (match.group(2) or "").strip().lower(), match.group(3)
        if word in _CHORES or _NOT_WORK.match(rest):
            return None, "", ""
        if word in KINDS:
            return KINDS[word], re.sub(r"[-_/]+", " ", scope), _tidy(rest)
        if " " not in word and len(word) < 14 and not scope:  # "deck: lead with the numbers"
            return "change", word, _tidy(rest)
        return "change", re.sub(r"[-_/]+", " ", scope), _tidy(rest)
    if _NOT_WORK.match(subject):
        return None, "", ""
    return "change", "", _tidy(subject)


def words(text: str) -> set:
    """The words of a subject, a title or a prompt that could be what it was about."""
    return {w for w in _WORD.findall(_NOT_PROSE.sub(" ", text.lower().replace("’", "'"))) if w not in _STOP}


# ----------------------------- 1. the ledger ------------------------------ #

# Parts of a folder's name that say how something is built, not what it is.
_TECH = set("""frontend backend web webapp app apps ui site website www api server client lp cli monorepo repo main dev
infra core kit starter template poc mvp io com ai fun org net""".split())
_BOILERPLATE = re.compile(r"starter|template|\bvite\b|next\.?js|create[- ]|getting started|welcome|agents\.md|readme|table of contents|docker|\bset ?up\b|install", re.I)


def _plain(text: str) -> str:
    """Lower case, no accents, letters and digits only: for comparing names."""
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if c.isalnum())


def read_hint(path: str | None, mine: set) -> dict:
    """What a folder says about itself: {"title", "line", "owner"}, each only when found."""
    hint: dict = {}
    if not path or not os.path.isdir(path):
        return hint
    try:
        readme = next(f for f in sorted(os.listdir(path)) if f.lower() in ("readme.md", "readme.txt", "readme"))
        with open(os.path.join(path, readme), encoding="utf-8", errors="replace") as fh:
            lines = [l.strip() for l in fh.read(4000).splitlines()]
    except (StopIteration, OSError):
        lines = []
    for line in lines:
        text = re.sub(r"<[^>]+>|!?\[([^\]]*)\]\([^)]*\)|[*_`#>]", lambda m: m.group(1) or "", line).strip(" -–—:")
        if line.startswith("# ") and "title" not in hint and text:
            hint["title"] = text[:80]
        elif len(text.split()) >= 4 and not line.startswith(("#", "[!", "<", "|", "```", "![")):
            hint["line"] = text[:160]
            break
    try:
        with open(os.path.join(path, "package.json"), encoding="utf-8") as fh:
            said = json.load(fh).get("description")
        if isinstance(said, str) and said.strip():
            hint.setdefault("line", said.strip()[:160])
    except (OSError, ValueError, AttributeError):
        pass
    remote = re.search(r"[:/]([^/:]+)/[^/]+?(?:\.git)?/?$", standup.run_git(path, "remote", "get-url", "origin") or "")
    if remote and _plain(remote.group(1)) not in mine:
        hint["owner"] = remote.group(1)
    return hint


def _whoami(authors) -> set:
    """The names a person's own git account could have, so it is not taken for a company."""
    name = standup.run_git(os.path.expanduser("~"), "config", "user.name") or ""
    login = standup.run_git(os.path.expanduser("~"), "config", "github.user") or ""
    return {_plain(x) for x in [name, login, *((a or "").split("@")[0] for a in authors or [])] if x}


def _folder_path(name: str, unit: dict) -> str | None:
    roots = unit.get("dev_roots") or []
    path = (unit.get("path") or "").rstrip("/")
    if os.path.basename(path) == name:
        return path
    return standup.resolve_repo_dir(name, roots) if roots else None


def ledger(commits: list, rows: list, unit: dict) -> dict:
    """{"months": {month: totals}, "folders": {folder: {"hint", "months": {month: counts}}}} from the
    window's work commits and conversations (collect_worked_on()'s untrimmed work rows). Plain
    JSON, so the MCP server can keep it and apply new names without reading the year again.
    "on" holds the days each topic came up. A conversation in no folder, in the home folder
    or in a code folder itself, is in the folder NOWHERE."""
    nowhere = {os.path.basename(r.rstrip("/")) for r in [standup.HOME, *(unit.get("dev_roots") or ())]}
    folders: dict = collections.defaultdict(lambda: {"months": collections.defaultdict(_empty)})
    months: dict = collections.defaultdict(lambda: {"days": set(), "prompts": 0, "commits": 0, "conversations": 0})
    for c in commits:
        key, day = c["date"][:7], c["date"][8:10]
        kind, scope, line = read_subject(c.get("subject") or "")
        f, total = folders[c.get("repo") or "repo"]["months"][key], months[key]
        f["days"].setdefault(day, [0, 0])[1] += 1
        total["days"].add(int(day))
        total["commits"] += 1
        if kind is None:
            continue
        f["kinds"].setdefault(kind, {}).setdefault(day, 0)
        f["kinds"][kind][day] += 1
        scopes, said = set(filter(None, re.split(r"\s*,\s*", scope))), words(line)
        f["scopes"].update(sorted(scopes))
        f["words"].update(sorted(said))
        for topic in sorted(scopes | said):
            f["on"][topic].setdefault(day, [0, 0])[1] += 1
        if len(line.split()) >= 3:
            f["lines"].append([c["date"][:10], scope, kind, line])
    for r in rows:
        by_month: dict = collections.defaultdict(list)
        for t in r["turns"]:
            by_month[t["at"][:7]].append(t)
        for key, turns in by_month.items():
            total = months[key]
            total["prompts"] += len(turns)
            total["conversations"] += 1
            total["days"].update(int(t["at"][8:10]) for t in turns)
            f = folders[NOWHERE if r["repo"] in nowhere else r["repo"]]["months"][key]
            title = words(r.get("title") or "")
            about = set(title)
            for t in turns:
                day = t["at"][8:10]
                f["days"].setdefault(day, [0, 0])[0] += 1
                said = title | (words(t["ask"]) if len(t["ask"].split()) <= standup.TYPED_WORDS else set())
                about |= said
                for topic in sorted(said):
                    f["on"][topic].setdefault(day, [0, 0])[0] += 1
            f["talk"].update(sorted(about))
            f["chats"].append([len(turns), turns[0]["at"][:10], r.get("title") or turns[0]["ask"][:140]])
    # A word that turns up in most folders says how this person writes, not what they worked on.
    seen: collections.Counter = collections.Counter()
    for f in folders.values():
        seen.update(set().union(*(set(m["words"]) | set(m["talk"]) for m in f["months"].values())))
    common = {w for w, n in seen.items() if len(folders) >= 5 and n > len(folders) * 0.45}
    weight = {"feature": 0, "change": 1, "improvement": 2, "fix": 3, "doc": 4}
    mine = _whoami(unit.get("authors"))
    # Each hint asks git: ask for all of them at once.
    paths = [_folder_path(name, unit) for name in folders]
    hints = dict(zip(folders, standup.pmap(lambda path: read_hint(path, mine), paths)))
    for name, f in folders.items():
        f["hint"] = hints[name]
        for m in f["months"].values():
            scopes = m["scopes"]
            # The lines worth quoting first: features before fixes, the scope worked on most, whole lines.
            # The best of each day comes before the second best of any.
            best, nth = sorted(m["lines"], key=lambda x: (weight[x[2]], -scopes[x[1]], x[3].endswith("…"), x[0])), collections.Counter()
            turn = []
            for x in best:
                turn.append(nth[x[0]])
                nth[x[0]] += 1
            m["lines"] = [x for _, x in sorted(zip(turn, best), key=lambda t: t[0])][:30]
            m["chats"] = sorted(m["chats"], key=lambda c: -c[0])[:4]
            for k in ("scopes", "words", "talk"):
                m[k] = dict(sorted(((w, n) for w, n in m[k].items() if w not in common), key=lambda kv: (-kv[1], kv[0]))[:24])
            kept = set(m["scopes"]) | set(m["words"]) | set(m["talk"])
            m["on"] = {w: days for w, days in m["on"].items() if w in kept}
    return {"months": {k: {**m, "days": sorted(m["days"])} for k, m in sorted(months.items())}, "folders": dict(folders)}


def _empty() -> dict:
    return {"days": {}, "kinds": {}, "scopes": collections.Counter(), "words": collections.Counter(),
            "talk": collections.Counter(), "on": collections.defaultdict(dict), "lines": [], "chats": []}


# ------------------------------- 2. the names ------------------------------ #


def names_path() -> str:
    return os.path.join(standup.CONFIG_DIR, "projects.json")


def load_names() -> dict:
    """projects.json: {"projects": {folder: {name, company, initiative, type}}, "topics": {word: plain
    words, or "" to leave it out}, "months": {month: [{date, project, text}]}, "hidden": {words: true}}."""
    saved = standup.load_user_json(names_path()) if os.path.isfile(names_path()) else {}
    parts = {k: saved.get(k) if isinstance(saved.get(k), dict) else {} for k in ("projects", "topics", "months", "hidden")}
    # The user may edit the file by hand: an entry that isn't right is left out, not a crash.
    return {k: {key: v for key, v in part.items() if v is not None and not _problem({k: {key: v}})} for k, part in parts.items()}


def _problem(new: dict) -> str | None:
    """What is wrong with names about to be saved, or None."""
    def text(v, n): return isinstance(v, str) and len(v) <= n and "\n" not in v
    if not isinstance(new, dict) or not new or set(new) - {"projects", "topics", "months", "hidden"}:
        return "Give projects, topics, months or hidden, each an object."
    if not all(isinstance(v, dict) for v in new.values()):
        return "projects, topics, months and hidden are objects."
    for words, on in (new.get("hidden") or {}).items():
        if on is not True and on is not None or not text(words, 60) or not re.search(r"\w", words):
            return f"hidden: {words!r} is the words to cover, at most 60 characters, with true, or null to show them again."
    for folder, p in (new.get("projects") or {}).items():
        if p is None:
            continue
        if not isinstance(p, dict) or set(p) - set(FIELDS) or not str(p.get("name") or "").strip():
            return f"{folder}: give name, and company, initiative and type where they apply."
        for k, v in p.items():
            if not text(v, FIELDS[k]):
                return f"{folder}: {k} is one line of at most {FIELDS[k]} characters."
    for word, plain in (new.get("topics") or {}).items():
        if plain is not None and not text(plain, 30):
            return f"topic {word!r}: plain words, at most 30 characters, or \"\" to leave it out."
    for month, done in (new.get("months") or {}).items():
        if done is None:
            continue
        if not re.fullmatch(r"\d{4}-\d{2}", month) or not isinstance(done, list) or len(done) > DONE:
            return f"months: {month!r} is YYYY-MM with a list of at most {DONE}."
        for d in done:
            if not isinstance(d, dict) or not text(d.get("text"), 90) or not text(d.get("project"), 40) or not text(d.get("part", ""), 30) \
                    or not re.fullmatch(re.escape(month) + r"-(0[1-9]|[12]\d|3[01])", str(d.get("date"))):
                return f"{month}: each line has a date in that month, a project, and text of at most 90 characters, and a part of at most 30 when it has one."
    return None


def save_names(new: dict) -> tuple:
    """Merge names, topics, months' highlights and hidden words into projects.json. A null takes one out."""
    problem = _problem(new)
    if problem:
        return False, problem
    with standup.user_files_lock():
        held = load_names()
        for part, values in new.items():
            for key, value in values.items():
                if part == "hidden":   # one entry a name, however it is written: null shows every spelling again
                    held[part] = {k: v for k, v in held[part].items() if _plain(k) != _plain(key)}
                if value is None:
                    held[part].pop(key, None)
                else:
                    held[part][key] = value
        standup.write_whole(names_path(), json.dumps(held, indent=2, ensure_ascii=False, sort_keys=True) + "\n")
    counts = [_n(len(values), "hidden name" if part == "hidden" else part[:-1]) for part, values in new.items() if values]
    return True, f"Saved {', '.join(counts) or 'nothing'} to {names_path()}."


BAND = "\u2588"
BANDS = (7, 6, 8, 5, 9, 4, 10)   # how long each hidden name's band is, in turn: never the name's own length, and no two the same
SAID = {"by_agent", "agent", "key", "date", "month", "kind"}   # what the posters look things up by


def covered(value, saved: dict):
    """The same data with every hidden name under a band, wherever it is written: "Blue Door" also
    covers blue-door and BlueDoor. Done here, so the page that gets shared never holds the name."""
    def plain(s): return "".join((unicodedata.normalize("NFD", c)[0].lower() + c)[0] for c in s)   # one for one: "\u0218" is "s"
    terms: dict = {}
    for words in sorted(saved.get("hidden") or {}):
        parts = re.findall(r"[^\W_]+", plain(unicodedata.normalize("NFC", words)))
        if parts:
            terms.setdefault(r"[\W_]*".join(map(re.escape, parts)), BANDS[len(terms)] if len(terms) < len(BANDS) else len(terms) + 4)
    if not terms:
        return value
    found = re.compile("|".join(rf"((?<![^\W_]){p}(?![^\W_]))" for p in sorted(terms, key=len, reverse=True)))
    sizes = [terms[p] for p in sorted(terms, key=len, reverse=True)]

    def walk(v):
        if isinstance(v, str):
            v, out, at = unicodedata.normalize("NFC", v), [], 0
            for m in found.finditer(plain(v)):
                out += [v[at:m.start()], BAND * sizes[m.lastindex - 1]]
                at = m.end()
            return "".join(out) + v[at:]
        if isinstance(v, dict):
            return {k: x if k in SAID else walk(x) for k, x in v.items()}
        return [walk(x) for x in v] if isinstance(v, list) else v
    return walk(value)


def _guess(folder: str, hint: dict, prefixes: set) -> str:
    """A name for a folder no one has named: its README's title, else its own name without
    the parts that say how it is built."""
    title = re.split(r"\s[-–—|:•·]\s|: ", hint.get("title") or "")[0].strip()
    written = title != title.lower() or _plain(title) != _plain(folder)   # "vibe-check" says no more than its folder
    if 2 < len(title) <= 32 and written and not _BOILERPLATE.search(title) and not re.search(r"[/\\@]", title):
        return title
    parts = [p for p in re.split(r"[-_.\s]+", folder) if p]
    if len(parts) > 1 and parts[0].lower() in prefixes:
        parts = parts[1:]
    while len(parts) > 1 and parts[-1].lower() in _TECH:
        parts = parts[:-1]
    text = " ".join(parts)
    return text if text != text.lower() else " ".join(p.upper() if len(p) < 3 else p.capitalize() for p in text.split())


def names(book: dict, saved: dict | None = None) -> dict:
    """{folder: {"name", "company", "initiative", "type"}} for every folder in the ledger."""
    saved = load_names() if saved is None else saved
    starts = collections.Counter(re.split(r"[-_]", f)[0].lower() for f in book["folders"] if re.search(r"[-_]", f))
    prefixes = {p for p, n in starts.items() if n >= 3 and len(p) <= 3}
    # The owner of one or two repos may only be someone whose code was borrowed.
    owners = collections.Counter(f["hint"].get("owner") for f in book["folders"].values())
    spelled = {_plain(p.get("company") or ""): p["company"] for p in saved["projects"].values() if p.get("company")}
    out = {}
    for folder, f in book["folders"].items():
        p = saved["projects"].get(folder)
        owner = f["hint"].get("owner") or ""
        owner = owner if owners[owner] >= min(3, len(book["folders"])) else ""
        out[folder] = {k: (p.get(k) or "").strip() for k in FIELDS} if p else \
            {"name": "Conversations" if folder == NOWHERE else _guess(folder, f["hint"], prefixes), "company": spelled.get(_plain(owner), " ".join(w[:1].upper() + w[1:] for w in owner.split("-"))), "initiative": "", "type": ""}
    # A shop for one client and a shop for another are two projects, whatever they were called.
    whose: dict = collections.defaultdict(set)
    for p in out.values():
        whose[p["name"]].update({p["company"]} - {""})
    for p in out.values():
        p["called"] = p["name"]   # as the lines of a month say it
        if len(whose[p["name"]]) > 1 and p["company"] not in ("", OWN):
            p["name"] = f"{p['name']}, {p['company']}"
    return out


# ------------------------------- 3. the work ------------------------------- #


class _Project:
    """A project over some months: its folders' counts added up."""

    def __init__(self) -> None:
        self.days: set = set()
        self.prompts = self.commits = 0
        self.scopes: collections.Counter = collections.Counter()
        self.words: collections.Counter = collections.Counter()   # in commits
        self.talk: collections.Counter = collections.Counter()    # in conversations
        self.kinds: dict = {}    # kind -> {day: commits}
        self.on: dict = {}       # topic -> {day: [prompts, commits]}
        self.lines: list = []
        self.chats: list = []
        self.own: set = set()    # the words of its own names, which are no topic

    def add(self, month: str, folder: str, f: dict) -> None:
        self.days.update(f"{month}-{d}" for d in f["days"])
        self.prompts += sum(n for n, _ in f["days"].values())
        self.commits += sum(n for _, n in f["days"].values())
        for k in ("scopes", "words", "talk"):
            getattr(self, k).update(f[k])
        for kind, days in f["kinds"].items():
            held = self.kinds.setdefault(kind, {})
            for d, n in days.items():
                held[f"{month}-{d}"] = held.get(f"{month}-{d}", 0) + n
        for topic, days in f["on"].items():
            held = self.on.setdefault(topic, {})
            for d, (asks, commits) in days.items():
                was = held.get(f"{month}-{d}", (0, 0))
                held[f"{month}-{d}"] = (was[0] + asks, was[1] + commits)
        self.lines += f["lines"]
        self.chats += f["chats"]
        self.own |= set(re.split(r"[^a-z]+", folder.lower()))

    def topics(self, plain: dict, most: int = 4, told: bool = False) -> list:
        """[(topic, count)]: commit scopes first, then words from the commits, then, for a
        project with few commits, words from its conversations. `plain` renames or drops one; `told`
        leaves out a word it doesn't have."""
        out: dict = {}
        seen = max(2, len(self.days) // 4)   # a short month is about what came up twice
        for source, least in ((self.scopes, 2), (self.words, min(3, seen)), (self.talk, min(4, seen))):
            if source is self.talk and self.commits > 20:
                break
            for topic, n in sorted(source.items(), key=lambda kv: (-kv[1], kv[0])):
                if n < least or len(out) >= most:
                    break
                said, topic = topic in plain, plain.get(topic, topic)
                if told and not said:
                    continue
                parts = set(topic.split())
                if not topic or topic in out or not said and (
                        parts <= self.own or len(topic) < 3 or topic[0].isdigit() or any(parts & set(t.split()) for t in out)
                        or any(topic.rstrip("s") == t.rstrip("s") for t in out)):  # theme, themes
                    continue
                out[topic] = n
        return list(out.items())

    def told(self, plain: dict) -> bool:
        """True once its words have been sorted into parts: the ones left over then say little."""
        return len({plain[w] for w in self.on if plain.get(w)}) >= 4

    def parts(self, plain: dict, most: int, alone: bool, told: bool) -> list:
        """The project broken down, for a month or a year with little else in it: each topic as
        {"name", "days" (a set), "prompts", "commits", "topics"}, else, when it is `alone`, each kind
        of change. Empty when neither gives two."""
        out: dict = {}
        for topic, _ in self.topics(plain, most * 3, told):
            said = {w for w in self.on if plain.get(w, w) == topic}
            part = out.setdefault(_plain(topic), {"name": topic[:1].upper() + topic[1:], "on": {}, "topics": []})
            for w in said:
                for d, (asks, commits) in self.on[w].items():
                    was = part["on"].get(d, (0, 0))
                    part["on"][d] = (max(was[0], asks), max(was[1], commits))
        if len(out) < 2 and alone:
            out = {k: {"name": KIND_NAMES[k], "on": {d: (0, n) for d, n in days.items()}, "topics": []} for k, days in self.kinds.items()}
        if len(out) < 2:
            return []
        rows = [{"name": p["name"], "days": set(p["on"]), "prompts": sum(a for a, _ in p["on"].values()),
                 "commits": sum(c for _, c in p["on"].values()), "topics": p["topics"]} for p in out.values() if p["on"]]
        kept: list = []
        for p in sorted(rows, key=lambda p: (-len(p["days"]), -(p["prompts"] + p["commits"]), p["name"])):
            # Two words that come up on the same days are one thing: "dark" and "theme".
            if not any(len(p["days"]) > 3 and len(p["days"] & q["days"]) > 0.85 * len(p["days"] | q["days"]) for q in kept):
                kept.append(p)
        return kept[:most]


def _rows(ranked: list, plain: dict, most: int, of: int, told: set) -> tuple:
    """(rows, split) that a poster lists: the projects or, where one takes most of the days and
    fewer than FEW are worth a line, its parts among the others. `of` is the days worked,
    `told` the projects whose parts have names."""
    as_row = lambda name, p: {"name": name, "days": p.days, "prompts": p.prompts, "commits": p.commits,
                              "topics": [t for t, _ in p.topics(plain)]}
    rows = [as_row(name, p) for name, p in ranked]
    most_of_it = rows and (len(rows) < FEW or len(rows[0]["days"]) > of * 0.5)
    if most_of_it and sum(len(p["days"]) > of * 0.1 for p in rows) < FEW:
        parts = ranked[0][1].parts(plain, most, len(ranked) == 1, ranked[0][0] in told)
        if parts:
            others = rows[1:]
            parts = parts[:max(2, most - min(len(others), most // 3))]
            return sorted(parts + others[:most - len(parts)], key=lambda p: -len(p["days"])), True
    return rows[:most], False


def work(book: dict, saved: dict | None = None) -> dict:
    """The year for the posters and the text: {"months", "projects", "rows", "companies", "types",
    "kinds", "topics"}. A month and the year each have "rows", what a poster lists, and "split",
    true when those are the parts of one project (_rows())."""
    saved = load_names() if saved is None else saved
    named, plain = names(book, saved), saved["topics"]
    keys = list(book["months"])[-MONTHS:]
    year: dict = {k: collections.defaultdict(_Project) for k in keys}
    whole: dict = collections.defaultdict(_Project)
    called = {p["name"]: p["called"] for p in named.values()}
    is_: dict = {}   # project -> its company, initiative and type, from the first folder that has one
    many = len({named[f]["name"] for f in book["folders"] if f != NOWHERE}) >= FEW
    for folder, f in book["folders"].items():
        if folder == NOWHERE and many and folder not in saved["projects"]:
            continue   # loose conversations: in the totals only, unless there is little else
        about = named[folder]
        held = is_.setdefault(about["name"], {"company": "", "initiative": "", "type": ""})
        for k in held:
            held[k] = held[k] or about[k]
        for key, m in f["months"].items():
            if key in year:
                year[key][about["name"]].add(key, folder, m)
                whole[about["name"]].add(key, folder, m)

    def rank(item) -> tuple:
        return -len(item[1].days), -(item[1].prompts + item[1].commits), item[0]

    told = {name for name, p in whole.items() if p.told(plain)}
    months = []
    for key in keys:
        total, projects = book["months"][key], sorted(year[key].items(), key=rank)
        rows, split = _rows(projects, plain, PROJECTS, len(total["days"]), told)
        written = saved["months"].get(key)
        done = sorted(({**d, "kind": "change"} for d in written), key=lambda d: d["date"]) if written else _done(projects)
        here = {name for name, _ in projects}
        for d in done:   # the row it is listed under
            if d["project"] not in here:
                d["project"] = next((name for name, _ in projects if called.get(name) == d["project"]), d["project"])
            part = d.pop("part", "")
            part = plain.get(part, part)
            if split and d["project"] == projects[0][0]:
                part = part or next((r["name"] for r in rows if r["name"].lower() in d["text"].lower()), "")
                d["row"] = part[:1].upper() + part[1:] if part else d["project"]
            else:
                d["row"] = d["project"]
        months.append({
            "month": key, "days": len(total["days"]), "prompts": total["prompts"], "commits": total["commits"],
            "conversations": total["conversations"], "kinds": {k: sum(k2 for _, p in projects for k2 in p.kinds.get(k, {}).values()) for k in KIND_NAMES}, "active": total["days"],
            "project_count": len(projects), "written": bool(written), "done": done,
            "projects": [{"name": name, **is_[name], "days": len(p.days), "prompts": p.prompts, "commits": p.commits,
                          "active": sorted(int(d[8:]) for d in p.days), "topics": [t for t, _ in p.topics(plain)]}
                         for name, p in projects[:PROJECTS]],
            "rows": [{**r, "days": len(r["days"]), "active": sorted(int(d[8:]) for d in r["days"])} for r in rows], "split": split,
        })
    ranked = sorted(whole.items(), key=rank)
    days = set().union(*(p.days for _, p in ranked))
    rows, split = _rows(ranked, plain, TIMELINE, len(days), told)
    cloud: collections.Counter = collections.Counter()
    for name, p in ranked:
        for topic, n in p.topics(plain, max(12, CLOUD // len(ranked)), split and name in told):
            topic = topic[:1].lower() + topic[1:] if topic[1:2].islower() else topic
            cloud[next((t for t in (topic, topic + "s", topic.rstrip("s")) if t in cloud), topic)] += n
    kinds = [(name, [p.kinds[k] for _, p in ranked if k in p.kinds]) for k, name in KIND_NAMES.items()]
    return {
        "months": months,
        "rows": [{**r, "days": len(r["days"]), "first": min(r["days"]), "last": max(r["days"]), "active": sorted(r["days"])} for r in rows],
        "split": split,
        "kinds": sorted(({"name": n, "days": len(set().union(*of)), "commits": sum(sum(d.values()) for d in of)} for n, of in kinds if of), key=lambda k: -k["days"]),
        "projects": [{"name": name, **is_[name], "days": len(p.days), "prompts": p.prompts, "commits": p.commits,
                      "first": min(p.days), "last": max(p.days), "active": sorted(p.days),
                      "topics": [t for t, _ in p.topics(plain, most=6)]}
                     for name, p in ranked[:TIMELINE]],
        "project_count": len(ranked),
        "companies": _grouped(ranked, is_, "company"),
        "types": _grouped(ranked, is_, "type"),
        "topics": [{"topic": t, "count": n} for t, n in cloud.most_common(CLOUD)] or [{"topic": p["name"], "count": len(p["days"])} for p in rows],
    }


def _grouped(ranked: list, is_: dict, key: str) -> list:
    """The projects under each company or type of work, by the days worked on any of them.
    The ones with none are last, under OTHERWISE. Empty when nothing has one."""
    groups: dict = {}
    for name, p in ranked:
        g = groups.setdefault(is_[name][key] or OTHERWISE, {"days": set(), "projects": []})
        g["days"] |= p.days
        g["projects"].append({"name": name, "initiative": is_[name]["initiative"], "days": len(p.days)})
    if set(groups) <= {OTHERWISE}:
        return []
    return [{"name": n, "days": len(g["days"]), "projects": g["projects"][:12], "project_count": len(g["projects"])}
            for n, g in sorted(groups.items(), key=lambda kv: (kv[0] == OTHERWISE, -len(kv[1]["days"]), kv[0]))]


# "Updates and fixes" says nothing about the work.
_VAGUE = re.compile(r"(?i)(?:(?:some|more|minor|small|various|misc|quick|code|ui|bug|and|&|,|updates?|fix(?:es)?|changes|tweaks|improvements|cleanup)\s*)+$")


def _done(projects: list) -> list:
    """What got done in a month, from the commits, oldest first: from each project in turn,
    its most worked-on scope first, one commit for each scope, features before fixes."""
    weight = {"feature": 0, "change": 1, "improvement": 2, "fix": 3, "doc": 4}
    queues = []
    for name, p in projects[:PROJECTS]:
        first, again, taken, said = [], [], set(), set()
        for date, scope, kind, line in sorted(p.lines, key=lambda x: (weight[x[2]], -p.scopes[x[1]], x[3].endswith("…"), x[0])):
            if line.lower() in said or _VAGUE.match(line):
                continue
            said.add(line.lower())
            (again if scope and scope in taken else first).append({"date": date, "project": name, "part": scope, "kind": kind, "text": line})
            taken.add(scope)
        if first:
            queues.append(first + again)
    out, openings, days = [], set(), set()
    while queues and len(out) < DONE:
        for q in list(queues):
            # The same change made in three projects is quoted once.
            while q and tuple(q[0]["text"].lower().split()[:3]) in openings:
                q.pop(0)
            if q and len(out) < DONE:
                # Of the next few, one from a day that has none yet.
                e = q.pop(next((i for i, e in enumerate(q[:8]) if e["date"] not in days), 0))
                days.add(e["date"])
                openings.add(tuple(e["text"].lower().split()[:3]))
                out.append(e)
            if not q:
                queues.remove(q)
    return sorted(out, key=lambda s: s["date"])


# --------------------------------- the text -------------------------------- #


def _n(count: int, word: str) -> str:
    return f"{count:,} {word}" + ("" if count == 1 else "s")


def _amount(p: dict) -> str:
    return ", ".join([_n(p["days"], "day")] + [_n(p[k], k[:-1]) for k in ("commits", "prompts") if p[k]])


def _line(p: dict) -> str:
    """"Shop, for Acme: 12 days. checkout, search"."""
    whose = f", for {p['company']}" if p.get("company") not in (None, "", OWN) and not p["name"].endswith(f", {p['company']}") else ""
    return f"- {p['name']}{whose}: {_n(p['days'], 'day')}" + (f". {', '.join(p['topics'])}" if p["topics"] else "")


def as_text(year: dict, start: str, end: str) -> str:
    """The year as plain text, to paste into a review form."""
    nice = lambda d: f"{dt.date.fromisoformat(d):%-d %B %Y}"
    out = [f"What I worked on, {nice(start)} to {nice(end)}"]
    for title, key in (("Who it was for", "companies"), ("Kinds of work", "types")):
        if year[key]:
            out += ["", title + ":"] + [f"- {g['name']}: {_n(g['days'], 'day')}, {_n(g['project_count'], 'project')}" for g in year[key]]
    out += ["", "The projects, by days worked on:"]
    for p in year["projects"][:10]:
        first, last = (dt.date.fromisoformat(p[k]).strftime("%b") for k in ("first", "last"))
        out.append(_line(p) + f" ({first if first == last else first + ' to ' + last})")
        if year["split"] and p is year["projects"][0]:
            out += [f"  - {r['name']}: {_n(r['days'], 'day')}" for r in year["rows"] if r["name"] not in {q["name"] for q in year["projects"]}]
    for m in year["months"]:
        out += ["", f"{dt.date.fromisoformat(m['month'] + '-01'):%B %Y}: {_n(m['days'], 'day')} of work, {_n(m['project_count'], 'project')}"]
        for p in m["projects"]:
            parts = [r for r in m["rows"] if r["name"] not in {q["name"] for q in m["projects"]}] if m["split"] and p is m["projects"][0] else []
            out.append(_line({**p, "company": "", "topics": [] if parts else p["topics"]}))
            out += [f"  {_line(r)}" for r in parts]
            out += [f"  · {d['text']}" for d in m["done"] if d["project"] == p["name"]]
        listed = {p["name"] for p in m["projects"]}
        out += [f"- {d['project']}: {d['text']}" for d in m["done"] if d["project"] not in listed]
    return "\n".join(out)


def unnamed(book: dict) -> str:
    """What this year's work has no words for: "names" while none of its folders has one, "months" while most are not written, else ""."""
    saved = load_names()
    if not set(saved["projects"]) & set(book["folders"]):
        return "names"
    return "months" if 2 * len(set(saved["months"]) & set(book["months"])) < len(book["months"]) else ""


# What an agent with only the tools, and not year.md, must know to name the work.
HOW = """NOT FINISHED: the posters and the review still need %s. Read the year below, then call this tool again with save (no tool: standup_year.py --save -):
{"projects": {"acme-shop-web": {"name": "Online shop", "company": "Acme", "type": "Product"}}, "topics": {"auth": "Sign-in", "misc": ""}, "months": {"%s": [{"date": "%s-12", "project": "Online shop", "text": "New checkout, live in three countries"}]}}
- projects: every folder listed under FOLDERS WITH NO NAME YET. name is what the user would call it to their manager, never the folder's name; folders of one product share it, and the same job for two clients is two names ("Acme shop", "Globex shop"). company is who it was for, from the evidence; their own: "Own projects". type is the kind of work, at most seven in all.
- months: every month listed under MONTHS TO WRITE, three to eight lines each, on different days: what now exists or changed, in plain words, at most 90 characters. The dated lines and openings below are the evidence: saying one of them plainly ("Menu added to the Acme shop") is enough, and no guess. No commit wording, file names or quotes from prompts, and no result or number that is not below.
- topics: plain words for the technical ones, "" for those that say nothing.%s
Do all of it now, before you answer and without asking the user; you can save in several calls. Leave out only what nothing below tells you. Then go on with what the user asked for: Wrapped prints with whatever was saved. Asked what they worked on this year or in a year, they want Wrapped: call standup_wrapped, then answer in a few lines; only a yearly or performance review is words alone.
"""


def for_agent(book: dict, start: str, end: str) -> str:
    """The same year for an agent, with what it needs to name the folders and write the
    months: every folder with what it says about itself, and how its longest conversations
    began. Those are the user's own words to their agents: evidence, never to be quoted."""
    saved = load_names()
    named, year = names(book, saved), work(book, saved)
    today = max(book["months"], default="")
    unnamed, small = [], []
    for folder, f in sorted(book["folders"].items(), key=lambda kv: -sum(len(m["days"]) for m in kv[1]["months"].values())):
        days = sum(len(m["days"]) for m in f["months"].values())
        prompts = sum(n for m in f["months"].values() for n, _ in m["days"].values())
        if folder in saved["projects"]:
            continue
        hint = f["hint"]
        said = " · ".join(x for x in (hint.get("title"), hint.get("line"), hint.get("owner") and f"git: {hint['owner']}") if x)
        chat = max((c for m in f["months"].values() for c in m["chats"]), default=None)
        row = f"- {folder} ({days}d, {min(f['months'])} to {max(f['months'])}), shown as \"{named[folder]['name']}\"" + (f": {said}" if said else "")
        if days < 2 and prompts < 10:
            small.append(folder)
            continue
        unnamed.append(row + (f" · began: {chat[2]}" if chat and not said else ""))
    if len(unnamed) > LISTED:
        small = [row[2:].split(" (", 1)[0] for row in unnamed[LISTED:]] + small
        unnamed = unnamed[:LISTED]
    out = [as_text(year, start, end)]
    to_name = []
    unwritten = [m["month"] for m in year["months"] if not m["written"] or m["month"] == today]
    if unnamed:
        out += ["", "FOLDERS WITH NO NAME YET", *unnamed] + ([f"- the smallest, which can stay as they are: {', '.join(small[:LISTED])}" + (f" and {len(small) - LISTED} more" if len(small) > LISTED else "")] if small else [])
    if year["split"] or any(m["split"] for m in year["months"]):
        whole, raw = year["projects"][0]["name"], collections.Counter()
        for folder, f in book["folders"].items():
            if named[folder]["name"] == whole:
                for m in f["months"].values():
                    for topic, days in m["on"].items():
                        raw[topic] += len(days)
        new = [f"{t} ({n}d)" for t, n in raw.most_common(80) if t not in saved["topics"] and n > 1][:48]
        if len(new) > 5:
            to_name = [f" {whole} fills whole months, so the posters show its parts: in topics, give the words under PARTS TO NAME 6 to 12 parts a manager would recognise, "
                       'several words to one part, "" for the rest; and give each line of months its "part": "Sign-in".']
            out += ["", f"PARTS TO NAME, of {whole}:", ", ".join(new)]
    if unwritten:
        out += ["", "MONTHS TO WRITE: " + ", ".join(unwritten), "How the longest conversations in them began (evidence, never quote it):"]
        for key in unwritten:
            chats = []  # the longest of each folder first, so that one busy folder leaves room for the others
            for folder, f in book["folders"].items():
                chats += [(i, c, folder) for i, c in enumerate(sorted(f["months"].get(key, {}).get("chats", []), key=lambda c: -c[0]))]
            chats = [(c, folder) for _, c, folder in sorted(chats, key=lambda x: (x[0], -x[1][0]))[:8]]
            out.append(f"{key}")
            out += [f"  {date} {named[folder]['name']}, {n} prompts: {text}" for (n, date, text), folder in chats]
    if saved["projects"]:
        out += ["", "NAMED: " + "; ".join(f"{k} = {v['name']}" for k, v in sorted(saved["projects"].items()) if k in book["folders"])]
    if saved["hidden"]:
        out += ["", f"HIDDEN, a band covers them on the posters: {', '.join(sorted(saved['hidden']))}. This text still names them: in anything the user will show someone, leave them out."]
    missing = [x for x in (unnamed and f"names for {_n(len(unnamed), 'folder')}", to_name and "parts", unwritten and f"{_n(len(unwritten), 'month')} written") if x]
    if unnamed or to_name or len(unwritten) > 1:
        month = unwritten[0] if unwritten else today
        out.insert(0, HOW % (", ".join(missing), month, month, to_name[0] if to_name else ""))
    return "\n".join(out)


# --------------------------------- main ------------------------------------ #


def scan(args) -> dict:
    """The week engine's report over the year: 1 January to today unless `args` says otherwise,
    in the unit or path it names, else the 'work' unit, else every repo in the code folders,
    else, for someone who never opened an agent there, everything in the home folder."""
    if args.month or args.week_offset:
        sys.exit("The year takes --since/--until, not --month or --week-offset.")
    args.since = args.since or f"{dt.date.today().year}-01-01"
    anywhere = not args.unit and not args.path
    if anywhere:
        if "work" in standup.load_units():
            args.unit = "work"
        else:
            roots = standup.load_config().get("dev_roots") or standup.DEV_ROOTS_DEFAULT
            args.path = os.path.expanduser(roots[0])
            args.all_branches = True
    if not anywhere or args.unit or os.path.isdir(args.path):
        report = standup_week.build_report(args, wrapped=True)
        if not anywhere or args.unit or report["asks"]["rows"] or report["commits"]:
            return report
    args.path = standup.HOME
    return standup_week.build_report(args, wrapped=True)


def main() -> None:
    p = standup_week.parser()
    p.description = ("What the year was spent on, by project, company and kind of work, month by month. "
                     "Default window: 1 January of this year to today.")
    p.add_argument("--save", metavar="FILE", help="save names and months' highlights from a JSON file (- for stdin), and stop")
    args = p.parse_args()
    if args.save:
        try:
            with (sys.stdin if args.save == "-" else open(args.save, encoding="utf-8")) as fh:
                ok, said = save_names(json.load(fh))
        except (OSError, ValueError) as e:
            ok, said = False, f"Could not read the names: {e}"
        if not ok:
            sys.exit("standup year: " + said)
        print(said)
        return
    args.json, as_json = False, args.json
    report = scan(args)
    book = ledger(report["commits"], report["asks"]["rows"], report["unit"])
    if as_json:
        print(json.dumps(work(book), ensure_ascii=False))
    else:
        print(for_agent(book, report["window"]["start"], report["window"]["end"]))


if __name__ == "__main__":
    main()
