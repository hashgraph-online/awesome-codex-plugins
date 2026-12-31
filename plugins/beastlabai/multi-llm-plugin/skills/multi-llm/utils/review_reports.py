"""Review report data and Markdown rendering. No dispatch or lifecycle imports.

Orchestrators gather filesystem/status inputs and publish the returned document;
these builders own counts, presentation order and the visible report text.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple
from pathlib import Path
from datetime import datetime
from . import validation_context as _validation_context
from .schema_validator import drop_non_record_entries
from .html_report_generator import failed_models_line, model_label, sort_raw_groups_by_priority, compute_max_importance
from . import importance as _importance
from . import report_markdown as _rm
from . import scope_report as _scope_report
import re
from .report_parser import issue_numbering_footer
from . import report_markdown
from . import commit_report
from .state_manager import match_issues_to_suggestions
from .validation_context import report_header_lines
from .git_utils import DIFF_COVERAGE_COMPLETE, DIFF_COVERAGE_PARTIAL, REVIEW_DIFF_DIRNAME, REVIEW_SCOPE_FILENAME
from .html_report_generator import served_model_label, VALIDATION_ORDER, UNKNOWN_STATUS_RANK

@dataclass(frozen=True)
class GroupReport:
    text: str
    groups: List[Dict]
    models: List[str]

@dataclass(frozen=True)
class CodeReport:
    text: str
    models: List[str]
    failed_models: Dict[str, str]

VALIDATION_COUNT_KEYS: Dict[str, str] = {
    "valid": "valid",
    "invalid": "invalid",
    "needs-human-decision": "needs_human_decision",
    "validation_failed": "validation_failed",
}


def validation_counts(
    groups: Optional[List[Dict[str, Any]]],
) -> Optional[Dict[str, int]]:
    """Count ``groups`` by exact ``validation_status``, or ``None`` if none has one.

    The one set of predicates behind both the report's ``**Validation:**``
    header line and the recorded ``validation_counts``, so the two cannot
    disagree. ``None`` means no validation ran over these groups (skipped, or
    nothing to validate) — not four zeros.
    """
    counts = {key: 0 for key in VALIDATION_COUNT_KEYS.values()}
    for g in groups or []:
        if not isinstance(g, dict):
            continue
        status = g.get("validation_status")
        key = VALIDATION_COUNT_KEYS.get(status) if isinstance(status, str) else None
        if key:
            counts[key] += 1
    return counts if any(counts.values()) else None


def validation_counts_line(counts: Optional[Dict[str, int]]) -> Optional[str]:
    """The report's ``**Validation:**`` header line for ``counts``, or ``None``."""
    if not counts:
        return None
    return (
        f"**Validation:** {counts['valid']} valid, {counts['invalid']} invalid, "
        f"{counts['needs_human_decision']} needs human review, "
        f"{counts['validation_failed']} validation failed"
    )


def format_group(
    group: Dict[str, Any],
    group_idx: int,
    scope_round: Optional[Dict[str, Any]] = None,
) -> List[str]:
    """Format a suggestion group for the markdown report.

    Args:
        group: Group dict with theme, suggestions, validation info, etc.
        group_idx: 1-based group index for display.
        scope_round: The review round's scope record
            (``scope_report.round_info``); ``None`` reads ``expand`` with no
            baseline. The group's validated scope tag and, under ``preserve``,
            its policy outcome sit between the checkboxes and the
            ``**Validation:**`` line.
    """
    theme = group.get("theme", "Untitled Group")
    category = group.get("category", "unknown")
    validation_status = group.get("validation_status")
    validation_reason = group.get("validation_reason")
    priority_score = group.get("priority_score", 0)
    models = group.get("models", [])
    suggestions = group.get("suggestions", [])

    validation_display = {
        "valid": "Valid",
        "invalid": "Invalid",
        "needs-human-decision": "? Needs Review",
        "validation_failed": "? Validation Failed",
    }
    validation_str = validation_display.get(validation_status, "? Unknown") if validation_status else "? Unknown"
    # A cascade stage's validator named the earlier-round entry this group
    # repeats; absent everywhere else, so the line keeps its bytes.
    reraise = group.get("validation_reraise_of")
    if reraise:
        validation_str += f" (re-raises {_rm.inline_text(reraise)})"

    highest_importance = compute_max_importance(suggestions) or "LOW"

    display_label = group.get("display_label", f"G{group_idx}")
    display_hash = group.get("display_hash", "")
    # Theme, metadata fields and the validation reason are model text: one
    # line each, or escaped line by line (`report_markdown`), so none of it
    # can pass for a header or a box the apply phase would read.
    lines = [
        _rm.group_header(display_label, display_hash, theme),
        "",
    ]

    lines.append(_rm.checkbox_line(_rm.SKIP_GROUP))
    if validation_status in ("needs-human-decision", "validation_failed"):
        lines.append(_rm.checkbox_line(_rm.MARK_VALID))
        lines.append(_rm.checkbox_line(_rm.MARK_INVALID))
    # "Let the agent decide" routes this item to the per-item judge at apply time.
    # Scoped to needs-human-decision only (validation_failed stays valid/invalid
    # or --revalidate).
    if validation_status == "needs-human-decision":
        lines.append(_rm.checkbox_line(_rm.LET_AGENT_DECIDE))

    lines.extend(_scope_report.md_group_lines(
        _scope_report.group_scope(group, scope_round or _scope_report.round_info({}, ""))
    ))

    lines.extend([
        f"**Validation:** {validation_str} | "
        f"**Category:** {_rm.inline_text(category)} | "
        f"**Priority:** {priority_score} | "
        f"**Highest Importance:** {_rm.inline_text(highest_importance)} | "
        f"**Models:** {_rm.inline_text(', '.join(models))}",
        "",
    ])

    if validation_reason and validation_status in ("invalid", "needs-human-decision", "validation_failed"):
        lines.append(
            f"> **Validation Reason:** {_rm.neutralize_model_text(validation_reason)}"
        )
        lines.append("")

    sorted_suggestions = sorted(
        suggestions,
        key=lambda s: _importance.rank(s.get("importance"), "LOW")
    )

    for suggestion_idx, suggestion in enumerate(sorted_suggestions, 1):
        lines.extend(format_suggestion_in_group(
            suggestion, group_idx, suggestion_idx,
            group_validation_status=validation_status or "",
            group_suggestion_count=len(suggestions),
        ))

    lines.append("---")
    lines.append("")

    return lines


