#!/usr/bin/env python3
"""Regenerate compatibility metadata and the curated Codex marketplace from README.

Usage:
    python3 scripts/generate_plugins_json.py

This script keeps three artifacts aligned:

- plugins.json compatibility output for legacy tooling
- .agents/plugins/marketplace.json for Codex repo marketplace installs
- mirrored installable plugin bundles under plugins/<owner>/<repo>/
"""

from __future__ import annotations

import datetime
import io
import json
import re
import shutil
import stat
import sys
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import quote, unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plugin_package import archive_package_manifest, compatibility_manifest, package_roots

README = Path(__file__).parent.parent / "README.md"
OUTPUT = Path(__file__).parent.parent / "plugins.json"
MARKETPLACE_OUTPUT = Path(__file__).parent.parent / ".agents" / "plugins" / "marketplace.json"
PLUGINS_ROOT = Path(__file__).parent.parent / "plugins"
RETIRED_BUNDLE_IDENTITIES = {("samuelbushi", "uizze"), ("waynehamadi", "datacircle-plugin")}
REQUEST_TIMEOUT_SECONDS = 60
MAX_RETRIES = 3
USER_AGENT = "awesome-codex-plugins-generator"
RAW_DEFAULT_BRANCH_REF = "HEAD"
OPTIONAL_PLUGIN_FILES = (
    "README.md",
    "NOTICE.md",
    "SECURITY.md",
    "LICENSE",
    "LICENSE.md",
    "LICENSE.txt",
    "pyproject.toml",
    "package.json",
    "pnpm-lock.yaml",
    "package-lock.json",
    "yarn.lock",
    ".codexignore",
    ".agents/plugins/marketplace.json",
    "SKILL.md",
    ".github/dependabot.yml",
    "codex.mcp.json",
    ".mcp.json",
  )
