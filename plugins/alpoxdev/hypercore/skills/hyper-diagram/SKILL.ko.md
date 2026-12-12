---
name: hyper-diagram
description: "구조, 흐름, 일정이나 의존 관계를 HTML과 JPG 다이어그램으로 만들 때 사용합니다. 숫자만 비교하는 차트 요청에는 쓰지 않습니다."
compatibility: bash 3.2+, jq, Chromium 계열 브라우저 실행 파일 하나(Playwright chrome-headless-shell, Chromium, Chrome, Edge, Brave)가 필요합니다. 그래프 타입은 elkjs 0.12.1이 필요하며 cdn.jsdelivr.net에서 한 번 받아 SHA-256을 확인한 뒤 ~/.cache/hyper-diagram(또는 HYPER_DIAGRAM_ELK)에 둡니다. 전달한 HTML은 오프라인에서 열립니다.
---

# Hyper Diagram

- **목적**: 설명, 저장소, 문서, Mermaid 소스, 요소 목록을 구조에 맞는 타입의 검사된 다이어그램으로 바꿔 단독 HTML과 2배 해상도 JPG로 전달하고, 요청하면 1쪽 벡터 PDF까지 만듭니다.
- **쓰지 않을 때**: 수치 데이터 차트, UI 화면·와이어프레임, 일러스트, 포스터, 슬라이드를 요청할 때, 렌더링한 파일 없이 채팅에 소스만 원할 때, 다이어그램이 여러 패널짜리 설명 페이지의 일부일 때.
- **입력**: 자료(사용자 표현, 저장소, 문서, 붙여 넣은 Mermaid, 목록), 선택 타입·형식(기본 `html,jpg`, 요청 시 `pdf`), 선택 테마, 출력 폴더(기본 `diagrams/`).
- **산출물**: `<out-dir>/<slug>.html`, `<slug>.jpg`, 요청 시 `<slug>.pdf`, 남겨 둔 `<slug>.diagram.json`, 경로·구조 요약·추정 요소·경고를 담은 한국어 마무리 보고.

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
요청한 구조를 정확하고 읽기 쉬운 다이어그램 파일로 전달합니다.
</purpose>

<routing_rule>
먼저 요청한 결과물을 확인하고 작업 방식을 정한 뒤 수정합니다.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 요청한 구조를 정확하고 읽기 쉬운 다이어그램 파일로 전달합니다. |
| Trigger | 구조, 흐름, 일정이나 의존 관계를 HTML과 JPG 다이어그램으로 만들 때 적용합니다. |
| Scope | 자료를 읽고 타입을 고르고 `<slug>.diagram.json`을 쓰고 `scripts/render-diagram.sh`를 실행하고 JPG를 보고 고쳐서 전달합니다. 제품 코드나 사용자 문서 수정은 범위 밖입니다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 모든 노드와 관계는 사용자의 말이나 읽은 파일에서 나옵니다. 추정한 요소는 `description`에 추정이라고 적습니다. |
| Tools | 파일 읽기·검색, 파일 쓰기, 렌더 스크립트용 셸, JPG 확인용 이미지 보기. 브라우저나 배치 엔진이 없으면 실행이 막히고, 가짜 이미지를 만드는 대신 그 사실을 보고합니다. |
| Loop | 한도가 있는 수정 반복: 렌더링, JSON 보고와 JPG 확인, spec 수정, 다시 렌더링. 수정은 최대 3회입니다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | 통과와 시각 확인을 마쳤을 때, 수정 3회를 다 쓰고 남은 결함을 보고했을 때, 또는 막혔을 때(종료 코드 3) spec을 남기고 해결 방법을 알렸을 때. |
</instruction_contract>

<activation_examples>
적용 예: 구조도 납품

제외 예: 숫자만 비교하는 차트
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
한도가 있는 수정 반복: 렌더링, JSON 보고와 JPG 확인, spec 수정, 다시 렌더링. 수정은 최대 3회입니다.
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/diagram-selection.ko.md](rules/diagram-selection.ko.md)
- [rules/render-and-verify.ko.md](rules/render-and-verify.ko.md)

선택한 작업에 필요한 자료

- [spec-format.md](references/spec-format.ko.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 0입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 0 | 요청과 파일 | 노드와 관계를 정리합니다 → `content` | 내용 목록 기록 | 목록 없이 그리면 요소가 빠지고 다른 질문에 답하게 됨 |
| 1 | `content` | 유형과 방향을 정합니다 → `layout` | 타입·방향·형식·테마·slug가 담긴 계획 확정 | 작성 중간에 타입을 바꾸면 spec을 처음부터 다시 써야 함 |
| 2 | `layout` | 그림 명세를 씁니다 → `spec` | spec이 디스크에 저장됨 | 렌더 스크립트는 spec만 읽으므로 채팅 내용만으로는 렌더링 불가 |
| 3 | `spec` | 요청한 파일을 만듭니다 → `render` | 종료 코드와 JSON 보고 확보 | 통과 여부를 짐작하면 기계가 이미 찾은 `errors`·`warnings`를 놓침 |
| 4 | `render` | JPG와 검사 결과를 봅니다 → `image` | `status: pass`와 확인한 JPG | 보지 않은 JPG는 검사가 못 보는 겹침, 잘린 글, 오해를 부르는 경로를 그대로 내보냄 |
| 5 | `image` | 입력과 표기를 대조합니다 → `delivery` | 경로·요약·추정·경고가 담긴 한국어 마무리 보고 | 대조 없이 마치면 추정 요소나 빠진 요소가 사실처럼 전달됨 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 시작 전에 출력 폴더에서 기존 spec이나 렌더 결과를 확인해 읽었는가? (예/아니오) | 0단계 |
| 2 | spec 필드를 쓰기 전에 내용 목록을 남겼고, 모든 노드와 관계가 자료로 이어지거나 추정 표시를 갖는가? (예/아니오) | 0단계 |
| 3 | 타입·방향·형식이 구조와 사용자 표현에 맞는가(기본 `html,jpg`, `pdf`는 요청 시만)? (예/아니오) | 1단계 |
| 4 | `scripts/render-diagram.sh`가 `status: pass`로 0을 반환했고 요청한 산출물이 모두 나왔으며 수정은 3회 이내였는가? (예/아니오) | 4단계 |
| 5 | 마무리 보고를 쓰기 전에 JPG를 열어 내용 목록과 대조해 다시 읽었는가? (예/아니오) | 5단계 |
</workflow>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: 빈자리를 채우려고 추측한 서비스 박스를 넣기 -> 좋은 예: 자료가 말한 요소만 그리고 빈 곳은 `description`에 추정 요소로 기록.
- 나쁜 예: `NODE_OVERLAP`을 없애려고 `spacing`을 올리거나 붐비는 노드를 삭제 -> 좋은 예: 라벨을 줄이거나 세부 내용을 `sub`로 옮겨 요소와 의미를 함께 지킴.
- 나쁜 예: 종료 코드만 보고 JPG를 열지 않은 채 전달 -> 좋은 예: 마무리 보고 전에 겹침, 잘린 글, 엉뚱한 간선 라벨을 JPG로 직접 확인.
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
