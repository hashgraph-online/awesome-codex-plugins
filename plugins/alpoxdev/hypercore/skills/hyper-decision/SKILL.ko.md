---
name: hyper-decision
description: "선택지, 확률, 점수나 좌표를 반환하는 판정 API를 설계하거나 검토할 때 사용합니다. 일반 대화문 생성 요청에는 쓰지 않습니다."
compatibility: "오프라인 요청 검사기를 돌릴 때만 bash 3.2 이상과 jq가 있으면 됩니다. 네트워크와 제공자 API 키는 승인된 실호출이나 문서 갱신에만 필요합니다. 스크립트 없이 파일 기반 런타임에서도 동작합니다."
---

# Hyper Decision

- **목적**: 다섯 질문 적합성 관문을 먼저 돌려 타입 질문, 호출 코드, 요청 템플릿, 평가 계획, 라벨 전용 LLM 호출 감사, 경로 설정 산출물을 오프라인 검증과 함께 만듭니다.
- **쓰지 않을 때**: 산문·코드 생성, 코딩 에이전트 뒷단 모델 교체, 분류기 학습·파인튜닝, 모더레이션 정책 문서 작성, 모델 호출 없는 일반 규칙 코드 작성 요청일 때.
- **입력**: 판단 문제 또는 대상 저장소, 선택적 공급자·경로 선호, 저장 경로(기본값 `.hyper/decision/<topic>/`).
- **산출물**: 적합성 판정과 `scripts/check-decision-request.sh`로 검증한 모드 산출물 및 한국어 요약 보고.

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
요청 모양에 맞는 decision API 산출물을 만들거나 결정 모델 부적합 사유와 대안을 제시합니다.
</purpose>

<routing_rule>
먼저 요청한 결과물을 확인하고 작업 방식을 정한 뒤 수정합니다.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 요청 모양에 맞는 decision API 산출물을 만들거나 결정 모델 부적합 사유와 대안을 제시합니다. |
| Trigger | 선택지, 확률, 점수나 좌표를 반환하는 판정 API를 설계하거나 검토할 때 적용합니다. |
| Scope | 지정 경로나 `.hyper/decision/<topic>/` 아래 산출물과 보고만 맡습니다. 감사 대상 트리와 저장소 게이트는 수정하지 않으며 모드 안에서 호스팅 API를 호출하지 않습니다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 경로·별칭·한도·엔드포인트·가격은 날짜 있는 스냅샷을, 요청 형태는 `scripts/check-decision-request.sh` 종료 코드를 근거로 삼습니다. |
| Tools | 파일 읽기·쓰기와 오프라인 검사기용 bash + jq입니다. 네트워크와 API 키는 승인된 실호출·문서 갱신에만 쓰며 키 값은 읽지도 출력·저장하지도 않습니다. |
| Loop | 열린 루프 없음. 요청 하나에 산출물 하나이며, 검사기 오류 시 지목된 필드를 고쳐 최대 두 번까지만 재실행합니다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | 산출물 생성과 검증 통과 시 종료하며, `code`·`llm` 판정·미검증 경로 계약·필수 입력 누락·미승인 실호출에서는 즉시 이유와 대안을 밝히고 멈춥니다(`hybrid`·`decompose`는 분할 설계 후 결정 파트만 진행). |
</instruction_contract>

<activation_examples>
적용 예: 판정 API 설계

제외 예: 일반 대화문 생성
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
열린 루프 없음. 요청 하나에 산출물 하나이며, 검사기 오류 시 지목된 필드를 고쳐 최대 두 번까지만 재실행합니다.
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/modes-and-routing.ko.md](rules/modes-and-routing.ko.md)
- [rules/safety-and-boundaries.ko.md](rules/safety-and-boundaries.ko.md)

선택한 작업에 필요한 자료

