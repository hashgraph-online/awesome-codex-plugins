"""Find a Chromium-family browser on this computer, and say in plain words when there is none or none may be started."""
from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import socket
import sys

# A browser named here wins; the second is the variable other tools already read.
OVERRIDES = ("NICODEEN_BROWSER", "CHROME_PATH")
MAC_APPS = ("Google Chrome", "Chromium", "Microsoft Edge", "Brave Browser")
COMMANDS = ("google-chrome-stable", "google-chrome", "chromium", "chromium-browser", "microsoft-edge-stable",
            "microsoft-edge", "brave-browser")
WINDOWS_PATHS = ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe",
                 "Chromium/Application/chrome.exe", "BraveSoftware/Brave-Browser/Application/brave.exe")
# Browsers that test tools download, by the folders and file names those tools use.
DOWNLOADS = ("chromium-*", "chrome/*", "chromium_headless_shell-*", "chrome-headless-shell/*")
EXECUTABLES = ("Google Chrome for Testing", "Chromium", "chrome", "chrome.exe", "headless_shell", "headless_shell.exe",
               "chrome-headless-shell", "chrome-headless-shell.exe")


class BrowserError(OSError):
    """The browser could not be found, started or driven; never a verdict on the page."""


def confined() -> None:
    """A host may run commands in a sandbox that refuses both the port a page is served from and the browser itself. Say so before either fails in its own words."""
    try:
        with socket.socket() as port:
            port.bind(("127.0.0.1", 0))
    except PermissionError as exc:
        raise BrowserError("This shell may open neither a port nor a browser, as in the sandbox some hosts run commands in. Run the same command outside it: "
                           "in Codex, ask for escalated permissions.") from exc


def _downloaded() -> list[Path]:
    """Browsers in the caches of Playwright and Puppeteer, newest first."""
    home = Path.home()
    caches = [Path(os.environ["PLAYWRIGHT_BROWSERS_PATH"])] if os.environ.get("PLAYWRIGHT_BROWSERS_PATH") else []
    caches += [home / "Library/Caches/ms-playwright", home / ".cache/ms-playwright", home / ".cache/puppeteer"]
    if local := os.environ.get("LOCALAPPDATA"):
        caches.append(Path(local, "ms-playwright"))

    def version(folder: Path) -> list[int]:
        return [int(part) for part in re.findall(r"\d+", folder.name)]

    found = []
    for pattern in DOWNLOADS:
        folders = sorted((folder for cache in caches for folder in cache.glob(pattern)), key=version, reverse=True)
        found += [path for folder in folders for path in folder.rglob("*") if path.name in EXECUTABLES and path.is_file()]
    return found


def locate(explicit: str | None = None) -> Path:
    """The browser to run: the one named, else an installed one, else one a test tool downloaded."""
    for source, value in (("--browser", explicit), *((name, os.environ.get(name)) for name in OVERRIDES)):
        if value:
            path = shutil.which(value) or value
            if not Path(path).is_file():
                raise BrowserError(f"{source} names no browser: {value}")
            return Path(path)
    if sys.platform == "darwin":
        installed = [root / f"{name}.app/Contents/MacOS/{name}" for name in MAC_APPS
                     for root in (Path("/Applications"), Path.home() / "Applications")]
    elif os.name == "nt":
        roots = [os.environ[name] for name in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA") if os.environ.get(name)]
        installed = [Path(root, path) for path in WINDOWS_PATHS for root in roots]
    else:
        installed = [Path(path) for name in COMMANDS if (path := shutil.which(name))]
    for path in installed:
        if path.is_file():
            return path
    if downloaded := _downloaded():
        return downloaded[0]
    raise BrowserError("No Chromium-family browser found. Install Chrome, Chromium, Edge or Brave, or name one with "
                       f"--browser or {OVERRIDES[0]}.")


def profile_home(browser: Path) -> str | None:
    """Ubuntu's packaged browser has a /tmp of its own, so its profile must lie in a folder both sides see."""
    common = Path.home() / "snap" / browser.name / "common"
    return str(common) if (str(browser).startswith("/snap/") or str(browser.resolve()).startswith("/snap/")) and common.is_dir() else None
