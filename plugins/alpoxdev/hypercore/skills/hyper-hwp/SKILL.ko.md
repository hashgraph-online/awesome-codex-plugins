---
name: hyper-hwp
description: "한글 HWP·HWPX 문서를 읽거나 서식을 채우고 변환 결과를 확인할 때 사용합니다. 스캔 이미지 문자 인식 요청에는 쓰지 않습니다."
compatibility: rhwp CLI v0.9.0 이상(Rust 바이너리, Python·Node·한글 설치 불필요)과 함께 제공되는 프로브를 돌릴 bash 3.2+가 필요합니다. PDF·SVG·PNG 렌더링에는 Skia 빌드와 한 번 내려받아 ~/.cache/rhwp/webfonts에 두는 한글 웹폰트가 필요합니다. 바이너리가 없거나 낮은 버전이면 전제 조건으로 보고하며 이 스킬이 임의로 설치하지 않습니다.
---

# Hyper HWP

- **목적**: 한글 HWP·HWPX 문서 하나를 rhwp CLI로 읽고, 고치고, 채우고, 짓고, 변환한 뒤 형식·쪽 수·바뀐 글자를 명령 출력으로 증명합니다.
- **쓰지 않을 때**: 입력이 PDF·DOCX·XLSX·PPTX·ODT·Markdown이거나, 스프레드시트 계산이나 스캔 쪽 문자 인식이거나, 한글 프로그램 자체를 조작하는 일일 때.
- **입력**: `.hwp`, `.hwpx`, HML 파일 경로 하나와 요청한 변경 내용·입력 칸 값·명세 내용, 선택 출력 경로.
- **산출물**: 원본을 건드리지 않은 새 문서 파일, `Result:` 줄 하나로 끝나는 한국어 채팅 답변, 여러 단계 작업이면 `.hyper/hwp/[슬러그]/report.md`.

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
한글 HWP·HWPX 문서 하나를 읽고, 검증하고, 고치거나 새로 만들어 검사를 통과한 파일을 남긴다.
</purpose>

<routing_rule>
먼저 요청한 결과물을 확인하고 작업 방식을 정한 뒤 수정합니다.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 한글 HWP·HWPX 문서 하나를 읽고, 검증하고, 고치거나 새로 만들어 검사를 통과한 파일을 남긴다. |
| Trigger | 한글 HWP·HWPX 문서를 읽거나 서식을 채우고 변환 결과를 확인할 때 적용합니다. |
| Scope | rhwp CLI로 확인하고, 내보내고, 고치고, 짓고, 변환한 뒤 검증한다. 한글 설치, 다른 라이브러리 설치, 쪽 이미지 문자 인식, 사용자의 서식 보관함 변경은 범위 밖이다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 문서에 대한 모든 단언은 JSON 출력을 인용하거나 기록한 명령에서 나온다. 쪽 수, 형식, 입력 칸 목록, 치환 개수, 왕복 차이가 그 대상이다. 명령 없이 한 문서 서술은 답이 아니다. |
| Tools | rhwp CLI와 함께 제공되는 프로브를 위한 셸, 확인을 위한 파일 읽기, 명세와 보고서 작성을 위한 파일 쓰기, 렌더링한 쪽을 보기 위한 이미지 열람. 바이너리가 없으면 설치가 아니라 전제 조건이다. |
| Loop | 요청당 수리 루프는 하나다. 왕복이나 검증에 실패한 수정은 같은 요청 안에서 최대 두 번 고쳐 본다. 세 번째 실패는 실패한 명령과 그 출력을 붙여 `blocked`로 끝낸다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | 산출물이 있고 검사가 통과하면 `done`이다. 그 밖에는 [rules/verification.ko.md](rules/verification.ko.md) §4의 `prerequisite_missing`, `awaiting_input`, `blocked`를 따른다. 커밋·푸시하지 않고 사용자의 원본 파일을 제자리에서 덮어쓰지 않는다. |
</instruction_contract>

<activation_examples>
적용 예: HWP 신청서의 정확한 항목만 치환