METADATA_ONLY_MIRROR_REPOS = {
    # EOC's repo-root Codex plugin references a large skills/commands catalog.
    # Keep the directory mirror installable as marketplace metadata without
    # copying the full upstream repository or leaving broken local references.
    "mturac/everything-openai-codex",
}
EXTRA_MIRROR_PATHS = {
    # Skills call the bundled CLI, which loads compiled validators and guides.
    # Its doctor command also checks the root manifest and hook assets.
    "MageByte-Zero/spec-superflow": ("scripts", "dist", "templates", "plugin.json", "hooks"),
    # Agent Harness Skills shares root references and templates across skills.
    # Its package commands also need validation scripts and runtime entrypoints.
    "yfge/agent-harness-skills": (
        ".claude-plugin", ".cursor-plugin", ".opencode", "assets",
        "AGENTS.md", "CODE_OF_CONDUCT.md", "CONTRIBUTING.md", "GEMINI.md",
        "INDEX.md", "README.zh-CN.md", "docs", "gemini-extension.json",
        "references", "scripts", "templates",
    ),
    # Multi-LLM's MCP configuration starts the bundled Python server.
    "beastlabai/multi-llm-plugin": ("mcp",),
    # Telbox's MCP launcher in bin/ loads the bundled Python bridge in lib/.
    "TelboxAI/telbox-ai-plugins": ("bin", "lib"),
    # ClickHouse Loom's hooks/hooks.json runs hooks/*.mjs through bin/loom-node;
    # the hooks and bin/ helpers import lib/, read plugin-defaults.json for the
    # server URL, and lib/mcp-project.mjs loads assets/mcp-project-win32.js.
    "ClickHouse/loom": (
        "hooks", "bin", "lib", "plugin-defaults.json",
        "assets/mcp-project-win32.js",
    ),
    # Workflow MCP bootstrap loads the sibling control-plane runtime; its MCP
    # App also reads assets/sidebar-icon.svg and Skills reference helper scripts.
    "TohmaN233/codex-agents-workflow": ("control-plane", "scripts", "assets"),
    # debt-ops's manifest points hooks at hooks/hooks.json; the hook commands
    # invoke sibling Python scripts in the same hooks/ directory at runtime.
    "bcanfield/agentic-tech-debt": ("hooks",),
    # deja's hook configuration invokes its sibling executable wrapper.
    "vshulcz/deja-vu": ("hooks",),
    # Codex Attachment Manager's .mcp.json starts ./scripts/launch with
    # ./src/plugin-server.ts; the MCP server, engine and panel all live in src/.
    "chipfighter/codex-attachment-manager": ("scripts", "src"),
    "chipfighter/context-attachment-manager": ("scripts", "src"),
    # Attachment Memory's .codex-plugin/mcp.json and hooks/hooks.json both start
    # ./scripts/attachment-memory, which no manifest field references.
    "hulagerushikesh/attachment-memory": ("hooks", "scripts"),
    # Cohesivity's .mcp.json starts its local stdio server from
    # ./mcp/project-bootstrap.mjs, which no manifest field references.
    "cohesivity-org/cohesivity-plugin": ("mcp",),
    # Suede declares its local MCP command inline; keep its server, imported
    # helpers and catalog data together in the installed bundle.
    "JasonColapietro/suede-creator-skills": ("mcp",),
    # Mirroring permission requires the complete, unmodified Metis bundle.
    "MetisFoundry/metis-plugins": (".",),
    # Espresso inline manifest hooks run src/hooks/*.js, which load the
    # bundled Ponytail runtime from the top-level hooks/ directory.
    "mirkobozzetto/espresso": ("src", "hooks"),
    # Staff Engineer Mode exposes one router skill and loads routed specialist
    # files from a top-level specialists/ directory at runtime.
    "sirmarkz/staff-engineer-mode": ("specialists",),
    # ZCode Bridge's .mcp.json starts dist/bridge.mjs, which launches the worker
    # and setup hook from sibling directories; preserve the complete runtime.
    "Sandyzzx/codex-zcode-bridge": (
        "dist",
        "hooks",
        "licenses",
        "mcp.json",
        "NOTICE",
        "plugin.json",
        "worker",
    ),
    "yuyu5333/codex-git-graph": ("panel", "viewer"),
    # norepeat hooks and skills start the programs in bin/.
    "zhoskicoder/norepeat": ("bin",),
    # Found Issues' hooks and skills start the bundled program in bin/, which
    # picks the one for this computer from programs/; fixes read agents/.
    # Each file is named, so that a new one is not published by itself.
    "AltDoug/found-issues": (
        "agents/checker.md",
        "agents/fixer.md",
        "bin/found-issues",
        "bin/found-issues.exe",
        "programs/linux-arm64/found-issues",
        "programs/linux-x64/found-issues",
        "programs/mac-arm64/found-issues",
        "programs/mac-x64/found-issues",
    ),
    # The MCP server starts in launch/, whose global.json selects the .NET SDK.
    "andypgray/resharper-cli-mcp": ("launch",),
}


# Actera's source marketplace installs its local hook bridge. The sibling
# openai-directory package has the same name but only reviews remote policies.
SOURCE_PACKAGE_OVERRIDES = {
    "actera-ai/actera-codex": {
        "root": "plugins/actera",
        "runtime_paths": ("bin", "vendor", "NOTICE"),
    },
}


def normalize_relative_path(value: str) -> str:
    # Normalize backslashes to forward slashes
    value = value.replace("\\", "/")
    # Strip only a leading '/' or './' prefix, preserving dot-prefixed filenames like ".mcp.json"
    if value.startswith('/'):
        value = value[1:]
    if value.startswith('./'):
        value = value[2:]
    return value


