#!/usr/bin/env bash
# Run from a target package. Feed one target report on stdin, including for read-only audits.
set -euo pipefail
fail() { printf 'tracks: %s\n' "$1" >&2; exit 1; }
if [ "$#" -ne 3 ]; then
  printf 'usage: verify-tracks.sh STACK TRACKS detect|audit|apply < report.json\n' >&2; exit 2
fi
stack=$1 tracks=$2 mode=$3
case $mode in detect|audit|apply) ;; *) fail 'invalid mode' ;; esac
case $tracks in setup|architecture|performance|setup,architecture|setup,performance|architecture,performance|setup,architecture,performance) ;; *) fail 'invalid track order' ;; esac
case $stack in tauri|electron|expo|lynx|tanstack-start|nextjs|vite|astro|hono|axum|rust) ;; *) fail 'unsupported stack' ;; esac
base=$(cd "$(dirname "$0")/.." && pwd -P)
[ -s "$base/stacks/$stack/core.md" ] || fail 'missing guide'
case ,$tracks, in *,performance,*) [ -s "$base/rules/$stack/performance.md" ] || fail 'missing performance rules' ;; esac
# Keep the signal set, including competing app frameworks. A file name alone never wins a conflict.
signals=''
if [ -f package.json ]; then
  signals=$(jq -r '((.dependencies // {}) + (.devDependencies // {})) | keys[]' package.json) || fail 'invalid package.json'
fi
has() { grep -Fxq -- "$1" <<<"$signals"; }
exists() { local p; for p in "$@"; do if [ -f "$p" ]; then return 0; fi; done; return 1; }
app=''
choose() { [ -z "$app" ] || fail "conflict $app and $1"; app=$1; }
if has @tauri-apps/api || has @tauri-apps/cli || exists src-tauri/tauri.conf.json; then choose tauri; fi
if has electron || exists electron.vite.config.{ts,mts,js,mjs} forge.config.{ts,js,cjs} electron-builder.{yml,json}; then choose electron; fi
if has expo || { [ -f app.json ] && jq -e 'has("expo")' app.json >/dev/null; }; then choose expo; fi
if has @lynx-js/react || has @lynx-js/rspeedy || exists lynx.config.{ts,js,mjs}; then choose lynx; fi
if has @tanstack/react-start || has @tanstack/solid-start || has @tanstack/start; then choose tanstack-start; fi
if has next || exists next.config.{ts,js,mjs}; then choose nextjs; fi
if has astro || exists astro.config.{ts,js,mjs,cjs}; then choose astro; fi
if [ -z "$app" ] && has vite && has @tanstack/react-router; then app=vite; fi
crate_dep() {
  awk -v name="$1" '/^[[:space:]]*\[/ { deps=($0 ~ /^[[:space:]]*\[dependencies\]/) }
    deps && $0 ~ "^[[:space:]]*" name "[[:space:]]*([.=])" {found=1}
    END {exit !found}' Cargo.toml
}
case $stack in
  hono) has hono || fail 'missing hono' ;;
  axum|rust)
    if [ ! -f Cargo.toml ] || ! grep -Eq '^[[:space:]]*\[package\]' Cargo.toml; then fail 'missing Rust package'; fi
    axum=false
    if crate_dep axum || { [ -d src ] && grep -rEq 'axum::Router' src; }; then axum=true; fi
    if [ "$stack" = axum ]; then "$axum" || fail 'missing axum';
    elif "$axum" && ! crate_dep rmcp; then fail 'axum owns the crate'; fi ;;
  *) [ "$stack" = "$app" ] || fail "expected ${app:-supported stack}" ;;
esac
if [ "$mode" = detect ]; then
  printf 'stack=%s tracks=%s\n' "$stack" "$tracks"
  exit 0
fi
# The caller supplies the requested track list separately so omitted tracks cannot pass.
jq -es --arg stack "$stack" --arg tracks "$tracks" --arg mode "$mode" '
  def text: type=="string" and test("\\S");
  def metric: (.command|text) and .command==.after_command and (.unit|text) and (.before|type=="number") and (.after|type=="number") and
    ((.direction=="lower" and .after<.before) or (.direction=="higher" and .after>.before)) and .guards_pass==true;
  length==1 and (.[0] | .stack==$stack and .mode==$mode and (.signal|text) and .guide==("stacks/"+$stack+"/core.md") and
    (.tracks | type=="array" and map(.name)==($tracks|split(",")) and all(.[];
      (.evidence|text) and
      if $mode=="audit" then .status=="audit" and (has("measurements")|not)
      else .status=="pass" and (.command|text) and .exit==0 and
        (if .name=="performance" then (.measurements|type=="array" and length>=1 and length<=3 and all(.[]; metric)) else true end)
      end)))' >/dev/null || fail 'report order, evidence or measurement'
printf 'tracks valid\n'