def format_suggestion_in_group(
    suggestion: dict,
    group_idx: int,
    suggestion_idx: int,
    group_validation_status: str = "",
    group_suggestion_count: int = 1,
) -> List[str]:
    """Format a single suggestion within a group for the markdown report.

    Args:
        suggestion: Suggestion dict.
        group_idx: 1-based group index.
        suggestion_idx: 1-based suggestion index within group.
        group_validation_status: Validation status of the parent group.
        group_suggestion_count: Number of suggestions in the parent group.
    """
    suggestion_id = f"G{group_idx}S{suggestion_idx}"
    title = suggestion.get("title", "Untitled")
    desc = suggestion.get("desc", "")
    stype = suggestion.get("type", "unknown")
    reference = suggestion.get("reference", "")
    importance = _importance.normalize(suggestion.get("importance"), "LOW")
    model = suggestion.get("model", suggestion.get("source_model", "unknown"))

    display_label = suggestion.get("display_label", suggestion_id)
    display_hash = suggestion.get("display_hash", "")

    # The title on the header line and the box right under it: the parser
    # reads the Skip tick off that line. Title, metadata fields and the
    # description are model text (`report_markdown`).
    lines = [
        _rm.suggestion_header(display_label, display_hash, title),
    ]
    lines.append(_rm.checkbox_line(_rm.SKIP))
    if group_validation_status in ("needs-human-decision", "validation_failed") and group_suggestion_count > 1:
        lines.append(_rm.checkbox_line(_rm.MARK_VALID))
        lines.append(_rm.checkbox_line(_rm.MARK_INVALID))
        # "Let the agent decide" — needs-human-decision only. Single-suggestion
        # groups use the group-level checkbox (no per-suggestion select here).
        if group_validation_status == "needs-human-decision":
            lines.append(_rm.checkbox_line(_rm.LET_AGENT_DECIDE))
    # The reviewer's own (provisional) scope tag, above the `**Importance:**`
    # line: `report_parser.parse_suggestion_descriptions` reads everything
    # after that line as the editable description, so an unchanged report
    # shows no edit.
    lines.append(_scope_report.md_member_line(suggestion))
    lines.extend([
        f"**Importance:** {_rm.inline_text(importance)} | "
        f"**Type:** {_rm.inline_text(stype)} | "
        f"**Section:** {_rm.inline_text(reference)} | "
        f"**Model:** {_rm.inline_text(model)}",
        "",
        _rm.neutralize_model_text(desc),
        "",
    ])

    return lines


REPORT_OMITTED_SAMPLE = 10


