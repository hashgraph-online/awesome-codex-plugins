"""Install and manage the opt-in per-user macOS update job."""

import io
import json
import os
import plistlib
import shutil
import subprocess
import sys
import zipfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from .. import MODULE_NAMES, verify_sources
from ..core.output import print_json
from ..core.storage import write_bytes
from ..core.throwaway import ThrowawayFolder
from ..stable_update.common import is_ahead

LABEL = "com.zagrosi.nicodeen.stable-update"
MARKER = b"nicodeen-stable-update-v1"
ENTRY_POINT = b"""import sys
from stable_update import update
raise SystemExit(update.scheduled_run() if sys.argv[1:] == ["--scheduled"] else update.main())
"""


def _supported() -> bool:
    return sys.platform == "darwin"


def _domain() -> str:
    return f"gui/{os.getuid()}"


def _bundle() -> bytes:
    """Freeze verified bytes before the update can replace our own plugin cache."""
    sources = verify_sources()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.comment = MARKER
        archive.writestr(zipfile.ZipInfo("__main__.py"), ENTRY_POINT)
        for path, name in sorted(MODULE_NAMES.items()):
            if path.startswith("forge/stable_update/"):
                archive.writestr(zipfile.ZipInfo(path.removeprefix("forge/")), sources[name])
    return buffer.getvalue()


def _command(runner: Path) -> list[str]:
    # Avoid scheduling an interpreter inside an ephemeral project virtualenv.
    python = getattr(sys, "_base_executable", None) or sys.executable
    return [str(Path(python).absolute()), "-I", "-B", str(runner)]


def _environment() -> dict[str, str]:
    # launchd does not read shell profiles. Keep only the tools' directories and
    # the configured profile roots, never tokens or the entire shell environment.
    folders = {}
    for tool in ("codex", "claude", "node", "git", "curl"):
        binary = shutil.which(tool)
        if binary and Path(binary).is_absolute():
            folders[str(Path(binary).parent)] = None
    for directory in ("/usr/bin", "/bin", "/usr/sbin", "/sbin"):
        folders[directory] = None
    env = {"HOME": str(Path.home()), "PATH": os.pathsep.join(folders)}
    for key in ("CODEX_HOME", "CLAUDE_CONFIG_DIR", "CLAUDE_CODE_PLUGIN_CACHE_DIR"):
        if value := os.environ.get(key):
            path = Path(value).expanduser()
            if not path.is_absolute():
                raise RuntimeError(f"{key} must be absolute for background updates")
            env[key] = str(path)
    return env


def _check(bundle: bytes) -> dict:
    with ThrowawayFolder(prefix="nicodeen-update-") as directory:
        runner = Path(directory) / "updater.pyz"
        runner.write_bytes(bundle)
        process = subprocess.run(
            _command(runner),
            env={**os.environ, **_environment()},
            cwd=Path.home(),
            capture_output=True,
            encoding="utf-8",
            check=False,
        )
    if process.returncode:
        raise RuntimeError(process.stderr.strip() or "Could not run the nicodeen updater")
    result = json.loads(process.stdout)
    if not result["success"] or result["outcome"] != "checked":
        raise RuntimeError(" ".join(result["messages"]) or "Update did not finish")
    return result


def _launchctl(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["launchctl", *args],
        capture_output=True,
        encoding="utf-8",
        timeout=30,
        check=False,
    )


def _require_launchctl(*args: str) -> None:
    response = _launchctl(*args)
    if response.returncode:
        raise RuntimeError(f"launchctl {args[0]} failed. {response.stderr.strip()}")


def _read(path: Path) -> bytes | None:
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise RuntimeError(f"Refusing a symlink or non-file at {path}")
    return path.read_bytes() if path.exists() else None


def _last_check(saved: bytes) -> dict:
    """A runner that predates `ahead` leaves its entries in place after moving those copies on. Drop them."""
    state = json.loads(saved)
    copies = state.pop("ahead", {}).items()
    ahead = {label: version for label, version in copies if is_ahead(version, state["version"])}
    return state | ({"ahead": ahead} if ahead else {})


