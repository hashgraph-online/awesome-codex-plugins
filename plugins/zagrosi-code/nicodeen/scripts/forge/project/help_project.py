"""Offer a next step from local files. Never start a workflow, invoke a tool or fetch a board."""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from ..core import output, policy, storage, wording
from ..implement import state, state_first
from ..install import capabilities
from ..plan import sections
from ..testing import mutation_plan
from . import handover

# Match the more specific questions before a broad word like "test" or "change".
TOPICS = {
    "updates": (r"auto(?:matic(?:ally)?)?[- ]?updat\w*|(?:updat|upgrad)\w* nicodeen|nicodeen updates?|launchagent",
                ["auto-update status", "auto-update install", "auto-update check", "auto-update uninstall"],
                "Set up nicodeen's daily updates for Codex and Claude Code on this Mac, and check that they run."),
    "undo": (r"undo\w*|undid|roll(?:ed|ing)?[- ]?back|revert\w*|recover\w*|restor\w*|lost (?:\w+ ){0,2}(?:files?|work|changes?|edits?)|"
             r"deleted (?:\w+ ){0,2}files?|take (?:\w+ ){0,3}back",
             ["undo show", "undo restore", "undo list", "undo find", "undo save"],
             "Use nicodeen to undo your last turn: show me what would change first, then put the files back."),
    "agents-md": (r"(?:agents|claude|gemini)\.?md|agent (?:instructions?|rules?)|(?:update|fix|check|stale|outdated|wrong) (?:\w+ ){0,3}(?:docs|documentation|readme)|"
                  r"(?:docs|documentation|readme) (?:\w+ ){0,3}(?:stale|outdated|wrong|match\w*|drift\w*)|remember|corrections?|same mistake|lessons?",
                  ["doc-check", "lessons add", "lessons select"],
                  "Use nicodeen to check that CLAUDE.md, AGENTS.md and the README still match the code."),
    "packages": (r"(?:safe|new|fake|which|add\w*|install\w*|check|vet|trust\w*|updat\w*|outdated|old|bump\w*|vulnerable) "
                 r"(?:(?:an?|the|this|these|our|my|any|all|some|new|old|npm|pypi|python|if|whether|of) ){0,4}(?:packages?|librar(?:y|ies))(?!/)|(?<!circular )(?<!cyclic )dependenc(?:y|ies)(?! (?:injection|inversion|cycles?|graphs?|arrays?))|"
                 r"(?:packages?|librar(?:y|ies)) (?:\w+ ){0,3}(?:safe|real|exists?|maintained|malware|malicious)|safe to (?:add|install|upgrade|update)(?! (?:\w+ )?(?:nicodeen|hooks?))|"
                 r"upgrad(?!ed)\w*|(?<!\bi )(?<!\bwe )upgraded|(?:updat|mov|migrat)\w* (?:\S+ ){1,3}(?:to|from) v?\d[\d.]*|maintained|dependabot|renovate|npm (?:audit|outdated)|pip[- ]audit|typosquat\w*",
                 ["packages check", "packages outdated", "packages upgrade", "packages step"],
                 "Use nicodeen to bring our dependencies up to date, one tested step at a time, and to check each new package before it is installed."),
    "agent-ready": (r"(?:agent|ai|llm)[- ]?(?:read(?:y|iness)|friendl\w*|navigab\w*)|(?:eas(?:y|ier)|hard(?:er)?) (?:\w+ ){0,4}for (?:\w+ ){0,2}(?:agents?|ai|claude|codex)\b|"
                    r"(?:code\w*|repo\w*|project|app) (?:ready )?for (?:\w+ ){0,2}(?:agents|ai|claude|codex)\b|"
                    r"(?:agents?|claude|codex) (?:\w+ ){0,3}(?:lost|wrong files?|find\w* (?:\w+ ){0,3}(?:code|files?|way))",
                    ["agent-ready", "where"],
                    "Use nicodeen to make this codebase easy for agents to work in. Measure it first, and show me what gets in their way."),
    "security": (r"secur\w*(?! hooks?)|vulnerab\w*|pen ?test\w*|hack\w*|(?:leak\w*|expos\w*) (?:\w+ ){0,4}(?:keys?|secrets?|data|passwords?|tokens?|databases?)|"
                 r"safe (?:\w+ ){0,2}(?:launch|ship|release|publish|customers|users)|ready (?:to|for) (?:\w+ ){0,2}(?:launch|production|customers|users)|before (?:\w+ ){0,2}launch\w*",
                 ["security-scan"],
                 "Use nicodeen to check this app for security holes before launch: try every route as a stranger and as another customer."),
    "adopt": (r"(?:(?:tak(?:es?|ing)|took) over|adopt\w*|inherit\w*|onboard\w*|(?:use|using|start\w*|does)(?: (?:nicodeen|it|work|working))* (?:with|on|in|for)(?= (?:\w+ )?(?:existing|legacy|old))) "
              r"(?:(?:an?|the|this|that|my|our|existing|legacy|old|whole|big|large|unfamiliar) ){0,4}(?:code ?bases?|code|projects?|apps?|applications?|products?|repos?|repositor\w+)|brownfield",
              ["adopt survey", "adopt area", "adopt check", "adopt prove", "adopt structure"],
              "Use nicodeen to take over this codebase: list what it does today, prove the riskiest part with tests, and keep later work from breaking it."),
    "guardrails": (r"guard\w*|protect\w*|safety|safe|secrets?|dangerous|destructive|hooks?|force[- ]?push\w*|rm -rf|"
                   r"(?:block|stop|prevent) (?:\w+ ){0,4}(?:from|delet\w*|push\w*|read\w*|command\w*)|before (?:you|it|the agent) (?:stops?|finish\w*)",
                   ["hooks install", "hooks self-test", "hooks uninstall"],
                   "Use nicodeen to block risky commands in this project, and to keep you working until its tests pass."),
    "issues": (r"issues?[ /]#?\d+|(?:open|github|our|stale|duplicate) issues|which issues (?:are|can|could|should)|triag\w*|backlog|"
               r"(?:file|open|draft|create|sort|label|close|go through) (?:(?:an?|the|this|that|these|those|all|any|our|my|some|every|each|new|old|open|stale|duplicate|github|\d+) ){0,4}issues?|"
               r"(?:file|turn|post|write) (?:\w+ ){1,6}(?:as|into) (?:(?:an?|new|github) ){0,2}issues?",
               ["issues read", "issues list", "issues sort", "issues left", "issues send"],
               "Use nicodeen to go through our open issues: show which are ready to build, and ask me what only I can answer."),
    "screens": (r"(?:did|does|do) to (?:\w+ ){0,2}(?:screens?|pages?)|(?:did|does|has|have) (?:\w+ ){1,4}chang\w* (?:\w+ ){0,3}(?:look|layout|screens?|pages?)|"
                r"which (?:screens?|pages?) (?:\w+ ){0,4}(?:chang\w*|mov\w*)|before[- ]and[- ]after (?:pictures?|screenshots?|images?)|visual (?:regress\w*|diff\w*)",
                ["design compare"],
                "Use nicodeen to show me what my change did to every screen, and which ones moved that I never touched."),
    "pull-request": (r"(?:open|prepare|describe|write|ready|split|answer|address|fix) (?:\w+ ){0,4}(?:prs?|pull requests?|review comments?|feedback)|"
                     r"(?:prs?|pull requests?) (?:\w+ ){0,2}(?:ready|description|queue|comments?|blocked|green)|which (?:prs|pull requests)|"
                     r"review comments?|(?:failing|red|green) (?:\w+ ){0,2}(?:ci|checks?|build)",
                     ["pr ready", "pr status", "pr queue", "leftovers"],
                     "Use nicodeen to get this branch ready for review and draft a description I can stand behind."),
    "explain": (r"explain (?!how to)|understand\w*|walk me through|(?:code(?:base)?|project|repo\w*) tour|tour of|how (?:does|do) (?!i\b|we\b|you\b)|what (?:does|did) (?:\w+ ){1,5}(?:do|change)",
                ["review-diff", "why", "codebase-evidence", "doc-check"],
                "Use nicodeen to explain what this change does, in plain words, with the lines that show it."),
    "resume": (r"resume|continue|carry on|next step|(?:left|leave) off|progress|existing plan|hand(?:ed|ing)?[- ]?over|(?:next|new) session|where we are",
               ["status", "next-section", "handover save", "handover show"],
               "Use nicodeen to show me where we left off, and carry on from there."),
    "routing": (r"models?|delegat\w*|routing|providers?|tokens?|cost", ["route-model", "provider-status"],
                "Use nicodeen to show which models it would choose for a quick lookup and a risky review. Send nothing."),
    "team": (r"inbox|team\w*|reserv\w*|handoffs?|acknowledg\w*", ["team status", "team inbox"],
             "Use nicodeen to show my open requests and what each of us has reserved. Change nothing."),
    "delivery": (r"deliver\w*|merge\w*|rehears\w*|ci|deploy\w*|approvals?", ["delivery sync", "delivery rehearse"],
                 "Use nicodeen to check CI on the commit that landed, and to rehearse merging these two changes together."),
    "performance": (r"query|queries|network|budget|performance|latency|benchmarks?", ["performance", "workflow checks"],
                    "Use nicodeen to compare query and network counts for the same 100 rows before and after this change."),
    "impact": (r"callers?|imports?|consumers?|impact|re-exports?|before (?:i|we|you) (?:edit|change|touch)", ["workflow brief", "impact"],
               "Use nicodeen to find what calls this function, and which tests cover it, before I change it."),
    "review": (r"reviews?|diff|pull request|pr", ["review-diff", "impact", "leftovers"],
               "Use nicodeen to review this change without editing it. Show me the caller each finding breaks."),
    "parallel": (r"parallel\w*|(?:several|many|multiple|two|three|four|five|six|\d+) (?:\w+ ){0,3}(?:agents?|workers?|sessions?)|worktrees?|swarm\w*",
                 ["parallel plan", "parallel run", "parallel status"],
                 "Use nicodeen to build this plan with four agents at once, and check what each of them says it did."),
    "debug": (r"debug\w*|bug|crash\w*|fail\w*|broken|regression", ["debug-record"],
              "Use nicodeen to find out why this test fails. Reproduce it and show me the cause before you fix it."),
    "overnight": (r"overnight|unattended|(?:keep|build|work|cod|go|run|finish|do)\w* (?:\w+ ){0,5}tonight|morning report|(?:build|work|cod|go)(?:ing)? (?:\w+ ){0,3}(?:all|through the|by) night|"
                  r"while (?:i|we)(?:'?m| am|'?re| are)? (?:\w+ ){0,2}(?:sleep\w*|asleep)|"
                  r"(?:keep|build|work|cod|go|run|finish)\w* (?:\w+ ){0,6}while (?:i|we)(?:'?m| am|'?re| are)? (?:\w+ ){0,2}(?:away|gone|out)|"
                  r"(?<!was )(?<!were )(?:build|work|cod)ing (?:\w+ ){0,5}(?:without (?:me|stopping|questions)|(?:until|till) "
                  r"(?:\d|noon|midnight|(?:the )?morning|dawn|tomorrow|everything|it(?:'?s| is) (?:done|built)|"
                  r"(?:i|we)(?:'?m| am|'?re| are| come| get)? (?:wake|back|up)))|"
                  r"(?:(?:do(?:n'?t| not)|never) (?:stop|wait)|without (?:stopping|waiting)) (?:to ask|for (?:me|us|my|our|questions?|answers?|any\w+))|"
                  r"who decides(?: what)?(?=\W*$)|what (?:\w+ )?(?:you|it|the agent) (?:decides?|asks? me)",
                  ["overnight start", "overnight report", "overnight stop", "question answer", "question policy"],
                  "Use nicodeen to keep building this project until 7:00 and don't stop for questions."),
    "user-testing": (r"user[- ]?test\w*|dogfood\w*|qa", [],
                     "Use nicodeen to try this app the way a new customer would, and tell me where they get stuck."),
    "design": (r"redesign\w*|design\w*(?! (?:\w+ ){0,3}(?:schemas?|databases?|tables?|apis?|endpoints?|protocols?|modules?|class(?:es)?|services?|architecture|queues?|algorithms?)\b)|ui|ux|landing pages?|websites?|web pages?|look and feel|typograph\w*|responsive|dashboards?",
               ["design pictures", "design prepare", "design type", "design look", "design film", "design check"],
               "Use nicodeen to design and build this page: tell its story as people scroll, and check it at every width."),
    "write-tests": (r"(?:writ\w*|add\w*|improv\w*|generat\w*|rais\w*|better|more|missing|unit|regression|good) (?:\w+ ){0,3}(?:tests?|coverage)|untested|coverage|"
                    r"(?:tests?|suite) (?:\w+ ){0,4}(?:miss\w*|useless|catch\w*|prove)|(?:nothing|no) tests?\b|test[- ]gaps?",
                    ["test-gaps"],
                    "Use nicodeen to find what the tests for this file would miss, and write the tests that are missing."),
    "verify": (r"checks?|verify|verification|tests?|testing|coverage|mutat\w*|vitest|stryker", ["test-gaps", "mutation-plan", "mutation-gate", "workflow checks"],
               "Use nicodeen to check this change with the project's tests, and show which changed lines no test would catch."),
    "cleanup": (r"clean[ -]?up|refactor\w*|simplif\w*|dedup\w*|slop|junk|dead code", ["leftovers"],
                "Use nicodeen to clean up what the last change left behind, without changing what the program does."),
    "project": (r"decompos\w*|multiple projects|split.+brief", ["project-setup"],
                "Use nicodeen to split this brief into parts that can be built on their own, and say which can start now."),
    "plan": (r"plans?|specs?|design\w*|brief", ["workflow-options", "plan-setup"],
             "Use nicodeen to plan this change. Show me the plan and stop before you build."),
    "build": (r"build|implement\w*|feature|start|create", ["workflow-options"],
              "Use nicodeen to build this: plan it, write the tests first, and stop before you publish anything."),
    "browse": ("", ["commands", "workflow-options", "capability-inventory"],
               "Use nicodeen to tell me how to start a small change here, and which checks I would need."),
}
SOURCE_TOPICS = {"browse", "verify", "plan", "build"}
PLAN_ROOTS = ("planning", ".planning", "plans", "docs/development", "docs/plans", *(f"{d}/plans" for d in policy.STATE_DIRS))
PLAN_MARKERS = ("sections/index.md", "zagrosi_plan_config.json", "deep_plan_config.json", "implementation/debug.json")
MAX_PLANS = 8


