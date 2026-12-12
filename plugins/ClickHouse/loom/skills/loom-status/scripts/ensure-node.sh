#!/bin/sh
# LF line endings only (.gitattributes): sh reads a CR as part of a command.
# Claude Code's hooks run the `node` on its PATH; Codex's run through
# bin/loom-node, which finds Node 18+ on PATH, under a version manager or in
# the usual install directories.
#   ensure-node.sh --check   report only: exit 0 when ready, 1 when missing
#   ensure-node.sh           install Node when missing (root or sudo -n);
#                            exit 2 names what blocks the install
#   ensure-node.sh --path-node   internal: the `node` on PATH is Node 18+
set -eu

# path_node: the `node` on PATH is Node.js 18+; prints the line the launcher's
# --check prints.
path_node() {
  n=$(command -v node 2>/dev/null) || return 1
  v=$("$n" --version 2>/dev/null) || return 1
  m=${v#v}
  m=${m%%.*}
  case $m in '' | *[!0-9]*) return 1 ;; esac
  [ "$m" -ge 18 ] || return 1
  # fnm's per-shell link goes away with the shell: name the directory it points at.
  case $n in
    */fnm_multishells/*)
      if d=$(cd -P "${n%/*}" 2>/dev/null && pwd -P); then
        n=$d/${n##*/}
      fi
      ;;
  esac
  printf 'Loom hook runtime ready: %s (%s)\n' "$n" "$v"
}

# Before any command runs: the Dock check's PATH may hold only Node's directory.
if [ "${1:-}" = '--path-node' ]; then
  path_node
  exit
fi

LAUNCHER="$(dirname "$0")/../../../bin/loom-node"
CLAUDE_SETTINGS="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json"
SETUP_FILE=''
trap 'if [ -n "$SETUP_FILE" ]; then rm -f "$SETUP_FILE"; fi' EXIT HUP INT TERM

as_root() {
  if [ "$(id -u)" -eq 0 ]; then
    "$@"
  else
    sudo -n "$@"
  fi
}

require_privilege() {
  if [ "$(id -u)" -ne 0 ] && { ! command -v sudo >/dev/null 2>&1 || ! sudo -n true 2>/dev/null; }; then
    echo 'Node is required, but installation needs root or passwordless sudo. Run this helper from a privileged shell.' >&2
    exit 2
  fi
}

download_setup() {
  SETUP_FILE=$(mktemp "${TMPDIR:-/tmp}/loom-node-setup.XXXXXX")
  curl -fsSL --connect-timeout 10 --max-time 120 "$1" -o "$SETUP_FILE"
}

# Claude Code's hooks run the `node` on its PATH. Started from the Dock it has
# no shell profile, only HOME, the system PATH and its settings `env`: the
# user's settings.json, then the settings.json and settings.local.json of the
# directory it started in, then the managed settings (the MDM profile when it
# sets a key, else managed-settings.json and managed-settings.d), a later file
# winning. PATH_FROM is the file whose PATH won. A test can replace the
# managed locations.
MANAGED=${LOOM_CLAUDE_MANAGED_DIR:-/Library/Application Support/ClaudeCode}
MDM=${LOOM_CLAUDE_MDM_FILE:-/Library/Managed Preferences/com.anthropic.claudecode.plist}

# The Bash tool keeps a `cd` between calls, so the start directory is the
# nearest one up from here that holds this session's transcript, in a folder
# named for its path with each UTF-16 unit other than a letter or digit as `-`,
# as Claude Code's JavaScript names it.
start_dir() {
  case ${CLAUDE_CODE_SESSION_ID:-} in '' | *[!A-Za-z0-9_-]*) return 0 ;; esac
  sh "$LAUNCHER" -e '
    const fs = require("fs");
    const path = require("path");
    const [here, id, root] = process.argv.slice(1);
    const slug = (d) => d.replace(/[^A-Za-z0-9]/g, "-");
    for (let d = here; ; d = path.dirname(d)) {
      if (fs.existsSync(path.join(root, "projects", slug(d), `${id}.jsonl`))) {
        console.log(d);
        break;
      }
      if (d === path.dirname(d)) break;
    }' \
    "$(pwd -P)" "$CLAUDE_CODE_SESSION_ID" "${CLAUDE_CONFIG_DIR:-$HOME/.claude}" 2>/dev/null
}

