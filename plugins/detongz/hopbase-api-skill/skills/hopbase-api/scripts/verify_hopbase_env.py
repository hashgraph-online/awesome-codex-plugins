#!/usr/bin/env python3
"""Safe, read-only HopBase environment & /v1/models health check.

Zero third-party dependencies (Python 3.8+ stdlib only).
NEVER prints full API keys or secret values.

Usage:
    python3 scripts/verify_hopbase_env.py
    python3 scripts/verify_hopbase_env.py --env-var ANTHROPIC_AUTH_TOKEN
    python3 scripts/verify_hopbase_env.py --offline
"""

import argparse
import datetime
import json
import os
import sys
import urllib.error
import urllib.request

DEFAULT_MODELS_URL = "https://api.hop-base.com/v1/models"
KEY_CANDIDATES = (
    "HOPBASE_API_KEY",
    "ANTHROPIC_AUTH_TOKEN",
    "OPENAI_API_KEY",
    "HOPBASE_CLAUDE_API_KEY",
    "HOPBASE_OPENAI_API_KEY",
    "HOPBASE_GEMINI_API_KEY",
)

SPOTLIGHT_MODEL_IDS = (
    "claude-sonnet-5-6",
    "claude-opus-5-6",
    "kling-v4-5-preview",
    "gpt-image-2.6-flare",
    "gpt-image-2.6-sunburst",
    "gemini-nano-banana-3",
    "deepseek-v4.1-flash-1017-sg",
    "dreamina-seedance-2-5-260628",
)


def mask_secret(value):
    if not value:
        return "NOT SET"
    trimmed = value.strip()
    prefix = trimmed[:4] if len(trimmed) >= 8 else "***"
    whitespace_warn = " [WARNING: leading/trailing whitespace detected!]" if trimmed != value else ""
    return "{}*** (len={}){}".format(prefix, len(trimmed), whitespace_warn)


def check_deepseek_offpeak_utc8():
    utc_now = datetime.datetime.now(datetime.timezone.utc)
    bj_now = utc_now + datetime.timedelta(hours=8)
    weekday = bj_now.weekday()  # 0=Mon .. 6=Sun
    hour = bj_now.hour
    is_peak = weekday < 5 and ((9 <= hour < 12) or (14 <= hour < 18))
    window = "PEAK (full list rate $0.2941 in / $1.176 out)" if is_peak else "OFF-PEAK (50% half-price rate ~$0.1471 in / ~$0.5882 out)"
    return bj_now.strftime("%Y-%m-%d %H:%M UTC+8 (%a)"), window


def check_base_urls():
    issues = []
    anth_base = os.environ.get("ANTHROPIC_BASE_URL", "")
    if anth_base:
        cleaned = anth_base.rstrip("/")
        print("  ANTHROPIC_BASE_URL : {}".format(anth_base))
        if cleaned.endswith("/v1"):
            issues.append(
                "ANTHROPIC_BASE_URL ends with '/v1' ({}). Remove '/v1' to avoid 404 /v1/v1/messages!".format(
                    anth_base
                )
            )
        elif cleaned == "https://api.hop-base.com":
            print("  [OK] Root base URL (no /v1) — correct for Claude Code direct HK/SG access (no VPN needed, live-tested 2026-12-25).")
        elif "hop-base.com" in cleaned:
            issues.append(
                "ANTHROPIC_BASE_URL for hop-base.com should be https://api.hop-base.com (root, no path suffix); got {}.".format(
                    anth_base
                )
            )
    else:
        print("  ANTHROPIC_BASE_URL : (unset — recommended: https://api.hop-base.com, root URL without /v1, no VPN needed from HK/SG)")

    oai_base = os.environ.get("OPENAI_BASE_URL", "")
    if oai_base:
        print("  OPENAI_BASE_URL    : {}".format(oai_base))
        if "hop-base.com" in oai_base and not oai_base.rstrip("/").endswith("/v1"):
            issues.append(
                "OPENAI_BASE_URL points to hop-base.com without '/v1' ({}). Expected https://api.hop-base.com/v1.".format(
                    oai_base
                )
            )
    else:
        print("  OPENAI_BASE_URL    : (unset — recommended: https://api.hop-base.com/v1)")

    gemini_base = os.environ.get("GOOGLE_GEMINI_BASE_URL", "")
    if gemini_base:
        print("  GOOGLE_GEMINI_BASE : {}".format(gemini_base))

    return issues


