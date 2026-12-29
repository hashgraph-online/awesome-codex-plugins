"""OpenCode CLI provider implementation with NDJSON event stream parsing."""
import atexit
import contextlib
import contextvars
import difflib
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from typing import (
    Any,
    Callable,
    Dict,
    FrozenSet,
    Iterator,
    List,
    Mapping,
    NamedTuple,
    Optional,
    Sequence,
    Tuple,
)

from ..json_extractor import extract_json_from_text, strip_jsonc
from ..process_state import process_cache
from .base import (
    CONFIG_AUTH_DECLARED,
    CONFIG_AUTH_UNKNOWN,
    LAUNCH_DIAGNOSTICS_NONE,
    PROFILE_AGENT_READONLY,
    PROFILE_AGENT_WRITE,
    PROFILE_GENERATE,
    CATEGORY_INVALID_MODEL,
    REASONING_LADDER,
    USAGE_FULL,
    LLMProvider,
    ModelVerdict,
    ReasoningLadder,
    StructuredSchema,
    split_reasoning_effort,
    version_tuple,
)
from .child_env import _provider_block, build_child_env
from .parse_kit import direct_json, fail

# OpenCode ships a built-in `plan` agent that denies every edit tool outside its
# own plan directory (measured on 2.6.7: a `write` in the workspace comes back
# as a tool error). `--agent` is a documented `opencode run` flag, so the
# read-only profile is opencode's own permission mechanism rather than a
# convention this repo layers on top. It does not confine `shell`: a redirect
# there writes the workspace, as it did on 1.x.

READONLY_AGENT = "plan"

# OpenCode's built-in edit-capable agent, the one `opencode run` uses when
# `--agent` is omitted. It is named EXPLICITLY on the `agent-write` profile
# rather than relying on the default, so a future change to opencode's default
# agent cannot silently move a write dispatch onto a different permission set.
WRITE_AGENT = "build"

# Reasoning effort values rendered as the model reference's variant
# (`provider/model#<variant>`, 2.x's only spelling: `--variant` is gone). The
# values are provider-specific, so this is the practical union across providers.
# A variant the model does not declare is REFUSED by 2.x before any request
# ("Variant unavailable for <model>: <name>", exit 1), where 1.x ignored it.
#
# `model_caps` carries the one combination measured to hang on 1.x: an effort on
# `openrouter/deepseek/deepseek-v4-flash-0731` wrote zero bytes to either stream
# and burned the whole slot timeout. Not re-measured on 2.x (it needs a paid
# call), so the declaration stays.
EFFORT_LADDER = ReasoningLadder(
    provider="opencode",
    rungs=REASONING_LADDER,
    model_caps=(("openrouter/deepseek/deepseek-v4-flash-0731", ()),),
)
REASONING_EFFORTS = EFFORT_LADDER.accepted

# ─────────────────────────────────────────────────────────────────────────────
# R3 — the structural model-spec refusal (opencode only).
#
# `opencode run --help` documents `--model` as "provider/model#variant", and a
# token with no `/` is refused before any HTTP call ("Invalid model reference:
# <token>", measured on 2.6.7). That is the whole predicate, and the reason it is
# safe to refuse on: a missing provider half is not a name any catalog, release
# or server can supply. It is deliberately NOT a catalog test — a well-formed
# slug opencode does not list may still be served by a provider declared in
# opencode's own config, and refusing those would break working setups.
# ─────────────────────────────────────────────────────────────────────────────

#: The version the bare-token behaviour above was observed on.
STRUCTURAL_MODEL_VERSION = "2.6.7"

# ─────────────────────────────────────────────────────────────────────────────
# The private server.
#
# OpenCode 2 runs every session in a server. By default `run` and every listing
# command attach to ONE background service per user account, starting it when it
# is absent. That service has the environment and config of whoever started it,
# so nothing this adapter puts in a child's environment (credentials, the
# hermetic redirect, the containment policies) would reach a session run there, and a
# probe would leave a daemon behind. `--standalone` gives the command its own
# server, which inherits the command's environment and exits with it.
#
# The server is a child in its OWN session (`serve --stdio`, its own pgid), so a
# process-group kill does not reach it; it exits when its parent's pipe closes
# (measured on 2.6.7: gone within 1 s of a SIGKILL or SIGTERM of `run`).
#
# Two private servers starting on a data directory with no database yet can
# collide while creating it ("table `account_state` already exists"; `run` then
# exits 1 with "Standalone server exited before reporting readiness"). Six at
# once on an existing database never did. So a dispatch that finds none has one
# made first, under a lock (:func:`ensure_database`).
# ─────────────────────────────────────────────────────────────────────────────

#: Rendered on every opencode spawn that talks to a server.
STANDALONE_FLAG = "--standalone"

#: `--log-level` reaches only the client half of `run`; the private server reads
#: this variable, and without it logs INFO to stderr (measured on 2.6.7).
LOG_LEVEL_ENV = "OPENCODE_LOG_LEVEL"
LOG_LEVEL = "error"

# ─────────────────────────────────────────────────────────────────────────────
# M4 — hermetic runs.
#
# The user's own opencode config can silently change the effective model, agent
# or permission set per machine and per repository. The containment is an empty,
# run-scoped `XDG_CONFIG_HOME` plus `OPENCODE_DISABLE_PROJECT_CONFIG=1`.
# Measured on 2.6.7 with `GET /api/config`, which lists every layer in force:
#
#   * the redirect removes the global directory, the switch removes the project's
#     `opencode.json` and every `.opencode/` on the walk up, and what remains is
#     the empty directory. Plugins are config entries or live in those
#     directories, so none loads; 1.x's `--pure` is gone and not needed.
#   * `OPENCODE_CONFIG`, `OPENCODE_CONFIG_CONTENT` and `OPENCODE_CONFIG_DIR` are
#     stripped from the inherited environment, because each is a layer (the last
#     one replaces the global directory) the redirect does not reach. So is
#     `OPENCODE_CONFIG_PROJECT_DISABLE`, which is read before the switch and, at
#     `0`, puts the project's layers back.
#   * `OPENCODE_TEST_HOME` moves opencode's own home, where it looks for
#     user-level skills (`~/.claude/skills`, `~/.agents/skills`) and keeps the
#     plan agent's directory. `HOME` is untouched, and the data directory (the
#     database, which holds the credentials) derives from XDG, not from it.
#
# `XDG_DATA_HOME` is passed through untouched, which is what keeps stored
# credentials working. `XDG_CACHE_HOME` is not redirected either: it holds the
# model catalog, and a cold cache degrades silently. The managed system config
# (`/etc/opencode` on Linux) outranks everything here: administrator policy.
# ─────────────────────────────────────────────────────────────────────────────

#: `providers.opencode.hermetic`. `off` restores today's inheritance; `on` (the
#: default) and `auto` both apply the redirect to the profiles in
#: :data:`HERMETIC_PROFILES`. `auto` is accepted and behaves as `on` today — it
#: exists so the documented vocabulary is a value the loader accepts rather than
#: a validation error, and it is the value that stays *scoped* if `on` is later
#: widened to write slots.
HERMETIC_POLICIES = ("auto", "on", "off")
HERMETIC_DEFAULT = "on"

#: Fan-out (`generate`, which is what Lane A and `ask` dispatch under) and
#: `agent-readonly` only. `agent-write` keeps the user's inherited config, with
#: the containment policies added to it. Write slots join once the ship gates are
#: green on a write slot.
HERMETIC_PROFILES = frozenset({PROFILE_GENERATE, PROFILE_AGENT_READONLY})

#: `tempfile.mkdtemp` prefix, so a leaked directory is sweepable by name.
HERMETIC_DIR_PREFIX = "multi-llm-opencode-"

#: The config home a previewed slot holds (:meth:`OpenCodeProvider.hermetic_preview`):
#: never a path anything is made at. The home is an environment value, which a
#: preview never composes.
PREVIEW_CONFIG_HOME = "<opencode config home: made at dispatch>"

#: Config-carrying variables an inherited environment may hold. Stripped while
#: hermetic — except the one this adapter emits itself, when it emits it.
CONFIG_ENV_NAMES = (
    "OPENCODE_CONFIG",
    "OPENCODE_CONFIG_CONTENT",
    "OPENCODE_CONFIG_DIR",
    "OPENCODE_CONFIG_PROJECT_DISABLE",
)

#: Closes the project layers the redirect does not reach.
PROJECT_CONFIG_ENV = "OPENCODE_DISABLE_PROJECT_CONFIG"

#: opencode's own home. A hermetic slot points it at its empty config home (see
#: the M4 notes above).
HOME_DIR_ENV = "OPENCODE_TEST_HOME"

# ─────────────────────────────────────────────────────────────────────────────
# The containment policies.
#
# 2.x allows a path outside the project by DEFAULT, for reads and for edits; 1.x
# asked, which under `run` meant no. `external_directory:* deny` is what keeps a
# dispatch inside its working directory, and a read-only one also gets
# `edit:* deny`. A denied call goes back to the model, which carries on. There is
# nothing for `.env`: 2.x asks before reading one and `run` rejects every `ask`.
#
# They are `policies` and not permission rules, because a rule can always be
# answered by a later one: the last match wins, an agent's rules follow the
# global ones, and a subagent runs on its OWN agent's rules, so a user's
# `agents.general` with `*: allow` let a read-only run's subagent write files. A
# policy is checked after every rule of every agent and never grants anything
# (all measured on 2.6.7). So no rule of the user's can widen a dispatch, and
# none is lost: an `allow` policy only lifts our own deny, and the user's rules
# then decide as they would have.
#
# What still outranks ours: opencode evaluates the content's policies first, so a
# `tool.use` allow in any config file (global, `OPENCODE_CONFIG`, the project's),
# a Console workspace or the managed system file lifts them. It is left in force
# and WARNed about once. A project's config is trusted as far as that anyway: its
# plugins are code that opencode runs. A hermetic slot reads none of those files
# but the managed one.
#
# WHAT THEY DO NOT COVER: `shell`. 2.x checks a command's working directory
# and its `cd` targets against `external_directory`, and no other argument.
# Measured on 2.6.7: `cd <outside> && cat x` is denied, while
# `cat <outside>/x`, `cp f <outside>` and `rm <outside>/f` all run. 1.x denied those.
# Nothing in opencode expresses the old check, so it is a documented limit.
#
# A hermetic slot carries them in its own `OPENCODE_CONFIG_CONTENT`. Any other
# keeps the user's config, so they are added to the inherited content
# (:func:`with_policies`), with the directories the user's own rules open lifted
# out of the deny (:func:`user_external_allows`).
# ─────────────────────────────────────────────────────────────────────────────

EXTERNAL_DIRECTORY = "external_directory"

#: The opencode agent each profile runs, whose rules (after the top-level ones)
#: say which outside directories the user opened. `generate` passes no
#: `--agent`, so it runs opencode's default agent, `build`.
AGENT_BY_PROFILE: Dict[str, str] = {
    PROFILE_AGENT_READONLY: READONLY_AGENT,
    PROFILE_GENERATE: WRITE_AGENT,
    PROFILE_AGENT_WRITE: WRITE_AGENT,
}


def _node_tmpdir(env: Mapping[str, str]) -> str:
    """The directory Node's ``os.tmpdir()`` returns for ``env`` (POSIX rule).

    ``TMPDIR``, then ``TMP``, then ``TEMP``, else the root ``tmp`` directory,
    with a trailing separator dropped — the order Node reads them in, which is
    not Python's ``tempfile`` order (and Node checks nothing for writability).
    """
    for name in ("TMPDIR", "TMP", "TEMP"):
        value = env.get(name)
        if value:
            stripped = value.rstrip("/\\")
            return stripped or value
    return os.path.join(os.sep, "tmp")


def _xdg_data_home(env: Mapping[str, str]) -> str:
    """``XDG_DATA_HOME``, else ``~/.local/share`` — what opencode's data dir
    (``<data>/opencode``) is rooted at. A hermetic slot passes it through."""
    value = env.get("XDG_DATA_HOME")
    if value:
        return value
    home = env.get("HOME") or os.path.expanduser("~")
    return os.path.join(home, ".local", "share")


