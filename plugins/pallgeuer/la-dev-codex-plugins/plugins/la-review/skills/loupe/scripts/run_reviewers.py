#!/usr/bin/env python3
"""Run configured Loupe reviewer commands and emit structured JSON.

This Python script must support Python 3.6+.
"""

import argparse
import collections
import errno
import json
import math
import os
import pathlib
import re
import select
import selectors
import shlex
import signal
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from typing import IO, Any, BinaryIO, Callable, Dict, Iterator, List, Mapping, NamedTuple, Optional, Sequence, Set, Tuple

DEFAULT_TIMEOUT_SECONDS = 30 * 60
PROCESS_TERMINATION_SECONDS = 5
FINAL_DRAIN_SECONDS = 0.1
PROCESS_REAP_SECONDS = 0.1
STDERR_LIMIT_BYTES = 64 * 1024
COMMAND_OUTPUT_LIMIT = 2048
DIAGNOSTICS_LIMIT_BYTES = 16 * 1024
DIAGNOSTIC_LIMIT_BYTES = 4 * 1024
NO_LAUNCHABLE_REVIEWERS_MESSAGE = "No launchable reviewers are available."

CODEX_COMMAND_TEMPLATE = """CODEX_DING_SILENT=1 codex exec --cd "$(git rev-parse --show-toplevel)" --ephemeral --sandbox workspace-write -c model_reasoning_effort='"{reasoning_effort}"' -c 'approval_policy="on-request"' -c 'approvals_reviewer="auto_review"' --json {prompt}"""
CLAUDE_COMMAND_TEMPLATE = (
    """cd "$(git rev-parse --show-toplevel)" && claude -p --session-id {session_id} --permission-mode auto --effort {reasoning_effort} --output-format stream-json --verbose {prompt}"""
)

REVIEW_SKILL_PROHIBITION = "Do not launch any kind of review skill."
VALIDATION_RECOVERY = "If a validation command is blocked by sandbox or approval policy or by an unavailable host resource, continue reviewing the diff and relevant files. Use an equivalent permitted check where available. Stay within existing sandbox and approval boundaries. In your final review, state which checks ran, which were skipped, and how any skip limits coverage."
REVIEW_POLICY = (
    "Review only. Do not modify repository files, stage changes, commit, install dependencies, or use external network access except normal web search. You may inspect files and run local validation, including manual tests; incidental temp/cache artifacts are okay. Keep manual-test scratch files in one private, review-named temporary directory outside the checkout. Remove your disposable scratch files after the checks finish and report the exact path and reason for any retained scratch. "
    + VALIDATION_RECOVERY
)
REVIEW_NOTE = "{} {}".format(REVIEW_SKILL_PROHIBITION, REVIEW_POLICY)

CODE_REVIEW_COMMAND_PROMPT_TEMPLATE = "{review_policy} /code-review {review_scope}"
REVIEW_COMMAND_PROMPT_TEMPLATE = "{review_policy} /review {review_scope}"
CORRECTNESS_REVIEW_PROMPT_TEMPLATE = """Review scope: {review_scope}
Task: It is very important to me that the code now works completely correctly and as intended, and robustly performs the exact required actions in all cases without the risk of unintended side-effects. Carefully analyze the code in detail to ensure this. Where permitted, construct and run manual tests for unusual, complex, and edge cases to find situations where the implementation fails or does the wrong thing. Explicitly consider measured test code coverage, if possible. If a manual test fails, then think critically whether the expectation of the test is truly correct or the current implementation behavior is actually truly correct.
Note: {review_note}"""
DESIGN_REVIEW_PROMPT_TEMPLATE = """Review scope: {review_scope}
Task: It is very important to me that the code is well-structured, well-organized, maintainable long-term, has clean/meaningful interfaces/contracts/abstraction boundaries throughout, and exhibits good design patterns/architectural choices. Carefully analyze the code in detail to ensure this, and identify any code smells/recommended refactoring opportunities. Search also explicitly for any duplicated logic, unnecessary thin wrappers, dead code, old compatibility code that is no longer needed, and unnecessarily inefficient code.
Note: {review_note}"""


class DiagnosticEntry(NamedTuple):
    """A retained record, charged by compact JSON size including its delimiter."""

    fields: Dict[str, Any]
    omitted_characters: Dict[str, int]
    size: int
    important: bool
    tool_id: Optional[str]


def diagnostic_record(fields: Dict[str, Any], omitted_characters: Dict[str, int]) -> Dict[str, Any]:
    """Render clipped text with a marker between its retained ends."""
    record = dict(fields)
    if "output" in fields:
        record["output_truncated"] = "output" in omitted_characters
    if omitted_characters:
        record["omitted_characters"] = omitted_characters
        if any(field != "output" for field in omitted_characters):
            record["text_truncated"] = True
        for field, omitted in omitted_characters.items():
            value = fields[field]
            middle = len(value) // 2
            record[field] = "{}\n[... {} characters omitted ...]\n{}".format(value[:middle], omitted, value[middle:])
    return record


def clip_diagnostic_field(fields: Dict[str, Any], omitted_characters: Dict[str, int], field: str, keep_per_end: int) -> None:
    """Retain equal-length source excerpts and count newly omitted characters."""
    value = fields[field]
    fields[field] = value[:keep_per_end] + value[-keep_per_end:] if keep_per_end else ""
    omitted_characters[field] = omitted_characters.get(field, 0) + len(value) - 2 * keep_per_end


