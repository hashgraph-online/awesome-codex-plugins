---
name: hyper-debate
description: "명시적으로 찬반 토론 후 승인을 받아 계획을 작성할 때 사용합니다. 토론 없는 일반 계획 요청에는 쓰지 않습니다."
compatibility: "근거 수집용 파일 읽기·검색, `.hyper/debate/`와 `.hyper/plans/` 쓰기, 읽기 전용 점검용 셸 역량이 필요하다. 병렬 하위 작업 위임은 선택 사항이며, 없으면 다섯 관점을 한 문맥에서 순차로 돌리고 토론이 축소됐다고 보고한다."
---

# Hyper Debate

- **목적**: 계획 작성 전에 다섯 고정 관점의 3라운드 적대적 논증을 실행해 근거가 검증된 제약만으로 결정 완결형 계획 하나를 만듭니다.
- **쓰지 않을 때**: 적대적 표현이 없는 일반 계획 요청, 완성된 코드 리뷰, 리서치 보고서, PRD, 즉시 코드 수정 요청에는 쓰지 않습니다.
- **입력**: 현재 턴 사용자의 명시적 적대적 계획 요청 문구와 대상 저장소 파일(재개 시 `.hyper/debate/<slug>/ledger.json`).
- **산출물**: `.hyper/debate/<slug>/` 아래 라운드별 영수증, `insight-bundle.md`, `approval.md`, `ledger.json` 및 승인 후 `.hyper/plans/<slug>.md`.

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
계획 작성 전에 3라운드 적대적 논증으로 전제를 검증하고 살아남은 인용 발견만으로 계획을 작성합니다.
</purpose>

<routing_rule>
먼저 요청한 결과물을 확인하고 작업 방식을 정한 뒤 수정합니다.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 계획 작성 전에 3라운드 적대적 논증으로 전제를 검증하고 살아남은 인용 발견만으로 계획을 작성합니다. |
| Trigger | 명시적으로 찬반 토론 후 승인을 받아 계획을 작성할 때 적용합니다. |
| Scope | 저장소 근거를 읽고 `.hyper/debate/<slug>/`와 승인 후 `.hyper/plans/<slug>.md`에만 씁니다. 제품 코드, 테스트, 설정, 커밋, 푸시, 배포는 범위 밖입니다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 모든 발견은 최소 하나의 인용(`path:line`, 공식 URL, 사용자 진술, `no evidence found`)을 가지며 인용 없는 발견은 폐기합니다. |
| Tools | 기능 단위로만 요구합니다: 파일 읽기·검색·쓰기, 읽기 전용 셸 점검, 선택적 병렬 하위 작업 위임(순차 대체는 `rules/rounds.ko.md` §5). |
| Loop | 고정 3라운드(`round1` -> `round2` -> `round3` -> `distill` -> `approve` -> `plan`). 실패 레인은 1회만 대체하고 두 번째 실패는 `blocked`로 종료합니다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | `.hyper/debate/<slug>/ledger.json`에 종료 상태(`planned`, `awaiting-approval`, `reduced-planned`, `declined`, `blocked`) 하나를 기록합니다. |
</instruction_contract>

<activation_examples>
적용 예: 찬반 토론 후 계획 작성

제외 예: 토론 없는 일반 계획
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
고정 3라운드(`round1` -> `round2` -> `round3` -> `distill` -> `approve` -> `plan`). 실패 레인은 1회만 대체하고 두 번째 실패는 `blocked`로 종료합니다.
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/rounds.ko.md](rules/rounds.ko.md)
- [rules/perspectives.ko.md](rules/perspectives.ko.md)
- [rules/approval-and-plan.ko.md](rules/approval-and-plan.ko.md)

선택한 작업에 필요한 자료

