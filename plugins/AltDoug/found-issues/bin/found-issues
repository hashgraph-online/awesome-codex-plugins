#!/bin/sh
# Starts the program for this computer. Windows uses found-issues.exe itself.
# Its own place, also if a link or a relative path leads here. Old Macs have no realpath.
self=$(realpath "$0" 2>/dev/null) ||
  self=$(CDPATH= && cd "$(dirname "$0")" && cd "$(dirname "$(readlink "$0" || echo .)")" && pwd)/found-issues
here=${self%/*}
FOUND_ISSUES_SELF=$self
export FOUND_ISSUES_SELF
system=$(uname -sm)
case $system in
  "Darwin arm64") kind=mac-arm64 ;;
  "Darwin x86_64") kind=mac-x64 ;;
  "Linux aarch64" | "Linux arm64") kind=linux-arm64 ;;
  "Linux x86_64") kind=linux-x64 ;;
  MINGW* | MSYS* | CYGWIN*) exec "$here/found-issues.exe" "$@" ;;
  *) kind=none ;;
esac
program=$here/../programs/$kind/found-issues
if [ ! -f "$program" ]; then
  # A session on such a computer must not see an error at every start.
  [ "$1" = hook ] && exit 0
  echo "found-issues: this copy has no program for $system" >&2
  exit 1
fi
exec "$program" "$@"