def _plan_paths(target: Path, warnings: list[str]):
    """Common private and shared locations, without recursively inspecting unrelated checkouts."""
    yield target
    for name in PLAN_ROOTS:
        folder = target / name
        try:
            if not storage.looked_up(folder).is_dir() or folder.resolve() != folder:
                continue
            yield folder
            yield from sorted(path for path in folder.iterdir()
                              if not path.is_symlink() and storage.looked_up(path).is_dir())
        except OSError as exc:
            warnings.append(str(exc))


def _hint(plan: Path) -> tuple[str, str | None]:
    """Read saved progress only. A real status check recomputes freshness and admission."""
    for directory in (plan / "sections", plan / "implementation"):
        if directory.is_symlink():
            raise ValueError("Linked plan directory.")
    mode = state_first.record_mode(plan)
    if mode == "direct":
        return "check the Direct record for the next verification or review step", None
    if mode == "state-first":
        rows = state_first.load_status(plan)["sections"]
        ordered = [row["section"] for row in state_first.parse_plan(plan)["sections"]]
        pending = next((name for name in ordered or rows if rows.get(name, {}).get("state") != "done"), None)
        if pending and not policy.SECTION_RE.fullmatch(pending):
            raise ValueError("Unrecognised section name.")
        return ("check the next state-first section" if pending else "check final verification"), pending

    if (plan / "implementation/debug.json").is_file():
        return "inspect the saved debug case and its latest evidence", None
    directory = plan / "sections"
    for path in (directory / "index.md", state.implementation_state_path(plan), *directory.glob("section-*.md")):
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError("Expected regular plan files.")
    progress = sections.check_section_progress(plan)
    if progress["state"] == "invalid_index":
        return "inspect the invalid sections index before continuing", None
    if progress["state"] != "complete":
        return "finish planning before implementation", progress.get("next_section")
    current = state.load_implementation_state(plan)
    pending = current.get("pending_sections", {})
    completed = set(current.get("completed_sections", {})) - set(pending)
    if section := next((name for name in progress["sections"] if name in pending), None):
        return "check pending completion evidence", section
    ready = sections.ready_sections(progress, sections.dependency_graph(plan, progress), completed)
    if ready:
        return "check admission and resume the next section", ready[0]
    return "check final verification and review", None


