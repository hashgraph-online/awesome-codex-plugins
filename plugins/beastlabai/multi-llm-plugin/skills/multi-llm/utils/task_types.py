"""Validated task records and vocabularies, independent of execution mechanics."""
from dataclasses import dataclass
from enum import Enum
from typing import Literal, Mapping, Union, cast, get_args

from .schema_validator import validate_subagent_task

ReadKind = Literal['validation', 'revalidation', 'consolidation', 'salvage', 'human_decision_judge', 'task_generation']
WriteKind = Literal['apply_suggestions', 'apply_task_suggestions', 'apply_code_fixes', 'implement']
TaskKind = Union[ReadKind, WriteKind]
ExecutorRole = Literal['agent', 'human']
ContextMode = Literal['inline', 'workspace-read']
TaskStatus = Literal['pending', 'in_progress', 'completed', 'failed', 'skipped']
READ_KINDS = get_args(ReadKind)
WRITE_KINDS = get_args(WriteKind)
TASK_STATUSES = get_args(TaskStatus)


@dataclass(frozen=True, kw_only=True)
class ReadTask:
    task_id: str
    kind: ReadKind
    executor_role: ExecutorRole
    context_mode: ContextMode
    prompt: str
    output_name: str
    document: Mapping[str, object]


@dataclass(frozen=True, kw_only=True)
class WriteTask:
    task_id: str
    kind: WriteKind
    executor_role: ExecutorRole
    context_mode: Literal['workspace-read']
    prompt: str
    output_name: str
    declared_files: tuple[str, ...]
    prior_changes_id: str
    document: Mapping[str, object]


TaskRecord = Union[ReadTask, WriteTask]


def decode_task(value: Mapping[str, object]) -> TaskRecord:
    """Validate untrusted JSON before narrowing; preserve the external document."""
    document = dict(value)
    errors = validate_subagent_task(document)
    if errors:
        raise ValueError('; '.join(errors))
    # The owned schema proves these types; casts do not replace validation.
    task_id = cast(str, document['task_id'])
    role = cast(ExecutorRole, document['executor_role'])
    prompt = cast(str, document['prompt'])
    output = cast(str, document['output_name'])
    if document['kind'] in WRITE_KINDS:
        return WriteTask(task_id=task_id, kind=cast(WriteKind, document['kind']),
                         executor_role=role, context_mode='workspace-read', prompt=prompt,
                         output_name=output, document=document,
                         declared_files=tuple(cast(list[str], document['declared_files'])),
                         prior_changes_id=cast(str, document['prior_changes_id']))
    return ReadTask(task_id=task_id, kind=cast(ReadKind, document['kind']),
                    executor_role=role, context_mode=cast(ContextMode, document['context_mode']),
                    prompt=prompt, output_name=output, document=document)


@dataclass(frozen=True, kw_only=True)
class WriteEvidence:
    files_touched: tuple[str, ...]
    expected_ids: tuple[str, ...]
    verified: bool


WriteOutcome = Literal['applied', 'no-op', 'clean-failure', 'partial-application', 'policy-violation']


WriteStatus = Literal['ok', 'batch_failed', 'partial_application', 'policy_violation']


class VerdictRule(Enum):
    """One member per terminal row of :func:`decide`, in the order it checks
    them."""

    POLICY_VIOLATION = "policy-violation"
    REPLACED_TARGET = "replaced-target"
    JAIL_PARTIAL = "jail-partial"
    JAIL_FAILED = "jail-failed"
    CHECK_UNOBSERVED = "check-unobserved"
    CHECK_MOVED = "check-moved"
    CHECK_COULD_NOT_RUN = "check-could-not-run"
    CHECK_FINDINGS = "check-findings"
    VERIFIED = "verified"
    PARTIAL = "partial"
    APPLIED_NO_OP_CLAIMED = "applied-no-op-claimed"
    FAILED = "failed"
    NO_OP = "no-op"
    PARTIAL_OUTSIDE = "partial-outside"
    APPLIED_OUTSIDE = "applied-outside"
    NOT_APPLIED = "not-applied"
    APPLIED = "applied"


#: Each row's ``(write_outcome, status)``.
OUTCOMES: dict[VerdictRule, tuple[WriteOutcome, WriteStatus]] = {
    VerdictRule.POLICY_VIOLATION: ('policy-violation', 'policy_violation'),
    VerdictRule.REPLACED_TARGET: ('clean-failure', 'batch_failed'),
    VerdictRule.JAIL_PARTIAL: ('partial-application', 'partial_application'),
    VerdictRule.JAIL_FAILED: ('clean-failure', 'batch_failed'),
    VerdictRule.CHECK_UNOBSERVED: ('clean-failure', 'batch_failed'),
    VerdictRule.CHECK_MOVED: ('partial-application', 'partial_application'),
    VerdictRule.CHECK_COULD_NOT_RUN: ('clean-failure', 'batch_failed'),
    VerdictRule.CHECK_FINDINGS: ('no-op', 'ok'),
    VerdictRule.VERIFIED: ('no-op', 'ok'),
    VerdictRule.PARTIAL: ('partial-application', 'partial_application'),
    VerdictRule.APPLIED_NO_OP_CLAIMED: ('applied', 'ok'),
    VerdictRule.FAILED: ('clean-failure', 'batch_failed'),
    VerdictRule.NO_OP: ('no-op', 'ok'),
    VerdictRule.PARTIAL_OUTSIDE: ('partial-application', 'partial_application'),
    VerdictRule.APPLIED_OUTSIDE: ('applied', 'ok'),
    VerdictRule.NOT_APPLIED: ('clean-failure', 'batch_failed'),
    VerdictRule.APPLIED: ('applied', 'ok'),
}


@dataclass(frozen=True, kw_only=True)
class ClassifiedWrite:
    """One verdict row and its evidence; paired values have one table owner."""
    rule: VerdictRule
    evidence: WriteEvidence

    @property
    def write_outcome(self) -> WriteOutcome:
        return OUTCOMES[self.rule][0]

    @property
    def status(self) -> WriteStatus:
        return OUTCOMES[self.rule][1]
