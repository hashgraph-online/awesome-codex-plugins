"""Write the page that shows a person each changed screen before and now, with the places marked, and the same pictures for a pull request."""
from __future__ import annotations

import base64
from collections.abc import Callable
from datetime import date
import json
from pathlib import Path
import re
import shlex
from typing import Any

from . import browser as _browser
from . import compare_report as _report
from . import design as _design
from . import design_look as _look
from . import design_plan, page_script
from .compare_report import Look
from .site_pages import REPORT

PAGE, PAGE_SHA256 = "compare_page.html", "b29d5762c9f622829966eb3b4d77f7a28d36191710b7dee8b6ffbcd785f431d6"
PLACES, PICTURED = 96, 8  # Places of all screens together that the page shows, and the most of one screen at one width.
PULLED = 6  # Screens that a pull request shows.
GONE, NEW = "Can no longer be opened", "New"
TEXT = "pull-request.md"
PNG = b"\x89PNG"
# Brings the page to one screen and gives the places of its pictures.
SHOW = """async index => { document.body.className = "bare"; go({screen: index, look: data.screens[index].first, shot: 0, view: "pair", whole: false, change: null});
  await Promise.all([...document.images].map(image => image.decode())); fit();
  return [...document.querySelectorAll(".frame")].map(frame => { const box = frame.getBoundingClientRect(); return [box.x, box.y + scrollY, box.width, box.height]; }); }"""


def ready(out: Path) -> None:
    """A report gets a folder of its own, or takes the place of an earlier one."""
    page = out / "index.html"
    if out.exists() and (not out.is_dir() or {one.name for one in out.iterdir()} - {".gitignore"}) and not (page.is_file() and REPORT in page.read_text(encoding="utf-8", errors="replace")):
        raise ValueError(f"{out} holds something else, which the report could overwrite. Name a new folder with --out, such as --out compared.")


def clear(out: Path) -> None:
    """Take an earlier report away, with the pictures that its text names, so that nobody takes them for this one's."""
    text = out / TEXT
    old = re.findall(r"\]\(\./([^()/]+\.png)\)", text.read_text(encoding="utf-8", errors="replace")) if text.is_file() else []
    for file in (out / "index.html", text, *(out / name for name in old)):
        file.unlink(missing_ok=True)