def builtin_external_allows(env: Optional[Mapping[str, str]] = None) -> List[str]:
    """opencode's own directories, which our ``external_directory`` deny covers.

    * ``<tmp>/opencode/*`` — its scratch directory;
    * ``<data>/opencode/tool-output/*`` — where it stores a tool result too long
      for the reply, which the model is then told to read.

    ``env`` is the dispatch's (default this process's; every name read here
    passes the env allowlist and the hermetic delta unchanged).

    **Known limitation, not lifted:** a discovered skill's directory and a
    config reference's path are covered too, but which ones opencode discovers
    depends on the machine. A read under one returns a deny to the model.
    """
    source = os.environ if env is None else env
    return [
        os.path.join(_node_tmpdir(source), "opencode", "*"),
        os.path.join(_xdg_data_home(source), "opencode", "tool-output", "*"),
    ]


def _tool_policy(resource: str, effect: str) -> Dict[str, str]:
    return {"action": "tool.use", "resource": resource, "effect": effect}


def containment_policies(
    env: Optional[Mapping[str, str]] = None,
    user_allows: Sequence[str] = (),
    *,
    readonly: bool = False,
) -> List[Dict[str, str]]:
    """The policies of one dispatch, in opencode's order (last match wins).

    An ``allow`` here only lifts the deny before it, for opencode's own
    directories and for ``user_allows``; whether the path is then readable is
    still the rules' answer.
    """
    policies = [_tool_policy(f"{EXTERNAL_DIRECTORY}:*", "deny")]
    policies += [
        _tool_policy(f"{EXTERNAL_DIRECTORY}:{path}", "allow")
        for path in dict.fromkeys([*builtin_external_allows(env), *user_allows])
    ]
    if readonly:
        policies.append(_tool_policy("edit:*", "deny"))
    return policies


def _dump_config(document: Dict[str, Any]) -> str:
    """The one serializer for an emitted ``OPENCODE_CONFIG_CONTENT``.

    Insertion order is kept: a 1.x-shaped ``permission`` map in an inherited
    document is an ordered rule list, and sorting it would change its meaning.
    """
    return json.dumps(document)


_CONFIG_HOME_LOCK = threading.RLock()
_CONFIG_HOME: Optional[str] = None
#: How many dispatch contexts are currently inside the shared directory. One
#: directory per *process*, shared by every concurrent slot (no slot writes
#: per-slot state there), removed when the last slot leaves.
_CONFIG_HOME_USERS = 0
#: The process that made :data:`_CONFIG_HOME`. A forked child neither reuses
#: nor removes its parent's directory (``fx`` keeps the same guard).
_CONFIG_HOME_PID: Optional[int] = None
_ATEXIT_REGISTERED = False

#: The active dispatch's hermetic state, or ``None``. A ``ContextVar`` rather
#: than a plain global because it must be per-thread AND per-asyncio-task: Lane A
#: fans out concurrently, and a slot must never see another slot's env.
#:
#: The env delta and the removals both read it, so the redirect and the strip
#: are rendered from one piece of state and cannot drift apart. Outside a
#: dispatch context the adapter renders neither.
_ACTIVE: contextvars.ContextVar[Optional[Dict[str, Any]]] = (
    contextvars.ContextVar("multi_llm_opencode_hermetic", default=None)
)

_WARNED_LOCK = threading.Lock()
_WARNED: set = process_cache("utils.providers.opencode._WARNED", set, lock=_WARNED_LOCK)


def _warn_once(key: str, message: str) -> None:
    # Check-and-add under a lock: the write scheduler dispatches disjoint
    # batches on threads, so concurrent first callers must not all print.
    with _WARNED_LOCK:
        if key in _WARNED:
            return
        _WARNED.add(key)
    print(message, file=sys.stderr)


def hermetic_policy(anchor: Optional[str] = None) -> str:
    """Resolve ``providers.opencode.hermetic`` (default :data:`HERMETIC_DEFAULT`).

    An unrecognized value warns once naming the key and falls back to the
    default: this is read on every dispatch, far from any parser, and raising
    out of the middle of a fan-out over a typo would be worse than the typo.
    """
    value = _provider_block("opencode", anchor).get("hermetic")
    if value is None:
        return HERMETIC_DEFAULT
    if isinstance(value, bool):
        # YAML 1.1 resolves a bare `on`/`off` to a boolean, and a user who wrote
        # the documented word should get the documented behaviour rather than a
        # warning about their own YAML loader.
        return "on" if value else "off"
    candidate = str(value).strip().lower()
    if candidate in HERMETIC_POLICIES:
        return candidate
    _warn_once(
        f"hermetic:{candidate}",
        f"multi-llm config warning: ignoring providers.opencode.hermetic="
        f"{value!r} (expected one of {', '.join(HERMETIC_POLICIES)}); using "
        f"{HERMETIC_DEFAULT}",
    )
    return HERMETIC_DEFAULT


def hermetic_enabled(profile: str, anchor: Optional[str] = None) -> bool:
    """Whether this profile runs hermetically under the resolved policy."""
    if hermetic_policy(anchor) == "off":
        return False
    return profile in HERMETIC_PROFILES


def _register_sweep() -> None:
    global _ATEXIT_REGISTERED
    if _ATEXIT_REGISTERED:
        return
    atexit.register(sweep_config_home)
    _ATEXIT_REGISTERED = True


def acquire_config_home() -> str:
    """The process-scoped 0700 config home, created on first use.

    One directory per orchestrator process, **shared** by every concurrent
    opencode slot: it exists only so opencode's config loader finds nothing of
    the user's, no slot keeps state in it, and a per-slot directory would
    multiply `mkdtemp` calls and cleanup races for zero isolation.
    """
    global _CONFIG_HOME, _CONFIG_HOME_USERS, _CONFIG_HOME_PID
    with _CONFIG_HOME_LOCK:
        if _CONFIG_HOME_PID != os.getpid():
            _CONFIG_HOME, _CONFIG_HOME_USERS = None, 0
            _CONFIG_HOME_PID = os.getpid()
        if _CONFIG_HOME is None or not os.path.isdir(_CONFIG_HOME):
            _CONFIG_HOME = tempfile.mkdtemp(prefix=HERMETIC_DIR_PREFIX)
            os.chmod(_CONFIG_HOME, 0o700)
            _register_sweep()
        _CONFIG_HOME_USERS += 1
        return _CONFIG_HOME


def release_config_home() -> None:
    """Drop one user of the shared directory; remove it when the last leaves."""
    global _CONFIG_HOME_USERS
    with _CONFIG_HOME_LOCK:
        _CONFIG_HOME_USERS = max(0, _CONFIG_HOME_USERS - 1)
        if _CONFIG_HOME_USERS == 0:
            sweep_config_home()


def sweep_config_home() -> None:
    """Remove the directory this process created. Idempotent, never raises.

    **Never removes a directory this process did not create** — a user-supplied
    ``XDG_CONFIG_HOME`` is overridden for opencode slots and never deleted, and a
    forked child forgets its parent's directory instead of removing it. It is
    `rmtree`, not `rmdir`, because opencode seeds a stub config file there
    (measured on 1.x); a leak costs one inode and is sweepable by prefix under
    ``TMPDIR``.
    """
    global _CONFIG_HOME, _CONFIG_HOME_USERS
    with _CONFIG_HOME_LOCK:
        path, _CONFIG_HOME, _CONFIG_HOME_USERS = _CONFIG_HOME, None, 0
        owned = _CONFIG_HOME_PID == os.getpid()
    if not path or not owned:
        return
    shutil.rmtree(path, ignore_errors=True)


#: One bare ``provider/model`` slug, the whole line: no whitespace, at least
#: one ``/``, nothing that could be a log field or a decoration.
_MODEL_SLUG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*/[^\s]+$")

#: A ``--print-logs`` line, which is what a listing must NOT open with.
_LOG_LINE = re.compile(r"^\s*(?:timestamp|level|service)=", re.IGNORECASE)


def _list_models(
    argv: List[str], env: Dict[str, str]
) -> Optional["subprocess.CompletedProcess"]:
    """Run the listing subcommand with the executor's own probe pins (D3 step 4).

    Mirrors ``runner_preflight._run_probe`` exactly — ``timeout=30``,
    ``stdin=DEVNULL``, captured text streams, ``None`` on any ``OSError`` /
    ``SubprocessError`` — because that ceiling is the one that matters: a
    ``subprocess.TimeoutExpired`` **is** a ``SubprocessError``, so a listing
    that hangs is killed at 30 s and read as *unknown*, which blocks nothing.
    It takes ``env`` because the listing must be read under the dispatch's own
    hermetic delta, which the executor's probe has no channel for.
    """
    launcher: List[str] = [argv[0]]
    # Imported here: `llm_client` loads the adapters, this one included.
    from ..llm_client import _resolve_executable
    try:
        launcher, _ = _resolve_executable(argv[0])
        launcher = list(launcher)
    except Exception:  # noqa: BLE001 - fall back to the bare name
        launcher = [argv[0]]
    try:
        return subprocess.run(
            [*launcher, *argv[1:]],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            stdin=subprocess.DEVNULL,
            env=env,
        )
    except (OSError, subprocess.SubprocessError):
        return None


def _parse_model_listing(text: str) -> Optional[FrozenSet[str]]:
    """The slugs of one ``opencode models`` stdout, or ``None`` if it is not one.

    ``None`` — "this is not a listing" — for an empty stream, a stream that
    opens with a log line, or one whose non-blank lines are mostly not
    ``provider/model`` shaped. A parsed listing is never empty by construction.
    """
    lines = [line.strip() for line in (text or "").splitlines()]
    lines = [line for line in lines if line]
    if not lines or _LOG_LINE.match(lines[0]):
        return None
    slugs = [line for line in lines if _MODEL_SLUG.match(line)]
    if not slugs or len(slugs) * 2 < len(lines):
        return None
    return frozenset(slugs)


class _UnreconstructibleProvider(Exception):
    """A slot's provider exists only in the config the redirect replaces."""


def _defines_an_implementation(block: Dict[str, Any]) -> bool:
    """True when a provider block supplies the provider *itself*.

    Deliberately narrow, because this is the only predicate that can produce a
    refusal and an over-broad one would refuse a working setup. Two shapes
    qualify, and they are the two that cannot be reconstructed once the user's
    config is out of reach: an SDK package, or a base URL pointing the provider
    at a server multi-llm has never heard of. Both spellings are read, since 2.x
    accepts both: ``package`` / ``settings.baseURL``, and 1.x's ``npm`` /
    ``api`` / ``options.baseURL``.

    Everything else is an *override* of a provider opencode already has, and an
    override still resolves after the redirect; it merely loses the override. In
    particular a user who adds a model to a built-in provider is not declaring a
    new provider, and refusing them would be exactly the over-refusal this
    design forbids.
    """
    if block.get("package") or block.get("npm") or block.get("api"):
        return True
    for key in ("settings", "options"):
        section = block.get(key)
        if isinstance(section, dict) and section.get("baseURL"):
            return True
    return False


def _provider_blocks(document: Mapping[str, Any]) -> Dict[str, Any]:
    """A config document's providers, whichever spelling declares them."""
    merged: Dict[str, Any] = {}
    for key in ("provider", "providers"):
        value = document.get(key)
        if isinstance(value, dict):
            merged.update(value)
    return merged


def _user_config_paths() -> List[str]:
    """The user's own opencode config files, read from the *inherited* env.

    This runs before the redirect is applied to a child, so ``XDG_CONFIG_HOME``
    here is still the user's. ``OPENCODE_CONFIG`` (an explicit file path) is
    honoured because opencode honours it. 2.x does not read 1.x's global
    ``config.json`` (measured on 2.6.7).
    """
    paths: List[str] = []
    explicit = os.environ.get("OPENCODE_CONFIG")
    if explicit:
        paths.append(os.path.expanduser(explicit))
    home = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
        os.path.expanduser("~"), ".config"
    )
    for name in ("opencode.jsonc", "opencode.json"):
        paths.append(os.path.join(home, "opencode", name))
    return paths


