---
name: hyper-data
description: "CSV, JSON, Parquet이나 내보낸 데이터에서 합계, 추세, 품질을 계산할 때 사용합니다. 데이터베이스 구조 설계 요청에는 쓰지 않습니다."
compatibility: bundled 프로브를 실행할 셸(bash 3.2+, jq), 데이터셋 읽기 권한, 그리고 쓸 수 있는 엔진 하나가 필요합니다. duckdb나 polars가 설치된 Python 3 인터프리터, duckdb CLI, 작은 정확한 파일이면 표준 라이브러리로 충분합니다. 없는 엔진은 전제 조건으로 보고하며 이 스킬이 설치하지 않습니다. 차트에는 matplotlib이 필요합니다.
---

# Hyper Data

- **목적**: 데이터셋 질문 하나를 계산되고 다시 실행할 수 있는 답으로 바꾸고 `.hyper/data/[slug]/report.md`에 숫자를 먼저, 이어서 질의, 집계 단위, 필터, 행 수, 소요 시간, 입력 다이제스트를 담아 저장합니다.
- **쓰지 않을 때**: 산출물이 스키마·마이그레이션·쿼리 튜닝·인덱스 작업, GA4 등 분석 제품의 속성 보고서, 대시보드나 정기 보고서 레이아웃, 모델 학습·예측, 질문 없는 차트, 직접 읽어야 하는 스프레드시트일 때.
- **입력**: 데이터셋에 무엇이 들어 있는지 또는 값들이 어떻게 관계되는지에 대한 질문 하나, 데이터셋 경로나 접속 정보, 선택 사항인 차트 요청·언어·깊이 제약.
- **산출물**: 채팅 답변과 네 가지 종료 상태 중 하나를 쓰는 `Result:` 줄 하나로 끝나는 한국어 `.hyper/data/[slug]/report.md`.

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
데이터셋 질문 하나에 계산되고 다시 실행 가능한 답과 저장된 보고서를 냅니다.
</purpose>

<routing_rule>
먼저 요청한 결과물을 확인하고 작업 방식을 정한 뒤 수정합니다.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 데이터셋 질문 하나에 계산되고 다시 실행 가능한 답과 저장된 보고서를 냅니다. |
| Trigger | CSV, JSON, Parquet이나 내보낸 데이터에서 합계, 추세, 품질을 계산할 때 적용합니다. |
| Scope | 엔진을 확인하고, 입력 스키마를 살피고, 계산 위치를 정하고, 질의를 실행하고, 답을 검증하고, `.hyper/data/[slug]/report.md`를 씁니다. 패키지 설치, 원본 데이터셋 변경, 대시보드 제작은 범위 밖입니다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 답은 이름 붙인 입력에 실제로 실행한 질의에서 나옵니다. 행 수, 소요 시간, 입력 다이제스트를 함께 기록합니다. 질의가 없는 숫자는 답이 아닙니다. |
| Tools | bundled 프로브와 엔진을 실행할 셸, 살펴보기 위한 파일 읽기, 보고서를 쓰는 파일 쓰기, 차트를 요청받았을 때 이미지 보기. 없는 엔진은 전제 조건이며 설치가 아닙니다. |
| Loop | 질문 하나에 수정 반복 한 번. 질의가 오류를 내거나 교차 검증이 어긋나면 같은 질문 안에서 최대 두 번 다시 씁니다. 그 뒤에도 실패하면 실패한 질의와 오류를 담아 `blocked`로 보고합니다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | 답과 질의와 근거가 보고서에 있으면 `answered`. 그 밖에는 [rules/query-evidence.ko.md](rules/query-evidence.ko.md) §4에 따라 `prerequisite_missing`, `awaiting_input`, `blocked`입니다. 이 스킬은 커밋하거나 푸시하지 않습니다. |
</instruction_contract>

<activation_examples>
적용 예: CSV, JSON, Parquet이나 내보낸 데이터에서 합계, 추세, 품질을 계산할 때