@dataclass(frozen=True)
class Job:
    plist: Path
    runner: Path
    log: Path

    @classmethod
    def current(cls):
        home = Path.home()
        return cls(
            home / f"Library/LaunchAgents/{LABEL}.plist",
            home / ".local/share/nicodeen-stable-update/updater.pyz",
            home / "Library/Logs/nicodeen/stable-update.log",
        )

    def definition(self) -> bytes:
        return plistlib.dumps(
            {
                "Label": LABEL,
                "ProgramArguments": [*_command(self.runner), "--scheduled"],
                "RunAtLoad": True,
                "StartCalendarInterval": {"Hour": 9, "Minute": 0},
                "EnvironmentVariables": _environment(),
                "StandardOutPath": str(self.log),
                "StandardErrorPath": str(self.log),
            }
        )

    def owned_files(self) -> tuple[bytes | None, bytes | None]:
        for directory in (self.runner.parent, self.plist.parent, self.log.parent):
            if directory.is_symlink():
                raise RuntimeError(f"Refusing a symlink at {directory}")
        plist, runner = _read(self.plist), _read(self.runner)
        if runner is not None:
            try:
                with zipfile.ZipFile(io.BytesIO(runner)) as archive:
                    if archive.comment != MARKER:
                        raise RuntimeError(f"Unrecognised updater at {self.runner}")
            except zipfile.BadZipFile as error:
                raise RuntimeError(f"Unrecognised updater at {self.runner}") from error
        if plist is not None:
            job = plistlib.loads(plist)
            args = job.get("ProgramArguments", [])
            legacy = ["/bin/sh", str(self.runner.with_name("run-scheduled.sh"))]
            managed = args[1:] == ["-I", "-B", str(self.runner), "--scheduled"]
            if job.get("Label") != LABEL or not (managed or args == legacy):
                raise RuntimeError(f"Unrecognised LaunchAgent at {self.plist}")
        return plist, runner

    def loaded(self) -> bool:
        response = _launchctl("print", f"{_domain()}/{LABEL}")
        if response.returncode == 113:  # launchctl: could not find service
            return False
        if response.returncode:
            raise RuntimeError(f"Cannot inspect LaunchAgent. {response.stderr.strip()}")
        paths = [line.strip() for line in response.stdout.splitlines()]
        if f"path = {self.plist}" not in paths:
            raise RuntimeError(f"Another job already owns {LABEL}")
        if not self.plist.exists():
            raise RuntimeError(f"The job is loaded but its definition is missing. Restore {self.plist}")
        return True

    @contextmanager
    def exclusive(self):
        """Never unload an active updater or interleave two replacements."""
        import fcntl

        lock = self.runner.with_name("run.lock")
        self.runner.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if lock.is_symlink():
            raise RuntimeError(f"Refusing a symlink at {lock}")
        with lock.open("a") as handle:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise RuntimeError("An update is in progress. Retry shortly.") from error
            yield

    def replace(self, plist: bytes | None, bundle: bytes | None) -> None:
        old = self.owned_files()
        loaded = self.loaded()
        if old == (plist, bundle) and loaded == (plist is not None):
            return
        if plist is not None:
            if self.log.is_symlink():
                raise RuntimeError(f"Refusing a symlink at {self.log}")
            self.log.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        replacing = False
        try:
            if loaded:
                _require_launchctl("bootout", f"{_domain()}/{LABEL}")
            replacing = True
            self._publish(plist, bundle)
            if plist is not None:
                _require_launchctl("bootstrap", _domain(), str(self.plist))
                if not self.loaded():
                    raise RuntimeError("The new LaunchAgent did not load")
        except BaseException:
            # SIGTERM from the host and Ctrl-C can interrupt either launchctl call.
            # Restore the previous job before propagating cancellation.
            if replacing:
                if self.loaded():
                    _require_launchctl("bootout", f"{_domain()}/{LABEL}")
                self._publish(*old)
            if loaded and not self.loaded():
                _require_launchctl("bootstrap", _domain(), str(self.plist))
            raise

    def _publish(self, plist: bytes | None, bundle: bytes | None) -> None:
        for path, data in ((self.runner, bundle), (self.plist, plist)):
            if data is None:
                path.unlink(missing_ok=True)
            else:
                write_bytes(path, data)


def _manage(action: str, report: dict | None = None) -> dict:
    job = Job.current()
    if report is None:
        report = {}
    report.update({
        "success": True,
        "supported": _supported(),
        "installed": False,
        "loaded": False,
        "plist": str(job.plist),
        "runner": str(job.runner),
        "log": str(job.log),
        "state": {},
    })
    if not _supported():
        if action != "status":
            raise RuntimeError("Automatic updates require macOS and a logged-in user")
        return report

    if action in ("install", "check"):
        bundle = _bundle()
        if action == "install":
            job.owned_files()
            job.loaded()
        report["result"] = _check(bundle)
        if action == "install":
            with job.exclusive():
                job.replace(job.definition(), bundle)
    elif action == "uninstall":
        job.owned_files()
        with job.exclusive():
            job.replace(None, None)

    plist, runner = job.owned_files()
    if plist is not None or runner is not None:
        report["loaded"] = job.loaded()
    if plist is not None:
        args = plistlib.loads(plist)["ProgramArguments"]
        report["installed"] = runner is not None or args[0] == "/bin/sh"
    state = _read(job.runner.with_name("last-release.json"))
    if state:
        report["state"] = _last_check(state)
    return report


def _pretty(report: dict) -> list[str]:
    if not report["success"]:
        return [report["error"], *report.get("result", {}).get("messages", [])]
    if not report["supported"]:
        return ["Automatic updates require macOS."]
    lines = list(report.get("result", {}).get("messages", []))
    lines.append("LaunchAgent loaded." if report["loaded"] else "LaunchAgent is not loaded.")
    state = report["state"]
    if state:
        release, date = state.get("version"), state.get("last_success_date")
        ahead = ", ".join(f"{label} {version}" for label, version in state.get("ahead", {}).items())
        if ahead:
            others = " Any other Claude Code copy was left unchanged too." if "Claude" in ahead else ""
            lines.append(f"Last successful check on {date}: release {release}.")
            lines.append(f"Already newer, so left unchanged: {ahead}.{others}")
        else:
            lines.append(f"Last verified {release} on {date}.")
    return lines


def run(args) -> int:
    report = {}
    try:
        _manage(args.action, report)
    except (
        OSError,
        RuntimeError,
        ValueError,
        TypeError,
        AttributeError,
        LookupError,
        subprocess.SubprocessError,
        plistlib.InvalidFileException,
    ) as error:
        # The plugin check may have finished before launchd rolled back the installation.
        checked = report.get("result")
        report = {"success": False, "supported": _supported(), "error": str(error)}
        if checked is not None:
            report["result"] = checked
    return print_json(report, int(not report["success"]), text=_pretty)