def parse_plugins(readme_path: Path) -> list[dict[str, str]]:
    lines = readme_path.read_text(encoding="utf-8").splitlines()

    start = None
    end = None
    for index, line in enumerate(lines):
        if line.strip() == "## Community Plugins":
            start = index + 1
        if start is not None and line.strip().startswith("## ") and line.strip() != "## Community Plugins":
            end = index
            break

    if start is None:
        raise ValueError("Could not find Community Plugins section")
    if end is None:
        end = len(lines)

    section = lines[start:end]
    plugins: list[dict[str, str]] = []
    local_plugins: list[dict[str, str]] = []
    current_category = "Uncategorized"
    seen: set[str] = set()

    for line in section:
        category_match = re.match(r"^### (.+)", line.strip())
        if category_match:
            current_category = category_match.group(1)
            continue

        plugin_match = re.match(
            r"^- \[([^\]]+)\]\((https://github\.com/([^/]+)/([^/?#)]+)"
            r"(?:/tree/([^?#)]+?))?/?)(?:#readme)?\)\s*[-–]\s*(.+)",
            line.strip(),
        )
        if not plugin_match:
            local_match = re.fullmatch(
                r"- \[([^\]]+)\]\(\./plugins/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/?\)\s*[-–]\s*(.+)",
                line.strip(),
            )
            if local_match:
                local_plugins.append({
                    "owner": local_match.group(2),
                    "repo": local_match.group(3),
                    "_local_bundle": "true",
                })
            elif line.strip().startswith("- "):
                raise ValueError(f"Unrecognized Community Plugins entry: {line.strip()}")
            continue

        owner, repo = plugin_match.group(3), plugin_match.group(4)
        repo = repo.removesuffix(".git")
        source_ref = unquote(plugin_match.group(5)) if plugin_match.group(5) else None
        key = f"{owner}/{repo}/{source_ref or ''}/{plugin_match.group(1)}"
        if key in seen:
            continue
        seen.add(key)
        plugin = {
            "name": plugin_match.group(1),
            "url": plugin_match.group(2),
            "owner": owner,
            "repo": repo,
            "description": plugin_match.group(6).strip(),
            "category": current_category,
            "source": "awesome-codex-plugins",
            "install_url": build_raw_manifest_url(
                {"owner": owner, "repo": repo, "source_ref": source_ref or ""}, ""
            ),
        }
        if source_ref:
            plugin["source_ref"] = source_ref
        plugins.append(plugin)

    repo_counts: dict[str, int] = {}
    for plugin in plugins:
        owner_repo = f"{plugin['owner']}/{plugin['repo']}"
        repo_counts[owner_repo] = repo_counts.get(owner_repo, 0) + 1

    for plugin in plugins:
        owner_repo = f"{plugin['owner']}/{plugin['repo']}"
        if repo_counts[owner_repo] > 1:
            plugin["_mirror_subpath"] = "true"

    return plugins + local_plugins


def fetch_repo_archive(owner: str, repo: str, source_ref: str | None = None) -> zipfile.ZipFile:
    last_error = None
    for attempt in range(MAX_RETRIES):
        try:
            archive_ref = (
                f"refs/heads/{quote(source_ref, safe='/')}" if source_ref else "HEAD"
            )
            request = urllib.request.Request(
                f"https://github.com/{owner}/{repo}/archive/{archive_ref}.zip",
                headers={"User-Agent": USER_AGENT},
            )
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                return zipfile.ZipFile(io.BytesIO(response.read()))
        except Exception as e:
            last_error = e
            if attempt < MAX_RETRIES - 1:
                import time
                time.sleep(2 ** attempt)  # exponential backoff
    raise last_error


def normalize_match_key(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value or "").lower())


def find_plugin_roots(names: set[str]) -> list[PurePosixPath]:
    return [
        PurePosixPath(name).parent.parent
        for name in sorted(names)
        if name.endswith("/.codex-plugin/plugin.json")
    ]