제외 예: 데이터베이스 구조 설계
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
질문 하나에 수정 반복 한 번. 질의가 오류를 내거나 교차 검증이 어긋나면 같은 질문 안에서 최대 두 번 다시 씁니다. 그 뒤에도 실패하면 실패한 질의와 오류를 담아 `blocked`로 보고합니다.
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/engine-selection.ko.md](rules/engine-selection.ko.md)
- [rules/placement.ko.md](rules/placement.ko.md)
- [rules/query-evidence.ko.md](rules/query-evidence.ko.md)
- [rules/charts.ko.md](rules/charts.ko.md)

선택한 작업에 필요한 자료

- [polars-api.ko.md](references/polars-api.ko.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 0입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 0 | 요청과 파일 | 집계 단위와 조건을 정합니다 → `question` | 질문 줄 기록 | 집계 단위나 필터를 밝히지 않으면 틀린 숫자가 맞는 답으로 보고됨 |
| 1 | `question` | 계산 도구를 확인합니다 → `engine` | 엔진 줄 기록 | 설치되지 않은 엔진을 import하면 데이터 질문이 설치 시도로 바뀜 |
| 2 | `engine` | 행과 빈 값, 중복을 확인합니다 → `profile` | 입력 프로필 기록 | 알 수 없는 null과 중복이 집계 단위를 조용히 바꿈 |
| 3 | `profile` | 메모리 적재 여부를 정합니다 → `placement` | 계산 위치 결정 기록 | 가용 메모리보다 큰 작업 집합을 적재하면 스왑에 걸려 끝나지 않음 |
| 4 | `placement` | 질의를 실행하고 시간을 잽니다 → `query` | 질의와 결과 확보 | 질의가 없는 숫자는 다시 돌릴 수도 검증할 수도 없음 |
| 5 | `query` | 주요 수치를 별도로 검산합니다 → `crosscheck` | 검증된 답 또는 없을 수밖에 없는 이유 기록 | 한 경로만으로는 산술만 맞고 집계 단위와 필터는 틀릴 수 있음 |
| 6 | `crosscheck` | 답을 맨 앞에 적고 저장합니다 → `report` | 보고서 저장 및 `Result:` 줄 출력 | 채팅만의 답은 사라지고 검증할 수 없음 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 다시 계산하기 전에 `.hyper/data/`에서 이 질문의 기존 보고서를 확인했는가? (예/아니오) | 0단계 |
| 2 | 질문 줄에 지표·집계 단위·모집단·필터가 하나씩 있고, 엔진 줄이 프로브 출력과 맞거나 엔진 부재 시 `prerequisite_missing`으로 끝났는가? (예/아니오) | 1단계 |
| 3 | 계산 위치를 고르기 전에 입력의 크기, 컬럼, null·중복 형태를 살폈는가? (예/아니오) | 2단계 |
| 4 | 보고서의 질의가 원문 그대로이고, 행 수·소요 시간·입력 다이제스트와 교차 검증(또는 없을 수밖에 없는 이유)이 함께 있는가? (예/아니오) | 5단계 |
| 5 | 보고서가 답을 먼저 쓰고 네 가지 종료 상태 중 하나를 쓰는 `Result:` 줄 하나로 끝나며, 요청하지 않은 차트나 커밋이 없는가? (예/아니오) | 6단계 |
</workflow>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: 가용 메모리보다 큰 데이터셋을 메모리에 적재하거나 이미 스왑을 일으킨 적재를 다시 시도 -> 좋은 예: 가용 메모리의 약 25% 이내에서만 적재하거나 파일을 원위치에서 질의하거나 스트리밍.
- 나쁜 예: 실행을 위해 패키지를 설치하거나 엔진을 내려받거나 인터프리터를 바꿈 -> 좋은 예: 없는 엔진과 설치 명령을 담아 `prerequisite_missing`으로 보고.
- 나쁜 예: `.xlsx`/`.xls` 파일을 직접 읽음 -> 좋은 예: CSV나 Parquet으로 먼저 내보내고 그렇게 했다고 알림.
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