def fetch_models(api_key, timeout=15):
    req = urllib.request.Request(
        DEFAULT_MODELS_URL,
        headers={
            "Authorization": "Bearer " + api_key.strip(),
            "Accept": "application/json",
            "User-Agent": "hopbase-api-skill/0.1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def main():
    parser = argparse.ArgumentParser(
        description="Read-only HopBase environment & /v1/models health checker (logs zero secrets)."
    )
    parser.add_argument(
        "--env-var",
        help="Specific environment variable name holding the HopBase API key.",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Skip live GET /v1/models network check and validate local env vars only.",
    )
    args = parser.parse_args()

    print("=== HopBase Environment Check (Read-Only, Secrets Redacted) ===")
    bj_time, ds_window = check_deepseek_offpeak_utc8()
    print("  Beijing time       : {} -> DeepSeek V4.1 Flash: {}".format(bj_time, ds_window))

    issues = check_base_urls()

    selected_var = None
    selected_key = None
    if args.env_var:
        selected_var = args.env_var
        selected_key = os.environ.get(args.env_var, "")
        print("  {:<18} : {}".format(selected_var, mask_secret(selected_key)))
    else:
        for name in KEY_CANDIDATES:
            val = os.environ.get(name, "")
            if val:
                print("  {:<18} : {}".format(name, mask_secret(val)))
                if not selected_key:
                    selected_var = name
                    selected_key = val
        if not selected_key:
            print("  HOPBASE_API_KEY    : NOT SET")

    if issues:
        print("\n[!] Configuration warnings:")
        for item in issues:
            print("  - " + item)

    if args.offline:
        print("\nOffline mode: skipped GET /v1/models check.")
        return 1 if issues else 0

    if not selected_key:
        print(
            "\n[!] No HopBase API key found in environment. Export HOPBASE_API_KEY locally and re-run:\n"
            "    export HOPBASE_API_KEY='sk-...'\n"
            "    python3 scripts/verify_hopbase_env.py"
        )
        return 2

    print("\nChecking GET {} using ${}...".format(DEFAULT_MODELS_URL, selected_var))
    try:
        status, payload = fetch_models(selected_key)
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", errors="replace")[:300]
        except Exception:
            pass
        print("[FAIL] HTTP {} from /v1/models".format(exc.code))
        if exc.code == 401:
            print("  Hint: Verify your key starts with 'sk-' and has not been revoked.")
        elif exc.code == 402:
            print("  Hint: Account balance or per-key spend cap reached (402 insufficient_quota).")
        elif exc.code == 429:
            print("  Hint: Concurrency cap reached; retry with backoff.")
        if body:
            print("  Response snippet: " + body)
        return 1
    except Exception as exc:
        print("[FAIL] Network error reaching /v1/models: {}".format(exc))
        return 1

    models = payload.get("data", []) if isinstance(payload, dict) else []
    ids = sorted(m.get("id", "") for m in models if isinstance(m, dict) and m.get("id"))
    id_set = set(ids)
    print("[OK] HTTP {} — {} model(s) enabled for ${}".format(status, len(ids), selected_var))
    print("  Preflight cost: $0 (read-only GET /v1/models — zero generation tokens or tasks created).")
    print("\nSpotlight / target model scope on this key:")
    for mid in SPOTLIGHT_MODEL_IDS:
        mark = "IN SCOPE" if mid in id_set else "NOT IN KEY SCOPE"
        print("  {:<28} : {}".format(mid, mark))
    print("  Note: HopBase does NOT list Seedance 2.6 or Google Veo in the 2026-12-25 live pricing catalog (never guess IDs).")
    print("  Groups reminder: deepseek-v4.1-flash-1017-sg needs 'DeepSeek Singapore Data Center'; gpt-image-2.6-* needs 'GPT Image (all models)'.")

    if ids:
        preview = ids[:20]
        print("\n  Sample model IDs:")
        for mid in preview:
            print("    - " + mid)
        if len(ids) > 20:
            print("    ... and {} more".format(len(ids) - 20))

    print("\nusage.cost_usd reconciliation reminder:")
    print("  - Actual USD deducted is usage.cost_usd (CNY in usage.cost), NOT pre-run list estimates.")
    print("  - Async tasks: read terminal GET /v1/video/tasks/{id} (or /api/v1/tasks/{id}, /v1/images/tasks?task_id=...) usage.cost_usd; absent while running; 0 on unbilled failures.")
    print("  - Non-streaming chat/images/Anthropic: body usage.cost_usd and X-HopBase-Cost-USD header; streaming SSE omits both -> use console Usage CSV (official cost x discount / FX = charged).")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
