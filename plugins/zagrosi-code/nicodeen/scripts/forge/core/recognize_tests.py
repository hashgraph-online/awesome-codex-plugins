"""Tell a test's file, command and names from other words."""

from __future__ import annotations

import re
import shlex
from pathlib import Path

ENV_ASSIGNMENT = re.compile(r"[A-Za-z_]\w*=.*")


def is_test_path(text: str) -> bool:
    filename = text.rsplit("/", 1)[-1]
    if re.search(r"\.(?:stories\.(?:mjs|[jt]sx?)|cy\.[cm]?[jt]sx?)$", filename, re.IGNORECASE):  # Storybook's and Cypress's names.
        return True
    test_tokens = {"test", "tests", "spec", "specs"}
    if any(
        test_tokens.intersection(re.split(r"[._-]+", component.lower()))
        for component in text.split("/")
    ):
        return True
    stem = filename.rsplit(".", 1)[0]
    return stem.lower() == "conftest" or bool(
        re.search(r"^(?:Test|Spec)[A-Z0-9]|(?:Test|Tests|Spec|Specs)$", stem)
    )


def test_names(text: str) -> list[str]:
    found: set[str] = set()
    for pattern in (
        r"\btest_[A-Za-z0-9_]+\b(?!\.)",
        r"\bTest[A-Z][A-Za-z0-9_]*\b",
        r"`([a-z][a-z0-9_]*_[a-z0-9_]+)`",
        r"\bit\([\"']([^\"']+)[\"']\)",
        r"\bdescribe\([\"']([^\"']+)[\"']\)",
    ):
        for match in re.finditer(pattern, text):
            found.add(match.group(1) if match.groups() else match.group(0))
    return sorted(found)


def program_name(word: str) -> str:
    """A command word's program without directory or Windows suffix; every Python version reads as python."""
    name = re.sub(r"\.(?:exe|cmd|bat)$", "", word.replace("\\", "/").rsplit("/", 1)[-1], flags=re.I)
    return "python" if re.fullmatch(r"python(?:\d+(?:\.\d+)*t?)?", name) else name


def is_test_command(command: str) -> bool:
    """Recognize runner invocations without executing shell input."""
    try:
        words = shlex.split(command)
    except ValueError:
        return False
    while words:
        executable, *words = words
        if ENV_ASSIGNMENT.fullmatch(executable):
            continue
        name = program_name(executable)
        if name in {"env", "npx"}:
            continue
        if name in {"uv", "poetry", "pipenv", "hatch"} and words[:1] == ["run"]:
            words = words[1:]
            while name == "uv" and words and (words[0] == "--with" or words[0].startswith("--with=")):
                option, *words = words
                if option == "--with":
                    if not words or not words[0] or words[0].startswith("-"):
                        return False
                    words = words[1:]
                elif not option.removeprefix("--with="):
                    return False
            continue
        if name == "python":
            while words and words[0] != "-m":
                option, *words = words
                if option in {"-W", "-X"} and words:
                    words = words[1:]
                elif not re.fullmatch(r"-(?:[BEIOPqsSuvx]+|W.+|X.+)", option):
                    return False
            if words[:1] != ["-m"]:
                return False
            return len(words) > 1 and words[1] in {"pytest", "unittest"}
        if name in {"pytest", "unittest", "vitest", "jest", "ctest", "rspec"}:
            return True
        if name == "node":
            return words[:1] == ["--test"]
        if name in {"go", "cargo", "dotnet", "swift", "mix", "mvn", "gradle", "gradlew", "npm", "pnpm", "yarn", "bun", "make"}:
            if words[:1] == ["run"]:
                words = words[1:]
            return bool(words and re.match(r"test\b", words[0]))
        return False
    return False


def section_owned_test_names(text: str) -> list[str]:
    """Return concrete test cases, excluding identifiers inferred from paths."""
    found: set[str] = set(re.findall(r"\btest_[A-Za-z0-9_]+\b(?!\.)", text))
    for pattern in (r"\bit\([\"']([^\"']+)[\"']\)", r"\bdescribe\([\"']([^\"']+)[\"']\)"):
        found.update(re.findall(pattern, text))
    referenced_test_modules = {
        Path(path).stem
        for path in re.findall(r"\b(?:tests|terraform)/[A-Za-z0-9_./-]+\.py\b", text)
    }
    return sorted(found - referenced_test_modules)