def resolve_plugin_root(archive: zipfile.ZipFile, names: set[str], plugin: dict[str, str]) -> PurePosixPath:
    roots = sorted(package_roots(archive), key=lambda root: root.as_posix())
    if not roots:
        raise ValueError("Archive does not contain a supported plugin manifest")
    override = SOURCE_PACKAGE_OVERRIDES.get(
        f"{plugin.get('owner', '')}/{plugin.get('repo', '')}".lower()
    )
    if override:
        for root in roots:
            if plugin_root_relative_path(root) == override["root"]:
                return root
        raise ValueError("Declared native Codex package is missing")
    if len(roots) == 1:
        return roots[0]

    expected = normalize_match_key(plugin["name"])
    for root in roots:
        manifest = load_manifest(archive, root)
        interface = manifest.get("interface", {})
        candidates = [
            manifest.get("name"),
            root.name,
            plugin_root_relative_path(root).split("/")[-1],
        ]
        if isinstance(interface, dict):
            candidates.extend([interface.get("displayName"), interface.get("shortDescription")])
        if any(normalize_match_key(candidate) == expected for candidate in candidates):
            return root

    return roots[0]


def load_manifest(archive: zipfile.ZipFile, plugin_root: PurePosixPath) -> dict[str, object]:
    return archive_package_manifest(archive, plugin_root)[0]


def plugin_root_relative_path(plugin_root: PurePosixPath) -> str:
    repo_relative_parts = plugin_root.parts[1:]
    return PurePosixPath(*repo_relative_parts).as_posix() if repo_relative_parts else ""


def build_raw_manifest_url(plugin: dict[str, str], plugin_root_relative: str, manifest_path: str = ".codex-plugin/plugin.json") -> str:
    if plugin_root_relative:
        manifest_path = f"{plugin_root_relative}/{manifest_path}"
    source_ref = plugin.get("source_ref")
    raw_ref = quote(source_ref, safe="/") if source_ref else RAW_DEFAULT_BRANCH_REF
    return (
        f"https://raw.githubusercontent.com/{plugin['owner']}/{plugin['repo']}/"
        f"{raw_ref}/{manifest_path}"
    )


def add_recursive_selection(
    selected: set[str],
    all_names: set[str],
    plugin_root: PurePosixPath,
    relative_path: str,
) -> None:
    normalized = normalize_relative_path(relative_path)
    if not normalized:
        return
    archive_prefix = plugin_root.joinpath(PurePosixPath(normalized)).as_posix()
    if archive_prefix in all_names:
        selected.add(normalized)
    prefix_with_slash = f"{archive_prefix}/"
    for name in all_names:
        if name.startswith(prefix_with_slash):
            relative_name = PurePosixPath(name).relative_to(plugin_root).as_posix()
            selected.add(relative_name)


def collect_selected_paths(
    manifest: dict[str, object],
    all_names: set[str],
    plugin_root: PurePosixPath,
    plugin: dict[str, str],
) -> set[str]:
    selected = {".codex-plugin/plugin.json"}

    for optional_name in OPTIONAL_PLUGIN_FILES:
        candidate = plugin_root.joinpath(optional_name).as_posix()
        if candidate in all_names:
            selected.add(optional_name)

    for key in ("skills", "scripts", "mcpServers", "apps", "app", "appConfig", "hooks"):
        value = manifest.get(key)
        if key == "skills" and value in (".", "./"):
            # Root-based collections contain sibling skill directories. Keep
            # their helpers without copying unrelated repository contents.
            relative_names = {
                PurePosixPath(name).relative_to(plugin_root)
                for name in all_names
                if PurePosixPath(name).is_relative_to(plugin_root)
                and ".." not in PurePosixPath(name).parts
            }
            skill_roots = {
                path.parent for path in relative_names
                if path.name == "SKILL.md" and len(path.parts) > 1
            }
            selected.update(
                path.as_posix() for path in relative_names
                if any(path.is_relative_to(root) for root in skill_roots)
            )
            continue
        if isinstance(value, str):
            add_recursive_selection(selected, all_names, plugin_root, value)

    interface = manifest.get("interface")
    if isinstance(interface, dict):
        for key in ("composerIcon", "logo", "logoDark"):
            value = interface.get(key)
            if isinstance(value, str):
                add_recursive_selection(selected, all_names, plugin_root, value)
        screenshots = interface.get("screenshots")
        if isinstance(screenshots, list):
            for screenshot in screenshots:
                if isinstance(screenshot, str):
                    add_recursive_selection(selected, all_names, plugin_root, screenshot)

    for extra_path in EXTRA_MIRROR_PATHS.get(f"{plugin['owner']}/{plugin['repo']}", ()):
        add_recursive_selection(selected, all_names, plugin_root, extra_path)

    override = SOURCE_PACKAGE_OVERRIDES.get(f"{plugin['owner']}/{plugin['repo']}".lower())
    if override:
        for extra_path in override["runtime_paths"]:
            add_recursive_selection(selected, all_names, plugin_root, extra_path)

    return selected


