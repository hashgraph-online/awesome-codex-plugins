"""Choose the model for one delegated task or review, and record what the host reported about it: `route-model`."""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import uuid
from pathlib import Path
from typing import Any

from ..core import output, storage, wording
from .review_cli import PREFERENCES, ROLES
TIERS = ("fast", "economy", "mid", "capable")
SCHEMA = "nicodeen-model-route-v1"
DEFAULT = "host default"


def _identifier(value: Any) -> bool:
    return (isinstance(value, str) and 0 < len(value) <= 256 and value.isprintable()
            and not value.startswith("-") and not any(c.isspace() for c in value))


def _policy(path: str | None) -> dict:
    if path is None:
        return {}
    policy = storage.load_json(Path(path))
    if not isinstance(policy, dict) or policy.keys() - {"preference", "tiers", "roles"}:
        raise ValueError("Supply a policy object with only preference, tiers and roles.")
    if policy.get("preference", "balanced") not in PREFERENCES:
        raise ValueError("Unknown routing preference.")
    for key, allowed in (("roles", ROLES), ("tiers", TIERS)):
        group = policy.get(key, {})
        if not isinstance(group, dict) or group.keys() - set(allowed):
            raise ValueError(f"Use known {key} in the routing policy.")
        for name, item in group.items():
            if (not isinstance(item, dict) or item.keys() - {"model", "provider"}
                    or not _identifier(item.get("model")) or not _identifier(item.get("provider", "host"))):
                raise ValueError(f"{key}.{name} needs a model ID and optional provider.")
    return policy


def _tier(role: str, risk: str, complexity: str, preference: str, retry: bool) -> tuple[str, str]:
    if role == "writer":
        return "session", "keep one primary writer on the active host"
    if retry:
        return "capable", "one approved retry after a failed attempt"
    if risk == "high" or complexity == "high":
        return "capable", "high risk" if risk == "high" else "high complexity"
    if role in {"whole-review", "debug", "test-author"}:
        return "capable", f"{role} requires the most capable tier"
    if preference == "quality":
        return "capable", "quality preferred"
    if role == "section-review" or risk == "medium":
        return "mid", "section review" if role == "section-review" else "medium risk"
    if complexity == "medium" and preference == "balanced":
        return "mid", "medium complexity"
    if role in {"research", "lookup"} or preference in {"cost", "speed"}:
        return "fast", f"bounded {role}, {preference} preference"
    return "session", "keep the session model"


def _previous(args: argparse.Namespace) -> dict:
    if not args.retry_of:
        if args.allow_escalation:
            raise ValueError("Escalation requires --retry-of and a failed attempt.")
        return {}
    if not args.allow_escalation:
        raise ValueError("Confirm the proposed retry with --allow-escalation before changing models.")
    data = storage.load_json(Path(args.retry_of))
    prior = data.get("route", data) if isinstance(data, dict) else None
    if (not isinstance(prior, dict) or prior.get("schema") != SCHEMA or prior.get("state") != "failed"
            or prior.get("role") != args.role or prior.get("task") != (args.task or args.role)):
        raise ValueError("Retry requires a failed route for this role and task.")
    if type(prior.get("attempt")) is not int or prior["attempt"] != 1:
        raise ValueError("One retry limit reached. Stop and show both failures.")
    identity = prior.get("attempt_id")
    if not isinstance(identity, str) or not re.fullmatch("[0-9a-f]{32}", identity):
        raise ValueError("Retry requires a saved first attempt with a valid attempt ID.")
    return prior


