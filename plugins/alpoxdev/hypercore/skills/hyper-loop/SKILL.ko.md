---
name: hyper-loop
description: "서로 의존하는 여러 목표를 근거와 함께 끝까지 실행할 때 사용합니다. 단일 단계 작업 계획 요청에는 쓰지 않습니다."
compatibility: "bash 3.2+, jq 1.6+, 커밋이 최소 하나 있는 git 작업 트리, .hyper/loop/<slug>/ 쓰기 권한이 필요하다. scripts/verify-loop-state.sh가 작업 트리 지문을 계산하고 비교한다."
---

# Hyper Loop

- **목적**: 서로 의존하는 다중 목표 작업을 `.hyper/loop/<slug>/` 상태 파일과 작업 트리 지문 증거로 관리하여 낡은 증거(`stale`) 없이 끝까지 완수합니다.
- **쓰지 않을 때**: 산출물 하나짜리 계획 파일, 단일 단계 의존 그래프 실행, 목표 간 상태가 필요 없는 단발 수정, 상태 파일을 남기지 않는 보고·리뷰에는 쓰지 않습니다.
- **입력**: 의존 관계와 완료 기준이 있는 다중 목표 요청(재개 시 기존 `.hyper/loop/<slug>/` 상태 디렉터리).
- **산출물**: `.hyper/loop/<slug>/{brief.md,goals.json,ledger.jsonl,final-gate.json}`, 비어 있지 않은 증거 파일, 검증된 코드 수정, 한국어 마무리 브리핑.

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
의존하는 다중 목표 요청의 모든 목표를 현재 작업 트리 지문 증거로 증명하고 재개 가능한 `.hyper/loop/<slug>/` 상태를 남깁니다.
</purpose>

<routing_rule>
먼저 요청한 결과물을 확인하고 작업 방식을 정한 뒤 수정합니다.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 의존하는 다중 목표 요청의 모든 목표를 현재 작업 트리 지문 증거로 증명하고 재개 가능한 `.hyper/loop/<slug>/` 상태를 남깁니다. |
| Trigger | 서로 의존하는 여러 목표를 근거와 함께 끝까지 실행할 때 적용합니다. |
| Scope | `.hyper/loop/<slug>/`(`brief.md`, `goals.json`, `ledger.jsonl`, `final-gate.json`, 증거 파일) 유지와 목표가 요구하는 제품 파일 편집. 푸시, 병합, PR 생성, 원격 배포는 범위 밖입니다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 작업 트리 지문(`tree`, `diff_sha256`)과 `command`를 담은 추가 전용 `ledger.jsonl` 행, 그리고 기준별 `expected_evidence` 경로의 비어 있지 않은 증거 파일. |
| Tools | 기능 단위로만 요구합니다: 파일 읽기·검색·편집, [scripts/verify-loop-state.sh](scripts/verify-loop-state.sh)와 프로젝트 검사를 돌릴 셸, 선택적 독립 리뷰어(없으면 `review: deterministic` 기록). |
| Loop | 기준마다 시나리오 실행 -> 증거 캡처 -> 장부 행 추가 -> 실패 시 수리. 동일 실패 서명 3회 또는 목표당 5회 순환에 닿으면 서명과 함께 `blocked` 처리합니다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | 모든 기준이 신선한 증거로 덮이고 `--final`이 종료 코드 0(`complete`)이거나, 진행 가능한 목표가 없어 `blocked`·`paused`로 기록됐을 때 멈춥니다. |
</instruction_contract>

<activation_examples>
적용 예: 의존 목표 전부 검증

제외 예: 단일 단계 작업 계획
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
기준마다 시나리오 실행 -> 증거 캡처 -> 장부 행 추가 -> 실패 시 수리. 동일 실패 서명 3회 또는 목표당 5회 순환에 닿으면 서명과 함께 `blocked` 처리합니다.
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/goal-and-criteria.ko.md](rules/goal-and-criteria.ko.md)
- [rules/evidence-binding.ko.md](rules/evidence-binding.ko.md)
- [rules/run-resume-and-gate.ko.md](rules/run-resume-and-gate.ko.md)