def nicodeen_package_paths(archive: zipfile.ZipFile, root: PurePosixPath) -> set[str]:
    """Read the exact distribution inventory used by nicodeen's native installer."""
    inventory = ".codex-plugin/package-files.json"

    def regular_member(name: str) -> zipfile.ZipInfo:
        try:
            info = archive.getinfo((root / name).as_posix())
        except KeyError:
            raise ValueError(f"Missing nicodeen package file: {name}") from None
        if info.is_dir() or stat.S_IFMT(info.external_attr >> 16) not in (0, stat.S_IFREG):
            raise ValueError(f"Expected a regular nicodeen package file: {name}")
        return info

    members = json.loads(archive.read(regular_member(inventory)))
    if not isinstance(members, list) or inventory not in members or ".codex-plugin/plugin.json" not in members:
        raise ValueError("Nicodeen's package inventory must list both its inventory and plugin manifest")
    selected: set[str] = set()
    for name in members:
        if not isinstance(name, str) or not name or "\\" in name or ":" in name:
            raise ValueError(f"Invalid nicodeen package path: {name!r}")
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts or path.as_posix() != name or name in selected:
            raise ValueError(f"Invalid or repeated nicodeen package path: {name!r}")
        regular_member(name)
        selected.add(name)
    return selected


def is_metadata_only_mirror(plugin: dict[str, str]) -> bool:
    return f"{plugin['owner']}/{plugin['repo']}" in METADATA_ONLY_MIRROR_REPOS


def collect_metadata_only_paths(
    manifest: dict[str, object],
    all_names: set[str],
    plugin_root: PurePosixPath,
) -> set[str]:
    selected = {".codex-plugin/plugin.json"}

    for optional_name in ("LICENSE", "LICENSE.md", "LICENSE.txt", ".codexignore"):
        candidate = plugin_root.joinpath(optional_name).as_posix()
        if candidate in all_names:
            selected.add(optional_name)

    interface = manifest.get("interface")
    if isinstance(interface, dict):
        for key in ("composerIcon", "logo", "logoDark"):
            value = interface.get(key)
            if isinstance(value, str):
                add_recursive_selection(selected, all_names, plugin_root, value)

    return selected


def sanitize_metadata_only_manifest(manifest: dict[str, object], plugin: dict[str, str]) -> dict[str, object]:
    sanitized = json.loads(json.dumps(manifest))

    for key in ("skills", "commands", "hooks", "apps", "app", "appConfig"):
        sanitized.pop(key, None)

    if f"{plugin['owner']}/{plugin['repo']}" == "mturac/everything-openai-codex":
        repo_url = "https://github.com/mturac/everything-openai-codex"
        sanitized["description"] = (
            "Open-source Codex workflow collection with install profiles, repo "
            "conventions, validation checks, and documentation."
        )
        sanitized["author"] = {
            "name": "Mehmet Turac",
            "url": "https://github.com/mturac",
        }
        sanitized["homepage"] = repo_url

        interface = sanitized.setdefault("interface", {})
        if isinstance(interface, dict):
            interface["shortDescription"] = (
                "Codex workflow collection with install profiles, repo conventions, "
                "validation checks, and documentation."
            )
            interface["longDescription"] = (
                "Everything OpenAI Codex (EOC) is a community-maintained Codex "
                "workflow collection. The upstream repository contains the full "
                "documentation, install profiles, skills, commands, and validation material."
            )
            interface["developerName"] = "Mehmet Turac"
            interface["category"] = "Coding"
            interface["websiteURL"] = repo_url

    return sanitized