def _selection(args: argparse.Namespace) -> dict:
    from ..install import hosts

    policy = _policy(args.policy)
    prior = _previous(args)
    preference = args.preference or policy.get("preference", "balanced")
    tier, reason = _tier(args.role, args.risk, args.complexity, preference, bool(prior))
    if tier == "fast" and preference == "cost" and "economy" in policy.get("tiers", {}):
        tier = "economy"
    configured = policy.get("roles", {}).get(args.role)
    if args.provider is not None and args.model is None:
        raise ValueError("An explicit --provider needs an exact --model.")
    if args.model is not None:
        provider, model, origin = args.provider or "host", args.model, "explicit request"
    elif prior.get("origin") in ("explicit request", "role override"):
        provider, model, origin = prior.get("provider"), prior.get("selected_model"), prior["origin"]
    elif configured:
        provider, model, origin = configured.get("provider", "host"), configured["model"], "role override"
    elif choice := policy.get("tiers", {}).get(tier):
        provider, model, origin = choice.get("provider", "host"), choice["model"], "tier policy"
    else:
        if prior.get("origin") == "tier policy":
            raise ValueError("The failed task used a tier policy. Choose its retry model or provide a capable tier.")
        aliases = {"fast": "haiku", "mid": "sonnet", "capable": "opus"} if hosts.detect_host() == "claude" else {}
        provider, model, origin = "host", aliases.get(tier, DEFAULT), "host"
    if not _identifier(provider) or not (_identifier(model) or (origin == "host" and model == DEFAULT)):
        raise ValueError("Supply a provider and model ID without whitespace or leading dashes.")
    return {
        "schema": SCHEMA, "task": args.task or args.role, "role": args.role,
        **({"retry_of": prior["attempt_id"]} if prior else {}),
        "attempt": 2 if prior else 1, "risk": args.risk, "complexity": args.complexity,
        "preference": preference, "tier": tier, "origin": origin, "reason": f"{reason}, {origin}",
        "provider": provider, "selected_model": model, "observed_models": [], "seconds": None,
        "input_tokens": None, "output_tokens": None, "cost_usd": None, "cost_source": "unknown",
    }


def _preflight(args: argparse.Namespace, route: dict) -> None:
    """A configured route is never permission to transmit data or run an adapter."""
    from . import provider_http, provider_ollama, providers

    if args.output:
        destination = storage.resolve_path(Path(args.output).absolute())
        for source in (args.input, args.adapter, args.policy, args.retry_of):
            if source and (destination == Path(os.path.realpath(source)) or storage.same_file(destination, source)):
                raise ValueError("Route output must differ from every input and prior attempt.")
        if destination.exists() and not destination.is_file():
            raise ValueError("Route output must be a file.")
    provider, model = route["provider"], route["selected_model"]
    if args.available_model and model not in args.available_model:
        raise ValueError(f"{model} is unavailable in the host model list. No fallback selected.")
    if args.observed_model is not None and not _identifier(args.observed_model):
        raise ValueError("Invalid observed model ID.")
    for value in (args.seconds, args.input_tokens, args.output_tokens, args.cost_usd, args.estimated_cost_usd):
        if value is not None and (value < 0 or type(value) is float and not math.isfinite(value)):
            raise ValueError("Measurements must be non-negative and finite.")
    if not args.outcome and any(value is not None for value in (
            args.seconds, args.input_tokens, args.output_tokens, args.cost_usd, args.estimated_cost_usd, args.observed_model)):
        raise ValueError("Host observations require --outcome.")
    if provider == "host":
        if args.input or args.adapter or args.allow_provider:
            raise ValueError("Host delegations run in the active host. Packet options require a named provider.")
        return
    if args.role not in {"section-review", "whole-review", "lookup", "research"} or args.outcome:
        raise ValueError("External packets are read-only reviews, lookups or research. Keep one writer on the host.")
    if args.allow_provider != provider:
        raise ValueError(f"Confirm host and user approval with --allow-provider {provider}. No request sent.")
    if args.input is not None and (not args.input or not args.output):
        raise ValueError("A packet review requires --input and --output.")
    if args.adapter:
        if provider in providers.PROVIDERS or provider in provider_http.ENDPOINTS or provider == "ollama":
            raise ValueError("Choose a distinct provider name for an adapter.")
        providers.review_command(provider, model, Path.cwd(), args.adapter)
    elif provider in providers.PROVIDERS:
        providers.review_executable(provider, providers.PROVIDERS[provider][0])
    elif provider == "ollama":
        provider_ollama.validate_model(model)
        provider_ollama.address()
    elif provider in provider_http.ENDPOINTS:
        try:
            provider_http.request_environment(provider)
        except ValueError as exc:
            raise ValueError(f"{provider} unavailable. {exc} No fallback selected.") from exc
    else:
        raise ValueError(f"{provider} unavailable. Check provider-status. No fallback selected.")