gui_check() {
  start=$(start_dir)
  start=${start:-$PWD}
  PATH_FROM=
  # Started in the home directory, the project's settings.json is the user's.
  project_settings=$start/.claude/settings.json
  [ "$project_settings" -ef "$CLAUDE_SETTINGS" ] && project_settings=
  set -- HOME="$HOME" PATH=/usr/bin:/bin:/usr/sbin:/sbin
  settings=$(sh "$LAUNCHER" -e '
    const fs = require("fs");
    const read = (file) => {
      try {
        const text = file.endsWith(".plist")
          ? require("child_process").execFileSync("/usr/bin/plutil", ["-convert", "json", "-o", "-", file])
          : fs.readFileSync(file, "utf8");
        const doc = JSON.parse(text);
        return doc && typeof doc === "object" ? doc : {};
      } catch {
        return {};
      }
    };
    const [user, project, local, mdm, ...files] = process.argv.slice(1);
    const profile = read(mdm);
    const control = ["managedSourcesBehavior", "wslInheritsWindowsSettings"];
    const managed = Object.keys(profile).some((k) => !control.includes(k)) ? [mdm] : files;
    const env = {};
    for (const file of [user, project, local, ...managed]) {
      const add = read(file).env || {};
      if (typeof add.PATH === "string") console.log(`@${file}`);
      Object.assign(env, add);
    }
    for (const [k, v] of Object.entries(env))
      if (/^[A-Za-z_]\w*$/.test(k) && typeof v === "string" && !v.includes("\n"))
        console.log(`${k}=${v}`);' \
    "$CLAUDE_SETTINGS" "$project_settings" "$start/.claude/settings.local.json" \
    "$MDM" "$MANAGED/managed-settings.json" "$MANAGED"/managed-settings.d/*.json 2>/dev/null)
  while IFS= read -r kv; do
    case $kv in
      @*) PATH_FROM=${kv#@} ;;
      ?*) set -- "$@" "$kv" ;;
    esac
  done <<SETTINGS
$settings
SETTINGS
  env -i "$@" /bin/sh "$0" --path-node >/dev/null 2>&1
}

