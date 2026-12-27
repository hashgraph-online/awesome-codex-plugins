"""Load the YAML subset used by this skill's input files, or JSON.

Uses PyYAML when it is installed. Otherwise it falls back to a small parser for
block mappings, block lists, inline [a, b] lists, inline {k: v} maps, quoted and
plain scalars, `|` / `>` block strings and `#` comments. That subset covers every
template shipped in assets/. Anchors, tags and multi-document files are not supported.

Usage (library):
    from _yamlish import load_file
    data = load_file("requirements.yaml")
"""

from __future__ import annotations

import json
import re
from pathlib import Path

__all__ = ["load_file", "loads", "YamlishError"]


class YamlishError(ValueError):
    """Raised when the input is outside the supported subset or malformed."""


def load_file(path: str | Path):
    """Load a .json, .yaml or .yml file and return Python data."""
    p = Path(path)
    text = p.read_text(encoding="utf-8-sig")
    if p.suffix.lower() == ".json":
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise YamlishError(f"{p}: invalid JSON: {exc}") from exc
    return loads(text, str(p))


def loads(text: str, name: str = "<string>"):
    """Parse YAML text (PyYAML if available, else the built-in subset parser)."""
    try:
        import yaml  # type: ignore
    except ImportError:
        yaml = None
    if yaml is not None:
        try:
            return yaml.safe_load(text)
        except yaml.YAMLError as exc:  # type: ignore[attr-defined]
            raise YamlishError(f"{name}: {exc}") from exc
    return _Parser(text, name).parse()


_NUM = re.compile(r"^[-+]?(\d+(\.\d*)?|\.\d+)([eE][-+]?\d+)?$")


def _strip_comment(line: str) -> str:
    out, quote = [], None
    for i, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            break
        out.append(ch)
    return "".join(out).rstrip()


def _split_top(s: str, sep: str = ",") -> list[str]:
    parts, depth, quote, cur = [], 0, None, []
    for ch in s:
        if quote:
            cur.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in "'\"":
            quote = ch
        elif ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
        if ch == sep and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
            continue
        cur.append(ch)
    if "".join(cur).strip():
        parts.append("".join(cur).strip())
    return parts


def _scalar(s: str):
    s = s.strip()
    if s == "" or s in ("~", "null", "Null", "NULL"):
        return None
    if s[0] == "[" and s[-1] == "]":
        return [_scalar(x) for x in _split_top(s[1:-1])]
    if s[0] == "{" and s[-1] == "}":
        out = {}
        for item in _split_top(s[1:-1]):
            k, _, v = item.partition(":")
            out[_scalar(k)] = _scalar(v)
        return out
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "'\"":
        body = s[1:-1]
        return body.replace("''", "'") if s[0] == "'" else bytes(body, "utf-8").decode("unicode_escape")
    if s in ("true", "True", "TRUE"):
        return True
    if s in ("false", "False", "FALSE"):
        return False
    if _NUM.match(s):
        return float(s) if any(c in s for c in ".eE") else int(s)
    return s


class _Parser:
    def __init__(self, text: str, name: str):
        self.name = name
        self.raw = text.splitlines()
        self.lines: list[tuple[int, int, str]] = []  # (lineno, indent, content)
        for n, line in enumerate(self.raw, 1):
            if "\t" in line[: len(line) - len(line.lstrip())]:
                raise YamlishError(f"{name}:{n}: tabs are not allowed for indentation")
            body = _strip_comment(line)
            if body.strip() in ("", "---"):
                continue
            self.lines.append((n, len(body) - len(body.lstrip()), body.strip()))
        self.i = 0

    def err(self, msg: str):
        n = self.lines[min(self.i, len(self.lines) - 1)][0] if self.lines else 0
        raise YamlishError(f"{self.name}:{n}: {msg}")

    def parse(self):
        if not self.lines:
            return None
        value = self.block(self.lines[0][1])
        if self.i < len(self.lines):
            self.err("unexpected content (check indentation)")
        return value

    def block(self, indent: int):
        _, ind, content = self.lines[self.i]
        if ind != indent:
            self.err("bad indentation")
        if content.startswith("- ") or content == "-":
            return self.seq(indent)
        return self.mapping(indent)

    def block_string(self, style: str, parent_indent: int) -> str:
        start = self.lines[self.i - 1][0]  # raw line number of the key line
        collected, j = [], start
        while j < len(self.raw):
            line = self.raw[j]
            if line.strip() and len(line) - len(line.lstrip()) <= parent_indent:
                break
            collected.append(line)
            j += 1
        while self.i < len(self.lines) and self.lines[self.i][0] <= j:
            self.i += 1
        nonblank = [ln for ln in collected if ln.strip()]
        cut = min((len(ln) - len(ln.lstrip()) for ln in nonblank), default=0)
        body = [ln[cut:] for ln in collected]
        while body and not body[-1].strip():
            body.pop()
        return ("\n".join(body) if style == "|" else " ".join(x.strip() for x in body if x.strip())) + "\n"

    def value_after(self, rest: str, indent: int):
        if rest in ("|", "|-", ">", ">-"):
            s = self.block_string(rest[0], indent)
            return s.rstrip("\n") if rest.endswith("-") else s
        if rest != "":
            return _scalar(rest)
        if self.i < len(self.lines) and self.lines[self.i][1] > indent:
            return self.block(self.lines[self.i][1])
        if self.i < len(self.lines) and self.lines[self.i][1] == indent and self.lines[self.i][2].startswith("- "):
            return self.seq(indent)
        return None

    def mapping(self, indent: int) -> dict:
        out: dict = {}
        while self.i < len(self.lines):
            _, ind, content = self.lines[self.i]
            if ind < indent:
                break
            if ind > indent:
                self.err("bad indentation in mapping")
            if content.startswith("- "):
                break
            key, sep, rest = self._split_key(content)
            if not sep:
                self.err(f"expected 'key: value', got {content!r}")
            self.i += 1
            out[key] = self.value_after(rest, indent)
        return out

    def seq(self, indent: int) -> list:
        out: list = []
        while self.i < len(self.lines):
            n, ind, content = self.lines[self.i]
            if ind != indent or not (content.startswith("- ") or content == "-"):
                break
            item = content[1:].strip()
            if item == "":
                self.i += 1
                out.append(self.block(self.lines[self.i][1]) if self.i < len(self.lines)
                           and self.lines[self.i][1] > indent else None)
                continue
            key, sep, rest = self._split_key(item)
            if sep and not item.startswith(("[", "{", "'", '"')):
                # "- key: value" starts an inline mapping; following keys are indented by 2.
                child = indent + 2
                self.lines[self.i] = (n, child, item)
                out.append(self.mapping(child))
            else:
                self.i += 1
                out.append(_scalar(item))
        return out

    @staticmethod
    def _split_key(content: str):
        if content[:1] in "'\"":
            q = content[0]
            end = content.find(q, 1)
            if end > 0 and content[end + 1: end + 2] == ":":
                rest = content[end + 2:]
                if rest == "" or rest[0] == " ":
                    return content[1:end], ":", rest.strip()
        m = re.match(r"^([^:\[\]{}]+?):(\s+(.*))?$", content)
        if not m:
            return content, "", ""
        return m.group(1).strip(), ":", (m.group(3) or "").strip()