선택한 작업에 필요한 자료

- [state-schemas.ko.md](references/state-schemas.ko.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 1입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 1 | 요청과 파일 | 목표와 의존 관계를 기록합니다 → `goals` | `.hyper/loop/<slug>/brief.md`와 비순환 `goals.json`(`expected_evidence`, `essential`, `cleanup` 포함)이 디스크에 존재함 | 대화에만 둔 목표는 컨텍스트 압축 뒤 사라지며 증거 경로를 묶을 수 없음 |
| 2 | `goals` | 준비된 목표를 선택합니다 → `active` | 활성 목표가 지정되고 상위 `depends_on` 목표들이 모두 신선한 통과 상태로 확인됨 | 미완료 상위 목표 위에서 다음 목표를 시작하면 기반이 무너짐 |
| 3 | `active` | 현 파일에 증거를 연결합니다 → `proof` | 각 기준의 비어 있지 않은 증거 파일과 `tree`·`diff_sha256`·`command`가 담긴 추가 행이 기록됨 | 옛 지문을 복사하거나 캡처를 건너뛰면 이후 수정이 만든 회귀를 놓침 |
| 4 | `proof` | 목표를 검사합니다 → `gate` | `--goal <id>`가 종료 코드 0으로 통과하거나 실패 서명과 함께 `blocked`가 기록됨 | 검증기 없이 자체 판단으로 목표를 닫으면 `stale` 기준을 통과로 착각함 |
| 5 | `gate` | 오래된 증거를 갱신합니다 → `freshness` | `--final .hyper/loop/<slug>/final-gate.json`이 종료 코드 0이거나 상태가 정직하게 `blocked`·`paused`로 기록됨 | 뒤 목표 편집이 앞 목표가 증명한 파일을 바꾸면 이전 증거가 무효화됨 |
| 6 | `freshness` | 최종 판정을 보고합니다 → `report` | 브리핑 내용이 `final-gate.json`과 일치하고 푸시·병합·PR을 수행하지 않음 | 파일 상태와 어긋나는 완료 보고는 후속 인계를 오염시킴 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 제품 코드를 고치기 전에 이분형 `pass_condition`과 `expected_evidence`가 있는 비순환 `goals.json`과 `brief.md`를 디스크에 썼습니까? (예/아니오) | 1단계 |
| 2 | `ledger.jsonl`을 수정·삭제 없이 추가 전용으로 유지했고 모든 증명 행에 실제 `tree`, `diff_sha256`, `command`가 있습니까? (예/아니오) | 3단계 |
| 3 | 조향 동사를 `pending` 목표에만 적용하고 실패한 캡처를 조향으로 통과 처리하지 않았습니까? (예/아니오) | 3단계 |
| 4 | 완료한 모든 목표에서 현재 작업 트리 기준 `verify-loop-state.sh --goal <id>`가 종료 코드 0입니까? (예/아니오) | 4단계 |
| 5 | `verify-loop-state.sh --final .hyper/loop/<slug>/final-gate.json`이 `stale` 0건 및 모든 사용자 표면 통과로 종료 코드 0입니까? (예/아니오) | 5단계 |
</workflow>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: 3번째 목표에서 공용 파일을 고친 뒤 `verify-loop-state.sh --final` 재검증 없이 1번째 목표를 그대로 통과로 둠. -> 좋은 예: `--final`로 `stale` 기준을 확인하고 현재 작업 트리에서 1번째 목표 시나리오를 다시 캡처해 새 장부 행을 추가함.
- 나쁜 예: 버그를 고친 뒤 `ledger.jsonl`의 이전 실패 행을 열어 통과로 덮어씀. -> 좋은 예: `ledger.jsonl`은 추가 전용으로 두고 새 캡처 결과 행을 끝에 덧붙임.
- 나쁜 예: 진행 중(`in_progress`) 기준이 실패하자 `revise_criterion`으로 통과 조건을 낮춤. -> 좋은 예: 조향 동사는 `pending` 목표에만 쓰고 동일 서명 3회·5회 순환 한도 안에서 코드를 고치거나 `blocked`로 기록함.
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
