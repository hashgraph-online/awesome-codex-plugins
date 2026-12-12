---
name: hyper-prd
description: "제품 요구사항 문서(PRD)를 작성하거나 목표와 인수 조건을 검토할 때 사용합니다. 구현 계획만 작성 요청에는 쓰지 않습니다."
compatibility: 저장소와 기존 문서 맥락을 읽으려면 파일 읽기와 검색이, `.hyper/prd/` 쓰기에는 쓰기 가능한 작업 디렉터리가 필요하다. 네트워크, 트래커, 하위 에이전트는 필요 없다. 선택 단계인 맥락 없는 독자 테스트는 하위 에이전트를 쓸 수 있을 때만 실행한다.
---

# Hyper PRD Skill

- **목적**: 웹, iOS, 안드로이드, 데스크톱 제품의 `prd.md` 하나를 쓰거나 고치거나 검토합니다. 문제, 목표와 지표, 범위, 검증 가능한 요구사항, 인수 시나리오, 플랫폼 블록, 가정, 열린 질문, 위험, 핸드오프 입력을 담습니다.
- **쓰지 않을 때**: 산출물이 사용자 흐름, 와이어프레임, 다이어그램, HTML 미리보기, 기술 설계, 태스크 분해, 구현 계획, 조사 보고서, README, 릴리스 노트일 때, 또는 이미 쓰인 PRD를 구현할 때.
- **입력**: 제품 아이디어, 기능 묶음, 앱 콘셉트, 또는 고치거나 검토할 기존 `prd.md`, 저장소와 붙여 준 맥락, 선택 모드(`--create`, `--update`, `--review`).
- **산출물**: `.hyper/prd/<slug>/prd.md`, `review` 모드에서는 파일을 고치지 않은 통과·실패 표, 막힘 질문이 남으면 `status: draft`와 그 보고.

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
문제, 목표와 지표, 범위, 검증 가능한 요구사항, 인수 시나리오, 플랫폼 블록, 가정, 열린 질문, 위험, 다음 단계 입력을 담은 `prd.md` 하나를 만듭니다.
</purpose>

<routing_rule>
먼저 요청한 결과물을 확인하고 작업 방식을 정한 뒤 수정합니다.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 문제, 목표와 지표, 범위, 검증 가능한 요구사항, 인수 시나리오, 플랫폼 블록, 가정, 열린 질문, 위험, 다음 단계 입력을 담은 `prd.md` 하나를 만듭니다. |
| Trigger | 제품 요구사항 문서(PRD)를 작성하거나 목표와 인수 조건을 검토할 때 적용합니다. |
| Scope | 플랫폼·규모 판정, 범위가 정해진 맥락 읽기, 질문 예산, 절 작성, 문장 안 표시, 저장 전 체크리스트, `.hyper/prd/<slug>/prd.md` 쓰기를 소유합니다. 흐름, 와이어프레임, 다이어그램, 미리보기, 기술 설계, 태스크 분해, 구현은 범위 밖입니다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 경로가 붙은 저장소 사실, 인용한 사용자 발화, 기존 문서, 측정한 수치. 출처가 없는 주장은 `[가정: …]`이나 `[확인 필요: …]`로 표시하고 사실로 쓰지 않습니다. |
| Tools | 파일 읽기와 검색, 디렉터리 목록, 읽기 전용 점검용 셸, `.hyper/prd/<slug>/prd.md` 쓰기용 파일 쓰기. 없는 기능은 이름을 밝히고 흉내 내지 않습니다. |
| Loop | 반복 없음. 인테이크 1회, 범위가 정해진 질문 1회, 작성 1회, 체크리스트 1회. 실패한 항목은 그 자리에서 고치고 다른 해석으로 재시도하지 않습니다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | `create`·`update`는 `prd.md` 저장과 체크리스트 통과입니다. `review`는 통과·실패 표 보고입니다. 막힘 질문이 남으면 문서를 `status: draft`로 두고 보고합니다. |
</instruction_contract>

<activation_examples>
적용 예: 기존 PRD 변경 없이 요구사항 검토

제외 예: 구현 계획만 작성
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
반복 없음. 인테이크 1회, 범위가 정해진 질문 1회, 작성 1회, 체크리스트 1회. 실패한 항목은 그 자리에서 고치고 다른 해석으로 재시도하지 않습니다.
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/intake-and-questions.ko.md](rules/intake-and-questions.ko.md)
- [rules/requirements-writing.ko.md](rules/requirements-writing.ko.md)
- [rules/validation.ko.md](rules/validation.ko.md)
- [references/prd-template.ko.md](references/prd-template.ko.md)

