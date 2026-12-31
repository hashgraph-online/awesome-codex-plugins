#!/bin/sh
# The packager binds this entry to exactly one layout. Never search PATH for jops.
set -eu
layout=github

fail() { printf '%s\n' "JOps: $*" >&2; exit 2; }
case $0 in
    /*) script=$0 ;;
    *)  script=$PWD/$0 ;;
esac
root=$(CDPATH= cd -P "${script%/*}/.." && pwd -P)
case $(command -p uname -s) in
    Darwin) os=darwin ;;
    Linux)  os=linux ;;
    *) fail "Expected macOS or Linux." ;;
esac
case $(command -p uname -m) in
    x86_64|amd64) arch=amd64 ;;
    arm64|aarch64) arch=arm64 ;;
    *) fail "Expected x64 or ARM64." ;;
esac
target=$os-$arch
[ "${1-}" != -- ] || shift

case $layout in
    github) exe=$root/bin/$target/jops ;;
    "$target") exe=$root/bin/jops ;;
    source)
        # Keep relative outputs in the caller's directory and preserve CLI exit codes.
        tmp=$(command -p mktemp -d /tmp/jops.XXXXXXXX)
        trap 'command -p rm -f "$tmp/jops"; command -p rmdir "$tmp"' 0
        (
            unset JENKINS_URL JENKINS_USER JENKINS_TOKEN JENKINS_AUTH_SECRET
            GOOS=$os GOARCH=$arch CGO_ENABLED=0 GOWORK=off go build -C "$root" -buildvcs=false -o "$tmp/jops" ./tools/jops
        ) || fail "Cannot build jops from source. Check Go and the checkout."
        status=0
        "$tmp/jops" "$@" || status=$?
        exit "$status" ;;
    *) fail "This bundle targets $layout. Install the $target bundle." ;;
esac
[ -f "$exe" ] && [ -x "$exe" ] && [ ! -L "$exe" ] || fail "Missing or unusable $target binary. Reinstall the bundle."
exec "$exe" "$@"
