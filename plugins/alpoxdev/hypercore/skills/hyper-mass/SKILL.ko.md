---
name: hyper-mass
description: "작업 의존 그래프에 따라 쓰기 범위를 나눠 단계별로 실행할 때 사용합니다. 순서가 없는 독립 작업 요청에는 쓰지 않습니다."
compatibility: "하위 에이전트나 백그라운드 에이전트 기능이 있고, 런타임이 제공하면 네이티브 workflow 또는 DAG 엔진이 있을 때 가장 잘 동작합니다. 실행 상태, handoff 파일, 근거 확인을 위한 로컬 셸이 필요하며, 하위 에이전트가 없으면 리더가 각 노드를 순차 실행하고 병렬성 없음을 기록합니다."
---

# Hyper Mass Skill

- **목적**: 의존 순서가 있는 다중 에이전트 작업의 한 단계를 겹치지 않는 쓰기 범위, 노드 handoff 파일, 숫자 상한, 독립 검증 노드를 갖춘 명시적 DAG로 계획하고 실행합니다.
- **쓰지 않을 때**: 작업 간 순서 의존이 없는 독립 병렬 작업, 단일 작업, 작성된 계획 파일의 체크박스 순차 실행, 조사 리포트 작성에는 쓰지 않습니다.
- **입력**: 순서 의존이 있는 한 단계의 목표와 저장소 맥락(재개 시 기존 `.hyper/mass/<run-key>/`의 `graph.json`과 `run.jsonl`).
- **산출물**: `.hyper/mass/<run-key>/{graph.json,run.jsonl,nodes/<node-id>.md}`, 검증된 대상 변경·아티팩트, 한국어 마감 보고.

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
의존 순서가 있는 작업의 한 단계를 그래프로 실행해 노드, handoff, 종단 검증 노드가 목표의 성공 기준을 증명하게 합니다.
</purpose>

<routing_rule>
먼저 요청한 결과물을 확인하고 작업 방식을 정한 뒤 수정합니다.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 의존 순서가 있는 작업의 한 단계를 그래프로 실행해 노드, handoff, 종단 검증 노드가 목표의 성공 기준을 증명하게 합니다. |
| Trigger | 작업 의존 그래프에 따라 쓰기 범위를 나눠 단계별로 실행할 때 적용합니다. |
| Scope | 한 단계의 선별, 목표·기준, justification 기록, `graph.json`, wave dispatch, `run.jsonl`, 복구(`retry`, `amend`, `send`, `cancel`), 종단 검증, 마감 보고를 맡습니다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | `.hyper/mass/<run-key>/nodes/` 아래 handoff 파일, 캡처한 명령 출력, 종단 검증 노드의 실제 확인입니다. 노드의 완료 주장만으로는 근거가 되지 않습니다. |
| Tools | 기능 단위로만 요구합니다: 하위·백그라운드 작업 위임, 런타임 노출 시 네이티브 workflow·DAG 엔진, 로컬 셸·파일 접근. 하위 위임이 없으면 순차 실행으로 정직하게 기록합니다. |
| Loop | `<bounds>`의 동시성, retry, amend 상한 안에서 도는 토폴로지 wave 루프입니다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | 성공 기준이 근거와 함께 통과해 검증 노드가 확인했거나, 상한 소진으로 `exhausted`가 됐거나, 사용자 전용 승인 노드에서 대기하거나, 같은 실패 서명이 2회 반복될 때 멈춥니다. |
</instruction_contract>

<activation_examples>
적용 예: 의존 그래프 실행

제외 예: 순서가 없는 독립 작업
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
실행 규칙에서 다음 항목을 먼저 대조합니다. `bounds`
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
`<bounds>`의 동시성, retry, amend 상한 안에서 도는 토폴로지 wave 루프입니다.
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/graph-planning.ko.md](rules/graph-planning.ko.md)
- [rules/run-and-recovery.ko.md](rules/run-and-recovery.ko.md)

선택한 작업에 필요한 자료