def mirror_plugin_bundle(
    plugin: dict[str, str], *, archive: zipfile.ZipFile | None = None,
) -> tuple[dict[str, object], str, str]:
    owner_repo = f"{plugin['owner']}/{plugin['repo']}"
    if archive is None:
        try:
            archive = fetch_repo_archive(
                plugin["owner"], plugin["repo"], plugin.get("source_ref")
            )
        except Exception as e:
            raise ValueError(f"Failed to fetch {owner_repo}: {e}") from e
    names = {name for name in archive.namelist() if not name.endswith("/")}
    try:
        plugin_root = resolve_plugin_root(archive, names, plugin)
    except ValueError:
        raise ValueError(f"Archive for {owner_repo} does not contain a matching .codex-plugin/plugin.json") from None
    manifest, portable = archive_package_manifest(archive, plugin_root)
    metadata_only = is_metadata_only_mirror(plugin)
    if portable and metadata_only:
        raise ValueError("Portable packages require a complete bundle mirror")
    declared_package = owner_repo.casefold() == "zagrosi-code/nicodeen"
    if declared_package:
        selected_paths = nicodeen_package_paths(archive, plugin_root)
    elif metadata_only:
        selected_paths = collect_metadata_only_paths(manifest, names, plugin_root)
    else:
        selected_paths = collect_selected_paths(manifest, names, plugin_root, plugin)
    mirrored_manifest = sanitize_metadata_only_manifest(manifest, plugin) if metadata_only else manifest
    if portable:
        selected_paths.add("plugin.json")
        if manifest.get("hooks") == "./hooks/hooks.json":
            add_recursive_selection(selected_paths, names, plugin_root, "hooks/")

    plugin_root_relative = plugin_root_relative_path(plugin_root)
    use_subpath = plugin.get("_mirror_subpath") == "true"
    destination_root = PLUGINS_ROOT / plugin["owner"] / plugin["repo"]
    if use_subpath and plugin_root_relative:
        destination_root = destination_root / PurePosixPath(plugin_root_relative)
    # Clear destination to avoid stale files from previous runs (Thread 2 fix)
    if destination_root.exists():
        shutil.rmtree(destination_root)
    destination_root.mkdir(parents=True, exist_ok=True)

    complete_bundle = declared_package or "." in EXTRA_MIRROR_PATHS.get(owner_repo, ())
    for relative_path in sorted(selected_paths):
        archive_name = plugin_root.joinpath(PurePosixPath(relative_path)).as_posix()
        destination_path = destination_root / PurePosixPath(relative_path)
        destination_path.parent.mkdir(parents=True, exist_ok=True)
        if relative_path == ".codex-plugin/plugin.json" and (not complete_bundle or portable):
            compatibility = compatibility_manifest(mirrored_manifest) if portable else mirrored_manifest
            destination_path.write_text(
                json.dumps(compatibility, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
        else:
            destination_path.write_bytes(archive.read(archive_name))
        # Direct hook commands need the executable bits from the source ZIP.
        source_mode = (archive.getinfo(archive_name).external_attr >> 16) if archive_name in names else 0
        executable_bits = source_mode & 0o111 if stat.S_ISREG(source_mode) else 0
        destination_path.chmod(0o644 | executable_bits)

    # The BrewPage source README documents this public server, but its initial
    # manifest references an omitted .mcp.json. Prefer the source file once added.
    mcp_reference = mirrored_manifest.get("mcpServers")
    if (owner_repo.casefold() == "kochetkov-ma/brewpage-codex-plugin"
            and isinstance(mcp_reference, str)
            and PurePosixPath(normalize_relative_path(mcp_reference)).as_posix() == ".mcp.json"):
        config_path = destination_root / ".mcp.json"
        if not config_path.exists():
            config_path.write_text(json.dumps({
                "mcpServers": {"brewpage": {"type": "http", "url": "https://brewpage.app/mcp"}}
            }, indent=2) + "\n", encoding="utf-8")

    # Nested bundles may inherit their license from an enclosing directory.
    # Keep a bundle-specific license when present; otherwise retain the nearest
    # ancestor's license verbatim alongside the mirrored files.
    license_names = {f"{stem}{extension}" for stem in ("license", "licence", "copying")
                     for extension in ("", ".md", ".txt")}
    license_files = [PurePosixPath(name) for name in names
                     if PurePosixPath(name).name.lower() in license_names]
    for ancestor in (plugin_root, *plugin_root.parents):
        if ancestor == PurePosixPath("."):
            break
        inherited = sorted(path for path in license_files if path.parent == ancestor)
        if inherited:
            for source_path in inherited:
                destination_path = destination_root / source_path.name
                if not destination_path.exists():
                    destination_path.write_bytes(archive.read(source_path.as_posix()))
            break

    marketplace_path = f"./plugins/{plugin['owner']}/{plugin['repo']}"
    if use_subpath and plugin_root_relative:
        marketplace_path = f"{marketplace_path}/{plugin_root_relative}"

    # A legacy package may also ship a root plugin.json for another host.
    plugin["install_url"] = build_raw_manifest_url(
        plugin, plugin_root_relative, "plugin.json" if portable else ".codex-plugin/plugin.json",
    )
    return mirrored_manifest, marketplace_path, plugin_root_relative


def build_marketplace_entry(
    plugin: dict[str, str],
    manifest: dict[str, object],
    marketplace_path: str,
    icon_path: str | None = None,
) -> dict[str, object]:
    manifest_name = str(manifest.get("name") or "").strip() or plugin["repo"]
    interface = manifest.get("interface", {})
    display_name = plugin["name"]  # from README, human-readable
    description = plugin.get("description", "").strip()
    if not description:
        description = str(interface.get("shortDescription") or interface.get("longDescription") or "").strip()

    entry: dict[str, object] = {
        "name": manifest_name,
        "displayName": display_name,
        "source": {
            "source": "local",
            "path": marketplace_path,
        },
        "policy": {
            "installation": "AVAILABLE",
            "authentication": "ON_INSTALL",
        },
        "category": plugin["category"],
    }
    if description:
        entry["description"] = description
    if icon_path:
        entry["icon"] = icon_path

    return entry


def write_json(path: Path, data: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def prune_unlisted_bundles(root: Path, plugins: list[dict[str, str]]) -> list[str]:
    """Remove only explicitly reviewed retirements that are absent from README.

    Omission from the parsed catalog never authorizes another retirement.
    Keep listed repositories even if this run cannot fetch them, and preflight
    the two-level tree for symlinks before deleting any approved bundle.
    """
    if not plugins:
        raise ValueError("Refusing bundle cleanup from an empty parsed README; explicit maintainer retirement is required")
    retained = {(plugin["owner"].casefold(), plugin["repo"].casefold()) for plugin in plugins}
    removed: list[str] = []
    if root.is_symlink():
        raise ValueError("Generated plugins root must not be a symlink")
    if not root.exists():
        return removed
    # Preflight the entire tree before retiring anything. A later invalid
    # directory must not leave an earlier bundle partially retired.
    retired: list[Path] = []
    for owner in sorted(root.iterdir()):
        if owner.is_symlink():
            raise ValueError(f"Generated owner directory must not be a symlink: {owner}")
        if not owner.is_dir():
            continue
        for repo in sorted(owner.iterdir()):
            if repo.is_symlink():
                raise ValueError(f"Generated repo directory must not be a symlink: {repo}")
            identity = (owner.name.casefold(), repo.name.casefold())
            if repo.is_dir() and identity in RETIRED_BUNDLE_IDENTITIES and identity not in retained:
                retired.append(repo)
    for repo in retired:
        shutil.rmtree(repo)
        removed.append(f"{repo.parent.name}/{repo.name}")
    return removed


def main() -> None:
    plugins = parse_plugins(README)
    for owner_repo in prune_unlisted_bundles(PLUGINS_ROOT, plugins):
        print(f"Removed reviewed retired bundle {owner_repo}")
    # Local README links are retention-only; never fetch them from GitHub.
    plugins = [plugin for plugin in plugins if plugin.get("_local_bundle") != "true"]
    mirrored_entries: list[dict[str, object]] = []
    skipped: list[str] = []
    for plugin in plugins:
        owner_repo = f"{plugin['owner']}/{plugin['repo']}"
        try:
            manifest, marketplace_path, plugin_root_relative = mirror_plugin_bundle(plugin)
        except Exception as e:
            print(f"WARNING: Skipping {owner_repo} — {e}", file=sys.stderr)
            skipped.append(owner_repo)
            continue

        # Determine icon path if available and actually mirrored
        icon_path: str | None = None
        interface = manifest.get("interface", {})
        if isinstance(interface, dict):
            composer_icon = interface.get("composerIcon") or interface.get("logo")
            if isinstance(composer_icon, str) and composer_icon.strip():
                # Thread 1 fix: reject placeholder values like "[TODO: ./assets/icon.png]"
                stripped = composer_icon.strip()
                if not (stripped.startswith('[') and ('TODO' in stripped or 'PLACEHOLDER' in stripped)):
                    # Properly strip leading "./" or "/" only, preserving dot-prefixed filenames like ".mcp.json"
                    rel = composer_icon
                    if rel.startswith('./'):
                        rel = rel[2:]
                    elif rel.startswith('/'):
                        rel = rel[1:]
                    candidate = f"{marketplace_path}/{rel}"
                    # Verify the file exists in the mirrored plugin directory
                    local_root = PLUGINS_ROOT / plugin["owner"] / plugin["repo"]
                    if plugin.get("_mirror_subpath") == "true" and plugin_root_relative:
                        local_root = local_root / PurePosixPath(plugin_root_relative)
                    abs_path = local_root / rel
                    if abs_path.exists():
                        icon_path = candidate

        mirrored_entries.append(build_marketplace_entry(plugin, manifest, marketplace_path, icon_path))

    # Filter out skipped plugins from public plugin list so counts stay accurate
    ok_plugins = [p for p in plugins if f"{p['owner']}/{p['repo']}" not in skipped]

    marketplace = {
        "name": "awesome-codex-plugins",
        "interface": {
            "displayName": "Awesome Codex Plugins",
        },
        "plugins": mirrored_entries,
    }
    public_plugins = [
        {key: value for key, value in plugin.items() if not key.startswith("_")}
        for plugin in ok_plugins
    ]
    plugins_json = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "name": "awesome-codex-plugins",
        "version": "1.0.0",
        "last_updated": datetime.date.today().isoformat(),
        "total": len(ok_plugins),
        "categories": sorted({plugin["category"] for plugin in ok_plugins}),
        "plugins": public_plugins,
    }

    write_json(MARKETPLACE_OUTPUT, marketplace)
    write_json(OUTPUT, plugins_json)
    print(f"Wrote {len(ok_plugins)} plugins to {OUTPUT}")
    if skipped:
        print(f"Skipped {len(skipped)} broken upstream(s): {', '.join(skipped)}", file=sys.stderr)
    print(f"Wrote curated marketplace to {MARKETPLACE_OUTPUT}")


if __name__ == "__main__":
    main()