# How to fix a failed gui_check: in the file whose PATH won, or the user's
# settings.json when none sets one. A project's settings.json is shared, so
# its uncommitted settings.local.json takes this machine's PATH.
gui_fix() {
  [ -n "$project_settings" ] && [ "$PATH_FROM" = "$project_settings" ] \
    && PATH_FROM=$start/.claude/settings.local.json
  case $PATH_FROM in
    "$MDM" | "$MANAGED"/*)
      echo 'PATH comes from the managed settings in '"$PATH_FROM"', which override every other settings file: ask whoever manages this Mac to put that Node'"'"'s directory first.'
      ;;
    *)
      echo 'set PATH in the env block of '"${PATH_FROM:-$CLAUDE_SETTINGS}"' to the whole search path with that Node'"'"'s directory first, such as "/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin".'
      ;;
  esac
}

# CLAUDE_PLUGIN_ROOT decides when a caller exports it. Claude Code's Bash tool
# does not, so there the script's own path decides; on Windows that path may
# use backslashes.
claude_code() {
  [ -n "${CLAUDE_PLUGIN_ROOT:-}" ] && return 0
  case $0 in */.claude/plugins/* | *'\.claude\plugins\'*) return 0 ;; esac
  [ -n "${CLAUDE_CONFIG_DIR:-}" ] && case $0 in "$CLAUDE_CONFIG_DIR"/plugins/* | "$CLAUDE_CONFIG_DIR"'\plugins\'*) return 0 ;; esac
  return 1
}

# Codex runs its MCP header helper with HOME and PATH, and no LOOM_NODE.
# LOOM_NODE_SYSTEM_DIRS is kept when set, so a test can replace the fixed
# directories both runs search.
codex_helper_check() {
  set -- HOME="$HOME" PATH="$PATH"
  [ -n "${LOOM_NODE_SYSTEM_DIRS+x}" ] && set -- "$@" LOOM_NODE_SYSTEM_DIRS="$LOOM_NODE_SYSTEM_DIRS"
  env -i "$@" sh "$LAUNCHER" --check >/dev/null 2>&1
}

if [ "${1:-}" = '--check' ]; then
  if claude_code; then
    path_node || {
      if n=$(command -v node 2>/dev/null); then
        echo "loom: the first \`node\` on this PATH, $n ($("$n" --version 2>/dev/null || echo 'no version')), is not Node.js 18+; Claude Code's hooks run that one." >&2
      else
        echo 'loom: no `node` on this PATH; Claude Code'"'"'s hooks run the first one there.' >&2
      fi
      exit 1
    }
  else
    sh "$LAUNCHER" --check || exit 1
  fi
  # On Windows a GUI app gets the user's PATH, and Codex runs no launcher.
  case "$(uname -s)" in Darwin | Linux) ;; *) exit 0 ;; esac
  if claude_code; then
    # A Linux desktop session's PATH already holds /usr/local/bin and the
    # like; only a macOS Dock launch has the bare system PATH.
    [ "$(uname -s)" = Darwin ] || exit 0
    gui_check || echo 'Found only with this shell'"'"'s environment: Claude Code started from the Dock or a desktop launcher finds no Node.js 18+ as `node`. Fix: '"$(gui_fix)"
  else
    codex_helper_check || echo 'The MCP header helper, which Codex runs without LOOM_NODE or a version manager'"'"'s variables, finds no Node. Put that Node'"'"'s directory on the PATH Codex starts with.'
  fi
  exit 0
fi

# ready: the Node this client's hooks run is Node 18+.
ready() {
  if claude_code; then
    path_node
  else
    sh "$LAUNCHER" --check 2>/dev/null
  fi
}

if ready; then
  exit 0
fi

if ! claude_code && [ -n "${LOOM_NODE:-}" ]; then
  echo "LOOM_NODE=$LOOM_NODE is not Node.js 18+, and it wins over any install; fix or unset it." >&2
  exit 2
fi

case "$(uname -s)" in
  Linux)
    require_privilege
    if command -v apt-get >/dev/null 2>&1; then
      if ! command -v curl >/dev/null 2>&1; then
        as_root apt-get update
        as_root apt-get install -y curl
      fi
      download_setup 'https://deb.nodesource.com/setup_22.x'
      as_root bash "$SETUP_FILE"
      as_root apt-get install -y nodejs
    elif command -v dnf >/dev/null 2>&1 || command -v yum >/dev/null 2>&1; then
      pkg=dnf
      command -v dnf >/dev/null 2>&1 || pkg=yum
      if ! command -v curl >/dev/null 2>&1; then
        as_root "$pkg" install -y curl
      fi
      download_setup 'https://rpm.nodesource.com/setup_22.x'
      as_root bash "$SETUP_FILE"
      as_root "$pkg" install -y nodejs
    elif command -v apk >/dev/null 2>&1; then
      as_root apk add --no-cache nodejs
    else
      echo 'Unsupported Linux package manager; install Node.js 18+ on PATH.' >&2
      exit 2
    fi
    ;;
  Darwin)
    if ! command -v brew >/dev/null 2>&1; then
      echo 'Homebrew is needed to install Node.js automatically on macOS.' >&2
      exit 2
    fi
    brew upgrade node || brew install node
    ;;
  *)
    echo 'No installer for this OS; install Node.js 18+ on PATH.' >&2
    exit 2
    ;;
esac

# After an install: Claude Code needs it first on PATH; the launcher says
# itself what it found.
if claude_code; then
  path_node || {
    echo "Node.js was installed, but the first \`node\` on this PATH, $(command -v node || echo none) ($(node --version 2>/dev/null || echo 'no version')), is not Node.js 18+; put Node.js 18+ first on PATH." >&2
    exit 2
  }
else
  sh "$LAUNCHER" --check || exit 2
fi
if claude_code && [ "$(uname -s)" = Darwin ] && ! gui_check; then
  echo 'Claude Code started from the Dock or a desktop launcher still finds no Node.js 18+ as `node`. Fix: '"$(gui_fix)"
fi
echo 'Restart the coding-agent session.'