def review_scope_report_lines(record: Optional[Dict[str, Any]]) -> List[str]:
    """``report.md``'s header lines for the scope manifest and its coverage."""
    if not record:
        return []
    if record.get("scopeFile"):
        manifest = f"[`{REVIEW_SCOPE_FILENAME}`]({REVIEW_SCOPE_FILENAME})"
    else:
        manifest = f"`{REVIEW_SCOPE_FILENAME}` (not on disk)"
    base_ref = record.get("baseRef") or ""
    if base_ref:
        base = f"base `{base_ref}`"
        if record.get("baseCommit"):
            base += f" at `{str(record['baseCommit'])[:12]}`"
    else:
        base = "no base ref"
    line = (
        f"**Review scope:** {manifest} — scope `{record.get('scopeId')}`, {base}, "
        f"written by {record.get('writtenBy')}"
    )
    if record.get("diffDir"):
        line += f"; per-file diffs in [`{REVIEW_DIFF_DIRNAME}/`]({REVIEW_DIFF_DIRNAME}/)"
    if record.get("regenerated"):
        if record.get("resultsMatch"):
            line += (
                ". Regenerated from the current tree, and every result's "
                "recorded scope matches it, so it is the set the reviewers "
                "were shown"
            )
        else:
            line += (
                ". Regenerated from the current tree: the change as it is now, "
                "not a record of what the reviewers read"
            )
    lines = [line]
    omitted = record.get("omitted") or []
    if record.get("coverage") == DIFF_COVERAGE_COMPLETE:
        lines.append(f"**Diff coverage:** {DIFF_COVERAGE_COMPLETE}")
    else:
        named = ", ".join(
            f"`{item['path']}` ({item['reason']})"
            for item in omitted[:REPORT_OMITTED_SAMPLE]
        )
        if len(omitted) > REPORT_OMITTED_SAMPLE:
            named += f", … and {len(omitted) - REPORT_OMITTED_SAMPLE} more"
        lines.append(
            f"**Diff coverage:** {DIFF_COVERAGE_PARTIAL} — {len(omitted)} source "
            f"and test file(s) have no diff file, so reviewers without a shell "
            f"could not review them" + (f": {named}" if named else "")
        )
    notes = record.get("results") or {}
    if notes:
        lines.append(
            "**Scope notes:** "
            + "; ".join(f"`{model}` {note}" for model, note in notes.items())
            + " — their findings stay in this report, but they did not review "
            "this scope"
        )
    return lines


def _format_issue(
    index: int,
    issue: Dict,
    validation_status: Optional[str] = None,
    validation_reason: Optional[str] = None,
    served_models: Optional[Dict[str, Dict[str, Any]]] = None,
    siblings: Optional[List[int]] = None,
    group_model_count: int = 0,
    introduced_by: Optional[str] = None,
    group_scope: Optional[Dict[str, Any]] = None,
    reraise_of: Optional[str] = None,
) -> List[str]:
    """Format a single issue for the report.

    Args:
        index: The issue number for display
        issue: The issue dict with title, desc, type, file, model, etc.
        validation_status: The validation status (valid, invalid, needs-human-decision, etc.)
        validation_reason: The reason for the validation decision (shown for invalid/needs-human-decision)
        served_models: Optional attribution.  The ``**Model:**`` field is
            the one place this report credits a finding to a model, so a slot
            served by a configured fallback is named here too — otherwise the
            row reads as if the primary produced it.
        siblings: Issue numbers of the other members of this issue's group.
            A consensus finding is rendered once per model, so without this
            line the same bug reads as three unrelated findings with three
            checkboxes — and the verdict shown on each is the *group's* one
            verdict, which is why the badge says so when there are siblings.
        group_model_count: Distinct models behind this issue's group, for the
            agreement phrase.
        introduced_by: A commit review's "Introduced by `<sha7>` — <subject>"
            line for this issue's group. It
            sits above the metadata line, so the description the parser reads
            after that line is unchanged, and its subject is escaped so it
            cannot pass for a checkbox.
        group_scope: The issue's group scope entry
            (``scope_report.group_scope``): its validated tag and, under
            ``preserve``, its policy outcome. The issue's own provisional tag
            is always shown. Both sit above the metadata line, so
            ``report_parser.parse_issue_descriptions`` reads the same
            description as before.
        reraise_of: A cascade stage's re-raise on the issue's group (the
            earlier-round entry its validator says it repeats), shown on the
            metadata line as ``re-raises <id>``. ``None`` keeps the line as it
            was.
    """
    # Both normalised on arrival (`normalize_issue_shapes`); a caller that
    # hands raw model output still gets a location, never an IndexError.
    file_ref = str(issue.get("file") or "unknown")
    line_range = _usable_line_range(issue.get("line_range"))
    if line_range:
        file_ref += f":{line_range[0]}-{line_range[1]}"

    # Build explicit validation status string
    validation_display = {
        "valid": "Valid",
        "invalid": "Invalid",
        "needs-human-decision": "? Needs Review",
        "validation_failed": "? Validation Failed",
    }
    validation_str = validation_display.get(validation_status, "? Unknown") if validation_status else "? Unknown"
    notes = []
    if siblings and validation_status:
        notes.append("group verdict")
    if reraise_of:
        notes.append(f"re-raises {report_markdown.inline_text(reraise_of)}")
    if notes:
        validation_str += f" ({'; '.join(notes)})"

    # The header and the Skip box are one unit to `report_parser`: it reads the
    # checkbox off the line *immediately* after `### N.`. A title is model
    # output and can hold a newline, which pushes the box a line further down
    # and loses the tick with no warning — so `issue_header` flattens the title
    # onto its own line rather than the parser being taught to hunt for the
    # box. The other model text below is one line or escaped line by line
    # (`report_markdown`), so it can forge neither a header nor a box.
    rm = report_markdown
    lines = [
        rm.issue_header(index, issue.get("title", "Untitled")),
        rm.checkbox_line(rm.SKIP),
    ]

    # Add override checkboxes for items needing human review
    if validation_status in ("needs-human-decision", "validation_failed"):
        lines.append(rm.checkbox_line(rm.MARK_VALID))
        lines.append(rm.checkbox_line(rm.MARK_INVALID))
    # "Let the agent decide" routes this issue to the per-item judge at apply time.
    # Scoped to needs-human-decision only.
    if validation_status == "needs-human-decision":
        lines.append(rm.checkbox_line(rm.LET_AGENT_DECIDE))

    # Name the other members of this issue's group. One finding, one verdict,
    # one fix — and one checkbox between them, whichever block it is ticked on.
    if siblings:
        refs = ", ".join(f"#{n}" for n in siblings)
        agreement = (
            f"{group_model_count} models agree"
            if group_model_count > 1
            else f"{len(siblings) + 1} findings grouped"
        )
        lines.append(f"_Same finding as {refs} ({agreement}); marking any marks all._")

    if introduced_by:
        lines.append(introduced_by)

    lines.append(_scope_report.md_member_line(issue))
    if group_scope is not None:
        lines.extend(_scope_report.md_group_lines(group_scope))

    lines.extend([
        f"**Validation:** {validation_str} | **File:** `{rm.inline_text(file_ref)}` | **Type:** {rm.inline_text(issue.get('type', 'unknown'))} | **Model:** {rm.inline_text(served_model_label(issue.get('model', 'unknown'), served_models))}",
        "",
    ])

    # Include validation reason for invalid or needs-human-decision issues.
    # Every line of it is quoted, so a reason of several paragraphs, or one
    # holding a `---` line, stays out of the description the apply phase reads
    # back (`report_parser.parse_issue_descriptions`).
    if validation_reason and validation_status in ("invalid", "needs-human-decision", "validation_failed"):
        first, *rest = rm.neutralize_model_text(validation_reason).split("\n")
        lines.append(f"> **Validation Reason:** {first}")
        lines.extend(f"> {line}".rstrip() for line in rest)
        lines.append("")

    lines.extend([
        rm.neutralize_model_text(issue.get("desc", "No description")),
        "",
        "---",
        "",
    ])
    return lines