def has_plan(folder: Path) -> bool:
    """Whether a folder holds a plan, by its files alone: reading its status may run Git and hash the source tree. Any
    record this user can read tells; where none does, a record the system refuses raises its error."""
    if any(os.path.isfile(folder / name) for name in PLAN_MARKERS) or state_first.record_mode(folder):
        return True
    for name in PLAN_MARKERS:
        storage.looked_up(folder / name)
    return False


def _plans(target: Path, selected: str | None) -> tuple[list[dict], list[str]]:
    plans, warnings = [], []
    for plan in [storage.resolve_path(selected)] if selected else _plan_paths(target, warnings):
        try:
            if not has_plan(plan):
                continue
        except (OSError, ValueError) as exc:
            if selected:
                raise
            warnings.append(str(exc))
            continue
        if len(plans) == MAX_PLANS:
            warnings.append(f"Showing {MAX_PLANS} plans. Use --planning-dir to select another.")
            break
        try:
            action, section = _hint(plan)
        except (ValueError, OSError, RecursionError):
            action, section = "inspect unreadable plan records with status before continuing", None
        plans.append({"planning_dir": str(plan), "next_action": action, "next_section": section,
                      "readiness_verified": False, "status_argv": ["status", "--path", str(plan)]})
    if selected and not plans:
        raise ValueError("No saved nicodeen plan found at --planning-dir.")
    return plans, warnings


