#!/usr/bin/env python3
"""Recommend a small, optional Roundtable plan from local marker metadata only."""
import argparse
import json
import os
from pathlib import Path
import stat
import sys

SCRIPTS = Path(__file__).absolute().parent
# Package default, verified against the actual role catalog by release tests.
# It is not a claim about installed settings or available host agents.
PACKAGE_DEFAULT_ROLE_COUNT = 250
ROLE_CAP = 8
# Exact top-level basenames only. No globbing, recursion, or reading contents.
MARKERS = {
    "php-tooling": ("composer.json",),
    "node-tooling": ("package.json",),
    "python-tooling": ("pyproject.toml", "requirements.txt", "setup.py"),
    "go-tooling": ("go.mod",),
    "rust-tooling": ("Cargo.toml",),
    "jvm-tooling": ("pom.xml", "build.gradle", "build.gradle.kts"),
    "dotnet-tooling": ("global.json", "Directory.Build.props"),
    "ruby-tooling": ("Gemfile",),
    "elixir-tooling": ("mix.exs",),
    "native-build-tooling": ("CMakeLists.txt",),
    "container-tooling": ("Dockerfile", "compose.yaml", "compose.yml", "docker-compose.yml", "docker-compose.yaml"),
    "laravel-candidate": ("artisan",),
    "typescript-candidate": ("tsconfig.json",),
}
LANGUAGE_ROLES = {
    "php-tooling": "roundtable_senior_php",
    "node-tooling": "roundtable_senior_node_typescript",
    "python-tooling": "roundtable_senior_python",
    "go-tooling": "roundtable_senior_go",
    "rust-tooling": "roundtable_senior_rust",
    "jvm-tooling": "roundtable_senior_java_spring",
    "dotnet-tooling": "roundtable_senior_csharp_dotnet",
    "ruby-tooling": "roundtable_senior_ruby",
    "elixir-tooling": "roundtable_senior_elixir",
    "native-build-tooling": "roundtable_language_generalist",
}
CORE = ("roundtable_cto", "roundtable_product_owner",
        "roundtable_application_security_reviewer", "roundtable_tester")
CORE_SKILLS = ("roundtable", "scope-gate", "capability-selection",
               "engineering-gate", "security-gate")
EXTRA_ROLES = {
    "laravel": "roundtable_senior_laravel",
    "generalist": "roundtable_language_generalist",
    "container": "roundtable_platform_engineer",
    "backend": "roundtable_backend",
}
CONTAINER_SKILL = "delivery-gate"


class ProfileError(ValueError):
    """Diagnostic messages are fixed and contain no project data."""


def is_link(info):
    return (stat.S_ISLNK(info.st_mode) or
            bool(getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT))


def check_root(project):
    path = Path(project)
    if (not path.is_absolute() or ".." in path.parts or
            (os.name == "nt" and (path.drive.startswith("\\\\") or
             any(":" in part for part in path.parts[1:])))):
        raise ProfileError("choose an absolute physical local project directory")
    home = Path.home()
    # Do not scan a broad volume, user profile, user-data collection, or kit.
    if (path == home or path in home.parents or path.parent == Path(path.anchor)
            or path.parent.name.casefold() in {"users", "home", "volumes", "mnt", "media"}
            or path in {Path("/private/tmp"), Path("/private/var"), Path("/var/tmp"),
                        Path("/private/var/folders"), Path("/var/folders")}
            or (path.parent == home and path.name.casefold() in {
                "desktop", "documents", "downloads", "library", "projects", "workspace",
                "workspaces", "repos", "repositories", "code", "development", "src", "appdata",
            })):
        raise ProfileError("choose a specific project, not a broad or home directory")
    if (SCRIPTS.parents[2].name == "agent-roundtable" and
            SCRIPTS.parents[3].name == "plugins"):
        kit = SCRIPTS.parents[4]
        if path == kit or kit in path.parents:
            raise ProfileError("choose a project outside the kit checkout")
    return path


def directory_info(path):
    info = path.lstat()
    if is_link(info) or not stat.S_ISDIR(info.st_mode):
        raise ProfileError("linked or non-directory project ancestor refused")
    return info


def marker_is_present(info):
    if is_link(info) or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ProfileError("unsafe marker type refused")
    return True


