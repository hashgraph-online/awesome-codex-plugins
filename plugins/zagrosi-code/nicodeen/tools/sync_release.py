#!/usr/bin/env python3
"""Keep native host and npm releases aligned with pyproject.toml."""
import argparse
import json
from pathlib import Path
import posixpath
import re
import subprocess
import tomllib
from urllib.parse import unquote, urlsplit

# Hosts that pin a manifest version (Claude Code) only refresh installs when it changes.
RUNTIME_PREFIXES = ("agents/", "skills/", "scripts/")
# Agents and skills load what their relative Markdown links reach; linked docs/ Markdown is followed further.
LINK_ROOTS = ("agents/", "skills/")
FOLLOWED_LINKS = (*LINK_ROOTS, "docs/")
# Forge's own link grammar (scripts/forge/plan/context_links.py; a test keeps them equal). Code spans count too.
MARKDOWN_LINK = re.compile(r'(?<!!)\[[^\]\n]+\]\(\s*(?:<([^>\n]+)>|([^\s)]+))(?:\s+["\'][^\n]*?["\'])?\s*\)')
# Generated hash manifests change with every test edit but ship no new behavior.
GENERATED_MANIFESTS = {"scripts/forge/detached/test_hashes.py": "TEST", "scripts/zagrosi_skills.py": "RUNTIME"}
# Each host and npm reads the version from a file of its own.
VERSIONED = (".codex-plugin/plugin.json", ".claude-plugin/plugin.json", "package.json", "gemini-extension.json")


def project_version(text: str) -> str:
    version = tomllib.loads(text)["project"]["version"]
    if not isinstance(version, str) or not version:
        raise ValueError("project.version must be a nonempty string")
    return version


def unreleased_changes(root: Path, base: str) -> list[str]:
    """Runtime and skill-linked paths changed since base while the release version stayed the same."""
    def git(*args: str) -> bytes:
        result = subprocess.run(["git", *args], cwd=root, capture_output=True, check=False)
        if result.returncode:
            message = result.stderr.decode("utf-8", "replace").strip() or "git failed"
            raise ValueError(f"Cannot compare with {base}: {message}")
        return result.stdout

    def manifest_only(path: str, kind: str) -> bool:
        block = re.compile(rb"^# BEGIN " + kind.encode() + rb" MANIFEST$.*?^# END " + kind.encode() + rb" MANIFEST$",
                           re.DOTALL | re.MULTILINE)
        return block.sub(b"", git("show", f"{merge_base}:{path}")) == block.sub(b"", git("show", f"HEAD:{path}"))

    def linked_files(rev: str) -> set[str]:
        """Tracked files that rev's agent and skill Markdown reaches through relative links."""
        tracked = set(git("ls-tree", "-r", "--name-only", "-z", rev).decode("utf-8", "surrogateescape").split("\0"))
        pending = [path for path in tracked if path.startswith(LINK_ROOTS) and path.endswith(".md")]
        reached = set(pending)
        while pending:
            path = pending.pop()
            for angle, bare in MARKDOWN_LINK.findall(git("show", f"{rev}:{path}").decode("utf-8", "replace")):
                target = urlsplit(angle or bare)
                if target.scheme or target.netloc or not target.path:
                    continue
                name = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(target.path)))
                if name in tracked and name not in reached:
                    reached.add(name)
                    if name.endswith(".md") and name.startswith(FOLLOWED_LINKS):
                        pending.append(name)
        return reached

    merge_base = git("merge-base", base, "HEAD").decode().strip()
    # Without rename detection, moving a file out of a runtime directory still counts; -z keeps
    # non-ASCII paths unquoted. Additions, deletions and mode changes always count.
    raw = git("diff", "--raw", "--no-renames", "-z", f"{merge_base}..HEAD")
    entries = raw.decode("utf-8", "surrogateescape").split("\0")
    changed, loaded = [], None
    for meta, path in zip(entries[0::2], entries[1::2]):
        if not path.startswith(RUNTIME_PREFIXES):
            # Links at the base count too, so deleting or unlinking a loaded doc still needs a release.
            if loaded is None:
                loaded = linked_files(merge_base) | linked_files("HEAD")
            if path not in loaded:
                continue
        old_mode, new_mode, *_, status = meta.lstrip(":").split()
        kind = GENERATED_MANIFESTS.get(path)
        if status != "M" or old_mode != new_mode or kind is None or not manifest_only(path, kind):
            changed.append(path)
    if changed and project_version(git("show", f"{base}:pyproject.toml").decode()) == project_version(
            (root / "pyproject.toml").read_text(encoding="utf-8")):
        return changed
    return []


def synchronize(root: Path, check: bool = False) -> list[str]:
    version = project_version((root / "pyproject.toml").read_text(encoding="utf-8"))
    changed = []
    for name in VERSIONED:
        path = root / name
        metadata = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(metadata, dict):
            raise ValueError(f"{name} must contain a JSON object")
        if metadata.get("version") != version:
            changed.append(name)
            if not check:
                metadata["version"] = version
                path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    marker = "docs7/index.mdx"
    if (page := root / marker).exists():
        text = page.read_text(encoding="utf-8")
        updated, count = re.subn(r"nicodeen release \d+\.\d+\.\d+", f"nicodeen release {version}", text)
        if count != 1:
            raise ValueError(f"Expected a single release marker in {marker}")
        if text != updated:
            changed.append(marker)
            if not check:
                page.write_text(updated, encoding="utf-8")
    return changed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--base", help="Git ref to release against; changes since it to agents/, skills/, scripts/ "
                        "or files that agents/ and skills/ Markdown links reach need a new version.")
    args = parser.parse_args()
    try:
        changed = synchronize(args.plugin_root, args.check)
        report = {"success": not args.check or not changed, "changed": changed}
        if args.base:
            report["unreleased"] = unreleased_changes(args.plugin_root, args.base)
            if report["unreleased"]:
                version = project_version((args.plugin_root / "pyproject.toml").read_text(encoding="utf-8"))
                report.update(success=False, error=f"Runtime or skill-linked files changed since {args.base} "
                                                   f"under release {version}; raise project.version and run "
                                                   "tools/sync_release.py.")
        print(json.dumps(report))
        return 0 if report["success"] else 1
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"success": False, "error": str(exc)}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