def pictured(looks: int) -> int:
    """How many places of a screen to picture, so that the page stays small enough to send."""
    return max(1, min(PICTURED, PLACES // max(looks, 1)))


def _picture(data: bytes) -> str:
    return f"data:image/{'png' if data.startswith(PNG) else 'webp'};base64,{base64.b64encode(data).decode()}" if data else ""


def _shown(look: Look) -> dict[str, Any]:
    """One screen at one width, as the page takes it."""
    size, got, groups = _look.view(look.width), look.got, _report.grouped([look], "own")
    rows = {id(told): number for number, group in enumerate(groups) for _, told in group.found}
    return {"at": look.at, "width": size.width, "height": size.height, "dark": look.dark, "trouble": got.trouble, "then": _report.followed([look]),
            "rows": [{"element": group.element[0], "words": group.element[1], "meant": group.meant, "facts": group.what} for group in groups],
            "shots": [{"before": _picture(shot.before), "now": _picture(shot.now), "marks": [{"row": rows[id(got.changes[mark.change])], "before": mark.before, "now": mark.now}
                                                                                          for mark in shot.marks if id(got.changes[mark.change]) in rows]} for shot in got.shots]}


def _groups(data: dict[str, Any]) -> list[tuple[str, list[str]]]:
    """The screens as a reader wants them: first those that nobody meant to change."""
    first, others = (("Not meant", data["stray"]), "Meant") if data["gate"] else (
        ("Outside the pages that were edited", list(data["through"])), "Edited") if data["own"] and data["through"] else (("Changed", data["changed"]), "")
    return [(title, screens) for title, screens in ((GONE, data["lost"]), first, (others, [screen for screen in data["changed"] if screen not in first[1]]),
                                                    (NEW, [screen for screen in data["new"] if screen not in first[1]])) if screens]


def _content(looks: list[Look], data: dict[str, Any], site: str) -> dict[str, Any]:
    """What the page's script lays out."""
    title, more = _report.headline(data)
    today = date.today()
    screens, troubled = [], {row["screen"] for row in data["wrong"]}
    for group, names in _groups(data):
        for name in sorted(names, key=lambda name: name not in troubled):
            found = [look for look in looks if look.screen == name and look.got.state != "same"]
            shown = list(map(_shown, found))
            pictured = [number for number, one in enumerate(shown) if one["shots"]]
            # A person opens it at the width where something is wrong, or else at the widest one in the light.
            first = min(pictured or [0], key=lambda number: (not shown[number]["trouble"], found[number].dark, -found[number].width))
            screens.append({"name": name, "group": group, "why": found[0].got.why, "first": first, "looks": shown})
    return {"title": title, "site": site.split(",")[0], "lines": [", ".join(filter(None, (site, f"{today.day} {today:%B %Y}"))), f"Compared with {data['compared_with']}.", *more],
            "before": data["compared_with"].split(",")[0], "screens": screens, "rest": _report.rest(data),
            "wrong": [*({"screen": row["screen"], "says": row["says"], "text": f"{row['screen']} {row['says']}{' ' + row['at'] if row['at'] else ''}"} for row in data["wrong"]),
                      *({"screen": screen, "says": why, "text": f"Not compared: {screen} {why}"} for screen, why in data["blocked"].items())]}


def _fence(words: str, least: int = 1) -> str:
    """A run of code marks that no run in the words can end."""
    return "`" * max(least, 1 + max(map(len, re.findall("`+", words)), default=0))


def _code(words: str) -> str:
    """Words of the page as code, so that none of them turns into a link, a picture or a call to someone. A blank line among them would end it."""
    words = " ".join(words.split())
    fence = _fence(words)
    return f"{fence} {words} {fence}" if len(fence) > 1 else f"`{words}`"


def _pulled(content: dict[str, Any], data: dict[str, Any], told: list[dict[str, Any]], stems: dict[str, str]) -> str:
    """The text for a pull request: the changes on the screens that are `told`, with the pictures beside it under their `stems`, and at its end what it rests on."""
    title, more = _report.headline(data, _code)
    said = [f"**{title}.** {' '.join([content['lines'][1], *more])}"]
    said += [f"- {_code(row['text'])}" for row in content["wrong"]]
    for screen in told:
        look = screen["looks"][screen["first"]]
        said += ["", f"{_code(screen['name'])} at {look['at']}", ""]
        if stem := stems.get(screen["name"]):
            said += ["| Before | Now |", "| --- | --- |", f"| ![{stem} before](./{stem}-before.png) | ![{stem} now](./{stem}-now.png) |", ""]
        said += [f"{number}. {_code(' '.join(filter(None, (row['element'], row['words']))))}: {', '.join(map(_code, row['facts']))}" for number, row in enumerate(look["rows"], 1)]
        said += ["", f"As a result: {', '.join(map(_code, look['then']))}"] if look["then"] else []
    left: dict[str, list[str]] = {}
    for screen in content["screens"]:
        if screen not in told:
            left.setdefault(screen["group"] if screen["group"] in (GONE, NEW) else "Also changed", []).append(_code(screen["name"]))
    said += ["", *(f"{title}: {', '.join(names)}." for title, names in left.items())] if left else []
    rest = "\n".join(content["rest"])
    return "\n".join([*said, "", "<details><summary>What was looked at</summary>", "", f"{_fence(rest, 3)}text", rest, _fence(rest, 3), "", "</details>"]) + "\n"


def write(out: Path, looks: list[Look], data: dict[str, Any], site: str, share: Callable[..., list[Any]]) -> list[str]:
    """Write the page and what a pull request needs into a folder, and say what is there."""
    content = _content(looks, data, site)
    page, text = out / "index.html", out / TEXT
    clear(out)
    if not (out / ".gitignore").exists():
        _design._save(out / ".gitignore", b"*\n")
    words = json.dumps(content, ensure_ascii=False).replace("<", "\\u003c")  # No word of a page can end the script that holds it.
    _design._save(page, page_script.read(PAGE, PAGE_SHA256).replace("{}</script>", f"{words}</script>", 1).encode())
    first = [screen["looks"][screen["first"]] for screen in content["screens"]]
    told = [number for number, look in enumerate(first) if look["rows"]][:PULLED]
    shown = [number for number in told if first[number]["shots"]]
    stems = _design._stems([content["screens"][number]["name"] for number in shown])

    def pictures(browser: _browser.Browser) -> list[Path]:
        view, files = browser.page(), []
        try:
            view.viewport(1440, 900)
            design_plan.ready(view, {"still": True})
            view.open(page.as_uri())
            for number, stem in zip(shown, stems):
                for side, box in zip(("before", "now"), view.evaluate(SHOW, number)):
                    files.append(out / f"{stem}-{side}.png")
                    _design._save(files[-1], view.capture(tuple(box), scale=2, small=True))
            return files
        finally:
            view.close()

    files = share([pictures])[0] if shown else []
    _design._save(text, _pulled(content, data, [content["screens"][number] for number in told], {content["screens"][number]["name"]: stem for number, stem in zip(shown, stems)}).encode())
    return [f"For a person: {page}", " ".join([f"For a pull request that is open: gh pr comment --body-file {shlex.quote(str(text))}", *(f"--attach {shlex.quote(str(file))}" for file in files)])]