def inspect_markers(project):
    root = check_root(project)
    names = tuple(dict.fromkeys(name for group in MARKERS.values() for name in group))
    found = set()
    if (os.open in os.supports_dir_fd and os.stat in os.supports_dir_fd and
            os.stat in os.supports_follow_symlinks and hasattr(os, "O_DIRECTORY") and
            hasattr(os, "O_NOFOLLOW")):
        # Walk each physical ancestor with descriptor-relative opens. No marker
        # file is opened; lstat-style metadata checks are relative to the pinned root.
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        fd = os.open(root.anchor, flags)
        try:
            for part in root.parts[1:]:
                new_fd = os.open(part, flags, dir_fd=fd)
                os.close(fd)
                fd = new_fd
            for name in names:
                try:
                    info = os.stat(name, dir_fd=fd, follow_symlinks=False)
                except FileNotFoundError:
                    continue
                if marker_is_present(info):
                    found.add(name)
        finally:
            os.close(fd)
    else:
        # Windows has no portable dir_fd interface. Validate lexical ancestors
        # with lstat (including reparse flags), then recheck identities before and
        # after each metadata probe. No target contents are opened on any platform.
        ancestors = [*reversed(root.parents), root]
        def snapshot():
            return [(info.st_dev, info.st_ino) for info in map(directory_info, ancestors)]
        initial = snapshot()
        for name in names:
            if snapshot() != initial:
                raise ProfileError("project changed during metadata inspection")
            try:
                info = (root / name).lstat()
            except FileNotFoundError:
                info = None
            if snapshot() != initial:
                raise ProfileError("project changed during metadata inspection")
            if info is not None and marker_is_present(info):
                found.add(name)

    signals = [signal for signal, group in MARKERS.items() if found.intersection(group)]
    # A lone marker is not evidence of the named framework or language.
    if "php-tooling" not in signals and "laravel-candidate" in signals:
        signals.remove("laravel-candidate")
    if "node-tooling" not in signals and "typescript-candidate" in signals:
        signals.remove("typescript-candidate")
    return signals


def profile(project):
    signals = inspect_markers(project)
    language_signals = [signal for signal in signals if signal in LANGUAGE_ROLES]
    preferred = []
    if "laravel-candidate" in signals:
        preferred.append(EXTRA_ROLES["laravel"])
    preferred.extend(LANGUAGE_ROLES[signal] for signal in language_signals)
    if not language_signals:
        preferred.append(EXTRA_ROLES["generalist"])
    if "container-tooling" in signals:
        preferred.append(EXTRA_ROLES["container"])
    if "laravel-candidate" in signals:
        preferred.append(EXTRA_ROLES["backend"])
    shortlist = list(dict.fromkeys([*CORE, *preferred]))[:ROLE_CAP]
    policy = {"mode": "smart", "shortlist": shortlist, "max_participants": ROLE_CAP,
              "max_opinion_words": 90, "challenge_rounds": 0}
    # Fixed recommendation IDs and count are checked against the canonical
    # role catalog, native definitions and skills during release tests. At
    # runtime no catalog, skill instructions or helper scripts are opened.
    skills = list(CORE_SKILLS)
    if "container-tooling" in signals:
        skills.append(CONTAINER_SKILL)
    return {
        "status": "recommendation_only",
        "primary_stack": language_signals[0] if len(language_signals) == 1 else "unknown",
        "signals": signals,
        "evidence": "fixed top-level marker metadata only; stack, framework and versions unverified",
        "recommended_skills": skills,
        "policy": policy,
        "enabled_by_default": PACKAGE_DEFAULT_ROLE_COUNT,
        "catalog_validation": "release_tests_only",
        "installed_configuration": "unknown",
        "availability": "unknown",
        "attempts": 0,
        "note": ("No application, manifest, catalog or skill content read, and no helpers executed. Package recommendations were checked in release tests; installed setup not inspected. No writes, model or network calls. "
                 "Review the suggested shortlist; use it only with explicit meeting approval. "
                 "The default all-enabled policy is unchanged. No performance or token savings measured."),
    }


class QuietParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Profile refused: invalid arguments; use --help.\n")


def main(argv=None):
    parser = QuietParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True, help="explicit physical local project root")
    parser.add_argument("--policy-only", action="store_true", help="print only the optional roster policy")
    args = parser.parse_args(argv)
    try:
        report = profile(args.project)
        print(json.dumps(report["policy"] if args.policy_only else report, indent=2))
    except ProfileError as error:
        print(f"Profile refused: {error}", file=sys.stderr)
        return 2
    except (OSError, ValueError, TypeError, RecursionError):
        print("Profile refused: unavailable or unsafe project metadata", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
