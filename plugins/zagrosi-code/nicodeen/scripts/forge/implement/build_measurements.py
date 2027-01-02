"""The `build-report` command: a build's recorded checks, review rounds, tokens and time. None of it is proof."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import hashlib
import json
import math

from ..core import managed_path, output, storage
from ..plan import sections
from . import direct, state_first


TOKENS = ("input_tokens", "cached_input_tokens", "output_tokens")
INTEGRATION = "integration"
# Every line that carries request usage names one of these; other transcript lines are parsed only to find
# where a fork's copied history ends.
REQUEST_MARKERS = {"claude": ('"usage"',), "codex": ('"token_count"', '"turn_context"', '"session_meta"')}
CLAUDE_CACHE = ("cache_read_input_tokens", "cache_creation_input_tokens")


def _integer(value):
    return value if type(value) is int and value >= 0 else None


def _sum(values):
    values = list(values)
    return sum(values) if values and None not in values else None


def _usage(provider, value):
    value = value if isinstance(value, dict) else {}
    input_count = _integer(value.get("input_tokens"))
    output_count = _integer(value.get("output_tokens"))
    if provider == "claude":
        cached = _integer(value.get("cache_read_input_tokens"))
        input_count = _sum((input_count, cached, _integer(value.get("cache_creation_input_tokens"))))
    else:
        cached = _integer(value.get("cached_input_tokens"))
    return dict(zip(TOKENS, [input_count, cached, output_count], strict=True))


def _claude_result(event):
    models = event.get("modelUsage")
    if not isinstance(models, dict) or not models:
        return _usage("claude", event.get("usage"))
    counts = {}
    for key in ("inputTokens", "cacheReadInputTokens", "cacheCreationInputTokens", "outputTokens"):
        counts[key] = _sum(_integer(model.get(key)) if isinstance(model, dict) else None for model in models.values())
    return {"input_tokens": _sum(counts[key] for key in ("inputTokens", "cacheReadInputTokens", "cacheCreationInputTokens")),
            "cached_input_tokens": counts["cacheReadInputTokens"], "output_tokens": counts["outputTokens"]}


def provider_usage(report: dict) -> dict:
    """Normalise packet statistics. An absent count on any model leaves that total unknown."""
    provider = report.get("provider")
    usage = report.get("usage")
    if provider == "claude":
        return _claude_result(report)
    if provider == "gemini" and isinstance(usage, dict) and isinstance(usage.get("models"), dict):
        rows = [item.get("tokens") if isinstance(item, dict) else None for item in usage["models"].values()]
        # Prompt includes cache hits. Gemini's 'input' field excludes them.
        return {name: _sum(_integer(row.get(key)) if isinstance(row, dict) else None for row in rows)
                for name, key in zip(TOKENS, ("prompt", "cached", "candidates"), strict=True)}
    return _usage(provider, usage)


def _events(path):
    with path.open(encoding="utf-8") as stream:
        if path.suffix.lower() == ".jsonl":
            for line in stream:
                if line.strip():
                    item = json.loads(line)
                    if not isinstance(item, dict):
                        raise ValueError("Expected a JSON object per telemetry line.")
                    yield item
        else:
            item = json.load(stream)
            if not isinstance(item, dict):
                raise ValueError("Expected a provider result or one JSON object per JSONL line.")
            yield item


def _telemetry(path, *, review=False):
    """Read one explicit provider result or native session, retaining only counts and identity."""
    identity = None
    provider = None
    complete = False
    identified = True
    totals = None
    messages = {}
    sequence = 0
    forked_from = None
    copied = False  # A fork's copy of its parent's history, until the fork names itself.
    inherited = None  # The copied totals the fork's own totals go on from.
    for event in _events(path):
        kind = event.get("type")
        payload = event.get("payload")
        payload = payload if isinstance(payload, dict) else {}
        if event.get("schema") in ("forge-provider-review-v1", "nicodeen-provider-analysis-v1"):
            if review and event["schema"] == "nicodeen-provider-analysis-v1":
                raise ValueError("A lookup or research packet contributes usage only. Pass --usage instead.")
            if type(event.get("returncode")) is not int:
                raise ValueError("The provider report does not record a review execution.")
            provider = event.get("provider")
            native = event.get("native_session_id")
            observed = native or event.get("review_id")
            identified = isinstance(observed, str) and bool(observed)
            identity = observed if identified else hashlib.sha256(json.dumps(event, sort_keys=True).encode()).hexdigest()
            counts = provider_usage(event)
            return (provider if native else "review", identity), counts, event.get("success") is True, identified
        if kind == "session_meta" or kind == "thread.started":
            current = payload.get("id") if kind == "session_meta" else event.get("thread_id")
            provider = "codex"
            if kind == "session_meta" and identity is None:
                forked_from = payload.get("forked_from_id")
            elif kind == "session_meta" and current and current == forked_from:
                current = None  # A forked rollout, such as a subagent's, repeats its parent's session_meta.
                copied = True
        else:
            # Claude Code transcripts name the session in camelCase; a subagent's lines add its agentId.
            current = event.get("session_id") or event.get("sessionId")
            if current:
                provider = "claude"
                if event.get("agentId"):
                    current = f"{current}/{event['agentId']}"
        if current:
            if identity is not None and current != identity:
                raise ValueError("Supply one native session per telemetry file.")
            identity = current
        if copied and payload.get("thread_id") == identity:
            # Counts before the fork named itself are its parent's, which the parent's own rollout reports.
            copied, inherited = False, totals if totals and None not in totals.values() else None
        if kind == "event_msg" and payload.get("type") == "token_count":
            info = payload.get("info")
            if isinstance(info, dict) and isinstance(info.get("total_token_usage"), dict):
                totals = _usage("codex", info["total_token_usage"])
                if inherited and any(value is None or value < inherited[key] for key, value in totals.items()):
                    inherited = None  # The fork's own totals started over.
        elif kind == "event_msg" and payload.get("type") in {"task_started", "task_complete", "task_aborted"}:
            complete = payload["type"] == "task_complete"
        elif kind == "turn.started":
            complete = False
        elif kind == "turn.completed":
            sequence += 1
            messages[event.get("turn_id") or sequence] = _usage("codex", event.get("usage"))
            complete = True
        elif kind in {"turn.failed", "error"}:
            complete = False
        elif kind == "assistant" and isinstance(event.get("message"), dict):
            message = event["message"]
            if message.get("id") and isinstance(message.get("usage"), dict):
                messages[message["id"]] = _usage("claude", message["usage"])
        elif kind == "result" and provider == "claude":
            totals = _claude_result(event)
            complete = event.get("subtype") == "success" and not event.get("is_error")
    if not isinstance(identity, str) or not identity or not provider:
        raise ValueError("No native session or provider review identity was found.")
    if totals is None:
        totals = {key: _sum(message[key] for message in messages.values()) for key in TOKENS}
    if inherited:
        totals = {key: totals[key] - inherited[key] for key in TOKENS}
    return (provider, identity), totals, complete, identified


def _moment(value):
    """An ISO 8601 time with its offset; naive times have no defined instant."""
    if not isinstance(value, str):
        return None
    try:
        date = datetime.fromisoformat(value)
    except ValueError:
        return None
    return date if date.utcoffset() is not None else None


def _timestamp(value):
    try:
        return date.timestamp() if (date := _moment(value)) else None
    except (OverflowError, OSError):
        return None


@dataclass(frozen=True)
class Request:
    """One model request in a host transcript: when it ran, its model and its token counts."""
    at: datetime
    model: str | None
    counts: dict


def merge_requests(into, rows):
    """Count a request seen on several lines or in several files once: first time, largest counts, a known model."""
    for key, row in rows.items():
        known = into.get(key)
        into[key] = row if known is None else Request(min(known.at, row.at), known.model or row.model,
                                                     {name: max(known.counts[name], row.counts[name]) for name in TOKENS})
    return into


def _claude_request(event, _thread):
    message = event.get("message")
    if event.get("type") != "assistant":
        return None  # Tool results can carry their own usage; only assistant messages are requests.
    if not isinstance(message, dict) or not isinstance(message.get("usage"), dict):
        raise ValueError("unreadable request")
    model = message.get("model")
    if model == "<synthetic>":  # Claude Code's own placeholder replies call no model.
        return None
    usage = message["usage"]
    # The API leaves a request's cache counts null, or out, when it used no cache.
    counts = _usage("claude", {**usage, **{name: 0 for name in CLAUDE_CACHE if usage.get(name) is None}})
    at = _moment(event.get("timestamp"))
    if not isinstance(message.get("id"), str) or not message["id"] or at is None or None in counts.values():
        raise ValueError("unreadable request")
    return message["id"], Request(at, model if isinstance(model, str) and model else None, counts)


def _codex_request(event, thread):
    payload = event.get("payload")
    payload = payload if isinstance(payload, dict) else {}
    kind = event.get("type")
    if "copied" in thread and payload.get("thread_id") == thread["id"]:
        # The fork names itself: requests before this were its parent's, which the parent's own rollout counts.
        del thread["copied"]
    if kind == "session_meta":
        if not isinstance(payload.get("id"), str):
            raise ValueError("unreadable session")
        if thread.setdefault("id", payload["id"]) != payload["id"]:
            thread.setdefault("copied", {})  # A fork copies its parent's history, starting with the parent's session_meta.
    elif kind == "turn_context" and isinstance(payload.get("model"), str):
        thread["model"] = payload["model"]
    elif kind == "event_msg" and payload.get("type") == "token_count":
        info = payload.get("info")
        if info is None:
            return None  # Rate-limit updates carry no totals.
        totals = _usage("codex", info.get("total_token_usage") if isinstance(info, dict) else None)
        at = _moment(event.get("timestamp"))
        if at is None or None in totals.values():
            raise ValueError("unreadable token count")
        previous = thread.get("totals")
        # Totals are cumulative per thread; one that falls has restarted.
        if previous is None or any(totals[name] < previous[name] for name in TOKENS):
            previous = dict.fromkeys(TOKENS, 0)
        thread["totals"] = totals
        delta = {name: totals[name] - previous[name] for name in TOKENS}
        if any(delta.values()):
            found = (thread.get("id"), tuple(totals.values())), Request(at, thread.get("model"), delta)
            if "copied" not in thread:
                return found
            merge_requests(thread["copied"], dict([found]))  # Copied totals still set where the fork's own go on from.
    return None


def transcript_requests(path, host):
    """Requests in one Claude Code transcript or Codex rollout, and how many usage lines could not be read."""
    read = _claude_request if host == "claude" else _codex_request
    rows, skipped, thread = {}, 0, {}
    with Path(path).open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            # While a fork's copied history lasts, the first line naming the fork's own thread ends it.
            if not any(marker in line for marker in REQUEST_MARKERS[host]) and not (
                    "copied" in thread and thread["id"] in line):
                continue
            try:
                event = json.loads(line)
                if not isinstance(event, dict):
                    raise ValueError("not a JSON object")
                found = read(event, thread)
            except (ValueError, RecursionError):  # Python 3.11 to 3.13 raise RecursionError for JSON nested too deep.
                skipped += line.endswith("\n")  # The host may still be writing its last line.
                continue
            if found:
                merge_requests(rows, dict([found]))
    # A fork that never names itself shows no end to what it copied, so those requests stay its own.
    return merge_requests(rows, thread.get("copied", {})), skipped


@dataclass(frozen=True)
class Check:
    command: tuple[str, ...]
    seconds: float | None
    start: float | None
    finish: float | None
    outcome: str | None


@dataclass
class Session:
    scope: str
    counts: dict
    complete: bool
    review: bool
    identified: bool
    conflicting: bool = False


@dataclass
class Observations:
    # A dual-scope ordinary receipt and a repeated group report share one execution ID.
    runs: dict = field(default_factory=dict)
    scopes: dict = field(default_factory=lambda: defaultdict(set))
    incomplete: set = field(default_factory=set)
    telemetry: dict = field(default_factory=dict)

    def check(self, scope, record):
        if record.get("source") in {"inspection", "attestation", "reported"}:
            return
        run_id = record.get("run_id")
        command = record.get("command")
        if (not isinstance(run_id, str) or not run_id or not isinstance(command, list) or not command
                or not all(isinstance(arg, str) for arg in command) or record.get("outcome") == "pending"
                or type(record.get("exit_code", record.get("returncode"))) is not int):
            self.incomplete.add(scope)
            return
        duration = record.get("seconds")
        if type(duration) not in (int, float) or duration < 0 or not math.isfinite(duration):
            duration = None
        start, finish = (_timestamp(record.get(field)) for field in ("started_at", "finished_at"))
        if start is None or finish is None or start > finish:
            start = finish = None
        measurement = Check(tuple(command), duration, start, finish, record.get("outcome"))
        if run_id in self.runs and self.runs[run_id] != measurement:
            raise ValueError("Conflicting measurements for the same execution ID.")
        self.scopes[scope].add(run_id)
        self.runs[run_id] = measurement

    def observe(self, scope, path, review):
        key, counts, complete, identified = _telemetry(path, review=review)
        previous = self.telemetry.get(key)
        incoming = Session(scope, counts, complete, review, identified)
        if previous:
            if previous.scope != scope:
                raise ValueError("The same native session or review was assigned to two scopes.")
            incoming.conflicting = previous.conflicting or previous.counts != counts
            if incoming.conflicting:
                # Overlapping exports of one session cannot be added. Preserve a lower bound.
                incoming.counts = {name: max((n for n in (previous.counts[name], counts[name]) if n is not None),
                                             default=None) for name in TOKENS}
                incoming.complete = False
            else:
                incoming.complete = complete or previous.complete
            incoming.review = review or previous.review
            incoming.identified = previous.identified or identified
        self.telemetry[key] = incoming

    def summary(self, selected, observation_scopes, *, telemetry_scopes=None):
        ids = set().union(*(self.scopes[scope] for scope in selected))
        runs = [self.runs[key] for key in ids]
        commands = Counter(run.command for run in runs)
        repeated = sum(n - 1 for n in commands.values())
        measured = (bool(runs) and not self.incomplete.intersection(selected)
                    and all(self.scopes[scope] for scope in observation_scopes))
        elapsed = _sum(run.seconds for run in runs)
        span = None
        if measured and all(run.start is not None and run.finish is not None for run in runs):
            span = round(max(run.finish for run in runs) - min(run.start for run in runs), 6)
        sessions = [row for row in self.telemetry.values() if row.scope in selected]
        reviews = [row for row in sessions if row.review]
        expected = observation_scopes if telemetry_scopes is None else telemetry_scopes
        review_complete = bool(reviews) and expected <= {row.scope for row in reviews}
        usage_complete = bool(sessions) and expected <= {row.scope for row in sessions}
        outcomes = Counter(run.outcome or "unknown" for run in runs)
        result = {"observed_checks": len(runs), "check_outcomes": dict(sorted(outcomes.items())), "checks": len(runs) if measured else None,
                  "observed_repeated_checks": repeated, "repeated_checks": repeated if measured else None,
                  "repeated_commands": [{"command": list(argv), "executions": count}
                                        for argv, count in sorted(commands.items()) if count > 1],
                  "observed_check_seconds": round(sum(run.seconds for run in runs if run.seconds is not None), 6),
                  "check_wall_span_seconds": span,
                  "check_seconds": round(elapsed, 6) if measured and elapsed is not None else None,
                  "observed_review_rounds": len(reviews),
                  "review_rounds": len(reviews) if review_complete and all(row.complete and row.identified for row in reviews) else None}
        for key in TOKENS:
            values = [row.counts[key] for row in sessions]
            result['observed_' + key] = sum(n for n in values if n is not None)
            result[key] = _sum(values) if usage_complete and all(row.complete for row in sessions) else None
        return result


def _read_checks(planning, names, observations):
    folder = planning / "implementation/verification"
    for scope in [*names, INTEGRATION]:
        for suffix in ("", "-compatibility") if scope != INTEGRATION else ("",):
            stem = scope + suffix
            current = folder / f"{stem}.json"
            history = folder / "history" / stem
            paths = [current] if managed_path.check_managed_path(planning, current) else []
            if managed_path.check_managed_path(planning, history, directory=True):
                paths.extend(storage.entries(history, "*.json"))
            for path in paths:
                if not managed_path.check_managed_path(planning, path):
                    continue
                try:
                    receipt = storage.load_json(path)
                    if not isinstance(receipt, dict):
                        observations.incomplete.add(scope)
                        continue
                    if suffix:
                        prior = receipt.get("prior_attempts", [])
                        if not isinstance(prior, list) or not all(isinstance(row, dict) for row in prior):
                            observations.incomplete.add(scope)
                            prior = []
                        attempts = [row.get("result") for row in prior]
                        attempts.extend(receipt[key] for key in ("baseline", "candidate") if key in receipt)
                    else:
                        attempts = [receipt]
                    for item in attempts:
                        if isinstance(item, dict):
                            observations.check(scope, item)
                        else:
                            observations.incomplete.add(scope)
                # Python 3.11 to 3.13 raise RecursionError for JSON nested too deep.
                except (UnicodeError, json.JSONDecodeError, RecursionError):
                    observations.incomplete.add(scope)
    if direct.active(planning):
        record = direct.load(planning)
        checks = [(direct.SECTION, check) for check in record["reds"]]
        checks += [(direct.SECTION, record[key]) for key in ("baseline", "green") if key in record]
        checks += [(INTEGRATION, record["final"])] if "final" in record else []
    elif state_first.active(planning):
        status = state_first.load_status(planning)
        checks = [(name, entry[key]) for name, entry in status["sections"].items()
                  for key in ("baseline", "check", "candidate") if isinstance(entry.get(key), dict)]
        checks += [(INTEGRATION, status["final"])] if isinstance(status.get("final"), dict) else []
    else:
        return
    for scope, check in checks:
        observations.check(scope, check)
    # Status keeps only the latest check of each kind; measurements keep the earlier runs.
    measurements = folder / "measurements"
    if managed_path.check_managed_path(planning, measurements, directory=True):
        for path in storage.entries(measurements, "*.json"):
            managed_path.check_managed_path(planning, path, single_link=True)
            row = storage.load_json(path)
            observations.check(row.get("section") or INTEGRATION, row)


def _groups(files, planning, known, observations):
    from ..core import models
    from ..team import group_evidence, team_git, team_plans

    if not files:
        return []
    try:
        prepared = team_plans.validate(planning)
        if prepared:
            marker = storage.load_json(planning / team_plans.MARKER)
            repo = team_git.Repository.discover(Path(marker["target"]))
            canonical, digest = prepared["path"], prepared["digest"]
        else:
            repo = team_git.Repository.discover(planning)
            canonical = planning.relative_to(repo.root).as_posix()
            records, _ = team_plans._bundle(repo, canonical)
            digest = team_plans._digest(records)
    except models.TeamError as exc:
        raise ValueError(f"Reading a group requires its committed plan: {exc}") from exc
    groups = []
    for file in files:
        package = group_evidence.read_report(file)
        identity = group_evidence.validate_identity(repo, package["handoff"])
        if canonical != identity["plan_path"] or digest != identity["plan_digest"]:
            raise ValueError("The group belongs to a different canonical plan or plan revision.")
        members = identity["sections"]
        if set(members) - known:
            raise ValueError("The group references sections outside this plan.")
        key = ("group", identity["plan_digest"], identity["commit_sha"], identity["tree_sha"], tuple(members),
               identity["target_path"], identity["pull_request"])
        if run := group_evidence.validated_run(package):
            observations.check(key, run)
        groups.append((key, set(members), identity.get("pull_request")))
    return groups


def _sections(planning):
    """The plan's section names: a Direct record's one section, a state-first status's, or the sections index's."""
    if direct.active(planning):
        return {direct.SECTION}
    if state_first.active(planning):
        return set(state_first.load_status(planning)["sections"])
    progress = sections.check_section_progress(planning)
    if progress.get("state") == "invalid_index":
        errors = "; ".join(progress.get("errors") or ())
        raise ValueError(f"The sections index is invalid: {errors}" if errors
                         else "The sections index is invalid; check sections/index.md.")
    return set(progress.get("sections", ()))


def run(args):
    try:
        planning = storage.resolve_path(args.planning_dir)
        known = _sections(planning)
        if not known:
            raise ValueError("Select a planning directory with sections.")
        observations = Observations()
        _read_checks(planning, known, observations)
        groups = _groups(args.group, planning, known, observations)
        group_members = set().union(*(members for _, members, _ in groups)) if groups else known
        selected = set(args.section) if args.section else group_members
        if not selected or selected - group_members:
            raise ValueError("Choose sections in the selected plan or section group.")
        pr_members = defaultdict(set)
        pr_groups = defaultdict(set)
        for key, members, pr in groups:
            if pr:
                pr_members[pr].update(members)
                if members <= selected:
                    pr_groups[pr].add(key)
        direct_scopes = {"pr:" + pr for pr in pr_members}
        for paths, review in ((args.usage, False), (args.review, True)):
            for scope, path in paths:
                if scope not in known | {INTEGRATION} | direct_scopes:
                    raise ValueError("Attribute telemetry to a known section, integration or pr:<group PR>.")
                observations.observe(scope, Path(path), review)
        scope_keys = selected | {key for key, members, _ in groups if members <= selected}
        if not groups and not args.section:
            scope_keys.add(INTEGRATION)
        prs = {}
        for pr, members in sorted(pr_members.items()):
            selected_members = members & selected
            if not selected_members:
                continue
            # A whole-PR session cannot be charged to a filtered subset of that PR.
            telemetry = {"pr:" + pr} if members <= selected else set()
            scope_keys.update(telemetry)
            attributed = observations.summary(pr_groups[pr] | telemetry, pr_groups[pr], telemetry_scopes=telemetry)
            prs[pr] = {**attributed, "scope": "direct_pr_observations", "sections": sorted(selected_members),
                       "section_history": observations.summary(selected_members, selected_members)}
        unique_groups = {(key, pr): members for key, members, pr in groups if members <= selected}
        result = {"schema": "forge-build-report-v1", "success": True,
                  "summary": observations.summary(scope_keys, selected),
                  "sections": {name: observations.summary({name}, {name}) for name in sorted(selected)},
                  "integration": observations.summary({INTEGRATION}, {INTEGRATION}) if INTEGRATION in scope_keys else None,
                  "pull_requests": prs,
                  "groups": [{"commit_sha": key[2], "tree_sha": key[3], "plan_digest": key[1], "target_path": key[5],
                              "sections": sorted(members), "pull_request": pr,
                              "verification": observations.summary({key}, {key})}
                             for (key, pr), members in unique_groups.items()]}
        return output.print_json(result)
    except (KeyError, OSError, TypeError, ValueError, RecursionError) as exc:
        return output.print_json({"success": False, "error": str(exc)}, 1)
