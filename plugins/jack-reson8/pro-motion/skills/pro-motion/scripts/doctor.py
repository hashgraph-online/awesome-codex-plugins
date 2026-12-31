"""Read-only Pro Motion install check. Run from the installed shared core."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import sys

SKILLS = Path(__file__).resolve().parents[2]
ROUTES = {
    "web": ("scripts/web_gate.py", "scripts/award_proof.py", "assets/motion-lab/index.html",
            "references/web-kb/libraries.md", "references/web-kb/original-direction.md"),
    "mg": ("core/scripts/setup.sh", "core/scripts/tempo.py", "core/scripts/render-fast.js", "core/assets/template/film.html"),
    "p5": ("assets/tide.html", "references/digital-art-short.md", "core/scripts/seek-check.cjs"),
    "3d": ("scripts/finish.sh", "scripts/shot_probe.py", "references/blender-recipes.md"),
    "aigc": ("scripts/ai_film_gate.py", "scripts/shot_compiler.py", "references/film-system.md"),
}


def audit(root=SKILLS):
    issues = []
    for route, paths in ROUTES.items():
        base = root / ("pro-motion-" + route)
        for path in (*paths, "SKILL.md", "core/references/continuity.md", "core/scripts/tools_check.py"):
            if not (base / path).is_file():
                issues.append(f"{base.name}/{path} missing. Keep all five siblings and pro-motion together.")
        if (base / "SKILL.md").is_file():
            text = (base / "SKILL.md").read_text(encoding="utf8")
            front = text.split("---", 2)
            if len(front) != 3 or front[0] or f"name: {base.name}\n" not in front[1] or "description: " not in front[1]:
                issues.append(f"{base.name}: invalid name or missing description")
            for link in re.findall(r"\]\(([^()\s]+)\)", text):
                if not link.startswith(("http:", "https:", "#")) and not (base / link.split("#")[0]).exists():
                    issues.append(f"{base.name}: missing guide {link}")
    for directory in [root / "pro-motion", *(root / ("pro-motion-" + k) for k in ROUTES)]:
        for path in directory.rglob("*"):
            if path.is_symlink() and not path.exists():
                issues.append(f"Broken link: {path}")
    manifests = [root.parent / x / "plugin.json" for x in (".codex-plugin", ".claude-plugin")]
    if all(p.is_file() for p in manifests):
        if len({json.loads(p.read_text())["version"] for p in manifests}) != 1:
            issues.append("Codex and Claude plugin versions differ")
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skills", type=Path, default=SKILLS, help="directory containing all six sibling directories")
    parser.add_argument("--strict", action="store_true", help="also require all optional host tools")
    args = parser.parse_args()
    issues = audit(args.skills)
    for problem in issues:
        print("FAIL", problem)
    if not issues:
        print("PASS five routes, shared core, entry links and resources")
    missing = [cmd for cmd in ("git", "node", "npm", "ffmpeg", "ffprobe", "bash", "curl")
               if not shutil.which(cmd)]
    missing.extend(mod for mod in ("numpy", "scipy", "matplotlib", "PIL")
                   if importlib.util.find_spec(mod) is None)
    if not (shutil.which("blender") or Path("/Applications/Blender.app/Contents/MacOS/Blender").exists()):
        missing.append("Blender (3D only)")
    if not (any(shutil.which(cmd) for cmd in ("chromium", "google-chrome", "chromium-browser")) or
            Path(os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")).is_file()):
        missing.append("Chrome (set CHROME)")
    print("Optional dependencies missing: " + (", ".join(missing) if missing else "none detected"))
    return int(bool(issues or (args.strict and missing)))


if __name__ == "__main__":
    sys.exit(main())
