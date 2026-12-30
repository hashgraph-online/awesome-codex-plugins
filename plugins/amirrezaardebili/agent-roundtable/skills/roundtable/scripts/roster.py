#!/usr/bin/env python3
"""Read-only local Roundtable planner. No native agent dispatch or API calls."""
import argparse
import json
import os
from pathlib import Path
import re
import sys

CATALOG = Path(__file__).resolve().parents[1] / "references" / "roles.md"
ROLE_PATTERN = re.compile(r"^\| `(roundtable_[a-z0-9_]+)` \|", re.MULTILINE)
MAX_POLICY_BYTES = 65536
KEYS = {"mode", "enable", "disable", "only", "shortlist", "available",
        "max_participants", "max_opinion_words", "challenge_rounds"}


class PolicyError(ValueError):
    """Validation failure with no user-provided data in the diagnostic."""


def catalog_roles():
    data = CATALOG.read_text(encoding="utf-8")
    roles = ROLE_PATTERN.findall(data)
    if not roles or len(roles) != len(set(roles)):
        raise PolicyError("bundled role directory is invalid")
    return roles


def read_policy(path):
    if path is None:
        return {}
    try:
        if path.is_symlink() or not path.is_file():
            raise PolicyError("policy must be a regular JSON file")
        with path.open("rb") as f:
            data = f.read(MAX_POLICY_BYTES + 1)
        if len(data) > MAX_POLICY_BYTES:
            raise PolicyError("policy is too large")
        def no_duplicate_keys(pairs):
            obj = {}
            for key, value in pairs:
                if key in obj:
                    raise PolicyError("duplicate policy key")
                obj[key] = value
            return obj
        result = json.loads(data, object_pairs_hook=no_duplicate_keys)
    except (OSError, UnicodeError, json.JSONDecodeError):
        raise PolicyError("policy cannot be read as JSON") from None
    if not isinstance(result, dict):
        raise PolicyError("policy must be a JSON object")
    if set(result) - KEYS:
        raise PolicyError("policy contains unsupported keys")
    return result


def plan(policy=None, roles=None):
    if policy is None:
        policy = {}
    if not isinstance(policy, dict) or set(policy) - KEYS:
        raise PolicyError("policy must be an object with supported keys")
    roles = catalog_roles() if roles is None else list(roles)
    known = set(roles)

    def role_list(key):
        value = policy.get(key, [])
        if (not isinstance(value, list) or len(value) > len(roles) or
                any(not isinstance(x, str) or x not in known for x in value) or
                len(set(value)) != len(value)):
            raise PolicyError("invalid or duplicate role ID in policy")
        return value

    def integer(key, default, low, high):
        value = policy.get(key, default)
        if type(value) is not int or not low <= value <= high:
            raise PolicyError("invalid numeric budget")
        return value

    mode = policy.get("mode", "all")
    if mode not in ("all", "smart", "manual"):
        raise PolicyError("mode must be all, smart or manual")
    enable, disable = role_list("enable"), role_list("disable")
    if set(enable) & set(disable):
        raise PolicyError("a role cannot be enabled and disabled together")
    only, shortlist, available = (role_list(k) for k in ("only", "shortlist", "available"))
    if mode == "manual" and "only" not in policy:
        raise PolicyError("manual mode requires an explicit only list")
    if mode != "manual" and "only" in policy:
        raise PolicyError("only is valid in manual mode")
    if mode != "smart" and "shortlist" in policy:
        raise PolicyError("shortlist is valid in smart mode")
    if mode == "smart" and "shortlist" not in policy:
        raise PolicyError("smart mode requires an explicit ordered shortlist")
    enabled = known if mode != "manual" else set(only)
    enabled = (enabled | set(enable)) - set(disable)
    if mode == "manual":
        order = list(dict.fromkeys(only + enable))
    elif mode == "smart":
        order = shortlist
    else:
        order = roles
    selected_candidates = set(order)
    cap = integer("max_participants", len(roles), 0, len(roles))
    words = integer("max_opinion_words", 120, 25, 1000)
    rounds = integer("challenge_rounds", 1, 0, 2)
    verified = "available" in policy
    available_set = set(available)
    possible = [role for role in order if role in enabled and
                (not verified or role in available_set)]
    planned_order = possible[:cap]
    selected = set(planned_order)
    counts = dict.fromkeys(("planned", "disabled", "not_applicable", "unavailable", "budget_deferred"), 0)
    roster = []
    for role in roles:
        if role not in enabled:
            state, reason = "disabled", "Disabled by user policy."
        elif role not in selected_candidates:
            state, reason = "not_applicable", "Not in the explicit shortlist."
        elif verified and role not in available_set:
            state, reason = "unavailable", "Not in the supplied verified host availability list."
        elif role not in selected:
            state, reason = "budget_deferred", "Outside the explicit participant cap."
        else:
            state = "planned"
            reason = ("Included in the supplied host availability list; dispatch not attempted."
                      if verified else "Host availability unknown; verify before dispatch.")
        counts[state] += 1
        roster.append({"role": role, "enabled": role in enabled, "state": state, "reason": reason})
    return {
        "status": "planned",
        "mode": mode,
        "availability": "supplied" if verified else "unknown",
        "roster": roster,
        "planned_order": planned_order,
        "counts": {"total": len(roles), "enabled": len(enabled), **counts},
        "budget": {
            "max_participants": cap, "max_opinion_words": words,
            "challenge_rounds": rounds,
            "planned_initial_calls": len(planned_order),
            "max_challenge_calls": len(planned_order) * rounds,
            "max_specialist_calls": len(planned_order) * (1 + rounds),
            "initial_opinion_word_cap_guidance": len(planned_order) * words,
        },
        "planned_initial_calls": len(planned_order),
        "note": ("Planning only: no dispatch, API calls, tokens, responses or votes. Verify actual host roles and confirm the roster and budget before starting. "
                 "Word limits are guidance, not token estimates. Share concise relevant disagreement summaries only; challenge rounds are ceilings, not mandatory.")
    }


class QuietParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Roster error: invalid arguments; use --help for supported flags.\n")

def main(argv=None):
    parser = QuietParser(description=__doc__)
    parser.add_argument("--policy", type=Path, help="Explicit JSON policy path.")
    parser.add_argument("--mode", choices=("all", "smart", "manual"))
    parser.add_argument("--enable", action="append", default=[], metavar="ROLE")
    parser.add_argument("--disable", action="append", default=[], metavar="ROLE")
    parser.add_argument("--only", action="append", metavar="ROLE", help="Manual list, repeat for each role.")
    parser.add_argument("--shortlist", action="append", metavar="ROLE", help="Ordered smart list.")
    parser.add_argument("--max-participants", type=int)
    parser.add_argument("--max-opinion-words", type=int)
    parser.add_argument("--challenge-rounds", type=int)
    parser.add_argument("--output", type=Path, help="Explicit new private output; never overwrites.")
    args = parser.parse_args(argv)
    try:
        policy = read_policy(args.policy)
        # Validate before overlay, including malformed policy values.
        for key in ("enable", "disable"):
            if key in policy and not isinstance(policy[key], list):
                raise PolicyError("invalid toggle list")
        if set(args.enable) & set(args.disable):
            raise PolicyError("a role cannot be enabled and disabled together")
        for key in ("mode", "only", "shortlist", "max_participants", "max_opinion_words", "challenge_rounds"):
            value = getattr(args, key)
            if value is not None:
                policy[key] = value
        if args.enable or args.disable:
            for key in ("enable", "disable"):
                if any(not isinstance(x, str) for x in policy.get(key, [])):
                    raise PolicyError("invalid toggle list")
            if args.enable:
                policy["disable"] = [r for r in policy.get("disable", []) if r not in args.enable]
                policy["enable"] = list(dict.fromkeys(policy.get("enable", []) + args.enable))
            if args.disable:
                policy["enable"] = [r for r in policy.get("enable", []) if r not in args.disable]
                policy["disable"] = list(dict.fromkeys(policy.get("disable", []) + args.disable))
        if args.only is not None and args.mode is None:
            policy["mode"] = "manual"
        if args.shortlist is not None and args.mode is None:
            policy["mode"] = "smart"
        data = (json.dumps(plan(policy), ensure_ascii=False, indent=2) + "\n").encode()
        if args.output is None:
            sys.stdout.buffer.write(data)
        else:
            fd = os.open(args.output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
    except PolicyError as exc:
        print(f"Roster error: {exc}", file=sys.stderr)
        return 2
    except (OSError, TypeError, RecursionError):
        print("Roster error: cannot read or write local data", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