선택한 작업에 필요한 자료

- [web.ko.md](references/platforms/web.ko.md)
- [ios.ko.md](references/platforms/ios.ko.md)
- [android.ko.md](references/platforms/android.ko.md)
- [desktop.ko.md](references/platforms/desktop.ko.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 0입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 0 | 요청과 파일 | 기존 문서와 작업 방식을 확인합니다 → `mode` | 모드가 정해지고 기존 `prd.md`와 메타 블록·이력·핸드오프를 읽음 | 기존 PRD를 처음부터 다시 하면 결정이 사라지고 앞선 작업을 덮어씀 |
| 1 | `mode` | 플랫폼과 작업 규모를 정합니다 → `platform` | 둘 다 문서 머리에 한 줄 근거와 함께 기록 | 플랫폼과 규모가 체크리스트 로딩과 질문 예산을 정함 |
| 2 | `platform` | 파일로 확인할 사실을 정리합니다 → `context` | 맥락을 읽고 저장소에서 답할 수 있는 사실을 모두 확보 | 출처가 답하는 것을 물으면 질문 예산을 낭비함 |
| 3 | `context` | 한도 안에서 결정 사항을 묻습니다 → `questions` | 모든 질문에 답을 받았거나 권장안을 택해 가정으로 표시 | 끝없는 질문은 작업을 멈추고, 조용한 추측은 결정을 숨김 |
| 4 | `questions` | 요구사항을 인수 조건과 연결합니다 → `stories` | 모든 절이 템플릿 순서로 있고 모든 게이트 행에 결론이 있음 | 빈 절, `N/A`, 결론 없는 게이트 행은 문서를 쓸 수 없게 만듦 |
| 5 | `stories` | 저장한 내용을 검사합니다 → `validation` | 저장한 본문에서 모든 체크리스트 항목 통과 | 의도만 보고 통과시킨 체크리스트는 다음 단계가 물려받을 결함을 내보냄 |
| 6 | `validation` | 문서를 전달하거나 막힌 사유를 씁니다 → `handoff` | 파일 저장(또는 검토 표 보고)과 증거 보고 완료 | 보고되지 않은 draft나 빠진 증거는 완성된 PRD로 읽힘 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 무엇을 정하기 전에 `.hyper/prd/`를 확인하고 기존 문서의 메타 블록·이력·핸드오프를 읽었는가? (예/아니오) | 0단계 |
| 2 | 질문 전에 플랫폼과 규모 결정을 각각 한 줄 근거와 함께 기록했는가? (예/아니오) | 1단계 |
| 3 | 첫 질문 전에 저장소, 기존 문서, 붙여 준 맥락을 읽었는가? (예/아니오) | 2단계 |
| 4 | 모든 질문이 한 번에 하나이고 `S 1, M 3, L 5` 안이며 선택지 2∼5개와 권장안 하나를 가졌고, 답이 없는 질문은 가정이 되었는가? (예/아니오) | 3단계 |
| 5 | 모든 절이 템플릿 순서이고 적용되지 않는 절은 `N/A` 대신 지웠으며 `[M]`·`[M-조건]` 게이트 행이 모두 결론을 가졌는가? (예/아니오) | 4단계 |
| 6 | 저장한 본문에서 저장 전 체크리스트가 통과했고, 완료 증거(또는 `status: draft`와 그 막힘 질문)를 보고했는가? (예/아니오) | 5단계 |
</workflow>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: 요청에 나온 저장소를 열기 전에 "어떤 플랫폼인가요? 규모는요?"라고 묻기 -> 좋은 예: 저장소와 기존 문서를 먼저 읽고, 거기서 답할 수 없는 것만 묻기.
- 나쁜 예: 빠진 측정 시점을 그럴듯한 날짜로 채우기 -> 좋은 예: `[확인 필요: 측정 시점]`으로 표시하고 막히면 `status: draft`로 두기.
- 나쁜 예: 요구사항 안에 라이브러리 이름이나 `src/auth/session.ts`를 쓰기 -> 좋은 예: 관측 가능한 동작을 쓰고 이름을 강제하는 스토어·OS 규칙을 인용하기.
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