- [graph-schema.ko.md](references/graph-schema.ko.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 1입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 1 | 요청과 파일 | 순서가 필요한지 봅니다 → `scope` | 선별 결과, 단일 단계 범위, 목표·성공 기준 블록이 기록됨 | 순서 없는 작업이나 다단계 작업을 한 그래프에 넣으면 상한과 종료 기준이 무너짐 |
| 2 | `scope` | 노드와 한도를 정의합니다 → `graph` | 모든 노드에 고유 ID, tier 사유, 병렬 비겹침 쓰기 범위, handoff 경로, prompt가 지정됨 | 병렬 노드의 쓰기 범위가 겹치면 서로의 변경을 조용히 덮어씀 |
| 3 | `graph` | 순환과 쓰기 충돌을 검사합니다 → `preflight` | `.hyper/mass/<run-key>/graph.json`이 비순환·상한·쓰기 범위·검증 노드 점검을 통과함 | 확정된 `graph.json` 없이 dispatch하면 실행 중 범위가 임의로 흔들림 |
| 4 | `preflight` | 전환을 기록합니다 → `run` | 전이마다 `run.jsonl`에 즉시 기록되고 완료 노드의 `nodes/<id>.md` handoff가 확인됨 | handoff 누락이나 사후 일괄 기록은 중단 복구와 하위 노드 입력을 깨뜨림 |
| 5 | `run` | 재시도와 수정 한도를 지킵니다 → `recovery` | 복구 이벤트가 `run.jsonl`에 기록되거나 한도 도달 시 `exhausted`로 정직하게 멈춤 | 같은 실패 서명에 세 번째 시도를 쓰면 원인을 바꾸지 못한 채 예산만 소모함 |
| 6 | `recovery` | 마지막 검증을 실행합니다 → `verifier` | 검증 명령 출력이 성공 기준을 증명하고 `run.settled` 기록 뒤 마감 보고가 출력됨 | 생산 노드의 완료 주장만 믿고 정산하면 깨진 통합 결과가 그대로 남음 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 실행이 실제 순서 의존이 있는 한 단계만 다루며 `run.created` 전에 6개 필드 `justification`을 적었습니까? (예/아니오) | 1단계 |
| 2 | `graph.json`에 순환이 없고 `<bounds>` 상한(노드 <= 32, `high` tier <= 1)과 병렬 노드 비겹침 쓰기 범위를 지켰습니까? (예/아니오) | 2단계 |
| 3 | 완료된 상위 노드마다 비어 있지 않은 `.hyper/mass/<run-key>/nodes/<id>.md`가 있고 다중 배치 reducer가 토큰 상한 digest만 주고받습니까? (예/아니오) | 4단계 |
| 4 | 모든 상태 전이와 `amend`·`retry` 이벤트가 상한 안에서 즉시 `run.jsonl`에 기록됐습니까? (예/아니오) | 5단계 |
| 5 | 생산자와 분리된 종단 검증 노드가 아티팩트를 열고 실제 검증 명령을 통과한 뒤 `run.settled`를 기록했습니까? (예/아니오) | 6단계 |
</workflow>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: 병렬로 도는 두 작업 노드가 동시에 `src/router.ts`를 수정하도록 배치함. -> 좋은 예: 병렬 노드의 쓰기 범위를 파일 단위로 분리하거나 직렬·통합 노드로 순서를 둠.
- 나쁜 예: `nodes/api.md` handoff 파일이 없는데 빈 결과로 치고 하위 UI 노드를 시작함. -> 좋은 예: handoff 누락을 `node.failed`로 기록하고 하위 dispatch 전에 복구 절차를 밟음.
- 나쁜 예: 생산 노드가 자기 결과를 스스로 검증하거나 날 노드 출력 20개를 최종 종합 노드에 바로 넣음. -> 좋은 예: 배치별 5,000 토큰 이하 인용 digest로 축약하고 분리된 종단 검증 노드가 실제 명령으로 확인함.
</forbidden>

<validation>
- [ ] 대상과 방식이 일치합니다.
- [ ] 각 단계의 근거를 구분했습니다.
- [ ] 필수 산출물이 있고 전용 검사를 통과했습니다.
- [ ] 미확인 항목을 밝히고 정해진 종료 조건을 지켰습니다.
</validation>

## Sources

> Checked 2026-12-12.

`rules/execution.ko.md`, `assets/runtime/check-steps.jq`, `instructions/harness-engineering/references/skill-common-rules.ko.md` (LOCAL)
