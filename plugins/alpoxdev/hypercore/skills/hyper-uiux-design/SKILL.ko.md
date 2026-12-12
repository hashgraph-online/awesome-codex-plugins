---
name: hyper-uiux-design
description: "구현 전 화면 시안 이미지와 일치하는 독립 HTML을 함께 만들 때 사용합니다. 운영 화면 코드 구현 요청에는 쓰지 않습니다."
compatibility: "`.hyper/uiux-design/` 파일 읽기·쓰기가 필요하고, 이미지는 런타임이 노출한 이미지 도구로 `../hyper-imagegen/SKILL.md`를 거쳐 렌더링하며, HTML 비교는 가용 브라우저를 쓰고 없으면 건너뜀으로 보고합니다. 도구 설치, 레퍼런스 사이트 로그인, API 키 사용은 하지 않습니다."
---

# Hyper UIUX Design

- **목적**: 구현 전에 1∼6 개 앱·웹 화면의 토큰을 정하고 공개 UI 패턴을 추상화해 시안 이미지와 일치하는 독립 HTML 화면 및 인계 메모를 만듭니다.
- **쓰지 않을 때**: 제품 화면이 아닌 이미지 1장, 기존 코드 리스타일·슬롭 감사, 운영 React·네이티브 코드 구현, 대량 화면 수집, PRD·텍스트 와이어프레임 요청일 때.
- **입력**: 화면·흐름 요청, 플랫폼(`mobile`, `tablet`, `web`), 테마(`light`, `dark`, `both`), 선택 `DESIGN.md` 또는 사용자 제공 레퍼런스.
- **산출물**: 시안 이미지, 독립 `.hyper/uiux-design/<slug>/html/*.html` 파일, `Result:` 한 줄로 끝나는 한국어 `.hyper/uiux-design/<slug>/mockup-notes.md`.

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
요청한 화면의 승인된 시안 이미지, 시안과 일치하는 독립 HTML 화면, 구현자용 패턴 근거·인계 메모를 전달합니다.
</purpose>

<routing_rule>
먼저 요청한 결과물을 확인하고 작업 방식을 정한 뒤 수정합니다.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 요청한 화면의 승인된 시안 이미지, 시안과 일치하는 독립 HTML 화면, 구현자용 패턴 근거·인계 메모를 전달합니다. |
| Trigger | 구현 전 화면 시안 이미지와 일치하는 독립 HTML을 함께 만들 때 적용합니다. |
| Scope | 화면·플랫폼·테마 확정, 토큰 결정, 공개 레퍼런스 기록, 패턴 요약, 완성 콘텐츠·브리프 작성, `hyper-imagegen` 렌더링, 최대 3 회 브리프 검토·재생성, 최대 3 회 HTML 대조, `.hyper/uiux-design/<slug>/mockup-notes.md` 작성. 프로젝트 소스 파일은 수정하지 않습니다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 레퍼런스마다 URL·읽은 날짜·비로그인 공개 범위를 기록하고([rules/reference-use.ko.md](rules/reference-use.ko.md)), 이미지 검토는 `seen`·`computed`·`not checkable in an image`([rules/mockup-is-evidence.ko.md](rules/mockup-is-evidence.ko.md)), HTML 밴드는 `match`·`differs`·`not checkable`([references/html-match.ko.md](references/html-match.ko.md))로 표기합니다. |
| Tools | 파일 읽기·쓰기, 가용 공개 웹 읽기, 기본 모델을 쓰는 `hyper-imagegen`, 가용 브라우저 스크린샷 기능을 사용합니다. |
| Loop | 화면·테마당 브리프 최대 3 개(회차마다 1 가지만 수정·불변 조건 재기재), HTML 화면당 밴드 순서대로 브라우저 비교 최대 3 회입니다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | `approved`, `awaiting_approval`, `briefs_saved`, `awaiting_input`, `blocked` 중 하나로 종료하며 운영 코드 작성·커밋·푸시는 하지 않습니다. |
</instruction_contract>

<activation_examples>
적용 예: 화면 시안과 일치하는 HTML 작성

