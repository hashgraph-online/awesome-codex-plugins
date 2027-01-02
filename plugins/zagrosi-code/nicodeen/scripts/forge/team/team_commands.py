"""Run one `team` command: read the shared board, change it, and print the result."""
from __future__ import annotations

from pathlib import Path

from ..core import output, policy, readable_run, session, storage
from ..core.models import TeamError
from . import team, team_plans
from .team_workflow import (binding_scope, board_section, check_dependencies, declared_dependencies, group_selection,
                            plan_scope, selector_args)


def _dispatch(args):
    try:
        args.target_dir = storage.resolve_path(args.target_dir)
        solo = args.team_action == "status" and not team._team_hint(args.target_dir)
    except OSError as exc:
        raise TeamError("team-repository", str(exc)) from exc
    if getattr(args, "planning_dir", None):
        args.planning_dir = team_plans.locate(args.planning_dir)
    action = args.team_action
    if action == "prepare":
        return team_plans.prepare(args.planning_dir, args.target_dir)
    if solo:
        return team.roster(None)
    with team.workspace(args.target_dir) as context:
        if action in {"init", "join"}:
            return team.onboard(context, action, args.remote, args.name)
        if action == "leave":
            return team.leave(context, abandon=args.abandon)
        observed = team._observe(context, offline=getattr(args, "offline", False))
        if action == "status":
            return team.roster(observed)
        if observed is None:
            raise TeamError("team-not-configured", "Initialize or join a team board before publishing work.")
        if context.get("reconciled") and action in {"start", "update", "finish", "recover", "retry", "migrate", "request", "ack", "result"}:
            return {**team._result(context, context["reconciled"]), "recovered_operation": True,
                    "next_action": "Previous publication confirmed. Review its result before starting another operation."}
        if action == "inbox":
            team._owned(context, args.session, args.generation, check_checkout=True)
            return {"inbox": [], "outbox": [], **team.roster(context, session_id=args.session)}
        if action in {"request", "ack", "result"}:
            return team.mutate(context, action, identity=args.session, generation=args.generation, inbox=args)
        if action == "retry":
            return team.retry(context)
        if action == "migrate":
            return team.migrate(context, args.expect)
        paths, binding = getattr(args, "path", None), None
        plan_fields, contracts = {}, {}
        selected = getattr(args, "section", None)
        if getattr(args, "sections", None):
            selected = group_selection(args.sections)
        if selected and not args.planning_dir:
            raise TeamError("team-invalid-plan", "A section selector requires --planning-dir.")
        if getattr(args, "planning_dir", None):
            prepared = team_plans.validate(Path(args.planning_dir), Path(args.target_dir))
            binding, declared = plan_scope(Path(args.planning_dir), Path(args.target_dir), context["repo"].root,
                                           selected, prepared=prepared, contracts=contracts)
            paths = sorted(set((paths or []) + declared))
            plan_fields["plan"] = {**prepared, "section": board_section(selected)} if prepared is not None else None
        if action == "check":
            result = team.check(context, args.session, generation=args.generation, paths=paths or [])
            if plan_fields.get("plan") is not None:
                current, expected = result["session"].get("plan"), plan_fields["plan"]
                if current not in (expected, {**expected, "section": None}):
                    raise TeamError("team-plan-binding", "Bind this prepared plan revision before continuing.")
            if contracts:
                planning, target = Path(args.planning_dir), Path(args.target_dir)
                actor = (args.session, args.generation)
                bindings = context["checkout"].get("bindings", {})
                bound, bound_section = binding_scope(planning, target, selected, bindings, actor=actor)
                grouped = any("sections" in value and (value["session_id"], value["generation"]) == actor
                              for value in bindings.values())
                if bound is None and (grouped or isinstance(selected, list)):
                    raise TeamError("team-plan-binding", "The requested sections are outside the bound group.")
            if contracts and result["protocol_version"] in (2, 4):
                from ..implement import actions

                if selected is not None and selected != bound_section:
                    plan_scope(planning, target, context["repo"].root, bound_section,
                               prepared=prepared, contracts=contracts)
                try:
                    check_dependencies(result["session"],
                                       declared_dependencies(contracts, target, context["repo"].root))
                except TeamError as exc:
                    selection = selector_args(bound_section)
                    command = actions.command("team", "update", "--target-dir", str(target),
                                              "--session", args.session, "--generation", args.generation,
                                              "--planning-dir", str(planning), *selection)
                    raise TeamError(exc.code, str(exc), **exc.details,
                                    commands={"team_update": command}) from exc
            return result
        if contracts:
            snapshot = context["snapshot"]
            upgrading = (getattr(args, "upgrade_protocol", False) and snapshot.board["version"] == 1
                         and getattr(args, "expect", None) == snapshot.revision)
            if snapshot.board["version"] in (2, 4) or upgrading:
                plan_fields["dependencies"] = declared_dependencies(
                    contracts, Path(args.target_dir), context["repo"].root)
        fields = {key: getattr(args, key) for key in ("generation", "task", "host", "state", "note", "expect", "reason", "upgrade_protocol")
                  if hasattr(args, key)}
        if isinstance(selected, list):
            plan_fields["binding_sections"] = selected
        return team.mutate(context, action, identity=getattr(args, "session", None), paths=paths,
                           binding=binding, **plan_fields, **fields)