- [mode-procedures.ko.md](references/mode-procedures.ko.md)
- [question-design.ko.md](references/question-design.ko.md)
- [patterns.ko.md](references/patterns.ko.md)
- [providers.ko.md](references/providers.ko.md)
- [jev-platform.ko.md](references/official/jev-platform.ko.md)
- [openai-decisions.ko.md](references/official/openai-decisions.ko.md)
- [decision-providers.ko.md](references/official/decision-providers.ko.md)
- [eval-and-audit.ko.md](references/eval-and-audit.ko.md)
- [ecosystem.ko.md](references/ecosystem.ko.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 0입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 0 | 요청과 파일 | 요청한 산출물을 정합니다 → `mode` | 산출물 모양 기준 모드 확정 및 기존 파일 확인 | 키워드만 보고 모드를 고르면 엉뚱한 산출물을 만들거나 기존 파일을 덮어씀 |
| 1 | `mode` | 판정 방식이 맞는지 봅니다 → `fit` | 판정(`decision`, `decompose`, `code`, `llm`, `hybrid`) 기록, `code`·`llm`은 즉시 정지 | 규칙 코드나 텍스트 생성 문제를 결정 모델로 짜면 불필요한 호출이 생김 |
| 2 | `fit` | 경로와 응답 형식을 정합니다 → `route` | 경로, 방언(`systemone`, `openai`, `aisdk`, `bai`), 확률 반환 여부와 출처 기록 | 방언 혼동이나 에뮬레이션 확률 오인은 첫 호출 거부와 오판정을 유발함 |
| 3 | `route` | 기준과 호출부를 씁니다 → `artifacts` | 지정 경로 또는 `.hyper/decision/<topic>/` 아래 산출물 저장 | 저신뢰·무분포 검토 경로가 빠지면 불확실한 판단이 자동 실행됨 |
| 4 | `artifacts` | 요청을 오프라인에서 검증합니다 → `offline` | 검사기 종료 코드 0 확인(bash/jq 부재 시 수동 점검 기록) | 실호출 전에 방언별 필드 오류(`noul` 대 `predicate` 대 `boolean`)를 잡음 |
| 5 | `offline` | 승인이 필요한 작업을 분리합니다 → `consent` | API 키 읽기·출력 없이 사용자 확인 항목 정리 | 미승인 과금, 키 노출, 개인 데이터 유출을 차단함 |
| 6 | `consent` | 보고와 파일을 대조합니다 → `report` | 보고 내용이 디스크 산출물과 일치하고 감사 대상 코드가 무변경 | 실서비스 연결 전 감사 가능한 결정 계약을 남김 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 생성 전에 적합성 관문을 실행해 `code`·`llm`은 멈추고 `decompose`·`hybrid`는 먼저 분할했는가? (예/아니오) | 1단계 |
| 2 | 날짜 있는 `references/official/` 스냅샷을 읽고 가격·한도 및 중복 엔드포인트·모델 ID를 산문·코드에 넣지 않았는가? (예/아니오) | 2단계 |
| 3 | 호출 코드가 응답 형태를 검증하고 `confidence`가 아닌 선택지 확률로 분기하며 저신뢰·무확률 결과를 사람 검토로 보내는가? (예/아니오) | 3단계 |
| 4 | `check-decision-request.sh`가 해당 방언에서 최대 두 번 수정 안에 종료 코드 0을 냈는가? (예/아니오) | 4단계 |
| 5 | API 키를 읽거나 출력하지 않았고 동의 없는 실호출·감사 대상 트리 수정·다른 스킬 언급이 0건인가? (예/아니오) | 5단계 |
</workflow>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: 기억만으로 `systemone` 요청에 `predicate` 타입 기재 -> 좋은 예: 방언별 타입(`noul` / `predicate` / `boolean`)을 맞추고 `check-decision-request.sh` 종료 코드 0 확인.
- 나쁜 예: 확률 분포가 없는 에뮬레이션 경로에 `prob > 0.8` 임계값 연결 -> 좋은 예: 분포 미반환을 명시하고 사람 검토 경로나 네이티브 결정 경로로 설계.
- 나쁜 예: 코드 곳곳에 모델 ID와 가격을 반복 작성 -> 좋은 예: 파일 상단 상수 하나에만 스냅샷 날짜·출처·실호출 전 재확인 주석과 함께 선언.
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
