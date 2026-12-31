"""Update existing Claude Code installations from nicodeen's stable release tag."""

import os
from copy import deepcopy
from functools import cache
from pathlib import Path

from .common import (
    PLUGIN_ID,
    REPOSITORY,
    HostResult,
    Release,
    ahead_message,
    is_ahead,
    json_cmd,
    run,
    update_json,
    verify_package,
)

MARKET = "zagrosi"


def installations(cwd):
    return [row for row in json_cmd("claude", "plugin", "list", "--json", cwd=cwd) if row["id"] == PLUGIN_ID]


def marketplace(cwd):
    rows = json_cmd("claude", "plugin", "marketplace", "list", "--json", cwd=cwd)
    return next((row for row in rows if row["name"] == MARKET), None)


def official_marketplace(cwd):
    current = marketplace(cwd)
    if current and (current.get("source"), current.get("repo")) != (
        "github",
        REPOSITORY,
    ):
        raise RuntimeError("Claude's zagrosi marketplace has a different source")
    return current


def pin_marketplace(current, release, settings_dir):
    prior = pinned = None
    existing_markets = False

    def set_ref(settings):
        nonlocal prior, pinned, existing_markets
        existing_markets = "extraKnownMarketplaces" in settings
        markets = settings.setdefault("extraKnownMarketplaces", {})
        if MARKET not in markets and not current:
            raise RuntimeError("Claude's nicodeen marketplace is no longer registered")
        prior = deepcopy(markets.get(MARKET))
        entry = markets.setdefault(MARKET, {})
        source = entry.setdefault("source", {"source": "github", "repo": REPOSITORY})
        if (source.get("source"), source.get("repo")) != ("github", REPOSITORY):
            raise RuntimeError("Claude's declared nicodeen marketplace has a different source")
        source["ref"] = release.tag
        entry["autoUpdate"] = False
        pinned = deepcopy(entry)

    def restore(settings):
        markets = settings.get("extraKnownMarketplaces", {})
        if markets.get(MARKET) != pinned:
            return  # Someone else edited the marketplace during the native command.
        if prior is not None:
            markets[MARKET] = prior
        else:
            del markets[MARKET]
            if not markets and not existing_markets:
                del settings["extraKnownMarketplaces"]

    path = settings_dir / "settings.json"
    update_json(path, set_ref)
    try:
        refresh_marketplace(current, release, settings_dir)
    except BaseException:
        if prior != pinned:
            update_json(path, restore)
        raise


def refresh_marketplace(current, release, settings_dir):
    # Claude refuses to add a changed ref until the user declaration agrees.
    if not current or current.get("ref") != release.tag:
        json_cmd(
            "claude",
            "plugin",
            "marketplace",
            "add",
            f"{REPOSITORY}#{release.tag}",
            "--scope",
            "user",
            "--json",
            cwd=settings_dir,
        )
    elif not at_commit(Path(current["installLocation"]), release.commit):
        run("claude", "plugin", "marketplace", "update", MARKET, cwd=settings_dir)
    verify_package(checked_marketplace(settings_dir, release), release)


def at_commit(checkout, expected):
    if not (checkout / ".git").exists():
        return False
    return run("git", "-C", str(checkout), "rev-parse", "HEAD") == expected


def checked_marketplace(cwd, release):
    market = marketplace(cwd)
    if not market or (market.get("repo"), market.get("ref")) != (
        REPOSITORY,
        release.tag,
    ):
        raise RuntimeError(f"Claude did not select {REPOSITORY}#{release.tag} in {cwd}")
    checkout = Path(market["installLocation"])
    if not at_commit(checkout, release.commit):
        raise RuntimeError(f"Claude's marketplace checkout differs from {release.tag}")
    return checkout


def active_installation(cwd, entry):
    # Claude's enabled flag reflects the invoking directory, not each listed path.
    matches = [
        row
        for row in installations(cwd)
        if row["scope"] == entry["scope"] and row.get("projectPath") == entry.get("projectPath")
    ]
    if len(matches) > 1:
        raise RuntimeError(f"Ambiguous Claude {entry['scope']} registration in {cwd}")
    return matches[0] if matches and matches[0].get("enabled") else None


def worktree_roots(cwd):
    listing = run("git", "-C", str(cwd), "worktree", "list", "--porcelain", "-z")
    return {
        Path(line.removeprefix("worktree ")) for line in listing.split("\0") if line.startswith("worktree ")
    }


def worktree_family(cwd):
    """Return the common Git directory only for a registered, existing checkout root."""
    if not (cwd / ".git").exists():
        return None
    root, common = run(
        "git",
        "-C",
        str(cwd),
        "rev-parse",
        "--path-format=absolute",
        "--show-toplevel",
        "--git-common-dir",
    ).splitlines()
    if Path(root) != cwd or cwd not in worktree_roots(cwd):
        return None
    return Path(common).resolve()


def check_project_targets(projects, release):
    """Claude can write to the first registered checkout even when invoked from a sibling."""
    if all(projects.values()):
        return

    # Unrelated disabled checkouts can outlive their Git metadata. Probe only
    # families with a pending upgrade, preserving Claude's registration order.
    candidates = set()
    for cwd, active in projects.items():
        if active and active["version"] != release.version and (cwd / ".git").exists():
            candidates.update(worktree_roots(cwd))

    first = {}
    for cwd, active in projects.items():
        if cwd not in candidates:
            continue
        family = worktree_family(cwd)
        if family is None:
            continue
        owner = first.setdefault(family, cwd)
        if active and active["version"] != release.version and not projects[owner]:
            raise RuntimeError(f"Cannot update {cwd} without changing the disabled Claude project at {owner}")


