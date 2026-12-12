---
name: hyper-docx
description: "Word 문서(.docx)를 만들거나 읽고 수정 이력과 페이지 배치를 확인할 때 사용합니다. PDF 전용 변환 요청에는 쓰지 않습니다."
compatibility: build, inspect, verify, 변경, 댓글 작업에는 Python 3.8 이상과 표준 라이브러리만 필요합니다. 화면 증거에는 Chromium 계열 헤드리스 브라우저(렌더한 HTML을 PDF로 인쇄)나 LibreOffice(docx를 PDF로 변환) 중 하나가 필요하고, `doctor`가 어느 쪽이 있는지 보고하며 이 스킬은 설치하지 않습니다.
---

# Hyper DOCX

- **목적**: 워드 프로세서가 복구 없이 여는 `.docx` 한 건을 만들거나 고치고, 그 파일에 대한 모든 주장을 검증 보고나 렌더한 쪽으로 뒷받침합니다.
- **쓰지 않을 때**: 산출물이 슬라이드 덱, 스프레드시트, PDF 자체, 한글·Google Docs 파일이거나 파일이 되지 않는 산문일 때.
- **입력**: 새 문서의 내용과 대상 경로, 또는 기존 `.docx`와 원하는 변경. 선택으로 페이지 프리셋, 글꼴, 여백, 증거 렌더 필요 여부.
- **산출물**: 요청한 경로의 `.docx`, 그 검증 보고, 배치가 문제될 때의 쪽 이미지나 PDF, 돌리지 못한 검사를 모두 적은 한국어 요약.

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
워드 문서 한 건을 만들거나 바꾸고, 그것이 열리고 읽히고 스펙대로 배치된다는 것을 증명합니다.
</purpose>

<routing_rule>
먼저 요청한 결과물을 확인하고 작업 방식을 정한 뒤 수정합니다.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 워드 문서 한 건을 만들거나 바꾸고, 그것이 열리고 읽히고 스펙대로 배치된다는 것을 증명합니다. |
| Trigger | Word 문서(.docx)를 만들거나 읽고 수정 이력과 페이지 배치를 확인할 때 적용합니다. |
| Scope | 스펙에서 만들기, 읽기, 검증, 증거 렌더, 추적 변경 적용·해제, 댓글 추가, 텍스트 교체를 변경으로 남기기가 포함됩니다. 오피스 제품 설치, 다른 문서 형식으로의 주 출력 변환, 게시는 범위 밖입니다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 파일에 대한 모든 주장은 그 바이트에서 나옵니다. inspect 보고, verify 보고, 렌더한 쪽, 텍스트 추출이 그것입니다. 기억한 배치는 증거가 아닙니다. |
| Tools | 모든 작업에 `assets/tools/hyper_docx.py`를 쓰고, 지금 기계가 무엇을 돌릴 수 있는지 알려면 `doctor`를 먼저 실행합니다. |
| Loop | 문서당 수리 반복은 한 번입니다. 검증 실패나 읽히지 않는 파일은 고칠 기회가 최대 두 번이고, 그 뒤에는 실패한 검사와 세부를 담아 `blocked`로 보고합니다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | 파일이 있고 검증이 통과하고 증거가 기록되면 `delivered`입니다. 아니면 `prerequisite_missing`, `awaiting_input`, `blocked`입니다. 이 스킬은 커밋이나 푸시를 하지 않습니다. |
</instruction_contract>

<activation_examples>
적용 예: Word 표가 다음 쪽으로 넘어가는지 확인

제외 예: PDF 전용 변환
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
문서당 수리 반복은 한 번입니다. 검증 실패나 읽히지 않는 파일은 고칠 기회가 최대 두 번이고, 그 뒤에는 실패한 검사와 세부를 담아 `blocked`로 보고합니다.
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/document-model.ko.md](rules/document-model.ko.md)
- [rules/korean-document.ko.md](rules/korean-document.ko.md)
- [rules/review-workflow.ko.md](rules/review-workflow.ko.md)
- [rules/runtime-and-verification.ko.md](rules/runtime-and-verification.ko.md)