# ─────────────────────────────────────────────────────────────────────────────
# The resolved config, read through `opencode api GET /api/config`.
#
# `auth list` is structurally blind to a provider declared only in config, and a
# Python read of the config files would have to re-implement opencode's layering:
# json *and* jsonc, the project walk, `OPENCODE_CONFIG*`, `{env:}` and `{file:}`
# substitution. This route returns every layer in force, lowest precedence
# first, each translated to the 2.x shape with its references substituted, from
# a private server that sees the dispatch's own environment. (`opencode debug
# config`, which 1.x offered for this, talks to the shared service on 2.x and
# prints only where the layers are.)
#
# It **prints secrets in plaintext** (an inline `apiKey`, a substituted `{env:}`
# value). The stdout is reduced in memory, inside :func:`_read_config`, to
# booleans and rule lists, and the raw text never leaves that function — not in
# a return value, not in a log line, not in an exception message. A reference
# that does not resolve reads as `""`, so "declares a key" here means a key the
# child really has.
# ─────────────────────────────────────────────────────────────────────────────

#: An operation's shape is not a contract this repo owns, so every failure reads
#: as "unknown" and keeps the caller's pre-existing verdict.
CONFIG_READ_ARGV: Tuple[str, ...] = (
    "opencode", "api", STANDALONE_FLAG, "GET", "/api/config",
)

#: The executor's probe ceiling (`runner_preflight._run_probe`), unchanged.
CONFIG_READ_TIMEOUT_S = 30.0

#: The three permission effects opencode accepts.
PERMISSION_EFFECTS = ("allow", "deny", "ask")

#: Where a rule list was read: the top-level `permissions`, or an agent's.
EXTERNAL_DIR_TOP = "top"
EXTERNAL_DIR_LAYERS: Tuple[str, ...] = (EXTERNAL_DIR_TOP, READONLY_AGENT, WRITE_AGENT)


class ProviderDecl(NamedTuple):
    """One provider, reduced to what the auth verdict reads.

    ``custom`` is :func:`_defines_an_implementation`; ``has_key`` is a
    non-empty ``apiKey`` after opencode's own substitution. Never the key.
    """

    custom: bool
    has_key: bool


class DeclaredConfig(NamedTuple):
    """What :func:`_read_config` keeps of the layers.

    ``external_directory`` holds, per :data:`EXTERNAL_DIR_LAYERS` name, the
    ``(resource, effect)`` pairs of every document in precedence order. Path
    globs, not secrets.
    """

    providers: Dict[str, ProviderDecl]
    external_directory: Dict[str, Tuple[Tuple[str, str], ...]]
    #: The actions we deny (`external_directory`, `edit`) for which a layer has a
    #: policy that lifts the deny (:func:`_lifted_actions`).
    lifted: FrozenSet[str] = frozenset()


def _opencode_launcher(binary: str) -> List[str]:
    """``binary`` resolved the way ``_list_models`` and the executor resolve it."""
    # Imported here: `llm_client` loads the adapters, this one included.
    from ..llm_client import _resolve_executable
    try:
        launcher, _ = _resolve_executable(binary)
        return list(launcher)
    except Exception:  # noqa: BLE001 - fall back to the bare name
        return [binary]


def _spawn_config_read(
    argv: List[str],
    env: Optional[Mapping[str, str]],
    cwd: Optional[str],
    timeout: float,
) -> Optional["subprocess.CompletedProcess"]:
    """Run the config read with the executor's probe pins, or ``None``.

    ``stdin=DEVNULL``, captured text, a hard timeout, and ``None`` on any
    ``OSError``/``SubprocessError`` (a ``TimeoutExpired`` is one). ``env`` of
    ``None`` inherits this process's environment. The one seam tests patch.
    """
    try:
        return subprocess.run(
            [*_opencode_launcher(argv[0]), *argv[1:]],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            stdin=subprocess.DEVNULL,
            env=dict(env) if env is not None else None,
            cwd=cwd,
        )
    except (OSError, subprocess.SubprocessError):
        return None


def _external_rules(permissions: Any) -> List[Tuple[str, str]]:
    """The pairs of one ``permissions`` list that decide ``external_directory``.

    In order, a wildcard action that covers it included. A rule that is not well
    formed is skipped, as opencode skips it.
    """
    rules: List[Tuple[str, str]] = []
    for rule in permissions if isinstance(permissions, list) else ():
        action = rule.get("action") if isinstance(rule, dict) else None
        if not isinstance(action, str) or not fnmatch.fnmatchcase(
            EXTERNAL_DIRECTORY, action.replace("[", "[[]")
        ):
            continue
        resource, effect = rule.get("resource"), rule.get("effect")
        if isinstance(resource, str) and effect in PERMISSION_EFFECTS:
            rules.append((resource, effect))
    return rules


def _lifted_actions(info: Mapping[str, Any]) -> FrozenSet[str]:
    """Which of our denies a ``tool.use`` allow in this document would lift.

    A resource is ``<action>:<value>``, and a wildcard may stand in either half
    (``external_dir*``). One that names a directory is not counted for
    ``external_directory``: it opens that directory, as a rule of the user's
    does. The route prints the older ``experimental.policies`` as ``policies``.
    """
    policies = info.get("policies")
    lifted = set()
    for item in policies if isinstance(policies, list) else ():
        if not isinstance(item, dict) or (item.get("action"), item.get("effect")) != (
            "tool.use", "allow"
        ):
            continue
        resource = str(item.get("resource", ""))
        literal = re.split(r"[*?]", resource, maxsplit=1)[0]
        for action in (EXTERNAL_DIRECTORY, "edit"):
            prefix = f"{action}:"
            if resource.startswith(prefix):
                if action == "edit" or _is_unrestricted(resource[len(prefix):]):
                    lifted.add(action)
            elif literal != resource and prefix.startswith(literal):
                lifted.add(action)
    return frozenset(lifted)


def _reduce_config_layers(text: str) -> Optional[DeclaredConfig]:
    """The route's stdout → :class:`DeclaredConfig`, or ``None``.

    ``None`` for anything that is not one JSON array. The parse error is caught
    **without** its message: a ``JSONDecodeError`` quotes the document it failed
    on, and this document carries plaintext keys.
    """
    try:
        layers = json.loads(text or "")
    except (ValueError, RecursionError):
        return None
    if not isinstance(layers, list):
        return None
    custom: Dict[str, bool] = {}
    has_key: Dict[str, bool] = {}
    external: Dict[str, List[Tuple[str, str]]] = {n: [] for n in EXTERNAL_DIR_LAYERS}
    lifted: FrozenSet[str] = frozenset()
    for layer in layers:
        info = layer.get("info") if isinstance(layer, dict) else None
        if not isinstance(info, dict):
            continue  # a directory entry, which carries no document
        for provider_id, block in _provider_blocks(info).items():
            if not isinstance(block, dict):
                continue
            custom[provider_id] = (
                custom.get(provider_id, False) or _defines_an_implementation(block)
            )
            has_key.setdefault(provider_id, False)
            settings = block.get("settings")
            if isinstance(settings, dict) and "apiKey" in settings:
                key = settings["apiKey"]
                has_key[provider_id] = isinstance(key, str) and bool(key.strip())
        lifted |= _lifted_actions(info)
        external[EXTERNAL_DIR_TOP] += _external_rules(info.get("permissions"))
        agents = info.get("agents")
        for name in (READONLY_AGENT, WRITE_AGENT):
            agent = agents.get(name) if isinstance(agents, dict) else None
            if isinstance(agent, dict):
                external[name] += _external_rules(agent.get("permissions"))
    return DeclaredConfig(
        providers={
            provider_id: ProviderDecl(is_custom, has_key[provider_id])
            for provider_id, is_custom in custom.items()
        },
        external_directory={name: tuple(rules) for name, rules in external.items()},
        lifted=lifted,
    )


def _read_config(
    env: Optional[Mapping[str, str]],
    cwd: Optional[str],
    *,
    timeout: Optional[float] = None,
) -> Optional[DeclaredConfig]:
    """Read the layers in force for ``env`` and ``cwd``, reduced in memory.

    ``env=None`` inherits this process's environment. ``timeout`` is what is
    left of a caller's deadline: it replaces the 30 s ceiling with
    ``min(30, timeout)``, and at ``<= 0`` nothing is spawned.

    ``None`` on **any** failure — spawn error, timeout, non-zero exit, a body
    that is not the list — which every caller reads as "unknown" and which
    therefore keeps that caller's pre-existing verdict: a config-read problem
    can never turn a refusal into a pass.
    """
    if timeout is None:
        budget = CONFIG_READ_TIMEOUT_S
    else:
        if timeout <= 0:
            return None
        budget = min(CONFIG_READ_TIMEOUT_S, float(timeout))
    if timeout is None:
        # Not under a caller's deadline: making a database can take longer.
        ensure_database(env)
    try:
        completed = _spawn_config_read(list(CONFIG_READ_ARGV), env, cwd, budget)
    except (OSError, ValueError, TypeError, subprocess.SubprocessError):
        # `_spawn_config_read` already maps OSError/SubprocessError to None;
        # this only covers a bad env/cwd value. Deliberately narrow: a test
        # tripwire raising AssertionError must surface, not read as a failure.
        return None
    if completed is None or completed.returncode != 0:
        return None
    return _reduce_config_layers(completed.stdout or "")


_USER_CONFIG_LOCK = threading.Lock()
_USER_CONFIG_MEMO: Dict[str, Optional[DeclaredConfig]] = process_cache(
    "utils.providers.opencode._USER_CONFIG_MEMO", lock=_USER_CONFIG_LOCK
)


def _user_config_memo_key(cwd: Optional[str]) -> str:
    """The memo key: the variables that change what the user's resolved config
    is, plus ``cwd`` (the project layer). Hashed, because an inherited
    ``OPENCODE_CONFIG_CONTENT`` may hold a key. Literal reads, one per name, so
    the packaging's environment-read walk can resolve each."""

    try:
        where = os.path.abspath(cwd or os.getcwd())
    except OSError:
        where = ""
    material = json.dumps([
        os.environ.get("HOME"),
        os.environ.get("XDG_CONFIG_HOME"),
        os.environ.get("OPENCODE_CONFIG"),
        os.environ.get("OPENCODE_CONFIG_DIR"),
        os.environ.get("OPENCODE_CONFIG_CONTENT"),
        os.environ.get("OPENCODE_DISABLE_PROJECT_CONFIG"),
        os.environ.get("OPENCODE_CONFIG_PROJECT_DISABLE"),
        where,
    ])
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def read_user_declared_config(
    *, cwd: Optional[str] = None, timeout: Optional[float] = None
) -> Optional[DeclaredConfig]:
    """The **user's own** resolved config: the layers with no hermetic delta.

    What "the user's config" means to :func:`_user_defines_provider` (T8.5),
    to ``doctor``'s ``config-only`` leg (T8.6) and to the directories a
    non-hermetic slot leaves open (T4.7): this process's inherited environment,
    ``cwd`` for the project layer (``None`` = this process's).

    Memoised per process, keyed on the config-locating variables and ``cwd``:
    the spawn costs ~0.5 s and prints secrets, so it must not run per dispatch.
    Concurrent first callers share one read (the fill runs under a lock). A
    failed read is cached too. A read bounded by an explicit ``timeout`` (a
    caller's shrinking deadline) is served from the memo when there is one and
    is never itself cached, so a budget-starved miss cannot poison a later
    unbounded read. A mid-run edit of ``opencode.json`` stays unseen for the
    rest of the process; that is accepted.
    """
    key = _user_config_memo_key(cwd)
    with _USER_CONFIG_LOCK:
        if key in _USER_CONFIG_MEMO:
            return _USER_CONFIG_MEMO[key]
        result = _read_config(None, cwd, timeout=timeout)
        if timeout is None:
            _USER_CONFIG_MEMO[key] = result
        return result


