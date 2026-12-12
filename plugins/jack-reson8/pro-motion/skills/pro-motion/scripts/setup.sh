#!/usr/bin/env bash
# setup.sh [project_dir] [--yes] — prepare a project folder for an MG film.
# Copies the template (film.html, film.js, motion-lib.js, fonts) and tools into the folder.
# Installing packages needs the user's yes: it lists what would be installed and stops unless --yes is passed
# (Claude: show this list to the user and rerun with --yes only after they agree).
set -euo pipefail
SKILL="$(cd "$(dirname "$0")/.." && pwd)"
YES=0; ARGS=(); for a in "$@"; do [ "$a" = "--yes" ] && YES=1 || ARGS+=("$a"); done
DIR="${ARGS[0]:-.}"; mkdir -p "$DIR"; cd "$DIR"
# Preserve customized files and avoid copying caches, local downloads or test fixtures.
mkdir -p tools music out stills
python3 - "$SKILL" <<'COPY'
from pathlib import Path
import shutil
import sys
base = Path(sys.argv[1])
def add(src, dest):
    if not dest.exists() and not dest.is_symlink():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
template = base / "assets/template"
if not Path("film.js").exists():
    for src in template.rglob("*"):
        if src.is_file() and not src.name.startswith("."):
            add(src, src.relative_to(template))
else:
    print("Keeping existing film.js and project assets")
for src in (base / "scripts").iterdir():
    if src.name in ("setup.sh", "doctor.py") or src.name.startswith("test_"):
        continue
    if src.is_file() and src.suffix in (".sh", ".js", ".cjs", ".swift", ".py"):
        add(src, Path("tools") / src.name)
COPY
PUPPETEER_VERSION=24.10.2; FFMPEG_STATIC_VERSION=5.2.0
if [ ! -d tools/node_modules/puppeteer ] || [ ! -d tools/node_modules/ffmpeg-static ]; then
  if [ "$YES" -ne 1 ]; then
    echo "Needs npm packages in $DIR/tools (no bundled browser download):"
    echo "  puppeteer@$PUPPETEER_VERSION  ffmpeg-static@$FFMPEG_STATIC_VERSION"
    echo "Rerun with --yes to install them."; exit 2
  fi
  (cd tools && { [ -f package.json ] || npm init -y >/dev/null; } && PUPPETEER_SKIP_DOWNLOAD=1 npm i --save-exact "puppeteer@$PUPPETEER_VERSION" "ffmpeg-static@$FFMPEG_STATIC_VERSION")
fi
chmod +x tools/node_modules/ffmpeg-static/ffmpeg 2>/dev/null || true
python3 -c "import numpy, scipy, matplotlib, PIL" 2>/dev/null || echo "⚠︎ python deps missing (ask the user before installing): pip3 install numpy scipy matplotlib Pillow"
B=$(node tools/render-fast.js --find-chrome 2>/dev/null) && echo "browser: $B" || echo "⚠︎ no Chrome/Chromium found — install one or set CHROME=/path/to/chrome"
echo "ready: put your track at music/track.mp3, then run tools/analyze_music.py (see SKILL.md §2)"