def _topic(selected: str | None, question: str, saved: list[dict]) -> str:
    if selected is not None:
        if selected not in TOPICS:
            raise ValueError(f"Choose a topic from {', '.join(TOPICS)}.")
        return selected
    for name, (terms, _, _) in TOPICS.items():
        if terms and re.search(rf"\b(?:{terms})\b", question, re.IGNORECASE):
            return name
    return "resume" if saved and not question.strip() else "browse"


def _guidance(topic: str, plans: list[dict], notes: list[dict], packages: list[dict], tools: dict[str, bool]) -> tuple[str, list[str]]:
    prompt = TOPICS[topic][2]
    needs = []
    if topic == "resume":
        if len(plans) > 1:
            prompt = "Use nicodeen to show the saved plans and help me choose which one to resume."
        elif plans:
            plan = plans[0]
            step = plan["next_action"]
            if plan["next_section"]:
                step += f" ({plan['next_section']})"
            prompt = f"Use nicodeen to check status for {plan['planning_dir']!r}, then {step}."
        elif notes:
            prompt = f"Use nicodeen to go on from the note {notes[0]['path']!r}."
        else:
            needs.append("Choose the saved plan directory with --planning-dir if it is outside the usual locations.")
    if topic in SOURCE_TOPICS:
        for package in packages:
            tool = {"stryker": "Stryker", "builtin": "Python"}.get(package["tool"], package["language"])
            name = "Project root" if package["package"] == "." else package["package"]
            needs.append(f"{name} ({tool}): {package['action']}")
        if topic == "verify" and any(package["runner"] == "vitest" for package in packages):
            prompt = ("Use nicodeen to check this change with Vitest and plan Stryker mutation checks. "
                      "Show any missing tools and ask before downloading anything.")
            if any(package["language"] == "python" for package in packages):
                prompt += " Include Python tests and mutations too."
        if not packages:
            needs.append("Identify the test command and affected files. No Python or TypeScript sources detected.")
    if topic in {"review", "impact", "team", "delivery", "pull-request"} and not tools["git"]:
        needs.append("Git is missing from PATH. Local repository checks need Git.")
    if topic in {"delivery", "pull-request", "issues"} and not tools["gh"]:
        needs.append("GitHub CLI is missing from PATH. " + ("Issues are read through it." if topic == "issues" else "A remote status refresh requires an authorised connection."))
    if topic == "updates":
        needs.append("See docs/automatic-updates.md. Setup requires macOS, Git, curl and an enabled official "
                     "installation. Only install the per-user 09:00 LaunchAgent on explicit request.")
    if topic == "packages":
        needs.append("Looking a package up sends its name to npm or PyPI and to the vulnerability database OSV. Names from a private registry are never sent.")
    if topic == "routing":
        needs.append("Use the host's available models. External packet review needs an approved provider and exact model.")
    if topic == "performance":
        needs.append("Choose a repeatable workload, equivalent expected results and explicit limits on operation counts.")
    return prompt, needs


