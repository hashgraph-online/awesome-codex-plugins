#!/usr/bin/env bash
# Offline check that NEOUGC_API_KEY is present and shaped like a NeoUGC key. Never prints the key
# and makes no network request; the server decides whether the key is valid (see references/api.md).
# Reads .env from the current directory if the variable is not already set.
set -uo pipefail
if [[ -z "${NEOUGC_API_KEY:-}" && -f .env ]]; then
  NEOUGC_API_KEY="$(grep -E '^NEOUGC_API_KEY=' .env | tail -1 | cut -d= -f2- | tr -d '"' | tr -d "'")"
fi
if [[ -z "${NEOUGC_API_KEY:-}" ]]; then
  echo "NEOUGC_API_KEY is not set. Create a key in neougc.com: Settings > Security & Data > API keys, then add NEOUGC_API_KEY=... to .env"
  exit 2
fi
if [[ ! "$NEOUGC_API_KEY" =~ ^neo_[A-Za-z0-9]{20,}$ ]]; then
  echo "NEOUGC_API_KEY does not look like a NeoUGC key (expected neo_ followed by letters and digits)."
  exit 2
fi
echo "ok: a key in the right format is set (not yet checked with the server)"
