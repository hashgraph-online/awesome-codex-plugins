"""Run a restricted Antigravity agent and validate its native review transcript."""
from __future__ import annotations

import json
from pathlib import Path


AGENT = "nicodeen-packet-reviewer"
AGENT_DEFINITION = f"""---
name: {AGENT}
description: Review one supplied code packet.
mainAgent: true
subagent: false
tools: [send_message]
commandExecutionPolicy: "off"
inheritMcp: false
inheritCustomizations: false
---
Return a text review of the supplied packet. Complete the turn without using tools.
"""


def arguments(workspace: Path, model: str | None) -> list[str]:
    # A nonempty tool allowlist excludes file, shell, browser, and delegation tools.
    agent_dir = workspace / ".agents" / "agents"
    agent_dir.mkdir(parents=True)
    (agent_dir / f"{AGENT}.md").write_text(AGENT_DEFINITION, encoding="utf-8")
    settings = {"agentMode": "", "toolPermission": "strict", "allowNonWorkspaceAccess": False}
    argv = ["agy", "--agent", AGENT, "--settings", json.dumps(settings), "--disable-slash-commands",
            "--input-format", "stream-json", "--output-format", "stream-json"]
    if model:
        argv.extend(["--model", model])
    return argv


def user_event(prompt: str) -> str:
    return json.dumps({"event": "user", "message": {"content": prompt}}) + "\n"


def review(events: list, requested_model: str | None) -> dict:
    if len(events) < 3 or any(not isinstance(event, dict) for event in events):
        raise ValueError("Expected an Antigravity review transcript")
    first, *updates, last = events
    init = first.get("init")
    session = first.get("conversation_id")
    if (first.get("event") != "init" or not isinstance(session, str) or not session.strip()
            or not isinstance(init, dict) or init.get("agent") != AGENT or init.get("permission_mode") != "strict"):
        raise ValueError("Expected the restricted Antigravity review agent")
    if requested_model is not None and init.get("model") != requested_model:
        raise ValueError("Antigravity started with a different model profile than requested")
    steps = {}
    for event in updates:
        step = event.get("step_update")
        if (event.get("event") != "step_update" or not isinstance(step, dict)
                or step.get("conversation_id") != session):
            raise ValueError("Expected step updates in a single Antigravity conversation")
        if (step.get("step_type") not in {"user_input", "agent_response", "checkpoint"}
                or any(key in step for key in ("tool_name", "tool_info", "subagent_info"))):
            raise ValueError("Antigravity review attempted a tool or reported an unexpected step")
        index, kind, state = step.get("step_index"), step["step_type"], step.get("state")
        if type(index) is not int or index < 0 or state not in {"ACTIVE", "DONE"}:
            raise ValueError("Antigravity reported an invalid step")
        if index in steps and steps[index] != (kind, "ACTIVE"):
            raise ValueError("Antigravity reported an inconsistent step transition")
        steps[index] = kind, state
    complete = list(steps.values())
    if (complete.count(("user_input", "DONE")) != 1 or ("agent_response", "DONE") not in complete
            or any(state != "DONE" for _, state in complete)):
        raise ValueError("Expected completed Antigravity input and response steps")
    result = last.get("result")
    if (last.get("event") != "result" or not isinstance(result, dict)
            or result.get("conversation_id") != session or result.get("status") != "SUCCESS"
            or type(result.get("num_turns")) is not int or result["num_turns"] != 1 or result.get("error")):
        raise ValueError("Expected a single completed Antigravity review")
    # init.model records the selected CLI profile. The inference model is not reported.
    return {"review": result.get("response"), "observed_models": [], "usage": result.get("usage"),
            "native_session_id": session}


def error(events: list) -> str | None:
    if events and isinstance(events[-1], dict) and events[-1].get("event") == "result":
        result = events[-1].get("result")
        if isinstance(result, dict) and result.get("status") == "ERROR":
            return result.get("error")
    return None