제외 예: 스캔 이미지 문자 인식
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
요청당 수리 루프는 하나다. 왕복이나 검증에 실패한 수정은 같은 요청 안에서 최대 두 번 고쳐 본다. 세 번째 실패는 실패한 명령과 그 출력을 붙여 `blocked`로 끝낸다.
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/rhwp-command-map.ko.md](rules/rhwp-command-map.ko.md)
- [rules/edit-safety.ko.md](rules/edit-safety.ko.md)
- [rules/gongmunseo.ko.md](rules/gongmunseo.ko.md)
- [rules/verification.ko.md](rules/verification.ko.md)

선택한 작업에 필요한 자료

- [research-2026-11-13.ko.md](references/research-2026-11-13.ko.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 1입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 1 | 요청과 파일 | 형식과 쪽 수를 확인합니다 → `format` | 형식과 쪽 수가 기록되고, 예상 밖 HWP3·HWPX는 그 쓰기 규칙([rules/edit-safety.ko.md](rules/edit-safety.ko.md) §2)으로 처리됨 | 형식마다 쓰기 규칙이 다르고, 배포용·암호 파일은 무엇을 쓸 수 있는지를 바꿈 |
| 2 | `format` | 원문을 찾아 인용합니다 → `match` | 원문 문자열이 인용되었거나, `matchCount: 0`을 "문서에 없음"으로 보고함 | 비슷한 말을 짐작하면 사용자가 말하지 않은 글자를 고침 |
| 3 | `match` | 최소 편집을 고릅니다 → `operation` | 조작과 그것이 가장 작은 이유가 기록됨 | 한 줄을 바꾸려고 문서를 다시 지으면 스타일·표·각주를 잃음 |
| 4 | `operation` | 별도 파일에 씁니다 → `copy` | 출력 경로가 정해지고 원본이 그대로이며 외부 파일 검사가 깨끗함 | `-o`가 없으면 도구가 원본 옆에 `_replaced`·`_filled`를 써서 결과를 놓치기 쉬움 |
| 5 | `copy` | 다시 읽어 변환 전후를 대조합니다 → `roundtrip` | 새 문자열이 있고 옛 문자열이 없으며 게이트 단어가 `[PASS]`임 | `[FORMAT_SKIP]`도 종료 0이고, 재확인 없는 `replacedCount`는 무언가가 일치했다는 것만 증명함 |
| 6 | `roundtrip` | 종료 상태 하나를 보고합니다 → `result` | 한국어 답변이나 보고서가 `Result:` 줄 하나로 끝남 | 만족하지 못한 요청을 완료로 보고하는 것이 이 스킬이 막으려는 실패임 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 디스크의 기존 보고서·출력을 먼저 확인했고, 수정 전에 `format`·`pageCount`·배포용·암호 여부를 기록했는가? (예/아니오) | 1단계 |
| 2 | 바꿀 원문 문자열을 정확히 인용했고, 고른 조작이 요청을 만족하는 가장 작은 조작인가? (예/아니오) | 2단계 |
| 3 | 출력이 명시한 `-o` 경로로 갔고 원본이 바이트 그대로이며, 외부 파일은 §4 검사를 먼저 통과했는가? (예/아니오) | 4단계 |
| 4 | 수정 JSON, `export-text` 재확인, `[PASS]` 게이트 단어가 모두 변경을 확인한 뒤에 보고하는가? (예/아니오) | 5단계 |
| 5 | 답변에 만든 형식과 쪽 수가 있고 전후 문자열을 인용했으며 `Result:` 줄 하나로 끝나는가? (예/아니오) | 6단계 |
</workflow>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: 출력 경로를 넘기지 않아 원본을 제자리에서 고침 -> 좋은 예: `-o`를 명시해 새 파일에 쓰고 원본을 바이트 그대로 두며 답변에 출력 경로를 밝힘.
- 나쁜 예: 문서가 "한글에서 잘 열린다"고 단언 -> 좋은 예: 이 환경에 한글 앱이 없으므로 `info`, 왕복 `[PASS]`, `verify`가 증명한 것만 단언.
- 나쁜 예: HWP5로 다시 쓰인 HWP3 파일을 형식이 보존된 것처럼 제시 -> 좋은 예: HWP3에서 HWP5로 바뀐다는 사실을 수정 전에 밝힘.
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
