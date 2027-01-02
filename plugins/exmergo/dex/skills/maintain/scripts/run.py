# /// script
# requires-python = ">=3.11,<3.15"
# dependencies = []
# ///
"""Thin PEP 723 wrapper that drives dex-core via the command contract.

The skill never re-implements logic. It forwards its arguments to the pinned
`dex-core` engine and lets the engine print the sanitized JSON envelope. Run it
with `uv run --no-project --script "${CLAUDE_SKILL_DIR}/scripts/run.py" <dex
subcommand> ...`.

`uv` is a hard prerequisite: it is what installs and runs the engine. When it is
absent this wrapper refuses with an error envelope naming the install command,
rather than letting the exec fail with a traceback. Invoked through `uv run` the
shell fails first (`uv: command not found`), which is why each SKILL.md also tells
the agent what that message means. Either way the install is the user's to run:
the message leads with package-manager commands rather than a piped installer, so
an agent relaying it has nothing to execute on the user's behalf.

The engine inherits this process's environment, minus what it must not see: see
_child_env.

Two execution modes, chosen automatically:
  - Monorepo checkout (this repo): `packages/dex-core` is found above the skill,
    so the engine runs from an editable local install. This is what makes the
    wrapper work before the package is published.
  - Installed plugin: the plugin ships `packages/dex-core` beside the skills, so
    the engine is built from that bundled source. There is no .git in a plugin
    cache, so the build reports hatch-vcs's fallback_version, which
    scripts/prepare_release.sh sets to the same release as DEX_CORE_VERSION.
  - Neither present (a skill copied on its own): the pinned PyPI release is
    installed hermetically by uv.

That environment is uv's own, and `--no-project` is what keeps it that way. Without
it uv discovers whatever Python project the caller happens to be standing in, builds
it, writes a `.venv/` and a `uv.lock` into their repo, and puts their dependencies on
the engine's import path: dex would be leaving unreviewed artifacts in a repo it was
asked only to read, and running against a closure it did not pin.

Neither uv nor Python may take anything from the directory the caller stands in.
`--project` points uv's own configuration search at this file's directory, so a
`uv.toml` in the caller's repo cannot choose where the engine is installed from,
while the user's own uv configuration still applies. `python -P` keeps that directory
off the engine's import path, so a file there is never imported in place of a module
the engine or its dependencies name. The working directory itself does not change:
the engine still finds the project from it.

The interpreter is uv's choice too, bounded to Python 3.11 to 3.14, the versions dex
is tested on: by the `requires-python` above for this wrapper, and by
SUPPORTED_PYTHON for the engine's own environment, which is a second uv invocation
that would otherwise pick the newest Python installed. The ceiling is what lets a
machine whose newest Python is 3.15 still run the skills: uv picks an installed 3.14
or older, or downloads one, rather than building the warehouse clients from source
on an interpreter they ship no wheels for (#1134). It sits here and not on the engine's
own `requires-python`, because there it would make pip on 3.15 fall back to an older
dex release rather than refuse. Raise it when the dependency stack ships wheels for
the next Python; the `python-next` canary says when.

`--warm` materializes that environment and exits without running a command, so the
install can be paid once out of band instead of on the first caller's clock (see
_warm).

The engine version is pinned; the *extras* are chosen at runtime, so one published
release serves every warehouse and the default install stays light. The connector
extra comes from the active connector; two commands need more than a warehouse
client and say so by being run (see _feature_extras). This wrapper is
stdlib-only and runs before the engine is installed, so it resolves the connector
itself (it cannot import the engine) with the same precedence the engine uses:
an explicit --connector flag, then the top-level `connector:` in the
`.dex/config.yml` found by walking up from the run directory to the git root (the
way git and dbt find their project), then DuckDB. The walk-up must mirror the
engine's: if it did not, a run from a subdirectory would install the DuckDB extra
while the engine resolves the project's real connector and then fails for want of
that connector's deps. The guess only picks which extra to install; the full argv
is still forwarded, so the engine stays authoritative for the actual connection
and a wrong guess surfaces as a clean error envelope.

`DEX_CORE_VERSION` is the single line bumped at release time, by
scripts/prepare_release.sh before the tag; nothing else here changes per release.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

# Rewritten by scripts/prepare_release.sh to the tagged version. The connector
# extra is deliberately NOT part of this pin: it is chosen at runtime (see
# _resolve_connector), so a release artifact is connector-neutral.
DEX_CORE_VERSION = "1.20.5"

#: Where this wrapper's skill lives, handed to the engine so `dex init` can see
#: the skills even when a shell shim invoked the wrapper and the host set none of
#: its own variables. Derived from this file rather than inherited, so nobody can
#: point the engine at another skill tree through the environment.
SKILL_DIR_ENV = "DEX_SKILL_DIR"

# Connector id -> packaging extra. The engine's connector ids and the pyproject
# extras share names, so this is the identity set today. An unknown or unset
# connector falls back to the light DuckDB on-ramp and lets the installed engine
# emit the canonical error rather than the wrapper guessing wrong.
_KNOWN_CONNECTORS = (
    "duckdb",
    "snowflake",
    "bigquery",
    "databricks",
    "postgres",
    "redshift",
    "clickhouse",
    "trino",
    "motherduck",
)
_DEFAULT_CONNECTOR = "duckdb"

# Credentials that turn up in a developer's or a CI runner's environment and that
# the engine never reads. They are dropped from the engine's environment so
# nothing it loads, dbt and package code included, can pick them up. A denylist
# rather than an allowlist on purpose: connector discovery reads open-ended
# families (DATABASE_URL, PG*, SNOWFLAKE_*, DATABRICKS_*, AWS_*, GOOGLE_*,
# CLICKHOUSE_PASSWORD, TRINO_*, DBT_SL_*) and dbt reads whatever env_var() a
# project names, so an allowlist would break a working setup every time it
# missed one. A private dbt package that authenticated through GITHUB_TOKEN
# should switch to dbt's own DBT_ENV_SECRET_GIT_CREDENTIAL, which passes
# through.
_WITHHELD_FROM_ENGINE = (
    "CLICKHOUSE_CLOUD_API_KEY",
    "CLICKHOUSE_CLOUD_API_SECRET",
    "DEX_TEST_CH_CLOUD_API_KEY",
    "DEX_TEST_CH_CLOUD_API_SECRET",
    "GITHUB_TOKEN",
    "GH_TOKEN",
    "GHRS_TOKEN",
)

# The one flag the wrapper answers itself. It is stripped before anything else
# reads the argv, so it never reaches the engine and never lands in the positionals
# that pick the extras.
_WARM_FLAG = "--warm"


def _connector_from_config(config_path: Path) -> str | None:
    """Read the top-level scalar `connector:` from .dex/config.yml, stdlib only.

    This bootstrap script has no YAML dependency and only needs enough to pick the
    right extra to install, so it scans for a single unindented `connector:` key.
    The engine remains the source of truth for the full config; anything richer or
    malformed here just falls through to the DuckDB default.
    """

    try:
        text = config_path.read_text(encoding="utf-8")
    except OSError:
        return None
    for line in text.splitlines():
        if line.startswith("connector:"):  # top-level only; indented keys ignored
            value = line.split(":", 1)[1].split("#", 1)[0].strip().strip("'\"")
            return value or None
    return None


def _nested_scalar(config_path: Path, block: str, key: str) -> str | None:
    """Read the scalar `<block>.<key>` from .dex/config.yml, stdlib only, lowered.

    The nested keys this bootstrap reads are the ones that decide an extra too
    heavy to install on a guess: `semantic.vendor` (see `_SLAYER_COMMANDS`) and
    `orchestration.vendor` (see `_DAGSTER_VENDOR`). Block style only: the
    first-level child `<key>:` under an unindented `<block>:` line. Anything else,
    a flow mapping included, reads as unset, which installs nothing for it and
    lets the engine refuse by name with the install line.
    """

    try:
        text = config_path.read_text(encoding="utf-8")
    except OSError:
        return None
    header = f"{block}:"
    entry = f"{key}:"
    inside = False
    child_indent = None
    for line in text.splitlines():
        body = line.split("#", 1)[0].rstrip()
        if not body.strip():
            continue
        indent = len(body) - len(body.lstrip(" "))
        if indent == 0:
            inside = body == header
            child_indent = None
            continue
        if not inside:
            continue
        if child_indent is None:
            child_indent = indent
        if indent == child_indent and body.lstrip().startswith(entry):
            value = body.split(":", 1)[1].strip().strip("'\"").lower()
            return value or None
    return None


def _semantic_vendor_from_config(config_path: Path) -> str | None:
    """Read `semantic.vendor` from .dex/config.yml (see `_nested_scalar`)."""

    return _nested_scalar(config_path, "semantic", "vendor")


def _orchestration_vendor_from_config(config_path: Path) -> str | None:
    """Read `orchestration.vendor` from .dex/config.yml (see `_nested_scalar`)."""

    return _nested_scalar(config_path, "orchestration", "vendor")


def _find_config(start: Path) -> Path | None:
    """Nearest ancestor `.dex/config.yml` at or above `start`, mirroring the
    engine's resolution: walk up to the enclosing git repo (the ceiling), and
    without one do not walk above `start`. Anchors on the file so a subdirectory
    holding only a `.dex/` cache never shadows the real config higher up."""

    start = start.resolve()
    ceiling = start
    for directory in (start, *start.parents):
        if (directory / ".git").exists():
            ceiling = directory
            break
    for directory in (start, *start.parents):
        candidate = directory / ".dex" / "config.yml"
        if candidate.is_file():
            return candidate
        if directory == ceiling:
            break
    return None


def _resolve_connector(argv: list[str], cwd: Path) -> str:
    """Pick the connector whose extra we install, mirroring the engine's order:
    explicit --connector, then the walked-up .dex/config.yml, then DuckDB."""

    # allow_abbrev=False and parse_known_args so we only peek at these two flags
    # and never consume or reorder the argv that is forwarded to the engine.
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--connector")
    known, _ = parser.parse_known_args(argv)

    connector = known.connector
    if connector is None:
        config_path = _config_for(argv, cwd)
        if config_path is not None:
            connector = _connector_from_config(config_path)
    return connector if connector in _KNOWN_CONNECTORS else _DEFAULT_CONNECTOR


def _config_for(argv: list[str], cwd: Path) -> Path | None:
    """The .dex/config.yml the connector comes from, or None where there is none:
    exactly the one in --config-root when it is given, as the engine reads it,
    and otherwise the one walked up to from --repo-root."""

    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--config-root")
    known, _ = parser.parse_known_args(argv)
    if known.config_root:
        path = cwd / known.config_root / ".dex" / "config.yml"
        return path if path.is_file() else None
    return _find_config(cwd / known.repo_root)


def _resolve_semantic_vendor(argv: list[str], cwd: Path) -> str | None:
    """The configured `semantic.vendor`, from the same walked-up .dex/config.yml
    the connector comes from, or None where nothing says."""

    config_path = _config_for(argv, cwd)
    if config_path is None:
        return None
    return _semantic_vendor_from_config(config_path)


def _resolve_orchestration_vendor(argv: list[str], cwd: Path) -> str | None:
    """The configured `orchestration.vendor`, read the way `semantic.vendor` is,
    or None where nothing says."""

    config_path = _config_for(argv, cwd)
    if config_path is None:
        return None
    return _orchestration_vendor_from_config(config_path)


# Every value-taking flag this peek has to consume, so a flag's *value* is never
# mistaken for the group, subcommand, or mode being run. The global connection
# flags, plus the ones `explore semantic` takes, because a metric read as a mode
# picks the wrong extras. `tests/test_skill_wrapper.py` holds this list to the
# real parser, since a flag added there and forgotten here fails silently.
_VALUE_FLAGS = (
    "--connector",
    "--path",
    "--scope",
    "--project",
    "--dataset",
    "--repo-root",
    "--config-root",
    "--budget",
    "--session-ceiling",
    "--metric",
    "--for-dimension",
    "--search",
    "--group-by",
    "--where",
    "--order-by",
    "--grain",
    "--limit",
)

# The `explore semantic` modes that can render a statement here. Bare
# `explore semantic` lists, so an absent mode is `list`, which renders none on
# either backend and therefore never needs the renderer.
_SEMANTIC_RENDERING_MODES = ("values", "query")

# The dbt semantic layer authoring commands (#639). Each validates definitions
# against MetricFlow's schemas before writing a plan, and therefore needs the
# `semantic` extra (which ships MetricFlow).
_SEMANTIC_AUTHORING_COMMANDS = (
    ("semantic", "define"),
    ("semantic", "update"),
    ("semantic", "plan"),
)

# The commands that can read a native Ossie semantic layer, as (group,
# subcommand). The `ossie` extra is `jsonschema` and nothing heavier, so it is
# taken whenever the layer *might* be read rather than resolved from
# `semantic.vendor`, which sits in a nested config block this bootstrap does not
# parse (#536). Without it the engine refuses by name when the vendor is `ossie`,
# which is the correct refusal and the one this exists to prevent; on BigQuery it
# worked only because that connector's own tree happened to carry `jsonschema`.
_OSSIE_READING_COMMANDS = (
    ("explore", "semantic"),
    ("semantic", "ossie"),
    ("maintain", "semantic"),
    ("maintain", "check"),
    ("maintain", "snapshot"),
)

# The commands that author the dbt semantic layer, as (group, subcommand).
# Authoring validates the YAML against MetricFlow's schemas, so these take the
# `semantic` extra even though they render nothing: without it the validation
# degrades to a structural check and the command warns instead of refusing,
# which is the failure #639 describes. The native document commands
# (`semantic ossie ...`, `semantic slayer ...`, `semantic cube ...`) validate
# against their own schemas and take their own extras, so they are not here.
_SEMANTIC_AUTHORING_COMMANDS = (
    ("semantic", "define"),
    ("semantic", "update"),
    ("semantic", "plan"),
)


# SLayer is the opposite trade. Its extra brings FastAPI, uvicorn, mcp, duckdb,
# jafgen and tantivy, far too much to install on every `maintain` run of every
# repository, so it follows the config instead: `semantic slayer` always takes it,
# and a command that reads the semantic layer takes it only where
# `semantic.vendor` is `slayer` (read by `_semantic_vendor_from_config`): every
# `maintain` command, `explore semantic`, `transform apply` (a SLayer plan is
# validated again as it is written), and an `explore` command asked to fold the
# layer in with `--use-project`. Where the read misses, the engine refuses by
# name with the install line rather than failing on an import.
_SLAYER_COMMANDS = (("semantic", "slayer"),)
_SLAYER_BACKED_GROUPS = ("maintain",)
_SLAYER_BACKED_COMMANDS = (("explore", "semantic"), ("transform", "apply"))
_SLAYER_BACKED_FLAG = "--use-project"
_SLAYER_VENDOR = "slayer"

# Cube follows the same config read for the same commands, though for the
# opposite reason: its extra is light (the dialect engine every connector extra
# already carries), and it is named explicitly so the commands that read a Cube
# layer keep resolving what that layer needs as the extra grows. Cube renders a
# metric query itself, so MetricFlow is never installed for a Cube `query` or
# `values`. `semantic cube` always takes it, as `semantic slayer` does: authoring
# validates a model file with the same port of Cube's rules the reader runs.
_CUBE_COMMANDS = (("semantic", "cube"),)
_CUBE_VENDOR = "cube"

# Databricks Metric Views follow the same config read for the same commands, for
# Cube's reason: `metric-views` is the dialect engine and nothing heavier, named
# so the commands that read a Metric View layer keep resolving what it needs as
# the extra grows. A Metric View query is SQL over the view, so MetricFlow is
# never installed for one. (`databricks` is also a connector name; the
# connector's extra is resolved from `connector:`, never from this.)
# `semantic databricks` always takes it, as `semantic cube` does: authoring
# validates a view file with the same port of the Metric View rules the reader
# runs.
_METRIC_VIEWS_COMMANDS = (("semantic", "databricks"),)
_METRIC_VIEWS_VENDOR = "databricks"

# Snowflake Semantic Views follow the same config read for the same commands,
# for the same reason: `semantic-views` is the dialect engine and nothing
# heavier. A Semantic View query is a `SEMANTIC_VIEW(...)` clause Snowflake runs,
# so MetricFlow is never installed for one. (`snowflake` is also a connector
# name; the connector's extra is resolved from `connector:`, never from this.)
# `semantic snowflake` always takes it, as `semantic databricks` does: authoring
# validates a view file with the same port of Snowflake's rules the reader runs.
_SEMANTIC_VIEWS_COMMANDS = (("semantic", "snowflake"),)
_SEMANTIC_VIEWS_VENDOR = "snowflake"

# Under the deployments whose catalog is the warehouse's own deployed views
# (Snowflake's `snowflake_account`, Databricks' `databricks_workspace`, #1364),
# `explore relationships|map --use-hosted-semantic-layer` reads the layer too,
# through the vendor's reader, so it takes the vendor's extra as `--use-project`
# does. Only for those two vendors: under any other the flag reads dbt Cloud,
# which needs no reader here, and SLayer's extra is too heavy to take for it.
_HOSTED_LAYER_FLAG = "--use-hosted-semantic-layer"
_READ_FROM_THE_WAREHOUSE = (_METRIC_VIEWS_VENDOR, _SEMANTIC_VIEWS_VENDOR)

# Configured projects share one environment, including --warm. The full demo
# and explicit Dagster setup need the extra before a config exists.
_DAGSTER_VENDOR = "dagster"

# The vendors that render a metric query without MetricFlow.
_RENDERS_WITHOUT_METRICFLOW = (
    _SLAYER_VENDOR,
    _CUBE_VENDOR,
    _METRIC_VIEWS_VENDOR,
    _SEMANTIC_VIEWS_VENDOR,
)


def _positionals(argv: list[str]) -> list[str]:
    """The bare tokens of an invocation: group, subcommand, and whatever follows.

    Flag-position agnostic, which is the point: the value flags above are consumed
    so the group and subcommand are the first two bare tokens wherever the
    connection flags sit."""

    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    for flag in _VALUE_FLAGS:
        parser.add_argument(flag)
    _, remaining = parser.parse_known_args(argv)
    return [tok for tok in remaining if not tok.startswith("-")]


def _feature_extras(
    argv: list[str], vendor: str | None = None, orchestration: str | None = None
) -> list[str]:
    """The extras this invocation needs on top of the connector's: what the command
    needs (see `_command_extras`), plus `dagster` where the configured
    `orchestration.vendor` is `dagster` (see `_DAGSTER_VENDOR`). With any other
    orchestration vendor, or none, the answer is exactly the command's own.
    """

    extras = _command_extras(argv, vendor)
    if orchestration == _DAGSTER_VENDOR and "dagster" not in extras:
        extras.append("dagster")
    return extras


def _command_extras(argv: list[str], vendor: str | None = None) -> list[str]:
    """The extras the command and the configured `semantic.vendor` need.

    Three commands need more than a warehouse client, and each is resolved from
    the command rather than installed always, so a repo that never clusters,
    never authors a semantic layer and never queries one resolves neither
    scikit-learn nor MetricFlow.

    `semantic define|update|plan` author the dbt semantic layer, and authoring
    validates the YAML against MetricFlow's schemas. Where MetricFlow is absent
    the validation degrades to a structural check, and the warning that says so
    reads like routine news, so the authoring commands take the `semantic` extra
    and the schemas actually run. The native document commands
    (`semantic ossie ...`, `semantic slayer ...`, `semantic cube ...`,
    `semantic databricks ...`) validate
    against their own schemas and take their own extras.

    `explore semantic` needs the hosted client on any of its subcommands, which is
    an httpx and nothing heavier. It needs MetricFlow only where a statement might
    be rendered *here*: `list` renders none on either backend, and `--api` sends
    the request to dbt Cloud, which renders and executes it there.

    Where the flag is absent the backend is ambient, chosen by `semantic.deployment`
    in a nested config block this bootstrap deliberately does not parse, so a mode
    that could execute either way takes both. That errs toward a heavier install
    and never toward a command that refuses for want of a dependency, which is the
    failure this exists to prevent.

    The same rule gives every command in `_OSSIE_READING_COMMANDS` the `ossie`
    extra: whether the layer is native Ossie is `semantic.vendor`, in that same
    nested block, so the extra follows the command rather than the config.

    `slayer` is the exception that does read `vendor`, the configured
    `semantic.vendor`, because it is too heavy to take on a guess (see
    `_SLAYER_COMMANDS`). The same read keeps MetricFlow out of a SLayer `query` or
    `values`: SLayer renders those itself, so `semantic` would be installed for
    nothing. `cube` follows the same read for the same commands (see
    `_CUBE_VENDOR`), and keeps MetricFlow out the same way, and so do
    `metric-views` (see `_METRIC_VIEWS_VENDOR`) and `semantic-views` (see
    `_SEMANTIC_VIEWS_VENDOR`).
    """

    positionals = _positionals(argv)
    command = tuple(positionals[:2])
    if command[:1] == ("demo",):
        return ["dagster"]
    if command == ("transform", "init"):
        parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
        parser.add_argument("--orchestrator", nargs="?")
        options, _ = parser.parse_known_args(argv)
        if options.orchestrator == _DAGSTER_VENDOR:
            return ["dagster"]
    if command == ("explore", "cluster"):
        return ["cluster"]
    extras = ["ossie"] if command in _OSSIE_READING_COMMANDS else []
    group = command[0] if command else None
    reads_layer = (
        group in _SLAYER_BACKED_GROUPS
        or command in _SLAYER_BACKED_COMMANDS
        or (group == "explore" and _SLAYER_BACKED_FLAG in argv)
        or (
            group == "explore"
            and _HOSTED_LAYER_FLAG in argv
            and vendor in _READ_FROM_THE_WAREHOUSE
        )
    )
    if command in _SLAYER_COMMANDS or (vendor == _SLAYER_VENDOR and reads_layer):
        extras.append("slayer")
    if command in _CUBE_COMMANDS or (vendor == _CUBE_VENDOR and reads_layer):
        extras.append("cube")
    if command in _METRIC_VIEWS_COMMANDS or (
        vendor == _METRIC_VIEWS_VENDOR and reads_layer
    ):
        extras.append("metric-views")
    if command in _SEMANTIC_VIEWS_COMMANDS or (
        vendor == _SEMANTIC_VIEWS_VENDOR and reads_layer
    ):
        extras.append("semantic-views")
    if command in _SEMANTIC_AUTHORING_COMMANDS:
        extras.append("semantic")
    if command != ("explore", "semantic"):
        return extras
    mode = positionals[2] if len(positionals) > 2 else "list"
    renders_with_metricflow = (
        vendor not in _RENDERS_WITHOUT_METRICFLOW and "--api" not in argv
    )
    if mode in _SEMANTIC_RENDERING_MODES and renders_with_metricflow:
        return [*extras, "semantic-api", "semantic"]
    return [*extras, "semantic-api"]


def _engine_spec(extras: str, skill_dir: Path | None = None) -> list[str]:
    # The skill directory is where this file lives, never an environment variable:
    # the harness already ran `${CLAUDE_SKILL_DIR}/scripts/run.py`, and honoring
    # the variable a second time would let whoever controls the environment point
    # uv at a different `packages/dex-core` to install and run. `skill_dir` exists
    # for tests.
    skill_dir = skill_dir or Path(__file__).resolve().parent.parent
    local_pkg = (skill_dir / ".." / ".." / "packages" / "dex-core").resolve()
    if local_pkg.is_dir():
        # Resolve the local package WITH the resolved extras (a plain path drops
        # extras). Non-editable is fine: the engine is imported fresh each run.
        return ["--with", f"exmergo-dex-core[{extras}] @ {local_pkg.as_uri()}"]
    return ["--with", f"exmergo-dex-core[{extras}]=={DEX_CORE_VERSION}"]


def _extras(argv: list[str]) -> list[str]:
    """The full extras list for an invocation: the connector's, plus whatever the
    command itself needs.

    Warm-up and a real run both resolve here, on the same argv, which is what stops
    a warmed environment from disagreeing with the one the next command asks for."""

    cwd = Path.cwd()
    return [
        _resolve_connector(argv, cwd),
        *_feature_extras(
            argv,
            _resolve_semantic_vendor(argv, cwd),
            _resolve_orchestration_vendor(argv, cwd),
        ),
    ]


# The Pythons dex supports: the `requires-python` at the top of this file, which a
# test holds equal to this. That header governs only this stdlib wrapper; the
# engine runs in the environment _uv_run asks uv for, which picks its own
# interpreter, so without the range there uv would build the engine on the newest
# Python installed, 3.15 included, and fail on dependencies that ship no wheels
# for it (#1134).
SUPPORTED_PYTHON = ">=3.11,<3.15"


def _uv_run(engine_spec: list[str], tail: list[str]) -> list[str]:
    """The single uv invocation this wrapper makes.

    `--no-project` is a correctness flag before it is a fast one: see the module
    docstring for what uv does to the caller's repo without it. The latency follows
    from the same thing, because installing the caller's project is far more work
    than resolving the engine.

    `--project` moves only where uv looks for its configuration, from the caller's
    directory to this file's. `--no-config` would also drop the user's own
    configuration, and with it a package mirror they depend on.

    `--python` bounds the engine's interpreter to SUPPORTED_PYTHON, unless the
    caller set `UV_PYTHON`: an explicit interpreter is theirs to choose, and the
    flag would silently override it."""

    python = [] if os.environ.get("UV_PYTHON") else ["--python", SUPPORTED_PYTHON]
    config_root = str(Path(__file__).resolve().parent)
    return [
        "uv",
        "run",
        "--no-project",
        "--project",
        config_root,
        *python,
        *engine_spec,
        *tail,
    ]


def _child_env() -> dict[str, str]:
    """The environment the engine (and the warm-up's uv) runs with.

    This process's environment minus the credentials listed in
    _WITHHELD_FROM_ENGINE and minus `VIRTUAL_ENV`: the engine runs in uv's own
    ephemeral environment, so an inherited one (the user's activated venv) is
    irrelevant there and only makes uv print a mismatch warning on every call.
    A copy, so this process's own environment is left as it was found.
    """

    withheld = {*_WITHHELD_FROM_ENGINE, "VIRTUAL_ENV"}
    env = {key: value for key, value in os.environ.items() if key not in withheld}
    env[SKILL_DIR_ENV] = str(Path(__file__).resolve().parent.parent)
    return env


# The first uv release whose vendored CA roots exclude the emSign ones withdrawn
# after the eMudhra key incident. An older uv still installs dex, so this is a
# warning and never a refusal: it is the user's toolchain, and the fix is theirs
# to run. SECURITY.md links the advisory.
_UV_CA_FLOOR = (0, 13, 4)


def _uv_ca_warning() -> str | None:
    """A warning when the uv on PATH predates the emSign CA removal, else None.

    Silent when the version cannot be read: a probe that guesses would warn
    about a uv it never identified.
    """

    try:
        # uv from PATH on purpose, like every other invocation here.
        completed = subprocess.run(
            ["uv", "--version"],  # noqa: S607
            capture_output=True,
            text=True,
            timeout=10,
            env=_child_env(),
        )
        found = tuple(int(part) for part in completed.stdout.split()[1].split(".")[:3])
    except (OSError, subprocess.SubprocessError, IndexError, ValueError):
        return None
    if found >= _UV_CA_FLOOR:
        return None
    floor = ".".join(str(part) for part in _UV_CA_FLOOR)
    return (
        f"uv {'.'.join(str(part) for part in found)} trusts the emSign CA roots "
        f"that were withdrawn after a key compromise; uv {floor} and later do "
        "not. Update it with `uv self update` (or your package manager). An "
        "agent relays this to the user rather than updating uv itself."
    )


def _envelope(
    status: str,
    *,
    data: dict[str, object] | None = None,
    errors: list[str] | None = None,
    reason: str | None = None,
    warnings: list[str] | None = None,
) -> str:
    """One JSON line in the engine's envelope shape, built by hand.

    The wrapper prints an envelope for the few things that happen before the engine
    exists to print its own: the missing-uv refusal and the warm-up. It cannot
    import `exmergo_dex_core.envelope` for precisely that reason, so the keys are
    mirrored here and have to stay in step with Envelope, Connection, and Cost.
    `cost.paradigm` stays null throughout, because nothing here opens a connection
    and `free_local` is a positive claim that the connector in play bills nothing
    rather than a stand-in for "no connector was involved". `reason` is populated
    only on an error, the same rule the engine's Reason enum follows.
    """

    return json.dumps(
        {
            "status": status,
            "data": data or {},
            "connection": {"connector": None, "target": {}, "source": None},
            "cost": {
                "paradigm": None,
                "estimate": None,
                "ceiling": None,
                "estimate_quality": None,
                "unit": None,
                "unpriced": None,
            },
            "warnings": warnings or [],
            "diffs": [],
            "errors": errors or [],
            "reason": reason,
        }
    )


def _warm(argv: list[str]) -> int:
    """Materialize the engine environment and exit, without running a command.

    Nearly all of a first command's latency is uv resolving and installing the
    engine's closure. This pays it out of band, at container build, plugin install,
    or a CI setup step, so no interactive caller waits for it.

    The extras come from `_extras` on the argv that remains after `--warm` is
    stripped, so warm-up can never install something a later command contradicts:
    bare `--warm` warms the connector this directory resolves to, `--warm
    --connector snowflake` warms a named one before any project exists, and `--warm
    explore cluster` warms exactly what that command needs. The last form earns its
    keep because a feature extra resolves into an environment of its own, so
    warming the connector alone leaves `explore cluster` and `explore semantic`
    cold.
    """

    extras = _extras(argv)
    spec = _engine_spec(",".join(extras))
    started = time.monotonic()
    # Captured rather than inherited: uv narrates resolution and installation, and
    # stdout here carries one envelope and nothing else.
    completed = subprocess.run(
        _uv_run(spec, ["python", "-P", "-c", "import exmergo_dex_core"]),
        capture_output=True,
        text=True,
        env=_child_env(),
    )
    elapsed = round(time.monotonic() - started, 3)
    if completed.returncode != 0:
        # A fixed message, never uv's stderr or the spec: an index URL, a proxy,
        # or a `file://` path in either can carry a credential, and this wrapper
        # is stdlib-only, so it has no redaction of its own to run them through.
        print(
            _envelope(
                "error",
                errors=[
                    "warm-up could not install the connector extra; re-run with "
                    "uv directly to see why"
                ],
                reason="prerequisite",
            )
        )
        return 1
    stale_uv = _uv_ca_warning()
    print(
        _envelope(
            "ok",
            data={
                "engine": spec[1],
                "connector": extras[0],
                "extras": extras,
                "elapsed_seconds": elapsed,
            },
            warnings=[stale_uv] if stale_uv else [],
        )
    )
    return 0


def main() -> int:
    argv = sys.argv[1:]
    if shutil.which("uv") is None:
        # The one refusal that happens before the engine exists, which is why the
        # envelope is hand-built. `prerequisite` is the engine's own classification
        # for a missing dependency the user installs and retries (the same one
        # DemoDependencyError and DialectDependencyError carry), so a caller reads
        # this exactly like any other refusal instead of parsing a traceback.
        print(
            _envelope(
                "error",
                errors=[
                    "dex runs its engine through uv, which was not found on "
                    "PATH. Install it with `brew install uv` or `pipx install uv` "
                    "(other platforms: see the installation page in uv's "
                    "documentation), "
                    "then re-run. An agent relays this to the user rather than "
                    "running an installer itself."
                ],
                reason="prerequisite",
            )
        )
        return 1
    if _WARM_FLAG in argv:
        return _warm([arg for arg in argv if arg != _WARM_FLAG])
    # The engine prints the envelope, and stdout carries that and nothing else,
    # so a stale uv is reported on stderr here and in `--warm`'s own envelope.
    stale_uv = _uv_ca_warning()
    if stale_uv:
        print(f"dex: {stale_uv}", file=sys.stderr)
    # The connector extra is always installed; `explore cluster` and
    # `explore semantic` add what only they need, so the default install stays
    # light for every repo that runs neither.
    cmd = _uv_run(
        _engine_spec(",".join(_extras(argv))),
        ["python", "-P", "-m", "exmergo_dex_core", *argv],
    )
    if os.name != "posix":
        # Windows keeps the spawn: exec there hands control back to the shell
        # before the child finishes, and the prompt would interleave with the one
        # envelope a caller is reading off stdout.
        return subprocess.call(cmd, env=_child_env())
    # Exec rather than spawn everywhere else: the wrapper has nothing left to do
    # once the engine starts, and replacing the process hands over the terminal,
    # the signals, and the exit code directly instead of relaying them through a
    # parent that is only waiting.
    os.execvpe(cmd[0], cmd, _child_env())
    return 0  # os.execvpe does not return; this keeps the signature a plain int


if __name__ == "__main__":
    sys.exit(main())