선택한 작업에 필요한 자료

- [ooxml-elements.ko.md](references/ooxml-elements.ko.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 1입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 1 | 요청과 파일 | 경로와 편집 방식을 정합니다 → `scope` | 경로·형식·언어·프리셋·신규/편집 기록 | 읽지 않고 쓰면 사용자가 지키려던 파일을 덮어씀 |
| 2 | `scope` | `doctor`를 실행합니다 → `doctor` | 인터프리터, 헤드리스 브라우저, LibreOffice, 거기서 도출한 능력을 담은 JSON 객체 하나 | 프로브 없는 능력 주장은 렌더 단계에서 실패함 |
| 3 | `doctor` | 기존 구성 요소를 읽거나 명세를 씁니다 → `source` | 구조 JSON 또는 작성된 스펙 확보 | 주변 산문으로 추측하면 스타일·직접 서식·기하를 잘못 읽음 |
| 4 | `source` | 생성하거나 지정한 부분을 고칩니다 → `document` | `out.docx`가 있고 스펙이 그 옆에 있음 | 스펙이나 같은 수치가 없으면 기하 검사를 다시 돌릴 수 없음 |
| 5 | `document` | 명세로 `verify`를 실행합니다 → `verify` | `result: pass`, 모든 검사가 `pass`이거나 정직한 `skipped` | 빨간 검사는 워드가 복구를 제안하는 파일임 |
| 6 | `verify` | 바뀐 쪽을 렌더링합니다 → `layout` | 쪽 이미지나 PDF 기록, 또는 빠진 능력 명시 | 구조 통과만으로는 겉모습을 보장하지 않음 |
| 7 | `layout` | 다른 프로그램에서 엽니다 → `reader` | 같은 텍스트가 보이고 복구 요청이나 오류 없음 | 리더 하나가 자기 자신과 일치하는 것은 독립 증거가 아님 |
| 8 | `reader` | 파일과 한계를 보고합니다 → `delivery` | 확인하지 못한 항목을 모두 적은 요약 전달 | 조용한 공백은 사용자에게 통과로 읽힘 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 빌드 전에 기존 파일을 읽고 경로·형식·언어·프리셋·신규/편집을 기록했는가? (예/아니오) | 1단계 |
| 2 | `doctor`를 돌렸고 보고가 의존하는 능력이 모두 `yes`이거나 빠진 것으로 명시됐는가? (예/아니오) | 2단계 |
| 3 | `verify`가 `pass`이고 `skipped` 검사를 통과 주장 안에 숨기지 않았으며, 기하 검사용 스펙이나 같은 수치가 있는가? (예/아니오) | 5단계 |
| 4 | 모든 배치 주장에 렌더한 쪽이나 PDF가 붙었거나 "구조만 확인"으로 표기했는가? (예/아니오) | 6단계 |
| 5 | 두 번째 리더가 파일을 열었고, 한국어 요약이 확인하지 못한 항목을 모두 지목했는가? (예/아니오) | 7단계 |
</workflow>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: `verify` 실행이나 렌더한 쪽 없이 파일이 열린다거나 배치가 맞는다고 주장 -> 좋은 예: 전달하는 모든 파일에 `verify`를 돌리고, 배치가 문제될 때는 `render --pdf`와 쪽 이미지를 붙임.
- 나쁜 예: 바이너리 `.docx`를 텍스트로 고치거나, 나머지 파트를 바이트 그대로 두지 않고 한 파트만 다시 씀 -> 좋은 예: `docxlib`으로 파트 트리를 고치고 바뀐 파트만 dirty로 표시해 나머지 파트를 바이트 그대로 둠.
- 나쁜 예: 검증이 `fail`인 파일을 전달하거나 `skipped` 검사를 통과 주장에 섞음 -> 좋은 예: 실패한 검사를 고치거나, 그 검사와 세부를 그대로 담아 `blocked`로 전달.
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