def _line_number(value: Any) -> Optional[int]:
    """*value* as a line number, ``None`` when it is not one."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str) and value.strip().isdecimal():
        return int(value.strip())
    return None


def _usable_line_range(value: Any) -> Optional[List[int]]:
    """*value* as the ``[start, end]`` the schema asks for, ``None`` when no
    line can be read from it. One line (``[42]``, ``42``, ``"42"``) is
    ``[42, 42]``."""
    if isinstance(value, (list, tuple)):
        numbers = [_line_number(item) for item in value[:2]]
        if not numbers or None in numbers:
            return None
        first, last = numbers[0], numbers[-1]
        assert first is not None and last is not None
        return [first, last]
    if isinstance(value, str):
        match = _LINE_TEXT_RE.fullmatch(value)
        if not match:
            return None
        start = int(match.group(1))
        return [start, int(match.group(2)) if match.group(2) else start]
    number = _line_number(value)
    return None if number is None else [number, number]


_LINE_TEXT_RE = re.compile(r"\s*L?(\d+)\s*(?:[-\u2013:]\s*L?(\d+))?\s*")


def build_group_report(
    prefix: str,
    groups_to_display: Optional[List[Dict]], phase_name: str, models: List[str],
    failed_models: Dict[str, str], served_models: Optional[Dict], usage: Optional[Dict],
    requested_models: Optional[int], scope_state: Dict, salvage_requested: List[str],
    result_files_line: Optional[str], validation_context: Optional[Dict],
) -> GroupReport:
    # Count suggestions by importance
    high_count = medium_count = low_count = total_suggestions = 0
    if groups_to_display:
        for group in groups_to_display:
            for s in group.get("suggestions", []):
                total_suggestions += 1
                importance = _importance.normalize(s.get("importance"), "LOW")
                if importance == "HIGH":
                    high_count += 1
                elif importance == "MEDIUM":
                    medium_count += 1
                else:
                    low_count += 1

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    successful_models = [m for m in models if m not in failed_models]

    phase_labels = {
        "review-plan": "Plan Review",
        "review-tasks": "Task Review",
        "code-review": "Code Review",
    }
    phase_label = phase_labels.get(phase_name, "Plan Review")

    report_lines = [
        # Model text below is escaped; the parser un-escapes descriptions
        # only under this first line (`report_markdown.has_escaped_text`).
        # The round line goes under it at publication (`publish_report`).
        _rm.ESCAPED_TEXT_MARKER,
        f"# {phase_label} Report: {prefix}",
        "",
        f"**Original plan:** {prefix}.md",
        f"**Generated:** {timestamp}",
        # `model_label`, not `served_model_label`: this line names each model
        # once, which is the one place a cost belongs. (The per-issue
        # `**Model:**` field in the code-review report repeats per finding and
        # keeps the bare attribution label.)
        f"**Models:** {', '.join(model_label(m, served_models, usage) for m in successful_models)}",
    ]
    # The models that produced nothing, directly under the ones that did — the
    # bottom `## Models Failed` section alone left a lost reviewer below the
    # fold, and a reaggregate never wrote it. The same salvage answer goes to
    # the HTML notice below, so the two surfaces render one string.
    # A jail-denied slot's `models_served` entry makes the line say "denied by
    # the plugin's jail: <path>".
    failure_line = failed_models_line(
        failed_models, requested_models, salvage_requested,
        served_models=served_models,
    )
    if failure_line:
        report_lines.append(failure_line)
    # A result file read from under the wrong name, or set aside as no
    # recorded model's (`utils/result_files.py`); absent when neither happened.
    if result_files_line:
        report_lines.append(result_files_line)
    report_lines += [
        # `G<n>` below counts from 1; `group_index` in grouped.json,
        # validation.json and validation_tasks.json counts from 0 (G12 is
        # group_index 11). A host reading both reported "group 11" beside a
        # report that says G12; the bracketed
        # hash is the number-free key.
        f"**Groups:** {len(groups_to_display) if groups_to_display else 0} "
        "(`G<n>` counts from 1; `group_index` in the JSON files counts from 0)",
        f"**Suggestions:** {high_count} HIGH, {medium_count} MEDIUM, {low_count} LOW ({total_suggestions} total)",
    ]

    #  T6.1: the same four counts `record_validation_counts` puts on the
    # result line below, from the same helper, so a `validation_failed` group
    # shows in the report summary too and the header and payload agree.
    validation_line = validation_counts_line(validation_counts(groups_to_display))
    if validation_line:
        report_lines.append(validation_line)
    # Read the published `validation_context`, never recomputed;
    # absent (every source inline) adds nothing, so the report is unchanged.
    report_lines.extend(
        _validation_context.report_header_lines(
            validation_context
        )
    )
    # Scope tags: the round's
    # effective policy and the distinct-group tag counts, from `state.json`'s
    # record of this review round (a legacy round reads `expand`).
    scope_round = _scope_report.round_info(scope_state, phase_name, groups_to_display or [])
    report_lines.extend(_scope_report.md_header_lines(
        scope_round,
        _scope_report.count_entries(
            (str(g.get("group_hash") or ""), _scope_report.group_scope(g, scope_round))
            for g in groups_to_display or []
        ),
    ))

    # NOTE: All phases (including review-tasks) use interactive reports with
    # skip/approve checkboxes.  The original code suppressed these controls for
    # review-tasks (readOnly=True), but the task-review workflow now supports
    # skip/override actions, so interactivity is intentionally enabled for every
    # phase.  See also html_report_generator.py where readOnly is set to False.
    report_lines.append("")
    report_lines.append("> **Note:** An interactive HTML report is also available at `report.html`.")
    report_lines.append("> If you export selections from the HTML report (`user_selections.json`),")
    report_lines.append("> those selections will take precedence over checkboxes in this file.")
    report_lines.append(_scope_report.md_legend_line())
    report_lines.append("")

    if groups_to_display:
        groups_to_display = sort_raw_groups_by_priority(groups_to_display)
        for group_idx, group in enumerate(groups_to_display, 1):
            report_lines.extend(format_group(group, group_idx, scope_round=scope_round))
    else:
        report_lines.append("_No suggestions found._")
        report_lines.append("")

    if failed_models:
        # After the last group: a failure message can carry model text
        # (`report_markdown`).
        report_lines.append("## Models Failed")
        report_lines.append("")
        for model, reason in failed_models.items():
            report_lines.append(
                f"- **{_rm.inline_text(model)}**: {_rm.neutralize_model_text(reason)}"
            )
        report_lines.append("")

    return GroupReport("\n".join(report_lines), groups_to_display or [], successful_models)


def build_code_report(
    plan_path: Path,
    results: Dict[str, Tuple[bool, Optional[List[Dict]], Optional[str]]],
    changed_files: List[str],
    validated_groups: Optional[List[Dict]] = None,
    phase_dir: Optional[Path] = None,
    base_ref: Optional[str] = None,
    template_style: str = 'pr',
    served_models: Optional[Dict[str, Dict[str, Any]]] = None,
    usage: Optional[Dict[str, Dict[str, Any]]] = None,
    failed_models: Optional[Dict[str, str]] = None,
    requested_models: Optional[int] = None,
    commit_review: Optional[Dict[str, Any]] = None,
    review_scope: Optional[Dict[str, Any]] = None,
    repo_root: Optional[str] = None,
    scope_state: Optional[Dict[str, Any]] = None,
    salvage_requested: Optional[List[str]] = None,
    result_files_note: Optional[str] = None,
    validation_context: Optional[Dict] = None,
) -> CodeReport:
    # "Commit brief", never "Plan", for a commit review, through the
    # one owner of the word.
    document = (
        commit_review.get("documentLabel") if commit_review
        else commit_report.label_title(None)
    )
    lines = [
        # Model text below is escaped; the parser un-escapes descriptions
        # only under this first line (`report_markdown.has_escaped_text`).
        # The round line goes under it at publication
        # (`review_round.publish_report`).
        report_markdown.ESCAPED_TEXT_MARKER,
        "# Code Review Report",
        "",
        f"**{document}:** {plan_path.name}",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"**Files Changed:** {len(changed_files)}",
        "",
    ]
    if commit_review:
        lines.extend(commit_report.report_header_lines(commit_review))

    # Collect all issues
    all_issues = []
    successful_models = []
    # F10: `success and issues` misclassified a reviewer that legitimately
    # returned `[]` as failed — it was listed under "## Failed Reviews" as
    # "No issues returned" even though `save_model_result` had already
    # written its (empty) result file and `.status.json.models_completed`
    # already counted it done. Testing `success` alone, on the caller's
    # authoritative map when it has one.
    if failed_models is None:
        failed_models = {
            model: (error or "No issues returned")
            for model, (success, issues, error) in results.items()
            if not success
        }
    for model, (success, issues, error) in results.items():
        if success:
            successful_models.append(model)
            # `drop_non_record_entries` because `issue["model"] = model` is an
            # item assignment: one non-dict element used to raise TypeError here
            # and lose every model's findings, not just this model's.
            for issue in drop_non_record_entries(issues, model, noun="issues"):
                issue["model"] = model
                all_issues.append(issue)

    lines.append(
        "**Models:** "
        + ", ".join(model_label(m, served_models, usage) for m in successful_models)
    )
    #  T5.2: the models that produced nothing, directly under the ones
    # that did (the bottom `## Failed Reviews` section alone left a lost
    # reviewer below the fold). The salvage answer is computed once and handed
    # to the HTML report too, so the notice there is this line minus its bold.
    # A jail-denied slot's `models_served` entry makes the line say "denied by
    # the plugin's jail: <path>".
    failure_line = failed_models_line(
        failed_models, requested_models, salvage_requested,
        served_models=served_models,
    )
    if failure_line:
        lines.append(failure_line)
    # A result file read from under the wrong name, or set aside as no
    # recorded model's (`utils/result_files.py`); absent when neither happened.
    result_files_line = result_files_note
    if result_files_line:
        lines.append(result_files_line)
    lines.append(f"**Total Issues:** {len(all_issues)}")

    # The blocks below are per issue (one per model finding) but every count
    # downstream of grouping — the validation line, grouped.json, report.html's
    # summary — is per group, so say how many groups there are and which count
    # is which. Without this the header read "12 issues, 7 valid, 1 invalid,
    # 1 needs human review" and nothing reconciled 12 with 7+1+1.
    if validated_groups:
        lines.append(
            f"**Groups:** {len(validated_groups)} "
            "(issues that report the same finding are one group; `group_index` "
            "in the JSON files counts from 0)"
        )

    # Add validation summary if available. T6.1: the four counts come from
    # the base's `validation_counts`, the same helper that records them on the
    # result line below, so a `validation_failed` group shows here too and the
    # header and payload agree.
    if validated_groups:
        counts = validation_counts(validated_groups) or {
            key: 0 for key in VALIDATION_COUNT_KEYS.values()
        }
        lines.append(
            f"**Validation:** {counts['valid']} valid, {counts['invalid']} invalid, "
            f"{counts['needs_human_decision']} needs human review, "
            f"{counts['validation_failed']} validation failed "
            f"(of {len(validated_groups)} groups)"
        )
    # The published `validation_context`, read from `.status.json`
    # and never recomputed; absent adds nothing, so the report is unchanged.
    if phase_dir is not None:
        lines.extend(
            report_header_lines(
                validation_context
            )
        )
    # Review-scope plan D2.2: the manifest and per-file diffs the reviewers
    # were pointed at, their coverage, and any result that reviewed another set.
    lines.extend(review_scope_report_lines(review_scope))
    # Scope tags: the round's
    # effective policy and the tag counts over distinct groups, never over the
    # issue rows below (a consensus finding is one row per model).
    scope_round = _scope_report.round_info(scope_state, "code-review", validated_groups or [])
    group_scopes = [
        (str(g.get("group_hash") or ""), _scope_report.group_scope(g, scope_round))
        for g in validated_groups or []
    ]
    lines.extend(_scope_report.md_header_lines(
        scope_round, _scope_report.count_entries(group_scopes)))
    lines.append("")

    lines.append("> **Note:** An interactive HTML report is also available at `report.html`.")
    lines.append("> If you export selections from the HTML report (`user_selections.json`),")
    lines.append("> those selections will take precedence over checkboxes in this file.")
    if validated_groups:
        lines.append("> Checkboxes act on the whole group: marking one issue marks every")
        lines.append("> issue listed as the same finding, because there is one fix between them.")
    lines.append(_scope_report.md_legend_line())
    lines.append("")

    # Build validation info lookup from validated_groups
    # Map (title, file) -> {status, reason} for correlation
    validation_lookup: Dict[Tuple[str, str], Dict[str, str]] = {}
    if validated_groups:
        for group in validated_groups:
            status = group.get("validation_status")
            reason = group.get("validation_reason", "")
            if status:
                info = {"status": status, "reason": reason}
                # Try to match by theme/title and file
                theme = group.get("theme", "")
                title = group.get("title", "")
                file_path = group.get("file", "")

                # Also look in suggestions for individual issue data
                suggestions = group.get("suggestions", [])
                for sugg in suggestions:
                    if isinstance(sugg, dict):
                        sugg_title = sugg.get("title", title or theme)
                        sugg_file = sugg.get("file", file_path)
                        if sugg_title:
                            validation_lookup[(sugg_title, sugg_file)] = info

                # Also store by theme/title directly
                if theme:
                    validation_lookup[(theme, file_path)] = info
                if title:
                    validation_lookup[(title, file_path)] = info

    def get_validation_info(issue: Dict) -> Tuple[Optional[str], Optional[str]]:
        """Look up validation status and reason for an issue."""
        title = issue.get("title", "")
        file_path = issue.get("file", "")
        # Try exact match first
        if (title, file_path) in validation_lookup:
            info = validation_lookup[(title, file_path)]
            return info.get("status"), info.get("reason")
        # Try with empty file
        if (title, "") in validation_lookup:
            info = validation_lookup[(title, "")]
            return info.get("status"), info.get("reason")
        return None, None

    # Build issue-to-global-index mapping (matches grouped.json order)
    issue_global_index = {}
    for idx, issue in enumerate(all_issues, 1):
        issue_global_index[id(issue)] = idx

    # Which group each numbered issue belongs to, and who its siblings are.
    # The same matcher the apply phase's issue->group map uses, so the report
    # and the checkbox contract agree — including on a word-identical finding
    # in two files, which is two groups and must not read "Same finding as".
    issue_siblings: Dict[int, List[int]] = {}   # id(issue) -> other issue numbers
    issue_group_models: Dict[int, int] = {}     # id(issue) -> models in its group
    if validated_groups:
        placement = match_issues_to_suggestions(all_issues, validated_groups)
        members: Dict[int, List[Dict]] = {}
        for idx, issue in enumerate(all_issues, 1):
            location = placement.get(idx)
            if location:
                members.setdefault(location[0], []).append(issue)
        for group_issues in members.values():
            if len(group_issues) < 2:
                continue
            model_count = len({i.get("model", "") for i in group_issues if i.get("model")})
            numbers = [issue_global_index[id(i)] for i in group_issues]
            for issue in group_issues:
                mine = issue_global_index[id(issue)]
                issue_siblings[id(issue)] = [n for n in sorted(numbers) if n != mine]
                issue_group_models[id(issue)] = model_count

    # Each finding names the commit its group was attributed to
    # (`introduced_by`, decided by `utils/commit_attribution.py`), with the
    # subject from `commit_range.commits`; an unattributed one shows nothing.
    issue_introduced: Dict[int, str] = {}
    if commit_review and validated_groups:
        commit_placement = match_issues_to_suggestions(all_issues, validated_groups)
        for idx, issue in enumerate(all_issues, 1):
            location = commit_placement.get(idx)
            if not location or not 0 < location[0] <= len(validated_groups):
                continue
            introduced = commit_report.group_introduced_by_line(
                validated_groups[location[0] - 1], commit_review
            )
            if introduced:
                issue_introduced[id(issue)] = introduced

    # Each numbered issue's group scope entry: every member of a group shows
    # the group's one validated tag, as it shows the group's one verdict.
    # A cascade stage's re-raise is the group's too, so it rides the same
    # placement.
    issue_scope: Dict[int, Dict[str, Any]] = {}
    issue_reraise: Dict[int, str] = {}
    if validated_groups:
        scope_placement = match_issues_to_suggestions(all_issues, validated_groups)
        for idx, issue in enumerate(all_issues, 1):
            location = scope_placement.get(idx)
            if location and 0 < location[0] <= len(group_scopes):
                issue_scope[id(issue)] = group_scopes[location[0] - 1][1]
            if location and 0 < location[0] <= len(validated_groups):
                reraise = validated_groups[location[0] - 1].get("validation_reraise_of")
                if reraise:
                    issue_reraise[id(issue)] = reraise

    # Group by importance, read in either case; a value naming no level is
    # MEDIUM (`utils/importance.py`), so every counted issue lands in a section.
    high = [i for i in all_issues if _importance.normalize(i.get("importance")) == "HIGH"]
    medium = [i for i in all_issues if _importance.normalize(i.get("importance")) == "MEDIUM"]
    low = [i for i in all_issues if _importance.normalize(i.get("importance")) == "LOW"]

    def _issue_sort_key(issue: dict[str, object]) -> tuple[int, int]:
        status, _ = get_validation_info(issue)
        return (
            VALIDATION_ORDER.get(status or "", UNKNOWN_STATUS_RANK),
            issue_global_index.get(id(issue), 0),
        )

    high.sort(key=_issue_sort_key)
    medium.sort(key=_issue_sort_key)
    low.sort(key=_issue_sort_key)

    # HIGH issues
    lines.append("## HIGH Priority")
    lines.append("")
    if high:
        for issue in high:
            status, reason = get_validation_info(issue)
            lines.extend(_format_issue(
                issue_global_index[id(issue)], issue,
                validation_status=status, validation_reason=reason,
                served_models=served_models,
                siblings=issue_siblings.get(id(issue)),
                group_model_count=issue_group_models.get(id(issue), 0),
                introduced_by=issue_introduced.get(id(issue)),
                group_scope=issue_scope.get(id(issue)),
                reraise_of=issue_reraise.get(id(issue)),
            ))
    else:
        lines.append("_No high priority issues._")
        lines.append("")

    # MEDIUM issues
    lines.append("## MEDIUM Priority")
    lines.append("")
    if medium:
        for issue in medium:
            status, reason = get_validation_info(issue)
            lines.extend(_format_issue(
                issue_global_index[id(issue)], issue,
                validation_status=status, validation_reason=reason,
                served_models=served_models,
                siblings=issue_siblings.get(id(issue)),
                group_model_count=issue_group_models.get(id(issue), 0),
                introduced_by=issue_introduced.get(id(issue)),
                group_scope=issue_scope.get(id(issue)),
                reraise_of=issue_reraise.get(id(issue)),
            ))
    else:
        lines.append("_No medium priority issues._")
        lines.append("")

    # LOW issues
    lines.append("## LOW Priority")
    lines.append("")
    if low:
        for issue in low:
            status, reason = get_validation_info(issue)
            lines.extend(_format_issue(
                issue_global_index[id(issue)], issue,
                validation_status=status, validation_reason=reason,
                served_models=served_models,
                siblings=issue_siblings.get(id(issue)),
                group_model_count=issue_group_models.get(id(issue), 0),
                introduced_by=issue_introduced.get(id(issue)),
                group_scope=issue_scope.get(id(issue)),
                reraise_of=issue_reraise.get(id(issue)),
            ))
    else:
        lines.append("_No low priority issues._")
        lines.append("")

    # Everything below sits inside the last issue's block, so a path, a
    # failure message or a validator's reason is written inert
    # (`report_markdown`): none of it may read as a header or a ticked box.
    # Changed files list
    lines.append("## Changed Files")
    lines.append("")
    for f in changed_files:
        lines.append(f"- `{report_markdown.inline_text(f)}`")
    lines.append("")

    # Failed models
    if failed_models:
        lines.append("## Failed Reviews")
        lines.append("")
        for model, error in failed_models.items():
            lines.append(
                f"- **{report_markdown.inline_text(model)}**: "
                f"{report_markdown.neutralize_model_text(error)}"
            )
        lines.append("")

    # Add section for items needing human review
    if validated_groups:
        needs_human = [g for g in validated_groups if g.get("validation_status") == "needs-human-decision"]
        if needs_human:
            lines.append("## Needs Human Review")
            lines.append("")
            lines.append("The following issues require human judgment:")
            lines.append("")
            for g in needs_human:
                theme = g.get("theme", "Unknown issue")
                reason = g.get("validation_reason", "No reason provided")
                lines.append(
                    f"- **{report_markdown.inline_text(theme)}**: "
                    f"{report_markdown.neutralize_model_text(reason)}"
                )
            lines.append("")

    # The binding between the `### N.` numbers above and the issues.json the
    # apply phase resolves them against (`build_issue_to_group_map` reads a
    # number as a POSITION in that file). A footer comment, so it renders as
    # nothing and leaves every parser of this report reading what it read
    # before; `apply-code-fixes` warns when it no longer matches.
    lines.append(issue_numbering_footer(all_issues))
    lines.append("")

    return CodeReport("\n".join(lines), successful_models, failed_models)