- [receipts.ko.md](references/receipts.ko.md)
- [plan-shape.ko.md](references/plan-shape.ko.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 1입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 1 | 요청과 파일 | 토론 요청을 확인합니다 → `optin` | `ledger.json`에 원문 선택 신호, 모드, 병렬·순차 축소 여부, 범위가 기록됨 | 선택 신호와 디스크 원장 없이는 권한 경계와 압축 후 재개가 깨짐 |
| 2 | `optin` | 독립 관점 다섯 개를 모읍니다 → `round1` | 다섯 개의 유효한 `round1/<perspective>.json`(각 발견 3∼7개와 인용 포함) 저장됨 | 인용이 없거나 관점이 섞이면 1라운드 관점 다양성이 무너짐 |
| 3 | `round1` | 주장을 교차 검토합니다 → `round2` | 다섯 개의 유효한 `round2/<perspective>.json`이 타 관점 발견을 정확히 한 번씩 덮음 | 공격을 요약해 완화하거나 자기 발견을 판정하면 전제 결함이 숨겨짐 |
| 4 | `round2` | 논쟁이 남은 근거를 판정합니다 → `round3` | 다섯 개의 유효한 `round3/<perspective>.json`이 자기 발견 전체에 응답함 | 재반박 단계를 생략하면 검증되지 않은 공격과 방어가 섞여 남음 |
| 5 | `round3` | 검토 결과를 한데 모읍니다 → `bundle` | `.hyper/debate/<slug>/insight-bundle.md`에 여섯 고정 섹션과 열린 게이트가 기록됨 | 인용 파일을 다시 읽지 않으면 근거 없는 자기 방어가 계획에 스며듦 |
| 6 | `bundle` | 명시한 승인을 기록합니다 → `approval` | `approval.md`에 명시적 승인이 기록되거나 `ledger.json`이 `awaiting-approval`·`declined`로 멈춤 | 승인 전에 계획을 쓰면 단일 인간 승인 게이트를 우회하게 됨 |
| 7 | `approval` | 승인된 계획을 씁니다 → `plan` | 계획 파일과 `ledger.json` 종료 상태(`planned` 또는 `reduced-planned`)가 디스크에서 확인됨 | 계획 헤더나 열린 게이트가 빠지면 후속 계획 실행기가 깨짐 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 현재 턴 사용자의 적대적 선택 문구를 원문 그대로 `ledger.json`에 인용했습니까? (예/아니오) | 1단계 |
| 2 | 완료한 라운드마다 영수증 5개가 디스크에 있고 인용 충족 및 2라운드 자기 판정 0건을 만족합니까? (예/아니오) | 2단계 |
| 3 | 살아남은 모든 `DEFEND`·`REFINE`의 인용 파일·URL을 직접 다시 열고 `CONCEDE` 주장을 모두 뺐습니까? (예/아니오) | 5단계 |
| 4 | `.hyper/plans/<slug>.md`를 쓰기 전에 명시적 사용자 승인을 `approval.md`에 기록했습니까? (예/아니오) | 6단계 |
| 5 | `insight-bundle.md`, `.hyper/plans/<slug>.md`(승인 시), `ledger.json`을 디스크에서 다시 읽고 병렬·축소 여부를 정직하게 적었습니까? (예/아니오) | 7단계 |
</workflow>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: `"결제 재시도 기능 계획 세워줘"`가 복잡해 보인다는 이유로 다섯 관점 토론을 시작함. -> 좋은 예: 적대적 선택 문구가 없는 일반 계획 요청은 이 스킬 밖으로 보냄.
- 나쁜 예: 3라운드 `DEFEND` 문장만 읽고 인용된 `path:line`을 확인하지 않은 채 생존 처리함. -> 좋은 예: 인용된 `path:line`을 직접 다시 열어 근거가 맞지 않으면 폐기함.
- 나쁜 예: `insight-bundle.md`를 쓴 같은 턴에 사용자 응답 없이 `.hyper/plans/<slug>.md`까지 바로 작성함. -> 좋은 예: `ledger.json`을 `awaiting-approval`로 두고 승인을 한 번 받은 뒤에만 계획을 작성함.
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
