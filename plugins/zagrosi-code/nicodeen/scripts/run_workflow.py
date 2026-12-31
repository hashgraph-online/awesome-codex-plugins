"""Start an interactive nicodeen workflow using the user's installed coding host."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
PROMPT_FLAGS = {
    "antigravity": "--prompt-interactive",
    "copilot": "--interactive", "gemini": "--prompt-interactive", "grok": "--",
    "opencode": "--prompt", "qwen": "--prompt-interactive", "vibe": "--",
}
# Expose the selected package so a skill can also read its siblings and run their helper.
PACKAGE_FLAGS = {
    "copilot": ("--plugin-dir", "--add-dir"), "gemini": ("--include-directories",),
    "qwen": ("--include-directories",), "vibe": ("--add-dir",),
}
NPM_PACKAGES = {
    "copilot": ("@github/copilot",), "gemini": ("@google/gemini-cli",),
    "kimi": ("@moonshot-ai/kimi-code",), "opencode": ("@opencode/cli", "opencode-ai"),
    "qwen": ("@qwen-code/qwen-code",),
}
# npm's final command passes %* to the quoted package bin, relative to the shim.
NPM_TARGET = re.compile(r'"%(?:dp0%|~dp0)[\\/]*([^"\r\n]+)"[ \t]+%\*\s*\Z', re.IGNORECASE)


def npm_entrypoint(host: str, shim: Path) -> Path | None:
    packages = NPM_PACKAGES.get(host)
    if not packages:
        return None
    modules = shim.parent.parent if shim.parent.name == ".bin" else shim.parent / "node_modules"
    try:
        match = NPM_TARGET.search(shim.read_text(encoding="utf-8-sig"))
        if not match:
            return None
        target = (shim.parent / match[1].replace("\\", "/")).resolve()
        for name in packages:
            package = (modules / name).resolve()
            if target.is_relative_to(package) and target.is_file():
                binaries = json.loads((package / "package.json").read_text(encoding="utf-8"))["bin"]
                entry = binaries[host] if isinstance(binaries, dict) else binaries
                if (package / entry).resolve() == target:
                    return target
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def host_command(host: str) -> list[str]:
    executable = shutil.which(host)
    if not executable:
        raise FileNotFoundError(f"Install {host} and add it to PATH.")
    path = Path(executable).absolute()
    if path.suffix.lower() not in {".bat", ".cmd"}:
        return [str(path)]

    # Windows npm shims run cmd.exe, which would reinterpret the task as shell text.
    entry = npm_entrypoint(host, path)
    if entry:
        if entry.suffix.lower() == ".exe":
            return [str(entry)]
        node = shutil.which("node.exe")
        if node:
            return [str(Path(node).absolute()), str(entry)]
    raise ValueError(f"Cannot run {path} safely. Install a native {host} executable"
                     " or use an official npm installation with Node.js on PATH.")


def opencode_mode(command: list[str], target: Path) -> list[str]:
    version = subprocess.run([*command, "--version"], cwd=target, capture_output=True,
                             text=True, timeout=10)
    match = re.fullmatch(r"(?:opencode )?v?([12])\.\d+\.\d+(?:[-+][^\s]+)?", version.stdout.strip())
    if version.returncode or not match:
        raise ValueError("Unsupported OpenCode version. Install OpenCode 1.x or 2.x.")
    return ["mini"] if match[1] == "2" else []


def verify_antigravity_model(command: list[str], model: str, target: Path) -> None:
    # The interactive CLI silently runs unknown slugs on its default model.
    catalog = subprocess.run([*command, "models"], cwd=target, stdin=subprocess.DEVNULL,
                             capture_output=True, encoding="utf-8", timeout=30)
    if catalog.returncode:
        raise ValueError("Could not list Antigravity models. Run 'agy models' in the target project.")
    if not any(row.startswith(model + "\t") for row in catalog.stdout.splitlines()):
        raise ValueError("Unknown Antigravity model. Select an exact slug from 'agy models'.")


def run_kimi(command: list[str], *, model: str, target: Path, plugin_root: Path,
             prompt: str, dry_run: bool) -> int:
    """Hand a task to the Kimi TUI. Its --prompt mode silently approves ordinary tool calls."""
    first_turn = "/skill:nicodeen Follow request.md in the additional nicodeen-request directory."
    args = [*command, "--add-dir", str(plugin_root), "--model", model, "--add-dir"]
    if dry_run:
        print(json.dumps({"argv": [*args, "<temporary-directory>/nicodeen-request"],
                          "cwd": str(target), "first_turn": first_turn, "request": prompt}))
        return 0

    with tempfile.TemporaryDirectory(prefix="nicodeen-kimi-") as temporary:
        directory = Path(temporary) / "nicodeen-request"
        directory.mkdir()
        (directory / "request.md").write_bytes(prompt.encode("utf-8"))
        print(f"Enter this first message in Kimi:\n{first_turn}", file=sys.stderr, flush=True)
        return subprocess.run([*args, str(directory)], cwd=target).returncode


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", choices=sorted({*PROMPT_FLAGS, "kimi"}))
    parser.add_argument("--model", required=True, help="Exact host model ID (provider/model for OpenCode)")
    parser.add_argument("--target-dir", type=Path, default=Path.cwd(), help="Project directory (default: current)")
    parser.add_argument("--dry-run", action="store_true", help="Print native arguments and working directory as JSON")
    parser.add_argument("task", help="Your request as a single argument")
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.error("The nicodeen helper requires Python 3.11 or newer.")

    model_words = args.model.split()
    if model_words != [args.model] or args.model.startswith("-") or not args.model.isprintable():
        parser.error("Give a model ID without whitespace or leading hyphens.")
    provider, _, model = args.model.partition("/")
    if args.host == "opencode" and not (provider and model):
        parser.error("OpenCode requires a provider/model ID.")
    if args.host == "copilot" and args.model.lower() in {"auto", "fusion"}:
        parser.error("Choose a specific Copilot model. Auto and Fusion enable model routing.")
    if args.host == "qwen" and "," in args.model:
        parser.error("Choose a single Qwen model ID without commas.")
    if not args.task.strip():
        parser.error("Give a nonempty task.")
    target = args.target_dir.resolve()
    if not target.is_dir():
        parser.error(f"Target directory does not exist: {target}")

    skill = ROOT / "skills/nicodeen/SKILL.md"
    helper = ROOT / "scripts/zagrosi_skills.py"
    if not (skill.is_file() and helper.is_file()):
        parser.error("Run this launcher from a complete nicodeen installation.")
    activation = f"Activate the installed nicodeen skill from {skill}. "
    if args.host == "antigravity":
        linked_skill = target / ".agents/skills/nicodeen/SKILL.md"
        if not args.dry_run and (not linked_skill.is_file() or linked_skill.resolve() != skill.resolve()):
            parser.error(f"Register {skill.parent} at {linked_skill.parent} before launching Antigravity.")
        activation = (f"Read and follow the nicodeen skill at {linked_skill}. "
                      f"Verify this project link resolves to {skill}. ")
    prompt = (activation +
              "Resolve symlinks when checking its location. If it is missing or comes from another "
              "installation, stop and report its location. "
              f"Run the bundled helper at {helper} with {sys.executable}. Use the current working directory as the target.\n\n"
              f"Follow the target project's contribution rules when editing it.\n\n{args.task}")
    try:
        executable = "agy" if args.host == "antigravity" else args.host
        need_executable = args.host == "opencode" or not args.dry_run
        command = host_command(executable) if need_executable else [executable]
        if args.host == "antigravity" and not args.dry_run:
            verify_antigravity_model(command, args.model, target)
        if args.host == "kimi":
            return run_kimi(command, model=args.model, target=target, plugin_root=ROOT,
                            prompt=prompt, dry_run=args.dry_run)
        arguments = []
        for flag in PACKAGE_FLAGS.get(args.host, ()):
            arguments.extend([flag, str(ROOT)])
        if args.host == "antigravity":
            # agy derives both its primary workspace and native shell directory from --add-dir.
            arguments.extend(["--add-dir", str(target)])
        if args.host == "qwen":
            # Override the user's configured fallback chain on capacity errors for this session.
            arguments.extend(["--fallback-model", args.model])
        arguments.extend(["--model", args.model, PROMPT_FLAGS[args.host], prompt])
        if args.host == "opencode":
            arguments = [*opencode_mode(command, target), *arguments]
        # Copilot BYOK may otherwise send an inherited wire model regardless of --model.
        overrides = {}
        if args.host == "copilot" and os.environ.get("COPILOT_PROVIDER_WIRE_MODEL"):
            overrides["COPILOT_PROVIDER_WIRE_MODEL"] = args.model
        if args.dry_run:
            preview = {"argv": [executable, *arguments], "cwd": str(target)}
            if overrides:
                preview["env"] = overrides
            print(json.dumps(preview))
            return 0
        env = {**os.environ, **overrides} if overrides else None
        return subprocess.run([*command, *arguments], cwd=target, env=env).returncode
    except FileNotFoundError as error:
        print(error, file=sys.stderr)
        return 127
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(error, file=sys.stderr)
        return 126
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