def _host_result(args: argparse.Namespace, route: dict) -> None:
    route.update(state=args.outcome or "selected", seconds=args.seconds, input_tokens=args.input_tokens,
                 output_tokens=args.output_tokens)
    if args.observed_model:
        route["observed_models"] = [args.observed_model]
        if route["selected_model"] not in {DEFAULT, args.observed_model}:
            route.update(state="failed", error="Reported model differs from selection. Resolve aliases before retrying.")
    if args.cost_usd is not None:
        route.update(cost_usd=args.cost_usd, cost_source="reported")
    elif args.estimated_cost_usd is not None:
        route.update(cost_usd=args.estimated_cost_usd, cost_source="estimated")


def _packet_result(route: dict, report: dict) -> None:
    from ..implement.build_measurements import provider_usage

    counts = provider_usage(report)
    route.update(state="succeeded" if report["success"] else "failed", seconds=report.get("seconds"),
                 observed_models=report["observed_models"], input_tokens=counts["input_tokens"],
                 output_tokens=counts["output_tokens"])
    if "error" in report:
        route["error"] = report["error"]
    cost = report.get("cost_usd")
    if type(cost) in {int, float} and 0 <= cost < math.inf:
        route.update(cost_usd=cost, cost_source="reported")


def _text(route: dict) -> list[str]:
    if route["state"] == "save_failed":
        return [f"Could not save the result: {route['save_error']!r}", json.dumps(route["report"])]
    lines = [f"nicodeen model route · {route['state']}"]
    if "selected_model" in route:
        observed = ", ".join(route["observed_models"]) or "unknown"
        lines.extend([
            f"{route['task']} · attempt {route['attempt']} · {route['tier']} tier",
            f"Selected {route['provider']} / {route['selected_model']} ({route['reason']})",
            f"Observed {observed}",
        ])
        if route["state"] in {"succeeded", "failed"}:
            counts = [str(route[key]) if route[key] is not None else "unknown"
                      for key in ("seconds", "input_tokens", "output_tokens")]
            cost = "unknown" if route["cost_usd"] is None else f"${route['cost_usd']} ({route['cost_source']})"
            lines.append(f"{counts[0]} seconds · {counts[1]} tokens in · {counts[2]} out · cost {cost}")
    if "error" in route:
        lines.append(route["error"])
    if "output" in route:
        lines.append(route["output"])
    return wording.printable_lines(lines)


def _reserve_retry(first: Path, identity: str) -> None:
    """Exclusive creation survives competing commands and a crash after dispatch."""
    claim = first.resolve(strict=True).parent / f".nicodeen-retry-{identity}"
    try:
        with claim.open("xb"):
            pass
    except FileExistsError as exc:
        raise ValueError("One retry limit reached. This attempt already has a reserved retry.") from exc
    except OSError as exc:
        raise ValueError(f"Cannot reserve a retry beside the failed attempt. No request sent. {exc}") from exc


def run(args: argparse.Namespace) -> int:
    route = {}
    try:
        route = _selection(args)
        _preflight(args, route)
        if args.input:
            from .providers import packet_report, read_packet

            packet = read_packet(args)
        if args.output:
            # Fail on an unusable parent before consuming a retry or sending a paid request.
            Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        if args.input or args.outcome:
            if args.retry_of:
                _reserve_retry(Path(args.retry_of), route["retry_of"])
            route["attempt_id"] = uuid.uuid4().hex
        report = None
        if args.input:
            args.provider, args.model = route["provider"], route["selected_model"]
            report = packet_report(args, packet_text=packet, analysis=args.role in {"lookup", "research"})
            _packet_result(route, report)
        else:
            _host_result(args, route)
        route["success"] = route["state"] != "failed"
        if args.output:
            saved = {**report, "route": route} if report else route
            try:
                storage.write_json(Path(args.output), saved)
            except (OSError, ValueError) as exc:
                # The provider may have billed this request. Return its only copy for recovery.
                route = {"state": "save_failed", "success": False, "save_error": str(exc), "report": saved}
            else:
                route["output"] = str(Path(args.output).resolve())
    except (OSError, ValueError, RecursionError) as exc:
        route.update(success=False, error=str(exc))
        route.setdefault("state", "blocked")
    return output.print_json(route, 0 if route["success"] else 1, text=_text)