# ─────────────────────────────────────────────────────────────────────────────
# T4.7 — the policies beside the user's own config.
# ─────────────────────────────────────────────────────────────────────────────


def _is_unrestricted(pattern: str) -> bool:
    """Whether a path pattern names no directory at all (``*``, ``/**``, ``?*``,
    ``**/*``, ``C:\\*``): lifting the deny for one would lift it for every path,
    or for every path of a drive."""
    rest = pattern.strip("*?/\\ ")
    return not rest or re.fullmatch(r"[A-Za-z]?:", rest) is not None


def user_external_allows(
    declared: Optional[DeclaredConfig], agent: str
) -> List[str]:
    """The outside directories the user's own rules open for ``agent``.

    Every ``external_directory`` allow at the top level or on the agent, whatever
    follows it: the user's rules are still evaluated, so a later deny of theirs
    holds. A pattern that names no directory is left out, with one WARN.
    ``~`` and ``$HOME`` are expanded, as opencode expands them in a rule.
    ``declared`` of ``None`` (the read failed) opens nothing, with one WARN.
    Rules an agent's own Markdown file sets are not in the layers the route
    prints, so they open nothing either.
    """
    if declared is None:
        _warn_once(
            "external-rules-unread",
            "multi-llm warning: opencode's resolved config could not be read "
            f"(`{' '.join(CONFIG_READ_ARGV)}` failed), so directories outside the "
            "project that your own external_directory rules allow stay closed on "
            "this run.",
        )
        return []
    if EXTERNAL_DIRECTORY in declared.lifted or (
        agent == READONLY_AGENT and "edit" in declared.lifted
    ):
        _warn_once(
            "user-policy-lifts",
            "multi-llm warning: an opencode config file in force has a `tool.use` "
            "policy that allows tools broadly. Policies in your global, "
            "OPENCODE_CONFIG or project config outrank multi-llm's, so it may let "
            "this dispatch read or edit files multi-llm closes to it.",
        )
    allows: List[str] = []
    for layer in (EXTERNAL_DIR_TOP, agent):
        for pattern, effect in declared.external_directory.get(layer, ()):
            if effect != "allow":
                continue
            if _is_unrestricted(pattern):
                _warn_once(
                    "external-rules-catch-all",
                    "multi-llm warning: your opencode config allows every external "
                    "directory (a catch-all external_directory allow); multi-llm "
                    "keeps this dispatch inside the project anyway. Allow specific "
                    "directories to open them.",
                )
                continue
            for prefix in ("~", "$HOME"):
                if pattern == prefix or pattern.startswith(prefix + "/"):
                    pattern = os.path.expanduser("~") + pattern[len(prefix):]
            allows.append(pattern)
    return allows


def _parse_inherited_content(value: Optional[str]) -> Tuple[Optional[Dict[str, Any]], str]:
    """``(document, "")`` or ``(None, <failure kind>)``; ``({}, "")`` when unset.

    The failure kind is a fixed phrase. The value's bytes are never quoted —
    an inherited ``OPENCODE_CONFIG_CONTENT`` can carry an inline ``apiKey`` —
    and neither is a ``JSONDecodeError``'s message, which quotes the document.
    """
    if value is None or not value.strip():
        return {}, ""
    try:
        document = json.loads(strip_jsonc(value))
    except (ValueError, RecursionError):
        return None, "it is not valid JSON"
    if not isinstance(document, dict):
        return None, "it is not a JSON object"
    return document, ""


def with_policies(
    inherited: Optional[str], policies: Sequence[Mapping[str, str]]
) -> str:
    """The inherited ``OPENCODE_CONFIG_CONTENT`` with ``policies`` added last.

    Every other key is the user's own, untouched, comments aside (opencode reads
    the variable as JSONC). A value that is no JSON object is left out, with one
    WARN naming the variable and the failure kind only: opencode ignores one too
    (measured on 2.6.7), and passing it through would drop the policies.
    """
    document, failure = _parse_inherited_content(inherited)
    if document is None:
        _warn_once(
            "inherited-content-unparseable",
            f"multi-llm warning: the inherited OPENCODE_CONFIG_CONTENT is ignored "
            f"because {failure}.",
        )
        document = {}
    document.setdefault("$schema", "https://opencode.ai/config.json")
    own = document.get("policies")
    document["policies"] = [*(own if isinstance(own, list) else []), *policies]
    return _dump_config(document)


#: Project-layer config names opencode picks up while walking up from ``cwd``.
_PROJECT_CONFIG_NAMES = (
    "opencode.json",
    "opencode.jsonc",
    os.path.join(".opencode", "opencode.json"),
    os.path.join(".opencode", "opencode.jsonc"),
)


def _user_config_files_conclusive() -> bool:
    """True when :func:`_user_defines_provider_from_files` sees every layer.

    The file read is exact only for the plain case: no ``OPENCODE_CONFIG*``
    variable (an explicit file, dir or inline content opencode layers in), no
    global ``opencode.jsonc`` (``json.load`` cannot read a commented one), every
    global ``opencode.json`` that exists parses as JSON, and no project config on
    the walk up from this process's ``cwd`` (unless opencode is told to skip that
    layer). Anything else is inconclusive and needs opencode's own read.
    """
    # Literal reads, one per name, so the packaging's env-read walk resolves each.
    if (
        os.environ.get("OPENCODE_CONFIG")
        or os.environ.get("OPENCODE_CONFIG_DIR")
        or os.environ.get("OPENCODE_CONFIG_CONTENT")
    ):
        return False
    home = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
        os.path.expanduser("~"), ".config"
    )
    base = os.path.join(home, "opencode")
    if os.path.exists(os.path.join(base, "opencode.jsonc")):
        return False
    plain = os.path.join(base, "opencode.json")
    if os.path.exists(plain):
        try:
            with open(plain, "r", encoding="utf-8") as handle:
                json.load(handle)
        except (OSError, ValueError, RecursionError):
            return False
    # opencode asks the first of the two that is set, and reads `1` and `true`.
    disabled = os.environ.get("OPENCODE_CONFIG_PROJECT_DISABLE")
    if disabled is None:
        disabled = os.environ.get("OPENCODE_DISABLE_PROJECT_CONFIG")
    if disabled is not None and disabled.lower() in ("1", "true"):
        return True
    try:
        where = os.path.abspath(os.getcwd())
    except OSError:
        return False
    while True:
        for name in _PROJECT_CONFIG_NAMES:
            if os.path.exists(os.path.join(where, name)):
                return False
        parent = os.path.dirname(where)
        if parent == where:
            return True
        where = parent


def _user_defines_provider(prefix: str) -> bool:
    """True when the user's own opencode config *defines* this provider.

    When the config files alone answer it (:func:`_user_config_files_conclusive`:
    only a plain global ``opencode.json``, no ``OPENCODE_CONFIG*``, no project
    config), the answer is the file read and **nothing is spawned** — this is
    reached by the structural leg, Lane A ``generate`` slots and the
    ``--dry-run-subagents`` renderer, none of which should pay for a spawn.

    Otherwise opencode reads it (:func:`read_user_declared_config`, T8.5),
    which parses a commented ``opencode.jsonc`` and every other layer exactly as
    a dispatch does.

    When that read fails (no binary, a timeout, a shape it cannot reduce), the
    answer falls back to the previous file read, :func:`_user_defines_provider_from_files`
    — so a reader failure never changes today's verdict, and an unreadable or
    unparseable config still answers ``False`` (dispatch, don't refuse).
    """
    if _user_config_files_conclusive():
        return _user_defines_provider_from_files(prefix)
    declared = read_user_declared_config()
    if declared is not None:
        decl = declared.providers.get(prefix)
        return bool(decl is not None and decl.custom)
    return _user_defines_provider_from_files(prefix)


def _user_defines_provider_from_files(prefix: str) -> bool:
    """The file-based fallback of :func:`_user_defines_provider`.

    Deliberately narrow. An unreadable or unparseable config answers ``False``
    (dispatch, don't refuse) — a config problem may never become a refusal, the
    same rule the structural model check follows. So does a block that only
    overrides a provider opencode already has: see
    :func:`_defines_an_implementation`.
    """
    for path in _user_config_paths():
        try:
            with open(path, "r", encoding="utf-8") as handle:
                document = json.load(handle)
        except (OSError, ValueError):
            continue
        if not isinstance(document, dict):
            continue
        block = _provider_blocks(document).get(prefix)
        if isinstance(block, dict) and _defines_an_implementation(block):
            return True
    return False


# ─────────────────────────────────────────────────────────────────────────────
# The first database.
# ─────────────────────────────────────────────────────────────────────────────

#: How long a dispatch waits for another process to finish making the database.
DATABASE_WAIT_S = 30.0
#: How soon it asks for the lock again.
DATABASE_POLL_S = 0.01


def database_path(env: Mapping[str, str]) -> Optional[str]:
    """opencode's database under ``env``, or ``None`` when it keeps none on disk.

    ``OPENCODE_DB`` overrides it; a relative value resolves under the data
    directory (its CLI docs).
    """
    data = os.path.join(_xdg_data_home(env), "opencode")
    override = env.get("OPENCODE_DB")
    if override == ":memory:":
        return None
    return os.path.join(data, override or "opencode.db")


def ensure_database(env: Optional[Mapping[str, str]] = None) -> None:
    """Have one private server make a missing database before others race to.

    Called before everything here that starts a server: the auth probe, the
    config and catalog reads, a dispatch. The lock is a file beside the database,
    so two processes that start together are covered too, and it is also what says
    "still being made": the database file appears before its tables do. So a
    caller that finds the lock file waits for whoever holds it, and one that
    finds a database and no lock file, one opencode made by itself, returns at
    once. The lock file stays, so later callers take it in turn: each holds it for
    under a millisecond, which is why a refused one asks again soon. Best effort: any
    failure leaves the caller to find out for itself, exactly as without this.
    """
    # Imported here: `process_control` is not needed to describe an argv.
    from .. import process_control

    source = os.environ if env is None else env
    path = database_path(source)
    if path is None:
        return
    lock_path = path + ".multi-llm.lock"
    if os.path.exists(path) and not os.path.exists(lock_path):
        return
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        lock = process_control.PhaseLock(lock_path)
        deadline = time.monotonic() + DATABASE_WAIT_S
        while True:
            try:
                lock.acquire()
                break
            except process_control.LockUnavailable:
                if time.monotonic() >= deadline:
                    return
                time.sleep(DATABASE_POLL_S)
        try:
            if not os.path.exists(path):
                _spawn_config_read(
                    list(CONFIG_READ_ARGV), source, None, DATABASE_WAIT_S
                )
        finally:
            lock.release()
    except Exception:  # noqa: BLE001 - preparation may never refuse a dispatch
        return


def reset_hermetic_state() -> None:
    """Forget the user-config read and the warn-once set (tests only)."""
    with _WARNED_LOCK:
        _WARNED.clear()
    with _USER_CONFIG_LOCK:
        _USER_CONFIG_MEMO.clear()