제외 예: 운영 화면 코드 구현
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
화면·테마당 브리프 최대 3 개(회차마다 1 가지만 수정·불변 조건 재기재), HTML 화면당 밴드 순서대로 브라우저 비교 최대 3 회입니다.
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/reference-use.ko.md](rules/reference-use.ko.md)
- [rules/mockup-workflow.ko.md](rules/mockup-workflow.ko.md)
- [rules/mockup-is-evidence.ko.md](rules/mockup-is-evidence.ko.md)

선택한 작업에 필요한 자료

- [review-checklist.ko.md](references/review-checklist.ko.md)
- [reference-sites.ko.md](references/reference-sites.ko.md)
- [visual-quality-recipe.ko.md](references/visual-quality-recipe.ko.md)
- [mockup-brief.ko.md](references/mockup-brief.ko.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 0입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 0 | 요청과 파일 | 화면과 플랫폼을 정합니다 → `scope` | 범위 한 줄 기록 완료 | 잘못된 뷰포트·테마·슬러그 충돌을 막음 |
| 1 | `scope` | 디자인 값을 확정합니다 → `tokens` | 출처가 붙은 토큰 표 기록 | 모든 시안과 HTML이 동일한 시각 체계를 공유하게 함 |
| 2 | `tokens` | 공개 사례를 기록합니다 → `references` | 출처 기록과 패턴 요약 완료 | 특정 앱 복제 없이 검증된 화면 위계를 확보함 |
| 3 | `references` | 화면별 내용을 확정합니다 → `briefs` | 콘텐츠 시트 및 불변 브리프 완성 | 문구 없이 브리프를 쓰면 막대형 와이어프레임이 나옴 |
| 4 | `briefs` | 이미지를 만들거나 도구 제약을 기록합니다 → `images` | 통과 시안 확보 또는 `briefs_saved` / `blocked` | 미검토 시안은 깨진 한글·낮은 밀도·누락 상태를 남김 |
| 5 | `images` | HTML을 아홉 구역으로 나눠 대조합니다 → `html` | HTML 파일과 9개 밴드 일치 표 기록 | 그림이 아니라 실제로 열리고 크기가 반응하는 마크업을 증명함 |
| 6 | `html` | 승인 여부를 기록합니다 → `approval` | 유효한 `Result:` 줄로 끝나는 메모 저장 | 시안 근거와 실제 운영 코드 계약을 명확히 분리함 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 첫 브리프 전에 출처가 있는 토큰을 정했고 로그인·대량 수집 없이 공개 레퍼런스만 읽었는가? (예/아니오) | 1단계 |
| 2 | 브리프 전에 앞뒤가 맞는 완성 문구·숫자를 모두 적었고 막대 자리표시자나 타사 브랜드명을 넣지 않았는가? (예/아니오) | 3단계 |
| 3 | 모든 이미지에 검토 체크리스트 표, 토큰 계산 대비, 글자 단위 `정확 n/m`, 브리프 3회 이하 상한을 지켰는가? (예/아니오) | 4단계 |
| 4 | 모든 HTML이 외부 네트워크·시안 이미지 없이 실제 텍스트·인라인 SVG로 열리며 9개 밴드 일치 표(3회 이하 또는 건너뜀 사유)가 있는가? (예/아니오) | 5단계 |
| 5 | `.hyper/uiux-design/<slug>/mockup-notes.md`가 유효한 `Result:` 한 줄로 끝나고 프로젝트 소스 파일을 건드리지 않았는가? (예/아니오) | 6단계 |
</workflow>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: 한글 깨짐을 피하려고 라벨 수를 줄이거나 글자 자리에 막대 도형을 둔 브리프 작성 -> 좋은 예: 화면의 모든 실제 문구·금액·날짜를 콘텐츠 시트에 먼저 완성하고 렌더 후 `정확 n/m`을 기록.
- 나쁜 예: 시안 이미지를 HTML의 배경이나 숨은 `<img>`로 깔고 그 위에 텍스트 배치 -> 좋은 예: 시안 이미지를 넣지 않고 토큰 블록, 실제 텍스트, 인라인 SVG만으로 독립 HTML 작성.
- 나쁜 예: 브라우저가 없어 9개 밴드 비교를 건너뛰었는데 검증된 것처럼 `Result: approved` 선언 -> 좋은 예: HTML을 전달하되 비교 생략 사유를 적고 미검증 비교만으로 `approved` 처리하지 않음.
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
