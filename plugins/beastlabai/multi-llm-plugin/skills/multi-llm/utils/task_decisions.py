"""Structured task decisions and the sole pure decoder of historical reason text.

Bindings detect status/reason/answer/reset changes made by older-style writers.
Readers never repair or publish state. Unknown prose never means acceptance.
"""
from __future__ import annotations

from dataclasses import dataclass
from copy import deepcopy
import re
from typing import Literal, Mapping, Optional, TypedDict, cast, get_args

ReasonCode = Literal['none', 'accepted-failed', 'accepted-findings', 'completed-manual',
                     'declined', 'deferred', 'dependent-skip', 'blocked-check',
                     'refused-before-dispatch', 'half-applied', 'unlanded', 'not-run']
Origin = Literal['human', 'system', 'unknown']
FACTS_KEY = 'task_decision_facts'
USER_DECLINED_REASON = 'skipped by user during pause-and-ask'
ANSWERED_SKIP_PREFIX = 'skipped — you answered --human-task '
ACCEPTED_REASON_PREFIX = 'accepted — '
ACCEPTED_WITH_FINDINGS_MARK = 'after its check reported problems'
COMPLETED_MANUAL_REASON = 'answered --human-task <id>=done'


@dataclass(frozen=True)
class Decision:
    code: ReasonCode = 'none'
    origin: Origin = 'unknown'
    blocked_on: Optional[str] = None
    outside_scope: bool = False

    @property
    def accepted(self) -> bool:
        return self.code in ('accepted-failed', 'accepted-findings')


class DecisionRecord(TypedDict):
    code: ReasonCode
    origin: Origin
    blocked_on: Optional[str]
    outside_scope: bool
    binding: dict[str, object]


def legacy(status: object, reason: object) -> Decision:
    """Conservative compatibility interpretation; no I/O and no mutation."""
    text = str(reason or '')
    if status == 'completed':
        if text.startswith(ACCEPTED_REASON_PREFIX):
            return Decision('accepted-findings' if ACCEPTED_WITH_FINDINGS_MARK in text else 'accepted-failed', 'human')
        if text == COMPLETED_MANUAL_REASON:
            return Decision('completed-manual', 'human')
    if status == 'skipped':
        if text.startswith((USER_DECLINED_REASON, ANSWERED_SKIP_PREFIX)):
            return Decision('declined', 'human')
        parent = re.match(r'^skipped — depends on skipped task (T[0-9]{3})\b', text)
        if parent:
            return Decision('dependent-skip', 'system', parent.group(1))
        return Decision('deferred', 'unknown')
    blocked = re.match(r'^not run — upstream check (\S+) ', text)
    if blocked:
        return Decision('blocked-check', 'system', blocked.group(1))
    if text.strip().lower().startswith('refused before dispatch'):
        return Decision('refused-before-dispatch', 'system', outside_scope=(
            'outside the repository, so no driver.write_paths rule can allow' in text))
    if (text + ' ').startswith('half-applied: '):
        return Decision('half-applied', 'system')
    if text.lower().startswith('said applied, no file changed'):
        return Decision('unlanded', 'system')
    if text.startswith('not run'):
        return Decision('not-run', 'system')
    return Decision()


def _entry(state: Mapping[str, object], key: str, task: str) -> object:
    table = state.get(key)
    return table.get(task) if isinstance(table, dict) else None


def binding(state: Mapping[str, object], task: str) -> dict[str, object]:
    resets = state.get('state_resets')
    return deepcopy({
        'status': _entry(state, 'task_status', task),
        'reason': _entry(state, 'task_status_reasons', task),
        'answer': _entry(state, 'human_task_decisions', task),
        'reset': _entry(state, 'implement_task_reset_at', task),
        'document_reset': resets.get('*') if isinstance(resets, dict) else None,
        'key_resets': {key: resets[key] for key in (
            'task_status', 'task_status_reasons', FACTS_KEY, 'human_task_decisions',
            'implement_task_reset_at', 'task_check_findings', 'task_check_trees',
        ) if key in resets} if isinstance(resets, dict) else {},
        'findings': _entry(state, 'task_check_findings', task),
        'check_tree': _entry(state, 'task_check_trees', task),
    })


def record(state: Mapping[str, object], task: str, decision: Decision) -> DecisionRecord:
    return {'code': decision.code, 'origin': decision.origin,
            'blocked_on': decision.blocked_on, 'outside_scope': decision.outside_scope,
            'binding': binding(state, task)}


def read(state: object, task: str) -> Decision:
    """Use fresh structured facts first, falling back on legacy prose exactly once."""
    document = getattr(state, 'state', state)
    if not isinstance(document, dict):
        # Some read-only adapters expose get() without exposing their document.
        getter = getattr(state, 'get', None)
        document = {key: getter(key) for key in (
            FACTS_KEY, 'task_status', 'task_status_reasons', 'human_task_decisions',
            'implement_task_reset_at', 'state_resets', 'task_check_findings', 'task_check_trees',
        )} if callable(getter) else {}
    stored = _entry(document, FACTS_KEY, task)
    if (isinstance(stored, dict) and stored.get('binding') == binding(document, task)
            and stored.get('code') in get_args(ReasonCode)
            and stored.get('origin') in get_args(Origin)
            and (stored.get('blocked_on') is None or isinstance(stored.get('blocked_on'), str))
            and isinstance(stored.get('outside_scope'), bool)):
        result = Decision(cast(ReasonCode, stored['code']), cast(Origin, stored['origin']),
                          stored.get('blocked_on'), stored['outside_scope'])
        if compatible(_entry(document, 'task_status', task), result):
            return result
    status = _entry(document, 'task_status', task)
    reason = _entry(document, 'task_status_reasons', task)
    fallback = legacy(status, reason)
    previous = stored.get('binding') if isinstance(stored, dict) else None
    # A retained acceptance sentence cannot renew consent to changed evidence.
    # Older writers can establish a new legacy decision by replacing its status
    # or reason; simultaneous mixed-version writes cannot prove an identical
    # sentence was re-authorized. Keep that case owed until an explicit answer.
    if (isinstance(previous, dict) and previous != binding(document, task)
            and previous.get('status') == status and previous.get('reason') == reason
            and (fallback.accepted or fallback.code == 'completed-manual')):
        return Decision()
    return fallback


def answer_produced(action: str, status: str, reason: object, decision: Optional[Decision] = None) -> bool:
    decision = decision or legacy(status, reason)
    return (action == 'done' and status == 'completed' and (decision.accepted or decision.code == 'completed-manual')
            or action == 'skip' and status == 'skipped')


def compatible(status: object, decision: Decision) -> bool:
    """A structured fact may never contradict the outcome it accompanies."""
    if decision.accepted or decision.code == 'completed-manual':
        return status == 'completed'
    if decision.code in ('declined', 'deferred', 'dependent-skip'):
        return status == 'skipped'
    if decision.code == 'blocked-check':
        return status == 'pending'
    if decision.code in ('refused-before-dispatch', 'half-applied', 'unlanded'):
        return status == 'failed'
    return True


def from_plan(plan: object, task: str) -> Decision:
    """A resolved in-memory plan, including compatibility for older plan adapters."""
    facts = getattr(plan, 'facts', {}) or {}
    if task in facts:
        return facts[task]
    accepted = getattr(plan, 'accepted', {}) or {}
    if task in accepted:
        return legacy('completed', accepted[task])
    skipped = getattr(plan, 'skipped', {}) or {}
    if task in skipped:
        return legacy('skipped', skipped[task])
    return Decision('completed-manual', 'human') if task in (getattr(plan, 'completed', []) or []) else Decision()