def _is_word(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


class _OpenCodeText(NamedTuple):
    """What :meth:`OpenCodeProvider._scan_text_parts` collected."""

    #: Every text part's text, in stream order (``parse_output``'s input).
    parts: List[str]
    #: The text parts of the last assistant message, in order (salvage's).
    last_message: List[str]
    #: Whether any line was one of ``OpenCodeProvider._EVENT_TYPES``.
    saw_event: bool


class OpenCodeProvider(LLMProvider):
    """Provider for OpenCode CLI tool.

    OpenCode outputs NDJSON (newline-delimited JSON) events when using
    --format json. The top-level event types are ``step_start``,
    ``step_finish``, ``tool_use``, ``text``, ``reasoning`` (only with
    ``--thinking``, which this adapter never passes), ``retry`` (a provider
    request that failed and will be re-sent), ``background_wait`` (``run``
    waiting for subagents it started) and ``error``. Each carries a
    ``part`` object except the last three.
    The actual LLM response is in the "text" events' part.text field.

    Model strings support an optional ``model[:effort]`` suffix (e.g.
    ``openai/gpt-5.5:high``), translated to opencode's own
    ``provider/model#variant``. Valid efforts are listed in REASONING_EFFORTS;
    anything else passes through verbatim as the model name.
    """

    # `opencode run` reads the message from stdin when no message argument is
    # given, so this adapter has a real non-argv transport (D2d). The fan-out
    # default stays "argv"; materialized prompts use stdin.
    supported_prompt_transports = ("argv", "stdin")

    # Subagent-runner declarations (D3e/D3j/D3m).
    agent_profiles = (PROFILE_GENERATE, PROFILE_AGENT_READONLY, PROFILE_AGENT_WRITE)
    supports_file_edits = True
    supports_workspace_reads = True
    usage_support = USAGE_FULL
    # Lists the credentials opencode has stored or finds in the environment: no
    # model call, no session, so it is the cheap non-generating probe the
    # once-per-run auth preflight needs (D3c). `--standalone` because the shared
    # service would answer for ITS environment, not the dispatch's. It is blind
    # to a provider declared only in config, so on its `False` the preflight asks
    # `config_credential_source`, which reads the dispatch's own resolved config.
    auth_check = ("opencode", "auth", "list", STANDALONE_FLAG, "--format", "json")
    login_cmd = "opencode auth login"
    #: D3 step 2 — the model tokens opencode serves with NO credential present,
    #: declared rather than sniffed and measured before being written down.
    #: `opencode/big-pickle`: probed 2026-12-22 on opencode 2.6.7 from scratch
    #: HOME and XDG directories with no provider key in the environment: `run
    #: --standalone --format json --model opencode/big-pickle "Reply with the
    #: single word OK."` exited 0 with the text `OK` in a few
    #: seconds. `openrouter/*`, `openai/*` and `google/*` stay OUT: each needs a
    #: stored or environment credential and the auth leg must keep refusing
    #: them. Zen's catalog is server-side and `opencode/sonnet` vanished from
    #: it once already, so re-probe this on each opencode bump and drop the
    #: entry the day the probe stops answering (see hosts/capabilities.yaml).
    credential_free_models = frozenset({"opencode/big-pickle"})
    version_cmd = ("opencode", "--version")
    # `run`'s own options, never the top-level command's.
    help_argv = ("run", "--help")
    # SUPPORT POLICY: the newest opencode release is the only one
    # supported, so the floor and the release the parser fixtures were captured
    # from are one version, always. Below it the executor refuses (exit 3,
    # naming `upgrade_hint`); above it — a release newer than this commit —
    # one line warns that stream parsing is best-effort until the next bump.
    # Every other pin of that version (`engines.opencode`, the container's
    # `opencode-ai` pin, lockfile and cli-versions.lock row, the mock's
    # `--version`) follows it, and `tests/test_opencode_version_pins.py` fails
    # the build on any one that does not. A bump is one command,
    # `make opencode-bump VERSION=<x.y.z>`: it moves every pin and re-captures
    # the fixtures offline on that release (`tests/fixtures/opencode/capture/`,
    # `auth_list.<v>.json`, `config_layers.<v>.json`), and the tests then grade
    # the parser on the new captures. `make opencode-latest-check` says when
    # npm has a newer release than this one.
    min_version = "2.6.7"
    verified_version = "2.6.7"
    #: What the below-floor refusal tells the user to run (never executed). A
    #: 1.x install needs `--major` to cross to 2.x, and 2.x refuses that flag.
    upgrade_hint = "opencode upgrade {version}, or from 1.x: opencode upgrade --major"

    # Per-adapter pattern overrides, EXTENDING the base sets (never replacing
    # them). These are opencode's own `error.type` values, captured in
    # `tests/fixtures/opencode/capture/`: the message beside them is the
    # upstream's and varies per provider, the type does not. The haystack they
    # see is **vendor-only** (`vendor_text` below).
    auth_error_patterns = LLMProvider.auth_error_patterns + ("provider.auth",)
    rate_limit_patterns = LLMProvider.rate_limit_patterns + (
        "provider.rate-limit",
        "provider.quota",
    )

    #: opencode's sentences for a model reference it cannot resolve, all printed
    #: before any request: an id no provider lists (a built-in provider with no
    #: credential lists none), a variant the model does not declare, a malformed
    #: reference. Matched on an ``error`` event's message only.
    _UNRESOLVED_MODEL = re.compile(
        r"^(?:Model unavailable|Variant unavailable for|Invalid model reference)\b"
    )

    #: :attr:`~.base.LLMProvider.EXIT0_CLASSIFIABLE`, reviewed: opencode's
    #: :meth:`vendor_text` drops the ``text``, ``reasoning``, ``tool_use`` and
    #: ``step_*`` events, a final line cut inside one included, and keeps
    #: opencode's ``error`` events and plain lines; in ``--format json`` the
    #: answer is never a plain line.
    EXIT0_CLASSIFIABLE = True

    #: :attr:`~.base.LLMProvider.LAUNCH_DIAGNOSTICS`: stderr is the client's and the
    #: private server's log, whose lines quote provider messages and paths the model
    #: chose, so none of it is read for a batch-fatal verdict.
    LAUNCH_DIAGNOSTICS = LAUNCH_DIAGNOSTICS_NONE

    #: 2.x prints ``opencode v2.6.7``, 1.x a bare ``1.19.6``. The shared pattern
    #: reads the first as ``6.7``: it starts a number at a word boundary, which a
    #: ``v`` in front of the major is not.
    _VERSION = re.compile(r"(?<![\d.])(\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?)")

    @property
    def name(self) -> str:
        return "opencode"

    def parse_version(self, stdout: str, stderr: str = "") -> Optional[str]:
        """The release ``opencode --version`` names, or ``None``."""
        found = self._VERSION.search(stdout or "") or self._VERSION.search(stderr or "")
        return found.group(1) if found else None

    def is_available(self) -> bool:
        return shutil.which("opencode") is not None

    # ── R3 — structural model-spec refusal ────────────────────────────────

    def describe_unresolvable_model(
        self,
        model: str,
        *,
        profile: Optional[str] = None,
        anchor: Optional[str] = None,
    ) -> Optional[str]:
        """Why opencode's *addressing scheme* cannot express this model, or None.

        With ``profile`` (the executor's preflight passes it T8.3), a
        slot that runs hermetically is also asked the hermetic
        reconstructibility question here, **before** the auth leg: a provider
        defined only in the user's own opencode config is refused with the
        ``config_providers`` sentence instead of reaching ``auth list`` and
        being told to run ``opencode auth login``, which cannot fix it. That
        check builds the hermetic content from config reads only (no catalog
        call, no auth probe, no dispatch). Its only possible spawn is the
        per-process user-config read of :func:`read_user_declared_config`, and
        only when the config files alone cannot answer
        (:func:`_user_config_files_conclusive`).

        Structural and nothing else: after any ``:effort`` suffix is stripped, a
        model token with no ``/`` cannot be addressed at all: opencode refuses it
        (``Invalid model reference: <token>``) before a single catalog lookup or
        HTTP call happens.

        **This never consults a catalog.** A catalog that is empty, stale or
        unreadable can only ever downgrade the caller to "no warning"; it can
        never produce a refusal here, because this method does not read one. A
        well-formed but uncatalogued slug (``stub/stub-model``, any provider a
        user declared in opencode's own config) returns ``None`` and keeps
        today's warn-and-dispatch.

        The message states the required shape and echoes the offending token; it
        does not rewrite the spec, because the correct provider prefix for an
        unknown model cannot be inferred and guessing one would dispatch
        somewhere the caller never asked for.
        """
        base_model, _effort = split_reasoning_effort(model, REASONING_EFFORTS)
        token = base_model.strip()
        if "/" in token:
            if profile is None or not hermetic_enabled(profile, anchor):
                return None
            try:
                self._hermetic_config_content(
                    token, anchor=anchor, profile=profile
                )
            except _UnreconstructibleProvider as exc:
                return str(exc)
            except Exception:  # noqa: BLE001 - a diagnostic may never refuse
                return None
            return None
        return (
            f"opencode models resolve as 'provider/model' (`opencode run --help`: "
            f"\"Model to use in the format provider/model#variant\"); {token!r} "
            f"has no provider prefix, so opencode refuses it with 'Invalid model "
            f"reference: {token}' before any HTTP call (observed on opencode "
            f"{STRUCTURAL_MODEL_VERSION}) — pass e.g. 'opencode/{token}' or the "
            f"provider that serves it."
        )

    # ── D3 step 4 — the CLI's own catalog ─────────────────────────────────

    #: The listing subcommand: one bare ``provider/model`` per stdout line and
    #: nothing else (measured on 2.6.7 — no header, no decoration).
    models_cmd = ("opencode", "models", STANDALONE_FLAG)

    def describe_unlisted_model(
        self,
        model: str,
        *,
        anchor: Optional[str] = None,
        profile: str = PROFILE_AGENT_READONLY,
    ) -> ModelVerdict:
        """Is ``model`` in ``opencode models``' live listing? (D3 step 4)

        **Read in the dispatch's own configuration, or the verdict is wrong.**
        The listing is taken inside the same :meth:`hermetic_dispatch` context
        the dispatch it vets will enter — same ``XDG_CONFIG_HOME`` redirect, same
        ``OPENCODE_CONFIG_CONTENT`` rebuilt from multi-llm's own
        ``config_providers`` — so a provider defined only in the user's own
        ``opencode.json`` is absent here exactly as it would be at dispatch. When
        :func:`hermetic_enabled` is false for ``profile`` the probe runs plain,
        matching dispatch again. ``XDG_CACHE_HOME`` is never redirected (it holds
        ``opencode/models.json``), so this reads the same catalog cache a
        dispatch would rather than paying a cold fetch.

        *Normalization*: the ``:effort`` suffix is split off with the same
        :func:`split_reasoning_effort` call :meth:`build_command` makes before it
        joins it back on as ``#variant``, so the token compared is the token dispatched. Then
        whole lines, exact, case-sensitive.

        *Unknown means unknown.* A probe that could not run, a non-zero exit,
        zero parsed slugs, or output that is not a listing at all (a stream whose
        lines are mostly not ``provider/model`` shaped, or that opens with a
        ``timestamp=… level=…`` log line) is ``known=None`` — never ``False``.
        "Not in an empty list" is not a fact. ``known=False`` is reserved for a
        listing that parsed cleanly and does not contain the token, and it
        carries a diagnostic composed *here* from that listing — the ids sharing
        the token's ``provider/`` prefix, nearest first, capped at three, plus
        how many ids that prefix lists. ``opencode models`` prints no "Did you
        mean" line; quoting the CLI's own is D4's job on the dispatch path.
        """
        base_model, _effort = split_reasoning_effort(model or "", REASONING_EFFORTS)
        token = base_model.strip()
        if "/" not in token:
            # Structural — `describe_unresolvable_model` refuses it first.
            return ModelVerdict(known=None)
        try:
            with self.hermetic_dispatch(
                profile, token, anchor=anchor, model_turn=False
            ) as refusal:
                if refusal:
                    # The slot itself is refused before spawn; a listing taken
                    # here would describe a configuration no dispatch will use.
                    return ModelVerdict(known=None)
                env = dict(os.environ)
                for name in self.get_remove_env() or ():
                    env.pop(name, None)
                env.update(self.get_env(token) or {})
                ensure_database(env)
                completed = _list_models(list(self.models_cmd), env)
        except Exception:  # noqa: BLE001 - a catalog read may never end a preflight
            return ModelVerdict(known=None)
        if completed is None or completed.returncode != 0:
            return ModelVerdict(known=None)
        listing = _parse_model_listing(completed.stdout or "")
        if listing is None:
            return ModelVerdict(known=None)
        if token in listing:
            return ModelVerdict(known=True)

        prefix = token.split("/", 1)[0]
        siblings = [slug for slug in listing if slug.startswith(prefix + "/")]
        nearest = tuple(
            difflib.get_close_matches(token, siblings, n=3, cutoff=0.0)
        )
        if siblings:
            hint = (
                f"; nearest: {', '.join(nearest)}" if nearest else ""
            )
            detail = (
                f"`opencode models` lists {len(siblings)} id(s) under "
                f"'{prefix}/' and {token!r} is not one of them{hint}."
            )
        else:
            detail = (
                f"`opencode models` lists no ids under '{prefix}/' "
                f"({len(listing)} ids listed in all) — this opencode has no "
                f"provider {prefix!r} configured, or none it can authenticate "
                f"to — so {token!r} cannot resolve."
            )
        return ModelVerdict(known=False, detail=detail, suggestions=nearest)

    # ── — config-declared providers (T8.3, T8.6) ────────────────────────

    def config_credential_source(
        self,
        model: str,
        *,
        profile: str = PROFILE_AGENT_READONLY,
        anchor: Optional[str] = None,
        cwd: Optional[str] = None,
        env_builder: Optional[Callable[[], Optional[Mapping[str, str]]]] = None,
    ) -> str:
        """``declared`` when the dispatch's own config supplies this provider.

        Asked by the executor's auth leg only after ``auth list`` said ``False``
        for a model that needs a credential (lazy: the common path spawns
        nothing new). It enters the same :meth:`hermetic_dispatch` context the
        dispatch will, builds the child env **inside** it with ``env_builder``
        (the executor's shared ``resolve_env`` + ``build_child_env`` helper, so
        the ``env_allowlist`` and host guards apply exactly as at dispatch), and
        reads the layers with the dispatch's ``cwd``. The verdict:

        * the prefix is declared **custom** (a package or a base URL) →
          ``declared``, with or without a key: ``auth list`` is blind to it and a
          keyless local server is a legitimate shape;
        * a declared **built-in override** whose ``apiKey`` is non-empty once
          opencode has substituted it in the child's env → ``declared``;
        * anything else — a keyless built-in override, an undeclared prefix, a
          refused hermetic slot, a reader failure, a builder that raises or
          yields ``None`` inside a hermetic slot → ``unknown``, which keeps
          today's ``not_authenticated`` refusal.

        ``env_builder`` of ``None`` composes ``resolve_env`` + ``build_child_env``
        here with no host guards (a caller outside the executor). Never raises.
        """
        base_model, _effort = split_reasoning_effort(model or "", REASONING_EFFORTS)
        token = base_model.strip()
        prefix = token.split("/", 1)[0].strip() if "/" in token else ""
        if not prefix:
            return CONFIG_AUTH_UNKNOWN
        try:
            with self.hermetic_dispatch(
                profile, token, anchor=anchor, model_turn=False
            ) as refusal:
                if refusal:
                    return CONFIG_AUTH_UNKNOWN
                if env_builder is not None:
                    env = env_builder()
                    slot = _ACTIVE.get()
                    if env is None and slot is not None and slot.get("config_home"):
                        # A hermetic slot always yields an `XDG_CONFIG_HOME`
                        # delta, so `None` here is a builder that lost it:
                        # the read would run with neither the delta nor the
                        # allowlist. Only a non-hermetic, unfiltered
                        # dispatch legitimately inherits unchanged.
                        return CONFIG_AUTH_UNKNOWN
                else:
                    env = self._plain_child_env(token, profile, anchor=anchor, cwd=cwd)
                declared = _read_config(env, cwd)
                decl = declared.providers.get(prefix) if declared else None
                if decl is not None and (decl.custom or decl.has_key):
                    return CONFIG_AUTH_DECLARED
        except Exception:  # noqa: BLE001 - a diagnostic read may never end a preflight
            return CONFIG_AUTH_UNKNOWN
        return CONFIG_AUTH_UNKNOWN

    def _plain_child_env(
        self,
        model: str,
        profile: str,
        *,
        anchor: Optional[str] = None,
        cwd: Optional[str] = None,
    ) -> Optional[Dict[str, str]]:
        """``resolve_env`` + ``build_child_env`` with no host guards.

        The fallback for :meth:`config_credential_source` when no executor
        builder is handed in. ``None`` means "inherit this process's env".
        """

        delta = {
            key: (os.path.expanduser(value) if isinstance(value, str) else value)
            for key, value in (
                self.resolve_env(model, profile, anchor=anchor, cwd=cwd) or {}
            ).items()
        }
        return build_child_env(self, provider_env=delta, anchor=anchor)

    def config_declared_providers(
        self, *, cwd: Optional[str] = None, timeout: Optional[float] = None
    ) -> Optional[Tuple[str, ...]]:
        """The ids the **user's own** resolved config declares, for ``doctor``.

        A provider counts when it is custom (a package or a base URL) or a
        built-in override with a key. Read with
        no hermetic delta (:func:`read_user_declared_config`) under ``timeout``
        (``doctor``'s remaining budget). ``None`` when the read failed or ran
        out of budget. Ids only, never a key.
        """
        declared = read_user_declared_config(cwd=cwd, timeout=timeout)
        if declared is None:
            return None
        return tuple(
            provider_id
            for provider_id, decl in declared.providers.items()
            if decl.custom or decl.has_key
        )

    def hermetic_config_providers(self, anchor: Optional[str] = None) -> Tuple[str, ...]:
        """``providers.opencode.config_providers`` ids: what a hermetic slot rebuilds."""
        declared = _provider_block("opencode", anchor).get("config_providers")
        if not isinstance(declared, dict):
            return ()
        return tuple(str(key) for key in declared)

    def dispatch_is_hermetic(self, profile: str, anchor: Optional[str] = None) -> bool:
        """Whether a dispatch under ``profile`` runs hermetically (duck-typed)."""
        return hermetic_enabled(profile, anchor)

    # ── M4 — hermetic dispatch ────────────────────────────────────────────

    def prepare_probe(self, env: Optional[Mapping[str, str]] = None) -> None:
        """Before the auth probe, which starts a server (:func:`ensure_database`)."""
        ensure_database(env)

    @contextlib.contextmanager
    def hermetic_dispatch(
        self,
        profile: str,
        model: str = "",
        *,
        anchor: Optional[str] = None,
        runner_version: Optional[str] = None,
        model_turn: bool = True,
    ) -> Iterator[Optional[str]]:
        """Scope one dispatch to the run's empty config home (donor).

        Yields ``None`` normally, or a refusal string when the slot's model names
        a provider that the redirect would make unreconstructible — a silent
        model-resolution failure is the one outcome the redirect may not produce.

        The environment is composed from the context (:meth:`get_env`). Its
        ``finally`` drops this slot's claim on the shared directory, which is
        removed when the last slot leaves — on normal exit, on exception, on a
        per-slot timeout and on ``KeyboardInterrupt`` alike, with the ``atexit``
        sweep as the idempotent backstop.

        ``runner_version`` is the caller's own read, when it has one; without it
        (Lane A has no preflight) the cached :meth:`gate_version` is asked. A
        version below :attr:`min_version` is refused here, before anything talks
        to a server, because no 1.x opencode accepts this argv.
        ``model_turn=False`` is for a caller that spawns no model turn (the
        catalog probe, the auth leg's config read).

        **Non-hermetic slots (T4.7).** ``agent-write``, and every profile under
        ``hermetic: off``, get a slot with **no** config home: no redirect,
        nothing stripped. It only records the profile; :meth:`resolve_env` adds
        that profile's policies to the inherited ``OPENCODE_CONFIG_CONTENT``. A
        ``model_turn=False`` caller gets no such slot, so it never triggers the
        user-config read.
        """
        if model_turn:
            refusal = self._below_floor(runner_version)
            if refusal:
                yield refusal
                return
            ensure_database()
        if not hermetic_enabled(profile, anchor):
            if not model_turn:
                # A policy cannot affect a caller that spawns no model turn, and
                # that caller must not pay for the user-config read.
                yield None
                return
            # T4.7: a slot with NO config home. The policies are added to the
            # inherited content later, lazily, in `resolve_env` — never here,
            # because a context entered without composing an environment must not
            # spawn the config read.
            token = _ACTIVE.set({
                "config_home": None, "config_content": None, "profile": profile,
            })
            try:
                yield None
            finally:
                _ACTIVE.reset(token)
            return
        try:
            content = self._hermetic_config_content(
                model, anchor=anchor, profile=profile
            )
        except _UnreconstructibleProvider as exc:
            # Raised BEFORE the directory is claimed, so a refusal leaks nothing.
            yield str(exc)
            return
        home = acquire_config_home()
        token = _ACTIVE.set({"config_home": home, "config_content": content})
        try:
            yield None
        finally:
            _ACTIVE.reset(token)
            release_config_home()

    def _below_floor(self, runner_version: Optional[str]) -> Optional[str]:
        """The refusal for an opencode older than the floor, or ``None``.

        An unreadable version refuses nothing.
        """
        found = runner_version or self.gate_version()
        if not found or not found[:1].isdigit():
            return None
        if version_tuple(found) >= version_tuple(self.min_version):
            return None
        return (
            f"opencode {found} is older than {self.min_version}, the oldest release "
            f"multi-llm supports (run: "
            f"{self.upgrade_hint.format(version=self.min_version)})"
        )

    @contextlib.contextmanager
    def hermetic_preview(
        self,
        profile: str,
        model: str = "",
        *,
        anchor: Optional[str] = None,
    ) -> Iterator[Optional[str]]:
        """:meth:`hermetic_dispatch`'s argv half, for a renderer that spawns
        no model turn (``llm_client.preview_dispatch_context``,
        ``--dry-run-subagents``).

        The same refusal (a provider defined only in the user's own config) and
        nothing made: the slot holds :data:`PREVIEW_CONFIG_HOME` in place of a
        config home, so no directory is created and no ``atexit`` sweep
        registered. The argv reads nothing from the slot, and a preview composes
        no environment (docs/development/review-results.md#a-dry-runs-reviewer-plan).
        """
        if not hermetic_enabled(profile, anchor):
            yield None
            return
        try:
            self._hermetic_provider_block(model, anchor=anchor)
        except _UnreconstructibleProvider as exc:
            yield str(exc)
            return
        token = _ACTIVE.set({"config_home": PREVIEW_CONFIG_HOME, "config_content": None})
        try:
            yield None
        finally:
            _ACTIVE.reset(token)

    def resolve_env(
        self, model: str, profile: str = PROFILE_GENERATE, **options: Any
    ) -> Dict[str, str]:
        """The base composition, plus T4.7's policies in a non-hermetic slot.

        They are added here and not in :meth:`get_env` because it needs the
        dispatch's ``cwd`` (the project layer of the user's config) and because
        :meth:`get_env` must stay a pure call: nothing but a real spawn's env
        composition may run the user-config read.
        """
        env = super().resolve_env(model, profile, **options)
        slot = _ACTIVE.get()
        if slot is None or slot.get("config_home") or not slot.get("profile"):
            return env
        base = options.get("base_env")
        source: Mapping[str, str] = os.environ if base is None else base
        profile = str(slot["profile"])
        # One spawn per process per (config-locating env, cwd); see the reader.
        declared = read_user_declared_config(cwd=options.get("cwd"))
        agent = AGENT_BY_PROFILE.get(profile, WRITE_AGENT)
        env["OPENCODE_CONFIG_CONTENT"] = with_policies(
            source.get("OPENCODE_CONFIG_CONTENT"),
            containment_policies(
                source, user_external_allows(declared, agent),
                readonly=profile == PROFILE_AGENT_READONLY,
            ),
        )
        return env

    @staticmethod
    def _hermetic_provider_block(
        model: str, *, anchor: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """The ``provider`` half of a hermetic slot's content, or ``None``.

        The block ``providers.opencode.config_providers`` declares for the
        model's provider prefix; ``None`` for a built-in provider. Raises
        :class:`_UnreconstructibleProvider` for a provider defined only in the
        user's own opencode config (the refusal :meth:`hermetic_dispatch` and
        :meth:`hermetic_preview` both yield).
        """
        base_model, _effort = split_reasoning_effort(model or "", REASONING_EFFORTS)
        prefix = base_model.split("/", 1)[0].strip() if "/" in base_model else ""
        if not prefix:
            return None
        declared = _provider_block("opencode", anchor).get("config_providers")
        if isinstance(declared, dict) and isinstance(declared.get(prefix), dict):
            return {prefix: declared[prefix]}
        if _user_defines_provider(prefix):
            raise _UnreconstructibleProvider(
                f"opencode provider {prefix!r} (from model {base_model!r}) is "
                f"defined only in your own opencode config, which a hermetic run "
                f"replaces — it would not resolve, so this slot is refused rather "
                f"than dispatched into a silent model-resolution failure. Declare "
                f"it under providers.opencode.config_providers (credentials "
                f"excluded — they stay in opencode's own store), or set "
                f"providers.opencode.hermetic: off to keep today's inheritance."
            )
        return None

    def _hermetic_config_content(
        self,
        model: str,
        *,
        anchor: Optional[str] = None,
        profile: str = PROFILE_AGENT_READONLY,
    ) -> str:
        """The ``OPENCODE_CONFIG_CONTENT`` this hermetic slot needs.

        Two halves, merged into one document:

        * **provider** — built from **multi-llm's own** resolved provider config
          (``providers.opencode.config_providers``) and from no other source,
          never copied out of the user's file, which is the config the redirect
          exists to neutralize. Credentials are never carried here; they stay in
          opencode's own store under the retained ``XDG_DATA_HOME``. A built-in
          provider needs no block. A provider defined **only** in the user's own
          opencode config raises :class:`_UnreconstructibleProvider`, because
          after the redirect there is nothing left for it to resolve against.
          The block is emitted under ``providers`` when it is written in the 2.x
          shape, else under 1.x's ``provider``, which opencode translates.
        * **policies** (T4.1) — :func:`containment_policies`, whatever the
          provider.

        **The refusal fires first**, so a refused slot produces no content at all
        and claims no config home.
        """
        provider_block = self._hermetic_provider_block(model, anchor=anchor)

        document: Dict[str, Any] = {}
        for prefix, block in (provider_block or {}).items():
            native = "package" in block or "settings" in block
            document["providers" if native else "provider"] = {prefix: block}
        document["policies"] = containment_policies(
            readonly=profile == PROFILE_AGENT_READONLY
        )
        document["$schema"] = "https://opencode.ai/config.json"
        return _dump_config(document)

    # ── env / argv ────────────────────────────────────────────────────────

    def get_env(self, model: str) -> Dict[str, str]:
        """Adapter env delta; hermetic keys only inside a dispatch context."""
        env = dict(super().get_env(model) or {})
        env[LOG_LEVEL_ENV] = LOG_LEVEL
        slot = _ACTIVE.get()
        if slot is None or not slot.get("config_home"):
            # Outside a dispatch, or a non-hermetic slot (T4.7): no redirect.
            return env
        # Exactly one XDG variable changes. XDG_DATA_HOME (the database and its
        # credentials), XDG_CACHE_HOME (the model catalog), XDG_STATE_HOME and
        # XDG_RUNTIME_DIR are passed through untouched.
        env["XDG_CONFIG_HOME"] = str(slot["config_home"])
        env[PROJECT_CONFIG_ENV] = "1"
        # User-level skills hang off opencode's own home, not HOME's XDG dirs.
        env[HOME_DIR_ENV] = str(slot["config_home"])
        content = slot.get("config_content")
        if content:
            env["OPENCODE_CONFIG_CONTENT"] = content
        return env

    def get_remove_env(self) -> List[str]:
        """Inherited config carriers, stripped only while hermetic."""
        names = list(super().get_remove_env() or ())
        slot = _ACTIVE.get()
        if slot is None or not slot.get("config_home"):
            # A non-hermetic slot (T4.7) strips nothing: the user's config is in
            # force, and its merged content replaces the inherited value.
            return names
        emitted = {"OPENCODE_CONFIG_CONTENT"} if slot.get("config_content") else set()
        names.extend(name for name in CONFIG_ENV_NAMES if name not in emitted)
        return names

    def build_command(
        self,
        prompt: str,
        model: str,
        *,
        timeout_s: Optional[int] = None,
        schema: Optional[StructuredSchema] = None,
    ) -> List[str]:
        # opencode run --standalone --format json --print-logs --log-level error
        #     --model <provider/model>[#<effort>] "<prompt>"
        #
        # --print-logs sends the logs to stderr, pinned to `error` here for the
        # client and in the environment for the private server (LOG_LEVEL_ENV),
        # so stdout stays pure NDJSON and a healthy run stays silent.
        base_model, effort = split_reasoning_effort(model, REASONING_EFFORTS)
        if effort is not None and EFFORT_LADDER.refuses_for_model(base_model, effort):
            # The per-model cap, asked at the ONE place a variant is emitted, so
            # both routes to a suffix are covered by one check: a user-typed
            # `--models opencode:<model>:high`, and the host session's own picker
            # variant, which the OpenCode plugin propagates as the same suffix.
            # A capped model is one measured to HANG on a variant rather than
            # merely ignore it (see EFFORT_LADDER), so dropping the word is the
            # conservative move: the slot answers at the model's default effort
            # instead of burning its whole timeout writing nothing. Said out loud
            # once per model+effort, because a silently different effort is the
            # defect this propagation exists to fix.
            _warn_once(
                f"variant-capped:{base_model}:{effort}",
                f"multi-llm warning: dropping the variant `#{effort}` for "
                f"{base_model} — that model is declared not to accept a "
                f"reasoning effort (measured to hang on one); dispatching at "
                f"its default effort instead",
            )
            effort = None
        reference = base_model if effort is None else f"{base_model}#{effort}"
        return [
            "opencode", "run", STANDALONE_FLAG, "--format", "json",
            "--print-logs", "--log-level", LOG_LEVEL,
            "--model", reference,
            prompt,
        ]

    def build_command_for_transport(
        self,
        prompt: str,
        model: str,
        transport: str = "argv",
        prompt_file: Optional[str] = None,
        *,
        timeout_s: Optional[int] = None,
        schema: Optional[StructuredSchema] = None,
        sandbox_fallback: Optional[str] = None,
        cwd: Optional[str] = None,
    ) -> Tuple[List[str], Optional[str]]:
        """Deliver the prompt on argv or on stdin (prompt omitted from argv)."""
        if transport != "stdin":
            return super().build_command_for_transport(
                prompt, model, transport, prompt_file, timeout_s=timeout_s,
                schema=schema,
                sandbox_fallback=sandbox_fallback,
            )
        cmd = self.build_command(prompt, model, timeout_s=timeout_s, schema=schema)
        return cmd[:-1], prompt

    def build_agent_command(
        self,
        prompt: str,
        model: str,
        profile: str = PROFILE_AGENT_READONLY,
        *,
        timeout_s: Optional[int] = None,
        schema: Optional[StructuredSchema] = None,
    ) -> List[str]:
        """Build ``opencode run`` under the profile's own agent (D3e).

        ``agent-readonly`` runs the built-in ``plan`` agent (every edit tool
        denied); ``agent-write`` runs the built-in ``build`` agent, named
        explicitly rather than inherited from opencode's default. Either way the
        permission set is opencode's own, and ``cwd`` is pinned by the executor.
        """
        if profile == PROFILE_AGENT_WRITE:
            cmd = self.build_command(prompt, model, timeout_s=timeout_s, schema=schema)
            return [*cmd[:2], "--agent", WRITE_AGENT, *cmd[2:]]
        if profile != PROFILE_AGENT_READONLY:
            return super().build_agent_command(
                prompt, model, profile, timeout_s=timeout_s, schema=schema
            )
        cmd = self.build_command(prompt, model, timeout_s=timeout_s, schema=schema)
        # `--agent` belongs to the `run` subcommand, so it goes after
        # `["opencode", "run"]` — never before it.
        return [*cmd[:2], "--agent", READONLY_AGENT, *cmd[2:]]

    def parse_usage(self, stdout: str, stderr: str) -> Optional[Dict[str, Any]]:
        """Sum per-step usage across the whole ``run --format json`` stream (D3j).

        OpenCode emits one assistant message per step — dozens for a long run —
        and the token counters live on each ``step_finish`` part
        (``tokens: {input, output, reasoning, cache: {read, write}}`` plus
        ``cost``, captured from 2.6.7). Reading
        the final message alone under-reports a multi-step run, which is the
        specific bug this method exists to prevent, so every step is summed.
        ``tool_uses`` is the count of ``tool_use`` events — a real tool count, not
        an inference.
        """
        totals = {
            "input_tokens": 0,
            "output_tokens": 0,
            "cached_input_tokens": 0,
            "cost_usd": 0.0,
        }
        seen = {key: False for key in totals}
        tool_uses = 0
        saw_tool_event = False

        def _num(value: Any) -> Optional[float]:
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                return value
            return None

        for event in self._iter_events(stdout):
            event_type = event.get("type")
            if event_type == "tool_use":
                saw_tool_event = True
                tool_uses += 1
                continue
            if event_type != "step_finish":
                continue
            part = event.get("part")
            if not isinstance(part, dict) or part.get("type") != "step-finish":
                continue
            cost = _num(part.get("cost"))
            if cost is not None:
                totals["cost_usd"] += cost
                seen["cost_usd"] = True
            tokens = part.get("tokens")
            if not isinstance(tokens, dict):
                continue
            step_input = _num(tokens.get("input"))
            if step_input is not None:
                totals["input_tokens"] += step_input
                seen["input_tokens"] = True
            step_output = _num(tokens.get("output"))
            step_reasoning = _num(tokens.get("reasoning")) or 0
            if step_output is not None:
                # opencode's own roll-up folds reasoning into output; mirror it.
                totals["output_tokens"] += step_output + step_reasoning
                seen["output_tokens"] = True
            cache = tokens.get("cache")
            if isinstance(cache, dict):
                cache_read = _num(cache.get("read"))
                if cache_read is not None:
                    totals["cached_input_tokens"] += cache_read
                    seen["cached_input_tokens"] = True

        out: Dict[str, Any] = {
            key: value for key, value in totals.items() if seen[key]
        }
        if "input_tokens" in out and "output_tokens" in out:
            out["total_tokens"] = out["input_tokens"] + out["output_tokens"]
        if saw_tool_event:
            out["tool_uses"] = tool_uses
        return out or None

    @staticmethod
    def _iter_events(stdout: str):
        """Yield the well-formed JSON objects in an NDJSON stream."""
        for line in stdout.strip().split('\n'):
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                # Skip malformed lines
                continue
            if isinstance(event, dict):
                yield event

    #: Every top-level ``run --format json`` event type (``error`` and ``retry``
    #: carry no ``part``). A line
    #: carrying one of them is what makes stdout an opencode event stream rather
    #: than a bare answer.
    _EVENT_TYPES = frozenset({
        "step_start", "step_finish", "tool_use", "text", "reasoning", "retry",
        "background_wait", "error",
    })

    @classmethod
    def _scan_text_parts(cls, stdout: str) -> "_OpenCodeText":
        """One walk over the stream for the answer text, shared by
        :meth:`parse_output` and :meth:`salvage_text`.

        A text part is a ``text`` event whose ``part.type`` is ``text`` —
        ``parse_output``'s rule, unchanged. Each step is one assistant message,
        named by ``part.messageID`` on every event of that step
        (``step_start``, ``tool_use``, ``text``, ``step_finish``), so the last
        message is the one the last such event names — even one that has
        printed no text yet. A text part that names no message counts as a
        message of its own.

        ``background_wait`` ends whatever came before it as an answer: ``run``
        is waiting for work the model started, and the model speaks again when it
        is done. A stream cut there has no last message.
        """
        parts: List[str] = []
        by_message: Dict[Any, List[str]] = {}
        last_key: Any = None
        saw_event = False
        for index, event in enumerate(cls._iter_events(stdout)):
            event_type = event.get("type")
            # `isinstance` first: an unhashable `type` would make the set
            # lookup raise, and this walk also serves `parse_output`.
            if isinstance(event_type, str) and event_type in cls._EVENT_TYPES:
                saw_event = True
            if event_type == "background_wait":
                last_key = None
                continue
            part = event.get("part")
            if not isinstance(part, dict):
                continue
            text = part.get("text")
            is_text = (
                event.get("type") == "text"
                and part.get("type") == "text"
                and isinstance(text, str)
            )
            message_id = part.get("messageID")
            if isinstance(message_id, str) and message_id:
                key: Any = message_id
            elif is_text:
                key = ("part", index)
            else:
                continue
            last_key = key
            if is_text:
                parts.append(text)
                by_message.setdefault(key, []).append(text)
        last_message = by_message.get(last_key, []) if last_key is not None else []
        return _OpenCodeText(parts, last_message, saw_event)

    #: The connection types ``auth list`` prints (``auth_list.<pin>.json``).
    _CONNECTION_TYPES = ("credential", "env")

    def classify_auth_probe(
        self, stdout: str, stderr: str, exit_code: int = 0
    ) -> Optional[bool]:
        """Read ``opencode auth list --format json`` (exit 0 carries no verdict).

        The command exits 0 whether or not anything is connected and prints one
        array: an entry per integration, ``{"id", "connections": [{"type"}]}``,
        each connection a stored credential or a key found in the environment.
        ``[]`` is ``False``, the one verdict that refuses a run, and an entry
        with a connection is ``True``. Anything else that exits 0 is a shape
        this release does not print: unknown, never a clearance. A non-zero exit
        falls through to the base rule.
        """
        if exit_code != 0:
            return super().classify_auth_probe(stdout, stderr, exit_code)
        try:
            listed = json.loads(stdout or "")
        except (ValueError, RecursionError):
            return None
        if not isinstance(listed, list):
            return None
        if not listed:
            return False
        for entry in listed:
            if not isinstance(entry, dict) or not _is_word(entry.get("id")):
                continue
            connections = entry.get("connections")
            if isinstance(connections, list) and any(
                isinstance(item, dict) and item.get("type") in self._CONNECTION_TYPES
                for item in connections
            ):
                return True
        return None

    #: The ``run --format json`` event types that carry the model's words or
    #: the repo's, never the vendor's verdict: prose, reasoning, tool output
    #: (a ``grep`` of a plan that discusses rate limits), tool errors ("The user
    #: rejected permission…") and per-step token/cost numbers.
    _NON_VENDOR_EVENT_TYPES = frozenset({
        "text", "tool_use", "reasoning", "step_start", "step_finish",
        "background_wait",
    })

    #: A final line the kill cut mid-event cannot be parsed, so whether it is
    #: droppable is read off its text: one of the droppable openers inside the
    #: first ~64 characters. Written without assuming ``type`` is the first key
    #: (a capture may lead with ``timestamp``), because key order is not
    #: guaranteed.
    _CUT_LINE_OPENER = re.compile(
        r'"type"\s*:\s*"(?:%s)"' % "|".join(sorted(_NON_VENDOR_EVENT_TYPES))
    )
    _CUT_LINE_WINDOW = 64

    def vendor_text(self, stdout: str, stderr: str) -> Tuple[str, str]:
        """The events opencode itself wrote as a verdict, and nothing the model
        or the repo said.

        opencode does not echo our prompt, but it echoes the **repository**:
        ``--format json`` stdout carries every tool call's output. Run b38de8bb
         was a validator that grepped a plan discussing rate
        limiting, died on an auto-rejected permission with exit 0, and was
        recorded ``rate_limited`` off ``bypasses the record rate limiter`` in a
        ``tool_use`` event — then halved opencode's concurrency for the rest of
        the batch. omp drops its tool results for the same reason.

        So ``text``, ``tool_use``, ``reasoning``, ``step_start`` and
        ``step_finish`` events are dropped. ``error`` events are kept whole, and
        so are unknown event types and non-JSON lines — the conservative
        direction, since keeping text can only preserve a verdict the unreduced
        haystack already reached.

        * **A ``retry`` event is kept only at the end of the stream.** It carries
          the provider's failure (a 429, a cut stream) and opencode then re-sends
          the request, so one followed by any other event is a failure the run
          got past. Kept, it would record a finished run's 429 as its verdict;
          the last ones are what a run stopped mid-retry was waiting on.
        * **An end-cut final line** (a stream killed mid-event) is dropped when
          a droppable ``"type"`` opener sits in its first ~64 characters, in any
          key position. A line cut at its *start* — the first line of a stored
          64 KB ``stdout_tail`` — carries no opener and is kept, by design: the
          live executor classifies the whole stream and never sees one.
        * **No line parses as an event** → the input, unchanged.
        * **Any exception** → the input, unchanged (the base contract).
        * **stderr is never reduced**: it is the client's and the server's log.

        The dropped events stay available for diagnostics: the executor's
        failure capture and ``describe_failure`` read the raw stream.

        kilocode is an opencode fork with the same event shape. It is fan-out
        only today, so no raw kilocode stdout reaches ``classify_failure``; give
        it this override when a kilocode agent profile appears.
        """
        try:
            text = stdout or ""
            lines = text.split("\n")
            last = max(
                (i for i, line in enumerate(lines) if line.strip()), default=-1
            )
            kept: List[str] = []
            pending_retries: List[str] = []
            events = 0
            for index, line in enumerate(lines):
                stripped = line.strip()
                if not stripped:
                    kept.append(line)
                    continue
                try:
                    event = json.loads(stripped)
                except ValueError:
                    if index == last:
                        opener = self._CUT_LINE_OPENER.search(stripped)
                        if opener is not None and opener.start() < self._CUT_LINE_WINDOW:
                            pending_retries.clear()
                            continue
                    kept.append(line)
                    continue
                if not isinstance(event, dict):
                    kept.append(line)
                    continue
                events += 1
                if event.get("type") == "retry":
                    pending_retries.append(line)
                    continue
                pending_retries.clear()
                if event.get("type") in self._NON_VENDOR_EVENT_TYPES:
                    continue
                kept.append(line)
            kept += pending_retries
            if not events:
                return stdout, stderr
            return "\n".join(line for line in kept if line.strip()), stderr
        except Exception:  # noqa: BLE001 - a failed reduction is the identity
            return stdout, stderr

    def _reported_errors(self, stdout: str) -> List[Dict[str, Any]]:
        """The ``error`` object of every ``error`` event, in order."""
        return [
            event["error"] for event in self._iter_events(stdout or "")
            if event.get("type") == "error" and isinstance(event.get("error"), dict)
        ]

    def classify_failure(
        self, stdout: str, stderr: str, exit_code: int = 0
    ) -> Optional[str]:
        """The shared tables over :meth:`vendor_text`, after one sentence of
        opencode's own: a model reference it could not resolve.

        That error's ``type`` is ``provider.no-route`` or ``unknown``, neither of
        which names the model, so the message decides, and only from an ``error``
        event: the same words in a tool result are the repository's.
        """
        try:
            for error in self._reported_errors(stdout):
                message = error.get("message")
                if isinstance(message, str) and self._UNRESOLVED_MODEL.match(message):
                    return CATEGORY_INVALID_MODEL
        except Exception:  # noqa: BLE001 - classification must not raise
            pass
        return super().classify_failure(stdout, stderr, exit_code)

    def describe_failure(self, stdout: str, stderr: str) -> Optional[str]:
        """Recover the reason for a failed run from the event stream.

        OpenCode writes ``{"type": "error", "error": {"type", "message"}}`` to
        *stdout*, so without this the caller sees only "exited with code 1". A
        run stopped while opencode was still retrying has no ``error`` event;
        its last ``retry`` event, when nothing followed it, says what it was
        waiting on.
        """
        messages: List[str] = []
        for error in self._reported_errors(stdout):
            parts = [
                p for p in (error.get("type"), error.get("message"))
                if isinstance(p, str) and p
            ]
            if parts:
                messages.append(": ".join(parts))
        if messages:
            return "; ".join(messages)
        last: Optional[Dict[str, Any]] = None
        for event in self._iter_events(stdout or ""):
            last = event
        if last is None or last.get("type") != "retry":
            return None
        error = last.get("error")
        message = error.get("message") if isinstance(error, dict) else None
        if not isinstance(message, str) or not message:
            return None
        return f"{message} (opencode was still retrying, attempt {last.get('attempt')})"

    def parse_output(self, stdout: str, stderr: str) -> Dict[str, Any]:
        """Parse NDJSON event stream output from OpenCode.

        OpenCode emits one assistant message per step, so a run that uses
        tools produces many ``text`` events — real sessions reach 47. The
        final answer is the last one; earlier ones are narration that may
        itself contain a JSON code block, so extracting from the concatenation
        would return a draft rather than the answer.

        Candidates are therefore ordered by confidence rather than position:
        an exact parse of the whole stream or of the final message is
        unambiguous and is tried first, and only then the loose extraction
        that can match a fragment or an early draft.

        The text parts come from :meth:`_scan_text_parts`, the walk
        :meth:`salvage_text` shares.
        """
        text_parts: List[str] = self._scan_text_parts(stdout).parts

        if not text_parts:
            error = "No text events found in output"
            reason = self.describe_failure(stdout, stderr)
            if reason:
                error = f"OpenCode reported an error: {reason}"
            return fail(error, stdout)

        last = text_parts[-1].strip()
        concatenated = "".join(text_parts).strip()
        # Newline-joined for the loose pass: separate steps are separate
        # messages, and gluing them directly runs the end of one into the
        # start of the next.
        joined = "\n".join(text_parts).strip()

        if not concatenated:
            return fail("Empty text response", stdout)

        # Exact parses first — they are unambiguous. The concatenation covers
        # a single document that arrived split across parts (a split can fall
        # mid-token, so only a separator-less join reassembles it); `last`
        # covers the ordinary case where the closing message is the answer.
        for candidate in (concatenated, last):
            if candidate:
                direct = direct_json(candidate)
                if direct is not None:
                    return direct

        # Then the loose pass, final message first so a late answer wins over
        # a draft quoted earlier in the run.
        result: Dict[str, Any] = {}
        for candidate in (last, joined):
            if not candidate:
                continue
            # Try to extract JSON from the text (may be in code blocks)
            result = extract_json_from_text(candidate, prefer_arrays=True)
            if result.get("success"):
                return result

        return result

    def salvage_text(self, stdout: str) -> Optional[str]:
        """The last assistant message's text, for the salvage gate (D4.1/D4.4).

        opencode's stdout is transport: every ``tool_use`` event carries the
        tool's input and output (a ``grep`` of the plan, a directory listing),
        and ``step_finish`` carries token counts. Judged whole by
        ``has_salvageable_json``, a tool part's arrays read as findings.

        The answer is the text of the **last** assistant message: one message
        per step, so the last ``messageID`` the stream names, and that step's
        text parts joined in order (:meth:`_scan_text_parts`). On a finished run
        that is the closing step's text, the answer :meth:`parse_output` reads.
        On a run killed mid-step it is that unfinished step's text — ``""``
        when it had printed none yet — never an earlier step's narration
        (plan D4.2: earlier messages are dropped, not joined, because narration
        can quote an example array). opencode emits a text part only once it is
        complete (``part.time.end``), so a reply cut mid-print leaves no text of
        its own behind.

        * ``None`` when no line is an opencode event (not this adapter's
          stream);
        * ``""`` when the last message has no text part — a verdict, final;
        * otherwise that message's text.

        Never raises: a failed walk is ``""``, the reading the caller would give
        a raise anyway.
        """
        try:
            scan = self._scan_text_parts(stdout or "")
            if not scan.saw_event:
                return None
            return "".join(scan.last_message)
        except Exception:  # noqa: BLE001 - the hook must never raise
            return ""