class Diagnostics:
    """Bound diagnostic records while preferring terminal and outstanding-work evidence."""

    def __init__(self) -> None:
        self.entries: List[DiagnosticEntry] = []
        self.size = 2
        self.omitted = 0

    def records(self) -> List[Dict[str, Any]]:
        """Render the retained records and omissions for the artifact."""
        return [diagnostic_record(entry.fields, entry.omitted_characters) for entry in self.entries]

    def add(self, fields: Dict[str, Any], *, important: bool = False, tool_id: Optional[str] = None) -> None:
        """Store a record and merge retained evidence for the same Claude tool call."""
        fields = dict(fields)
        omitted_characters: Dict[str, int] = {}
        replaced_index = None
        if tool_id is not None:
            for index, entry in enumerate(self.entries):
                if entry.tool_id == tool_id:
                    replaced_index = index
                    updates = {key: value for key, value in fields.items() if value is not None}
                    fields = {**entry.fields, **updates}
                    omitted_characters = {key: count for key, count in entry.omitted_characters.items() if key not in updates}
                    if entry.fields["type"] == "permission_denied":
                        fields["type"] = "permission_denied"
                    important = important or entry.important
                    break

        if len(fields.get("output", "")) > COMMAND_OUTPUT_LIMIT:
            clip_diagnostic_field(fields, omitted_characters, "output", COMMAND_OUTPUT_LIMIT // 2)

        # A long command or error can use the budget even after its output is clipped.
        size = len(json.dumps(diagnostic_record(fields, omitted_characters), separators=(",", ":"))) + 1
        while size > DIAGNOSTIC_LIMIT_BYTES:
            field = max((key for key, value in fields.items() if key != "type" and isinstance(value, str) and value), key=lambda key: len(json.dumps(fields[key])), default=None)
            if field is None:
                fields = {"type": "capture", "diagnostic_truncated": True}
                omitted_characters = {}
                size = len(json.dumps(fields, separators=(",", ":"))) + 1
                break
            clip_diagnostic_field(fields, omitted_characters, field, len(fields[field]) // 4)
            size = len(json.dumps(diagnostic_record(fields, omitted_characters), separators=(",", ":"))) + 1

        candidates = self.entries.copy()
        total_size = self.size + size
        if replaced_index is not None:
            total_size -= candidates.pop(replaced_index).size
        candidates.append(DiagnosticEntry(fields, omitted_characters, size, important, tool_id))

        if total_size > DIAGNOSTICS_LIMIT_BYTES:
            remaining = DIAGNOSTICS_LIMIT_BYTES - 2
            retained = set()
            for index in sorted(range(len(candidates)), key=lambda index: (candidates[index].important, index), reverse=True):
                candidate_size = candidates[index].size
                if candidate_size <= remaining:
                    retained.add(index)
                    remaining -= candidate_size

            # A rejected update leaves every previous record, including any merge target, intact.
            if len(candidates) - 1 not in retained:
                self.omitted += 1
                return
            self.omitted += len(candidates) - len(retained)
            candidates = [entry for index, entry in enumerate(candidates) if index in retained]
            total_size = DIAGNOSTICS_LIMIT_BYTES - remaining

        self.entries = candidates
        self.size = total_size


class ReviewCapture(NamedTuple):
    """Provider completion and recoverable evidence, independent of process status."""

    final_response: str
    messages: List[str]
    diagnostics: Diagnostics
    activity: Optional[Dict[str, Any]]
    message_annotations: List[Dict[str, Any]]


OutputParser = Callable[[BinaryIO], ReviewCapture]


def json_events(output_file: BinaryIO) -> Iterator[Optional[Dict[str, Any]]]:
    """Read captured JSONL records, yielding None for each malformed nonblank row."""
    output_file.seek(0)
    for line in output_file:
        if not line.strip():
            continue
        try:
            event = json.loads(line.decode("utf-8", errors="replace"))
        except (ValueError, RecursionError):
            yield None
            continue
        yield event if isinstance(event, dict) and isinstance(event.get("type"), str) else None


def codex_command_diagnostic(item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Extract the status and output of an unsuccessful command."""
    status = item.get("status")
    exit_code = item.get("exit_code")
    if type(exit_code) is not int:
        exit_code = None
    if status not in ("failed", "declined") and exit_code in (None, 0):
        return None

    command = item.get("command")
    output = item.get("aggregated_output")
    return {
        "type": "command_execution",
        "command": command if isinstance(command, str) else None,
        "status": status if isinstance(status, str) else None,
        "exit_code": exit_code,
        "output": output if isinstance(output, str) else "",
    }


def capture_codex_review(output_file: BinaryIO) -> ReviewCapture:
    """Read Codex completion, messages, and diagnostics from the captured stream."""
    messages: List[str] = []
    diagnostics = Diagnostics()
    pending = collections.OrderedDict()  # type: collections.OrderedDict[str, Dict[str, Any]]
    final_answer = ""
    unphased_answer = ""
    turn_status = None
    invalid_event_count = 0

    for event in json_events(output_file):
        if event is None:
            invalid_event_count += 1
            continue
        event_type = event["type"]
        if event_type == "turn.completed":
            turn_status = event_type
        elif event_type in ("turn.failed", "error"):
            error = event
            if event_type == "turn.failed":
                turn_status = event_type
                error = event.get("error")
            message = error.get("message") if isinstance(error, dict) else None
            diagnostics.add({"type": event_type, "message": message if isinstance(message, str) else None}, important=event_type == "turn.failed")
        elif event_type in ("item.started", "item.updated", "item.completed"):
            item = event.get("item")
            if not isinstance(item, dict):
                invalid_event_count += 1
                continue
            item_type = item.get("type")
            if item_type == "command_execution":
                item_id = item.get("id")
                if isinstance(item_id, str):
                    if event_type == "item.completed" or item.get("status") in ("completed", "failed", "declined"):
                        pending.pop(item_id, None)
                    else:
                        command = item.get("command")
                        activity = pending.setdefault(item_id, {"type": "pending_command", "item_id": item_id})
                        if isinstance(command, str):
                            activity["command"] = command
                        pending.move_to_end(item_id)
            if event_type != "item.completed":
                continue
            if item_type == "agent_message":
                message = item.get("text")
                if isinstance(message, str) and message.strip():
                    messages.append(message)
                    phase = item.get("phase")
                    if phase == "final_answer":
                        final_answer = message
                    elif phase is None:
                        unphased_answer = message
            elif item_type == "command_execution":
                diagnostic = codex_command_diagnostic(item)
                if diagnostic is not None:
                    diagnostics.add(diagnostic)
            elif item_type == "error":
                message = item.get("message")
                diagnostics.add({"type": "item.error", "message": message if isinstance(message, str) else None})

    if invalid_event_count:
        diagnostics.add({"type": "capture", "invalid_event_count": invalid_event_count})
    final_response = final_answer or unphased_answer
    if turn_status is None:
        diagnostics.add({"type": "capture", "missing": "turn.completed"}, important=True)
    elif turn_status == "turn.completed" and not final_response:
        diagnostics.add({"type": "capture", "missing": "final_response"}, important=True)
    return ReviewCapture(final_response if turn_status == "turn.completed" else "", messages, diagnostics, pending[next(reversed(pending))] if pending else None, [])


def claude_objects(content: Any) -> Iterator[Dict[str, Any]]:
    """Yield object entries from a Claude event's optional list field."""
    if isinstance(content, list):
        yield from (block for block in content if isinstance(block, dict))


def claude_text(content: Any) -> str:
    """Extract text from Claude content without retaining other block types."""
    if isinstance(content, str):
        return content
    return "\n".join(block["text"] for block in claude_objects(content) if block.get("type") == "text" and isinstance(block.get("text"), str))


def claude_tool_error(block: Dict[str, Any], tool_result: Any, tool_calls: Mapping[str, Tuple[str, Optional[str]]]) -> Dict[str, Any]:
    """Describe a failed tool call using the command and result evidence Claude supplied."""
    tool_id = block.get("tool_use_id")
    tool_name, command = tool_calls.get(tool_id, ("", None)) if isinstance(tool_id, str) else ("", None)
    exit_code = tool_result.get("exit_code") if tool_name == "Bash" and isinstance(tool_result, dict) else None
    return {
        "type": "tool_error",
        "tool_use_id": tool_id if isinstance(tool_id, str) else None,
        "tool_name": tool_name or None,
        "command": command,
        "exit_code": exit_code if type(exit_code) is int else None,
        "output": claude_text(block.get("content")),
    }


def claude_denial(event: Dict[str, Any], tool_calls: Mapping[str, Tuple[str, Optional[str]]]) -> Optional[Dict[str, Any]]:
    """Extract the diagnostic fields of a streaming or terminal denial."""
    tool_id, tool_name = event.get("tool_use_id"), event.get("tool_name")
    if not isinstance(tool_id, str) or not isinstance(tool_name, str):
        return None
    denial = {"type": "permission_denied", "tool_use_id": tool_id, "tool_name": tool_name}
    if tool_name == "Bash":
        tool_input = event.get("tool_input")
        command = tool_input.get("command") if isinstance(tool_input, dict) else None
        if not isinstance(command, str):
            command = tool_calls.get(tool_id, ("", None))[1]
        if command is not None:
            denial["command"] = command
    for field in ("message", "decision_reason", "decision_reason_type", "auto_mode_unchecked"):
        value = event.get(field)
        if isinstance(value, str) and value:
            denial[field] = value
    return denial


class ClaudeTools:
    """Correlate Claude tool calls, results, denials, and foreground Bash activity."""

    def __init__(self, diagnostics: Diagnostics) -> None:
        self.diagnostics = diagnostics
        self.calls: Dict[str, Tuple[str, Optional[str]]] = {}
        self.pending = collections.OrderedDict()  # type: collections.OrderedDict[str, Dict[str, Any]]

    def start(self, blocks: Any, foreground: bool, turn: "ClaudeTurn") -> None:
        """Track tool calls and retain the turn that started each foreground Bash call."""
        for block in claude_objects(blocks):
            tool_id, tool_name = block.get("id"), block.get("name")
            if block.get("type") != "tool_use" or not isinstance(tool_id, str) or not isinstance(tool_name, str):
                continue
            tool_input = block.get("input")
            command = tool_input.get("command") if tool_name == "Bash" and isinstance(tool_input, dict) else None
            command = command if isinstance(command, str) else None
            self.calls[tool_id] = (tool_name, command)
            if foreground and tool_name == "Bash":
                self.pending[tool_id] = {"type": "pending_command", "tool_use_id": tool_id, "command": command, "turn": turn}
                self.pending.move_to_end(tool_id)

    def progress(self, event: Dict[str, Any]) -> None:
        """Update the last observed progress of an outstanding Bash call."""
        tool_id = event.get("tool_use_id")
        elapsed = event.get("elapsed_time_seconds")
        if not isinstance(tool_id, str) or tool_id not in self.pending:
            return
        if (type(elapsed) is int or (isinstance(elapsed, float) and math.isfinite(elapsed))) and elapsed >= 0:
            self.pending[tool_id]["elapsed_time_seconds"] = elapsed
        if event.get("heartbeat") is True:
            self.pending[tool_id]["heartbeat"] = True
        self.pending.move_to_end(tool_id)

    def finish(self, blocks: Any, tool_result: Any) -> None:
        """Capture failed calls and remove all completed calls from outstanding work."""
        for block in claude_objects(blocks):
            if block.get("type") != "tool_result":
                continue
            tool_id = block.get("tool_use_id")
            tool_id = tool_id if isinstance(tool_id, str) else None
            if block.get("is_error") is True:
                self.diagnostics.add(claude_tool_error(block, tool_result, self.calls), tool_id=tool_id)
            if tool_id is not None:
                self.calls.pop(tool_id, None)
                self.pending.pop(tool_id, None)

    def deny(self, event: Dict[str, Any]) -> None:
        """Record a denial, merging tool errors recorded for the same call."""
        denial = claude_denial(event, self.calls)
        if denial is not None:
            self.diagnostics.add(denial, tool_id=denial["tool_use_id"])
            self.pending.pop(denial["tool_use_id"], None)


def claude_final_response(terminal: Optional[Dict[str, Any]], messages: List[str], diagnostics: Diagnostics) -> str:
    """Validate the original Claude result and retain recoverable incomplete text."""
    if terminal is None:
        diagnostics.add({"type": "capture", "missing": "result"}, important=True)
        return ""

    subtype = terminal.get("subtype")
    final_response = terminal.get("result")
    final_response = final_response if isinstance(final_response, str) and final_response.strip() else ""
    is_error = terminal.get("is_error")
    zero_turns = terminal.get("num_turns") == 0
    stop_reason = terminal.get("stop_reason")
    terminal_reason = terminal.get("terminal_reason")
    api_status = terminal.get("api_error_status")
    api_error = type(api_status) is int or terminal_reason == "api_error" or bool(terminal.get("startup_failure_reason"))
    incomplete = stop_reason in ("max_tokens", "refusal", "pause_turn", "model_context_window_exceeded", "tool_deferred") or (isinstance(terminal_reason, str) and terminal_reason != "completed")
    if subtype != "success" or is_error is not False or zero_turns or api_error or incomplete:
        diagnostic = {"type": "result", "subtype": subtype if isinstance(subtype, str) else None, "is_error": is_error if isinstance(is_error, bool) else None}
        errors = terminal.get("errors")
        error_messages = [error for error in errors if isinstance(error, str)] if isinstance(errors, list) else []
        if zero_turns:
            diagnostic["reason"] = "zero_turns"
        if type(api_status) is int:
            diagnostic["api_error_status"] = api_status
        if final_response and (zero_turns or api_error):
            if final_response not in error_messages:
                error_messages.append(final_response)
            final_response = ""
        if error_messages:
            diagnostic["output"] = "\n".join(error_messages)
        for field in ("startup_failure_reason", "terminal_reason", "stop_reason"):
            value = terminal.get(field)
            if isinstance(value, str):
                diagnostic[field] = value
        diagnostics.add(diagnostic, important=True)
        append_distinct_message(messages, final_response)
        return ""
    if not final_response:
        diagnostics.add({"type": "capture", "missing": "final_response"}, important=True)
    return final_response


def append_distinct_message(messages: List[str], text: str) -> None:
    """Keep useful final text once when it duplicates a captured assistant message."""
    if text and all(text.strip() != message.strip() for message in messages):
        messages.append(text)


def claude_event_origin(event: Dict[str, Any]) -> Optional[str]:
    """Classify a documented Claude turn origin when the stream provides one."""
    origin = event.get("origin")
    kind = origin.get("kind") if isinstance(origin, dict) else None
    if kind in ("task-notification", "auto-continuation"):
        return "follow_up"
    return "review" if kind == "human" else None


def claude_prompt_ids(event: Dict[str, Any]) -> Tuple[str, ...]:
    """Get the prompt IDs that Claude associated with this turn event."""
    ids = event.get("user_message_uuids")
    if isinstance(ids, list):
        prompts = tuple(value for value in ids if isinstance(value, str) and value)
        if prompts:
            return prompts
    prompt = event.get("user_message_uuid")
    return (prompt,) if isinstance(prompt, str) and prompt else ()


class ClaudeTurn(NamedTuple):
    """Provenance available when a Claude message or command was captured."""

    segment: int
    prompt_ids: Tuple[str, ...]
    origin: Optional[str]


class ClaudeTurns:
    """Resolve foreground evidence without assigning mixed streams to a follow-up."""

    def __init__(self) -> None:
        self.current = ClaudeTurn(0, (), None)
        self.origins: Dict[str, str] = {}
        self.ambiguous_segments: Set[int] = set()

    def observe(self, event: Dict[str, Any]) -> ClaudeTurn:
        """Track explicit prompt boundaries and reply IDs without reading token deltas."""
        origin = claude_event_origin(event)
        if event["type"] == "user" and origin is not None:
            prompt = event.get("uuid")
            prompt_ids = (prompt,) if isinstance(prompt, str) and prompt else ()
            self.origins.update((prompt_id, origin) for prompt_id in prompt_ids)
            self.current = ClaudeTurn(self.current.segment + 1, prompt_ids, origin)
        elif event["type"] in ("assistant", "stream_event"):
            prompt_ids = claude_prompt_ids(event)
            if prompt_ids and prompt_ids != self.current.prompt_ids:
                self.current = ClaudeTurn(self.current.segment, prompt_ids, origin)
        return self.current

    def finish(self, event: Dict[str, Any]) -> str:
        """Close a result segment and return its review, follow-up, or unknown origin."""
        reported_ids = claude_prompt_ids(event)
        origin = claude_event_origin(event)
        if origin is None:
            turn = self.current if not reported_ids or reported_ids == self.current.prompt_ids else ClaudeTurn(self.current.segment, reported_ids, None)
            origin = self.origin_for(turn)
        if origin != "review":
            self.ambiguous_segments.add(self.current.segment)
        # A different untagged reply may have preceded this result.
        if origin != "unknown":
            for prompt in reported_ids:
                self.origins.setdefault(prompt, origin)
        self.current = ClaudeTurn(self.current.segment + 1, (), None)
        return origin

    def origin_for(self, turn: ClaudeTurn) -> str:
        """Identify known provenance, retaining the legacy single-turn fallback."""
        if turn.origin is not None:
            return turn.origin
        if turn.prompt_ids:
            origins = {self.origins.get(prompt) for prompt in turn.prompt_ids}
            if origins == {"review"}:
                return "review"
            if origins == {"follow_up"}:
                return "follow_up"
            if origins != {None}:
                return "unknown"
        return "unknown" if turn.segment in self.ambiguous_segments else "review"


def capture_claude_review(output_file: BinaryIO) -> ReviewCapture:
    """Extract Claude's original review and recover evidence from unfinished runs."""
    candidates: List[Tuple[str, bool, ClaudeTurn]] = []
    diagnostics = Diagnostics()
    tools = ClaudeTools(diagnostics)
    turns = ClaudeTurns()
    terminal: Optional[Dict[str, Any]] = None
    invalid_event_count = 0

    for event in json_events(output_file):
        if event is None:
            invalid_event_count += 1
            continue
        event_type = event["type"]
        turn = turns.observe(event)
        if event_type == "result":
            origin = turns.finish(event)
            if terminal is None and origin == "review":
                terminal = event
            elif terminal is None and origin == "unknown":
                text = event.get("result")
                if isinstance(text, str) and text.strip():
                    candidates.append((text, False, ClaudeTurn(turn.segment, (), "unknown")))
            for denial in claude_objects(event.get("permission_denials")):
                tools.deny(denial)
        elif event_type == "system" and event.get("subtype") == "permission_denied":
            tools.deny(event)
        elif event_type == "tool_progress":
            tools.progress(event)
        elif event_type in ("assistant", "user"):
            message = event.get("message")
            if not isinstance(message, dict):
                invalid_event_count += 1
                continue
            blocks = message.get("content")
            if event_type == "assistant":
                error = event.get("error")
                foreground = event.get("parent_tool_use_id") is None
                if isinstance(error, str) and error:
                    diagnostics.add({"type": "assistant_error", "message": error, "output": claude_text(blocks)}, important=True)
                elif foreground and terminal is None:
                    text = claude_text(blocks)
                    if text.strip():
                        candidates.append((text, event.get("aborted") is True, turn))
                command_turn = turn if terminal is None else ClaudeTurn(turn.segment, (), "follow_up")
                tools.start(blocks, foreground, command_turn)
            else:
                tools.finish(blocks, event.get("tool_use_result"))

    if invalid_event_count:
        diagnostics.add({"type": "capture", "invalid_event_count": invalid_event_count})
    messages = []
    annotations = []
    for text, aborted, turn in candidates:
        origin = turns.origin_for(turn)
        if origin == "follow_up":
            continue
        if aborted or origin == "unknown":
            annotations.append({"index": len(messages), "aborted": aborted, "origin": origin})
        messages.append(text)
    response = claude_final_response(terminal, messages, diagnostics)
    activity = None
    if tools.pending:
        activity = dict(tools.pending[next(reversed(tools.pending))])
        activity["origin"] = turns.origin_for(activity.pop("turn"))
    return ReviewCapture(response, messages, diagnostics, activity, annotations)


SessionLogPath = Callable[[Mapping[str, str], Optional[str], str], Optional[str]]


class ReviewerProvider:
    """Shared launch, capture, and reasoning-effort configuration for provider roles."""

    def __init__(
        self,
        provider_key: str,
        default_reasoning_effort: str,
        allowed_reasoning_efforts: Sequence[str],
        required_executable: str,
        command_template: str,
        output_parser: OutputParser,
        session_log_path: Optional[SessionLogPath] = None,
    ) -> None:
        """Store the provider's CLI, output protocol, optional transcript lookup, and effort settings."""
        self.provider_key = provider_key
        self.default_reasoning_effort = default_reasoning_effort
        self.allowed_reasoning_efforts = tuple(allowed_reasoning_efforts)
        self.required_executable = required_executable
        self.command_template = command_template
        self.output_parser = output_parser
        self.session_log_path = session_log_path

    def reviewer(self, name: str, prompt_template: str, effort_key: str) -> "Reviewer":
        """Configure a role with this provider's launch and capture settings."""
        return Reviewer(
            name,
            self.command_template,
            prompt_template,
            required_executable=self.required_executable,
            reviewer_key=effort_key,
            provider=self,
            session_log_path=self.session_log_path,
            output_parser=self.output_parser,
        )


class Reviewer:
    """Command and prompt template for one external reviewer."""

    def __init__(
        self,
        reviewer_name: str,
        command_template: str,
        prompt_template: str,
        required_executable: Optional[str] = None,
        reviewer_key: Optional[str] = None,
        provider: Optional[ReviewerProvider] = None,
        session_log_path: Optional[SessionLogPath] = None,
        output_parser: Optional[OutputParser] = None,
    ) -> None:
        """Store reviewer identity, launch configuration, session policy, and how to interpret stdout."""
        self.reviewer_name = reviewer_name
        self.command_template = command_template
        self.prompt_template = prompt_template
        self.required_executable = required_executable
        self.reviewer_key = reviewer_key
        self.provider = provider
        self.session_log_path = session_log_path
        self.output_parser = output_parser

    def build_prompt(self, review_scope: str) -> str:
        """Return the complete prompt passed to this reviewer for a scope."""
        return self.prompt_template.format(review_scope=review_scope, review_policy=REVIEW_POLICY, review_note=REVIEW_NOTE)

    def build_command(self, review_scope: str, reasoning_effort: Optional[str] = None, session_id: Optional[str] = None) -> str:
        """Return the launched shell command for this reviewer, scope, effort, and assigned session."""
        if self.session_log_path is not None and session_id is None:
            raise ValueError("persistent reviewer '{}' requires a session ID".format(self.reviewer_name))
        resolved_reasoning_effort = reasoning_effort
        if resolved_reasoning_effort is None and self.provider is not None:
            resolved_reasoning_effort = self.provider.default_reasoning_effort
        return self.command_template.format(
            prompt=shlex.quote(self.build_prompt(review_scope)),
            reasoning_effort=resolved_reasoning_effort or "",
            session_id=shlex.quote(session_id or ""),
        )


class ReviewerRun:
    """Mutable execution state for one launched reviewer process."""

    def __init__(
        self,
        reviewer: Reviewer,
        launched_command: str,
        session_id: Optional[str] = None,
        session_log_path: Optional[str] = None,
    ) -> None:
        """Initialize process, timing, output, and persistent-session fields."""
        self.reviewer = reviewer
        self.launched_command = launched_command
        self.session_id = session_id
        self.session_log_path = session_log_path
        self.process = None  # type: Optional[subprocess.Popen[bytes]]
        self.started_at: Optional[float] = None
        self.finished_at: Optional[float] = None
        self.launch_error: Optional[str] = None
        self.collection_error: Optional[str] = None
        self.stdout_file: Optional[BinaryIO] = None
        self.stderr_file: Optional[BinaryIO] = None
        self.output_pipes: Dict[IO[bytes], BinaryIO] = {}
        self.process_exited = False
        self.ownership_lost = False
        self.kill_at: Optional[float] = None
        self.reap_until: Optional[float] = None
        self.timed_out = False
        self.timeout_streams: List[str] = []

    def launch(self) -> None:
        """Start the reviewer with pipes that will be drained into temporary files."""
        try:
            self.stdout_file = tempfile.TemporaryFile(mode="w+b")  # noqa: SIM115
            self.stderr_file = tempfile.TemporaryFile(mode="w+b")  # noqa: SIM115
            self.started_at = time.monotonic()
            self.process = subprocess.Popen(
                ["bash", "-lc", self.launched_command],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                bufsize=0,
                start_new_session=True,
            )
        except OSError as exc:
            self.launch_error = str(exc)
            self.finished_at = time.monotonic()
            self.close()
            return

        assert self.process.stdout is not None
        assert self.process.stderr is not None
        self.output_pipes = {self.process.stdout: self.stdout_file, self.process.stderr: self.stderr_file}

    def read_pipe(self, selector: selectors.BaseSelector, pipe: IO[bytes]) -> None:
        """Drain one ready pipe and close it on EOF or a capture error."""
        try:
            data = os.read(pipe.fileno(), 65536)
            if data:
                self.output_pipes[pipe].write(data)
                return
        except OSError as exc:
            self.collection_error = str(exc)
        self.close_pipe(selector, pipe)

    def close_pipe(self, selector: selectors.BaseSelector, pipe: IO[bytes]) -> None:
        """Unregister and close a reviewer pipe."""
        selector.unregister(pipe)
        del self.output_pipes[pipe]
        pipe.close()

    def _read_output_file(self, output_file: BinaryIO) -> str:
        """Return current text from a temporary output file."""
        output_file.seek(0)
        return output_file.read().decode("utf-8", errors="replace")

    def _read_stderr(self, output_file: BinaryIO) -> Tuple[str, int]:
        """Read bounded stderr head and tail excerpts and count omitted source bytes."""
        size = output_file.seek(0, os.SEEK_END)
        if size <= STDERR_LIMIT_BYTES:
            return self._read_output_file(output_file), 0
        half = STDERR_LIMIT_BYTES // 2
        output_file.seek(0)
        head = output_file.read(half).decode("utf-8", errors="replace")
        output_file.seek(-half, os.SEEK_END)
        tail = output_file.read(half).decode("utf-8", errors="replace")
        omitted = size - 2 * half
        return "{}\n[... {} stderr bytes omitted ...]\n{}".format(head, omitted, tail), omitted

    def close(self) -> None:
        """Close any remaining pipes and temporary output files."""
        for pipe in self.output_pipes:
            pipe.close()
        self.output_pipes.clear()
        for output_file in (self.stdout_file, self.stderr_file):
            if output_file is not None:
                output_file.close()
        self.stdout_file = None
        self.stderr_file = None

    def is_running(self) -> bool:
        """Set the capture finish time once the observed exit and both EOFs are available."""
        if self.process is None or self.finished_at is not None:
            return False
        if (not self.process_exited and self.process.returncode is None) or self.output_pipes:
            return True
        self.finished_at = time.monotonic()
        return False

    def elapsed_seconds(self) -> float:
        """Return elapsed reviewer runtime in seconds."""
        if self.started_at is None:
            return 0.0
        finished_at = self.finished_at
        if finished_at is None:
            finished_at = time.monotonic()
        return round(finished_at - self.started_at, 3)

    def return_code(self) -> Optional[int]:
        """Return the subprocess return code when a process was launched."""
        if self.process is None:
            return None
        return self.process.returncode

    def status(self, capture: Optional[ReviewCapture]) -> str:
        """Resolve the public status from the process and provider outcomes."""
        if self.launch_error is not None:
            return "launch_failed"
        if self.timed_out:
            return "timed_out"
        if self.collection_error is not None or self.return_code() != 0:
            return "failed"
        if self.reviewer.output_parser is not None and (capture is None or not capture.final_response):
            return "failed"
        return "succeeded"

    def result(self) -> Dict[str, Any]:
        """Read captured output and return the JSON-serializable reviewer result."""
        stderr_parts: List[str] = []
        stderr_omitted = 0
        stdout = ""
        capture: Optional[ReviewCapture] = None
        output_parser = self.reviewer.output_parser
        try:
            if self.stderr_file is not None:
                stderr, stderr_omitted = self._read_stderr(self.stderr_file)
                if stderr:
                    stderr_parts.append(stderr)
        except OSError as exc:
            self.collection_error = str(exc)
        try:
            if self.stdout_file is not None:
                if output_parser is not None:
                    capture = output_parser(self.stdout_file)
                else:
                    stdout = self._read_output_file(self.stdout_file)
        except OSError as exc:
            self.collection_error = str(exc)
        if self.launch_error is not None:
            stderr_parts.append(self.launch_error)
        if self.collection_error is not None:
            stderr_parts.append(self.collection_error)
        status = self.status(capture)
        partial_messages: List[str] = []
        if capture is not None:
            if status == "succeeded":
                stdout = capture.final_response
            else:
                append_distinct_message(capture.messages, capture.final_response)
                partial_messages = capture.messages
                if capture.activity is not None:
                    capture.diagnostics.add(capture.activity, important=True)
        result = {
            "reviewer_name": self.reviewer.reviewer_name,
            "launched_command": self.launched_command,
            "session_id": self.session_id,
            "session_log_path": self.session_log_path,
            "status": status,
            "timed_out": self.timed_out,
            "return_code": self.return_code(),
            "elapsed_seconds": self.elapsed_seconds(),
            "stdout": stdout,
            "stderr": "\n".join(stderr_parts),
        }
        if stderr_omitted:
            result["stderr_omitted_bytes"] = stderr_omitted
        if capture is not None and status != "succeeded" and capture.message_annotations:
            result["partial_message_annotations"] = capture.message_annotations
        if output_parser is not None or self.timeout_streams:
            diagnostics = capture.diagnostics if capture is not None else Diagnostics()
            if self.timeout_streams:
                diagnostics.add(
                    {"type": "capture_timeout", "reason": "output_open_after_process_exit", "streams": self.timeout_streams, "provider_completed": bool(capture and capture.final_response)},
                    important=True,
                )
            result.update(partial_messages=partial_messages, diagnostics=diagnostics.records())
            if diagnostics.omitted:
                result["diagnostics_omitted"] = diagnostics.omitted
        return result


def executable_is_available(executable: str) -> bool:
    """Return whether the reviewer launch shell can resolve an executable."""
    try:
        completed = subprocess.run(
            ["bash", "-lc", "command -v {}".format(shlex.quote(executable))],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            check=False,
        )
    except OSError:
        return False
    return completed.returncode == 0


def claude_config_root(environment: Mapping[str, str], git_root: Optional[str]) -> str:
    """Return Claude's absolute configuration root for the reviewer launch environment."""
    configured_root = environment.get("CLAUDE_CONFIG_DIR")
    expanded_root = pathlib.Path(configured_root or "~/.claude").expanduser()
    if not expanded_root.is_absolute():
        expanded_root = pathlib.Path(git_root) / expanded_root if git_root is not None else pathlib.Path.cwd() / expanded_root
    return str(expanded_root.absolute())


def claude_session_log_path(environment: Mapping[str, str], git_root: Optional[str], session_id: str) -> Optional[str]:
    """Return the expected absolute Claude transcript path for one assigned session."""
    if git_root is None:
        return None
    project_storage_name = re.sub(r"[^A-Za-z0-9]", "-", git_root)
    return str(pathlib.Path(claude_config_root(environment, git_root)) / "projects" / project_storage_name / "{}.jsonl".format(session_id))


CLAUDE_PROVIDER = ReviewerProvider("claude", "medium", ("low", "medium", "high", "xhigh", "max"), "claude", CLAUDE_COMMAND_TEMPLATE, capture_claude_review, claude_session_log_path)
CODEX_PROVIDER = ReviewerProvider("codex", "high", ("minimal", "low", "medium", "high", "xhigh", "max", "ultra"), "codex", CODEX_COMMAND_TEMPLATE, capture_codex_review)
PROVIDERS = (CLAUDE_PROVIDER, CODEX_PROVIDER)

REVIEWERS = (
    CLAUDE_PROVIDER.reviewer("Claude Code Review", CODE_REVIEW_COMMAND_PROMPT_TEMPLATE, "claude-code-review"),
    CODEX_PROVIDER.reviewer("Codex Review", REVIEW_COMMAND_PROMPT_TEMPLATE, "codex-review"),
    CODEX_PROVIDER.reviewer("Codex Correctness", CORRECTNESS_REVIEW_PROMPT_TEMPLATE, "codex-correctness"),
    CODEX_PROVIDER.reviewer("Codex Design", DESIGN_REVIEW_PROMPT_TEMPLATE, "codex-design"),
)


def reviewer_launch_plan(
    reviewers: Sequence[Reviewer],
    review_scope: str,
    reasoning_efforts: Optional[Mapping[str, str]] = None,
    git_root: Optional[str] = None,
    environment: Optional[Mapping[str, str]] = None,
) -> List[ReviewerRun]:
    """Return eligible reviewer runs with their assigned session metadata."""
    availability_cache: Dict[str, bool] = {}
    resolved_reasoning_efforts = reasoning_efforts or {}
    active_environment = os.environ if environment is None else environment
    runs: List[ReviewerRun] = []
    for reviewer in reviewers:
        required_executable = reviewer.required_executable
        if required_executable is not None and required_executable not in availability_cache:
            availability_cache[required_executable] = executable_is_available(required_executable)
        if required_executable is not None and not availability_cache[required_executable]:
            continue
        reasoning_effort = resolved_reasoning_efforts.get(reviewer.reviewer_key) if reviewer.reviewer_key is not None else None
        session_id = None
        session_log_path = None
        if reviewer.session_log_path is not None:
            session_id = str(uuid.uuid4())
            session_log_path = reviewer.session_log_path(active_environment, git_root, session_id)
        runs.append(
            ReviewerRun(
                reviewer=reviewer,
                launched_command=reviewer.build_command(review_scope, reasoning_effort, session_id),
                session_id=session_id,
                session_log_path=session_log_path,
            )
        )
    return runs


def provider_registry(providers: Sequence[ReviewerProvider]) -> Dict[str, ReviewerProvider]:
    """Return validated providers keyed by their stable configuration key."""
    registry: Dict[str, ReviewerProvider] = {}
    for provider in providers:
        if not isinstance(provider, ReviewerProvider):
            raise ValueError("reasoning-effort providers must be ReviewerProvider instances")
        if not isinstance(provider.provider_key, str) or not provider.provider_key:
            raise ValueError("reasoning-effort provider keys must be nonempty strings")
        if provider.provider_key in registry:
            raise ValueError("duplicate reasoning-effort provider key '{}'".format(provider.provider_key))
        if not provider.allowed_reasoning_efforts or len(set(provider.allowed_reasoning_efforts)) != len(provider.allowed_reasoning_efforts):
            raise ValueError("reasoning-effort provider '{}' must define unique allowed efforts".format(provider.provider_key))
        if any(not isinstance(effort, str) or not effort for effort in provider.allowed_reasoning_efforts):
            raise ValueError("reasoning-effort provider '{}' has an invalid allowed effort".format(provider.provider_key))
        if provider.default_reasoning_effort not in provider.allowed_reasoning_efforts:
            raise ValueError("reasoning-effort provider '{}' default '{}' is not allowed".format(provider.provider_key, provider.default_reasoning_effort))
        registry[provider.provider_key] = provider
    return registry


def effort_key_providers(reviewers: Sequence[Reviewer], providers: Sequence[ReviewerProvider] = PROVIDERS) -> Dict[str, ReviewerProvider]:
    """Return validated provider and reviewer effort keys mapped to providers."""
    registry = provider_registry(providers)
    key_providers = dict(registry)
    for reviewer in reviewers:
        if not isinstance(reviewer, Reviewer):
            raise ValueError("reviewers must be Reviewer instances")
        if (reviewer.reviewer_key is None) != (reviewer.provider is None):
            raise ValueError("reviewer '{}' must configure both reviewer_key and provider or neither".format(reviewer.reviewer_name))
        if reviewer.reviewer_key is None:
            continue
        if not isinstance(reviewer.reviewer_key, str) or not reviewer.reviewer_key:
            raise ValueError("reviewer '{}' has an invalid reviewer key".format(reviewer.reviewer_name))
        if reviewer.reviewer_key in key_providers:
            raise ValueError("duplicate or colliding reasoning-effort key '{}'".format(reviewer.reviewer_key))
        provider = reviewer.provider
        if provider is None:
            raise AssertionError("validated reviewer provider is unexpectedly absent")
        registered_provider = registry.get(provider.provider_key)
        if registered_provider is not provider:
            raise ValueError("reviewer '{}' references unregistered provider '{}'".format(reviewer.reviewer_name, provider.provider_key))
        key_providers[reviewer.reviewer_key] = provider
    return key_providers


def effort_environment_variable(effort_key: str) -> str:
    """Return the environment variable corresponding to an effort key."""
    return "LOUPE_EFFORT_{}".format(effort_key.upper().replace("-", "_"))


def validate_reasoning_effort(effort_key: str, reasoning_effort: str, source: str, key_providers: Mapping[str, ReviewerProvider]) -> str:
    """Return a valid provider-specific reasoning effort or raise a configuration error."""
    provider = key_providers.get(effort_key)
    if provider is None:
        raise ValueError("{} uses unknown reasoning-effort key '{}' (choose from: {})".format(source, effort_key, ", ".join(sorted(key_providers))))
    allowed_reasoning_efforts = provider.allowed_reasoning_efforts
    if reasoning_effort not in allowed_reasoning_efforts:
        raise ValueError("{} sets invalid {} reasoning effort '{}' (choose from: {})".format(source, provider.provider_key, reasoning_effort, ", ".join(allowed_reasoning_efforts)))
    return reasoning_effort


def parse_cli_effort_overrides(assignments: Sequence[str], key_providers: Mapping[str, ReviewerProvider]) -> Dict[str, str]:
    """Parse repeatable KEY=VALUE effort assignments, with later values taking precedence."""
    overrides: Dict[str, str] = {}
    for assignment in assignments:
        effort_key, separator, reasoning_effort = assignment.partition("=")
        effort_key = effort_key.strip()
        reasoning_effort = reasoning_effort.strip()
        if not separator or not effort_key or not reasoning_effort:
            raise ValueError("--effort value '{}' must use KEY=VALUE with nonblank fields".format(assignment))
        overrides[effort_key] = validate_reasoning_effort(effort_key, reasoning_effort, "--effort", key_providers)
    return overrides


def environment_effort_overrides(environment: Mapping[str, str], key_providers: Mapping[str, ReviewerProvider]) -> Dict[str, str]:
    """Return validated effort overrides from recognized Loupe environment variables."""
    overrides: Dict[str, str] = {}
    for effort_key in key_providers:
        variable = effort_environment_variable(effort_key)
        if variable in environment:
            reasoning_effort = environment[variable].strip()
            overrides[effort_key] = validate_reasoning_effort(effort_key, reasoning_effort, variable, key_providers)
    return overrides


def resolve_reasoning_efforts(reviewers: Sequence[Reviewer], cli_overrides: Mapping[str, str], environment_overrides: Mapping[str, str]) -> Dict[str, str]:
    """Resolve each configurable reviewer effort using CLI, environment, and built-in precedence."""
    reasoning_efforts: Dict[str, str] = {}
    for reviewer in reviewers:
        if reviewer.reviewer_key is None or reviewer.provider is None:
            continue
        provider_key = reviewer.provider.provider_key
        if reviewer.reviewer_key in cli_overrides:
            reasoning_effort = cli_overrides[reviewer.reviewer_key]
        elif provider_key in cli_overrides:
            reasoning_effort = cli_overrides[provider_key]
        elif reviewer.reviewer_key in environment_overrides:
            reasoning_effort = environment_overrides[reviewer.reviewer_key]
        elif provider_key in environment_overrides:
            reasoning_effort = environment_overrides[provider_key]
        else:
            reasoning_effort = reviewer.provider.default_reasoning_effort
        reasoning_efforts[reviewer.reviewer_key] = reasoning_effort
    return reasoning_efforts


def timeout_seconds(value: str) -> float:
    """Parse one finite nonnegative reviewer timeout."""
    try:
        parsed = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("timeout must be a finite nonnegative number") from exc
    if not math.isfinite(parsed) or parsed < 0:
        raise argparse.ArgumentTypeError("timeout must be a finite nonnegative number")
    return parsed


def parse_args(argv: Optional[Sequence[str]], reviewers: Sequence[Reviewer] = REVIEWERS, environment: Optional[Mapping[str, str]] = None) -> argparse.Namespace:
    """Parse runner arguments and resolve validated reviewer reasoning efforts."""
    parser = argparse.ArgumentParser(description="Run external Loupe reviewers and emit structured JSON.")
    parser.add_argument("scope", help="Review scope text.")
    parser.add_argument("--timeout-seconds", type=timeout_seconds, default=DEFAULT_TIMEOUT_SECONDS, help="Global reviewer timeout in seconds.")
    parser.add_argument("--output", help="Path where the exact runner JSON should be written.")
    parser.add_argument("--artifact-only", action="store_true", help="Write the JSON to --output without printing it on stdout.")
    parser.add_argument("--dry-run", action="store_true", help="Print the commands that would run without launching reviewers.")
    parser.add_argument("--effort", action="append", default=[], metavar="KEY=VALUE", help="Override a provider or reviewer reasoning effort; may be repeated.")
    args = parser.parse_args(argv)
    if args.artifact_only and not args.output:
        parser.error("--artifact-only requires --output")
    args.review_scope = args.scope.strip()
    if not args.review_scope:
        parser.error("review scope must not be empty")
    active_environment = os.environ if environment is None else environment
    try:
        key_providers = effort_key_providers(reviewers)
        cli_overrides = parse_cli_effort_overrides(args.effort, key_providers)
        environment_overrides = environment_effort_overrides(active_environment, key_providers)
    except ValueError as exc:
        parser.error(str(exc))
    args.reasoning_efforts = resolve_reasoning_efforts(reviewers, cli_overrides, environment_overrides)
    return args


def get_repo_root() -> Optional[str]:
    """Return the current Git repository root, if available."""
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return completed.stdout.strip() or None


def macos_group_has_exited(group_id: int) -> bool:
    """Confirm that no live processes remain in a pinned macOS process group."""
    try:
        processes = subprocess.check_output(("/bin/ps", "-ax", "-o", "pgid=", "-o", "stat="), stderr=subprocess.DEVNULL, timeout=1)
    except (OSError, subprocess.SubprocessError):
        return False
    rows = [line.split() for line in processes.splitlines() if line.strip()]
    group = str(group_id).encode("ascii")
    return bool(rows) and all(len(row) == 2 and row[0].isdigit() and (row[0] != group or row[1].startswith(b"Z")) for row in rows)


def signal_reviewer_group(run: ReviewerRun, signal_number: int) -> bool:
    """Return whether the original process group accepted the signal."""
    if run.process is None or run.process.returncode is not None or run.ownership_lost:
        return False
    try:
        os.killpg(run.process.pid, signal_number)
    except ProcessLookupError:
        return False
    except OSError as exc:
        # Darwin can return EPERM when the pinned group contains only zombies.
        if exc.errno == errno.EPERM and sys.platform == "darwin" and run.process_exited and macos_group_has_exited(run.process.pid):
            return False
        run.collection_error = str(exc)
        return False
    return True


class BatchInterruption:
    """Record an interruption without raising between spawning and tracking a child."""

    def __init__(self) -> None:
        self.signum: Optional[int] = None

    def record(self, signum: int, _frame: Any) -> None:
        """Request orderly cleanup and preserve the first interrupt signal."""
        if self.signum is None:
            self.signum = signum


def launch_reviewer_runs(runs: Sequence[ReviewerRun], interruption: BatchInterruption) -> None:
    """Launch reviewers until an interruption prevents starting another one."""
    for run in runs:
        if interruption.signum is None:
            run.launch()
        else:
            run.launch_error = "Reviewer launch skipped because the batch was interrupted."


class ReviewerExits:
    """Observe child exit while retaining the leader PID until group signals end."""

    def __init__(self) -> None:
        # Older macOS Python versions lack waitid but expose process exit through kqueue.
        self.queue = None if hasattr(os, "waitid") else select.kqueue()  # ty: ignore[missing-attribute]
        self.watched: Dict[int, ReviewerRun] = {}

    def register(self, run: ReviewerRun) -> None:
        """Register a launched child with kqueue when waitid is unavailable."""
        if self.queue is None or run.process is None or run.process_exited or run.process.returncode is not None:
            return
        pid = run.process.pid
        change = select.kevent(pid, filter=select.KQ_FILTER_PROC, flags=select.KQ_EV_ADD | select.KQ_EV_ONESHOT, fflags=select.KQ_NOTE_EXIT)  # ty: ignore[missing-attribute]
        try:
            self.queue.control([change], 0, 0)
        except OSError as exc:
            if exc.errno != errno.ESRCH:
                raise
            # The direct child can become a zombie before kqueue finds its live process.
            run.process_exited = True
        else:
            self.watched[pid] = run

    def poll(self, runs: Sequence[ReviewerRun]) -> None:
        """Mark exited children without calling the reaping Popen poll method."""
        if self.queue is not None:
            for event in self.queue.control(None, len(runs), 0):
                run = self.watched.pop(event.ident)
                run.process_exited = True
            return
        for run in runs:
            process = run.process
            if process is not None and not run.process_exited and process.returncode is None:
                try:
                    status = os.waitid(os.P_PID, process.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                    run.process_exited = status is not None and status.si_pid == process.pid
                except ChildProcessError:
                    run.ownership_lost = True
                    run.process_exited = True
                    run.collection_error = "Reviewer process was reaped before group cleanup."

    def close(self) -> None:
        """Close the platform's process-exit event queue if it was needed."""
        if self.queue is not None:
            self.queue.close()


def stop_reviewer_group(run: ReviewerRun, now: float) -> bool:
    """Advance shared TERM/KILL/reap cleanup and report whether it has finished."""
    process = run.process
    if process is None or process.returncode is not None or run.ownership_lost:
        return True
    if run.kill_at is None:
        sent = signal_reviewer_group(run, signal.SIGTERM)
        run.kill_at = now + PROCESS_TERMINATION_SECONDS if sent else now
    if now < run.kill_at:
        return False
    if run.reap_until is None:
        signal_reviewer_group(run, signal.SIGKILL)
        run.reap_until = now + PROCESS_REAP_SECONDS
    if process.poll() is not None:
        return True
    if now >= run.reap_until:
        run.collection_error = run.collection_error or "Reviewer process did not exit after group cleanup."
        return True
    return False


def drain_ready(selector: selectors.BaseSelector, runs: Sequence[ReviewerRun]) -> None:
    """Collect immediately ready bytes and EOFs for these runs within one shared bound."""
    deadline = time.monotonic() + FINAL_DRAIN_SECONDS
    while time.monotonic() < deadline:
        ready = [key for key, _ in selector.select(0) if key.data in runs]
        if not ready:
            return
        for key in ready:
            key.data.read_pipe(selector, key.fileobj)


def finish_captures(selector: selectors.BaseSelector, active: Sequence[ReviewerRun], interrupted: bool) -> None:
    """Complete ready captures and mark captures that a deadline or signal ended."""
    drain_ready(selector, [run for run in active if run.process_exited])
    now = time.monotonic()
    for run in active:
        if run.is_running():
            run.finished_at = now
            if interrupted:
                run.collection_error = run.collection_error or "Reviewer capture was interrupted."
            else:
                run.timed_out = True
                if run.process_exited:
                    run.timeout_streams = ["stdout" if target is run.stdout_file else "stderr" for target in run.output_pipes.values()]


def wait_for_reviewer_runs(runs: Sequence[ReviewerRun], timeout_seconds: float, interruption: Optional[BatchInterruption] = None) -> None:
    """Drain captures and clean up each original group alongside active siblings."""
    deadline = time.monotonic() + timeout_seconds
    exits = ReviewerExits()
    try:
        with selectors.DefaultSelector() as selector:
            for run in runs:
                exits.register(run)
                for pipe in run.output_pipes:
                    selector.register(pipe, selectors.EVENT_READ, run)
            while True:
                exits.poll(runs)
                active = [run for run in runs if run.is_running()]
                now = time.monotonic()
                interrupted = interruption is not None and interruption.signum is not None
                if active and (interrupted or now >= deadline):
                    finish_captures(selector, active, interrupted)
                    active = []
                    now = time.monotonic()

                stopping = [run for run in runs if run not in active and not stop_reviewer_group(run, now)]
                if not active and not stopping:
                    drain_ready(selector, runs)
                    for run in runs:
                        for pipe in list(run.output_pipes):
                            run.close_pipe(selector, pipe)
                    return
                delay = min(0.05, max(0.0, deadline - now)) if active else 0.05
                if selector.get_map():
                    for key, _ in selector.select(delay):
                        key.data.read_pipe(selector, key.fileobj)
                else:
                    time.sleep(delay)
    finally:
        exits.close()


def run_reviewer_batch(runs: Sequence[ReviewerRun], timeout_seconds: float) -> Optional[int]:
    """Own cancellation and cleanup, returning the signal that interrupted the batch."""
    interruption = BatchInterruption()
    previous_handlers = {}
    try:
        if threading.current_thread() is threading.main_thread():
            for signum, handler in ((signal.SIGINT, interruption.record), (signal.SIGTERM, interruption.record), (signal.SIGCHLD, signal.SIG_DFL)):
                previous_handlers[signum] = signal.signal(signum, handler)
        try:
            launch_reviewer_runs(runs, interruption)
            wait_for_reviewer_runs(runs, timeout_seconds, interruption)
        except (OSError, KeyboardInterrupt) as exc:
            if isinstance(exc, KeyboardInterrupt):
                interruption.record(signal.SIGINT, None)
            for run in runs:
                if run.finished_at is None and (run.process is None or run.is_running()):
                    run.collection_error = str(exc) or "Reviewer capture was interrupted."
                    run.finished_at = time.monotonic()
        finally:
            # Selector setup or collection can fail before the normal shutdown step.
            stopping = list(runs)
            while stopping:
                now = time.monotonic()
                stopping = [run for run in stopping if not stop_reviewer_group(run, now)]
                if stopping:
                    time.sleep(0.05)
    finally:
        for signum, handler in previous_handlers.items():
            signal.signal(signum, handler)
    return interruption.signum


def result_exit_code(results: Sequence[Dict[str, Any]]) -> int:
    """Return zero only when every reviewer succeeded."""
    if results and all(result["status"] == "succeeded" for result in results):
        return 0
    return 1


def dry_run_output(review_scope: str, git_root: Optional[str], timeout_seconds: float, runs: Sequence[ReviewerRun]) -> Dict[str, Any]:
    """Return the dry-run JSON payload without reviewer result fields."""
    return {
        "review_scope": review_scope,
        "git_root": git_root,
        "timeout_seconds": timeout_seconds,
        "reviewers": [
            {
                "reviewer_name": run.reviewer.reviewer_name,
                "launched_command": run.launched_command,
                "session_id": run.session_id,
                "session_log_path": run.session_log_path,
            }
            for run in runs
        ],
    }


def review_output(review_scope: str, git_root: Optional[str], timeout_seconds: float, elapsed_seconds: float, results: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Return the completed review JSON payload."""
    return {
        "review_scope": review_scope,
        "git_root": git_root,
        "timeout_seconds": timeout_seconds,
        "elapsed_seconds": elapsed_seconds,
        "reviewers": list(results),
    }


def emit_json_output(payload: Dict[str, Any], output_path: Optional[str], *, artifact_only: bool = False) -> bool:
    """Deliver the results, returning whether the requested output succeeded."""
    output = json.dumps(payload, indent=2, allow_nan=False) + "\n"
    if not artifact_only:
        sys.stdout.write(output)
    if output_path is None:
        return True
    try:
        pathlib.Path(output_path).write_text(output, encoding="utf-8")
        return True
    except OSError as exc:
        print("Could not write reviewer results: {}".format(exc), file=sys.stderr)

    if artifact_only:
        try:
            fallback = pathlib.Path(tempfile.mkdtemp(prefix="loupe-recovery.")) / "reviewers.json"
            fallback.write_text(output, encoding="utf-8")
        except OSError as exc:
            print("Could not write fallback reviewer artifact: {}".format(exc), file=sys.stderr)
            sys.stdout.write(output)
        else:
            print(json.dumps({"reviewers_artifact_fallback": str(fallback)}, separators=(",", ":")))
    return False


def emit_no_launchable_reviewers_message() -> None:
    """Report that every configured reviewer was filtered out."""
    sys.stderr.write("{}\n".format(NO_LAUNCHABLE_REVIEWERS_MESSAGE))


def main(argv: Optional[Sequence[str]] = None, reviewers: Sequence[Reviewer] = REVIEWERS, environment: Optional[Mapping[str, str]] = None) -> int:
    """Run configured external reviewers with environment and CLI effort overrides."""
    active_environment = os.environ if environment is None else environment
    args = parse_args(argv, reviewers=reviewers, environment=active_environment)
    git_root = get_repo_root()
    runs = reviewer_launch_plan(reviewers, args.review_scope, args.reasoning_efforts, git_root=git_root, environment=active_environment)
    if args.dry_run:
        written = emit_json_output(dry_run_output(args.review_scope, git_root, args.timeout_seconds, runs), args.output, artifact_only=args.artifact_only)
        if not runs:
            emit_no_launchable_reviewers_message()
            return 1
        return 0 if written else 1
    if not runs:
        emit_json_output(review_output(args.review_scope, git_root, args.timeout_seconds, 0.0, []), args.output, artifact_only=args.artifact_only)
        emit_no_launchable_reviewers_message()
        return 1

    try:
        started_at = time.monotonic()
        interrupted_by = run_reviewer_batch(runs, args.timeout_seconds)
        elapsed_seconds = round(time.monotonic() - started_at, 3)
        results = [run.result() for run in runs]
        written = emit_json_output(review_output(args.review_scope, git_root, args.timeout_seconds, elapsed_seconds, results), args.output, artifact_only=args.artifact_only)
        if interrupted_by is not None:
            return 128 + interrupted_by
        return result_exit_code(results) if written else 1
    finally:
        for run in runs:
            run.close()


if __name__ == "__main__":
    sys.exit(main())