def _text(result: dict) -> list[str]:
    lines = [f"nicodeen help · {result['topic']}", result["prompt"]]
    lines.extend(f"  {name} · {example}" for name, example in result.get("examples", {}).items())
    if result["commands"]:
        lines.append(f"Related helpers: {', '.join(result['commands'])}")
    lines.extend(result["prerequisites"])
    for plan in result["plans"]:
        section = f" ({plan['next_section']})" if plan["next_section"] else ""
        lines.append(f"Saved {plan['planning_dir']!r} · {plan['next_action']}{section}. Verify with status.")
    lines.extend(f"Note {note['path']!r} · {note['branch'] or 'no branch'}, {note['saved'][:10]}. Read it with handover show."
                 for note in result["notes"])
    lines.extend(result["warnings"])
    lines.extend([f"Topics: {', '.join(result['topics'])}", result["follow_up"]])
    return wording.printable_lines(lines)


def run(args) -> int:
    try:
        target = storage.resolve_path(args.target_dir)
        if not target.is_dir():
            raise ValueError("Choose a project directory with --target-dir.")
        plans, warnings = _plans(target, args.plan_path)
        try:
            notes = handover.current(target)[:MAX_PLANS]
        except (OSError, ValueError) as exc:
            notes = []
            warnings.append(str(exc))
        topic = _topic(args.topic, args.question, plans + notes)
        tools = {key: row["available"] for key, row in
                 capabilities.local_tool_status(["git", "node", "npm", "uv", *policy.LOCAL_TOOL_NAMES]).items()}
        packages = []
        if topic in SOURCE_TOPICS:
            packages = [{key: value for key, value in row.items() if key != "files"}
                        for row in mutation_plan.inspect_project(
                            target, closed=lambda error: warnings.append(str(error)))["packages"]]
        prompt, needs = _guidance(topic, plans, notes, packages, tools)
        advice = capabilities.workflow_advice(args.question)
        result: dict[str, Any] = {
            "success": True, "topic": topic, "topics": list(TOPICS), "skills": list(policy.SKILLS.values()),
            "commands": TOPICS[topic][1], "prompt": prompt, "prerequisites": needs, "tools": tools,
            "packages": packages, "plans": plans, "notes": notes,
            "warnings": list(dict.fromkeys(warnings)),  # Both listings may name one closed folder.
            "depth": advice["depth"]["recommended"],
            "follow_up": ("Which saved plan should we look at?" if len(plans) > 1 else
                          "Which prerequisites or example would you like to explore?"),
        }
        if topic == "browse":
            result["examples"] = {name: example for name, (_, _, example) in TOPICS.items() if name != "browse"}
        return output.print_json(result, text=_text)
    except (OSError, ValueError, RecursionError) as exc:
        return output.print_json({"success": False, "error": str(exc)}, 1)