def reconcile_worktrees(config, release, current, stale):
    """Claude can update one project registration for a whole family of linked worktrees."""
    root = Path(os.environ.get("CLAUDE_CODE_PLUGIN_CACHE_DIR") or config / "plugins").expanduser()
    registry = root / "installed_plugins.json"
    packages = root / "cache/zagrosi/nicodeen"
    if registry.is_symlink() or not registry.is_file():
        raise RuntimeError(f"Expected a regular Claude registry at {registry}")
    verify_package(packages / release.version, release)

    def repair(data):
        if data.get("version") != 2:
            raise RuntimeError("Unrecognised Claude plugin registry format")
        projects = {}
        for row in data["plugins"][PLUGIN_ID]:
            if row["scope"] == "project":
                path = Path(row["projectPath"])
                if path in projects:
                    raise RuntimeError(f"Duplicate Claude project registration in {path}")
                projects[path] = row

        def checked_row(path, observed):
            row = projects.get(path)
            fields = ("version", "installPath", "installedAt", "lastUpdated")
            if not row or any(row.get(k) != observed.get(k) for k in fields):
                raise RuntimeError(f"Claude registration changed during update in {path}")
            expected = packages / observed["version"]
            if (
                row.get("readFromFolder")
                or observed.get("readFromFolder")
                or Path(row["installPath"]) != expected
                or expected.is_symlink()
            ):
                raise RuntimeError(f"Unexpected Claude installation path for {path}")
            return row

        # Verify both roots. An abandoned path can now belong to a different repo.
        family = cache(worktree_family)
        for path, observed in stale.items():
            common = family(path)
            source_path = next((peer for peer in current if common and family(peer) == common), None)
            if source_path is None:
                raise RuntimeError(f"No verified Claude project in the same worktree family as {path}")
            source = checked_row(source_path, current[source_path])
            if source.get("gitCommitSha") != release.commit:
                raise RuntimeError(f"Claude project revision differs from {release.tag}")
            target = checked_row(path, observed)
            for field in ("version", "gitCommitSha", "installPath", "lastUpdated"):
                target[field] = source[field]

    # Validate every affected entry before replacing the file in one atomic write.
    update_json(registry, repair)


def update_claude(release: Release) -> HostResult:
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude").expanduser()
    if not config.is_dir():
        return HostResult(False, ["Claude Code: no configuration directory, skipped"])
    messages = []
    targets = []
    projects = {}
    ahead = {}
    for entry in installations(config):
        scope = entry["scope"]
        if scope not in {"user", "project", "local"}:
            continue
        cwd = config if scope == "user" else Path(entry["projectPath"])
        label = f"Claude {scope}" if scope == "user" else f"Claude {scope} ({cwd})"
        if not cwd.is_dir():
            messages.append(f"{label}: project directory unavailable, skipped")
            continue
        active = active_installation(cwd, entry)
        if scope == "project":
            projects[cwd] = active
        if not active:
            messages.append(f"{label}: absent or disabled, skipped")
            continue
        if is_ahead(active["version"], release.version):
            ahead[label] = active["version"]
            messages.append(ahead_message(label, active["version"], release))
        else:
            targets.append((scope, cwd, active, label))

    if not targets and not ahead:
        return HostResult(False, [*messages, "Claude Code: no active installations, skipped"])
    current_marketplace = official_marketplace(config)
    if ahead:
        # Pinning the one marketplace for an older copy would let Claude downgrade those ahead.
        messages.extend(
            f"{label}: nicodeen {row['version']} left unchanged, as every Claude copy shares one marketplace"
            for _, _, row, label in targets
        )
        return HostResult(False, messages, ahead)
    check_project_targets(projects, release)
    pin_marketplace(current_marketplace, release, config)
    updated_projects = set()
    for scope, cwd, row, _ in targets:
        if scope != "user":
            checked_marketplace(cwd, release)
        if row["version"] != release.version:
            result = json_cmd(
                "claude",
                "plugin",
                "update",
                PLUGIN_ID,
                "--scope",
                scope,
                "--json",
                cwd=cwd,
            )
            if (
                scope == "project"
                and result.get("outcome") == "ok"
                and result.get("newVersion") == release.version
            ):
                updated_projects.add(cwd)

    # Re-read after all native updates. The entry Claude actually upgraded can
    # precede or follow the requesting worktree in the registry.
    current, stale = {}, {}
    for scope, cwd, row, label in targets:
        fresh = active_installation(cwd, row)
        if fresh and fresh["version"] == release.version:
            verify_package(Path(fresh.get("readFromFolder") or fresh["installPath"]), release)
            if scope == "project":
                current[cwd] = fresh
        elif scope == "project" and cwd in updated_projects and fresh and fresh["version"] == row["version"]:
            stale[cwd] = fresh
        else:
            raise RuntimeError(f"{label} did not load nicodeen {release.version}")

    if stale:
        reconcile_worktrees(config, release, current, stale)
        for cwd, row in stale.items():
            fresh = active_installation(cwd, row)
            if not fresh or fresh["version"] != release.version:
                raise RuntimeError(f"Claude did not reload the repaired registration in {cwd}")
            verify_package(Path(fresh["installPath"]), release)
        messages.append(
            f"Claude: repaired linked worktree records for {len(stale)} of {len(targets)} installs"
        )

    messages.extend(f"{label}: verified {release.version}" for _, _, _, label in targets)
    return HostResult(True, messages)