def run(args):
    try:
        result = _dispatch(args)
    except TeamError as exc:
        result = {"success": False, "clearance": False, "status": "unavailable",
                  "error_code": exc.code, "error": str(exc), **exc.details}
    except (OSError, ValueError) as exc:
        cause = f": {exc}" if isinstance(exc, OSError) else ""  # Another error may quote shared text, which is untrusted.
        result = {"success": False, "clearance": False, "status": "unavailable", "error_code": "team-local-error",
                  "error": f"The local team operation failed{cause}; preserve its state and inspect repository access.",
                  "failure_type": type(exc).__name__}
    if args.team_action == "status":
        from ..hooks.hook_install import reinstall_notice

        if notice := reinstall_notice(args.target_dir):
            result["hooks_notice"] = notice
    if (session._CLI_CONTEXT.get() or {}).get("pretty"):
        lines = [f"{policy.PRODUCT} team: {result.get('status', 'unknown')}"]
        for key, label in (("revision", "Board revision"), ("planning_dir", "Planning directory"),
                           ("sections_dir", "Sections directory")):
            if result.get(key):
                lines.append(f"{label}: {result[key]}")
        for row in result.get("sessions", []):
            scope = ", ".join(row["paths"]) or "no paths reserved"
            lines.append(f"{row['name']} · {row['id']} · {row['host']} · {row['state']}: {row['task']} [{scope}]"
                         + (" — stale; reservation retained" if row["stale"] else ""))
            lines.append(f"  Generation: {row['generation']}")
            if plan := row.get("plan"):
                lines.append(f"  Plan: {plan['path']} · {plan['digest'][:12]} · {plan['section'] or 'whole plan'}")
        for box in ("inbox", "outbox"):
            for item in result.get(box, ()):
                link = item["commit"] or item["section"]
                lines.append(f"{box} {item['id']} · {item['state']} · {link} · {item['author']} → "
                             f"{item['accepted_by'] or item['recipient']}: {item['text']}")
                if item["result"]:
                    lines.append(f"  Result: {item['result']}")
        lines.extend(readable_run.format_dependency_awareness(result))
        lines.extend(readable_run.format_actions(result))
        lines.extend(result[key] for key in ("note", "hooks_notice") if result.get(key))
        lines.append("Editing clearance: " + ("current reservation checked" if result.get("clearance") else "not established"))
        output.print_pretty("\n".join(lines))
        return 0 if result["success"] else 1
    return output.print_json(result, 0 if result["success"] else 1)
