---
name: hyper-frontend
description: "웹 화면을 구현하거나 시안 일치와 반응형 동작을 검증할 때 사용합니다. 네이티브 앱 화면 구현 요청에는 쓰지 않습니다."
compatibility: "대상 프로젝트에 대한 파일 읽기·검색·편집과 프로젝트 자체의 빌드·테스트 명령이 필요합니다. 렌더링 확인은 이미 쓸 수 있는 브라우저 기능을 쓰고, 없으면 정적 확인만 했다고(`not verified`) 보고하며, 브라우저·드라이버·의존성을 설치하지 않습니다. 프로젝트 소스와 `.hyper/frontend/` 아래에만 씁니다."
---

# Hyper Frontend

- **목적**: 웹 UI 코드(HTML, CSS, JS, React, Vue, Svelte, Astro)를 극단적 콘텐츠에도 깨지지 않고 상태마다 치수가 고정되며 모션이 안전하게 동작하도록 구현·수정·매칭·렌더링 검증합니다.
- **쓰지 않을 때**: 시각 디자인 방향 수립·AI 티 감사, 저장소 폴더 구조·린트 초기 설정, 네이티브 앱 UI(SwiftUI, Compose 등), 차단된 외부 웹페이지 열람, git 커밋.
- **입력**: 웹 UI 생성·수정·레퍼런스 매칭(`--match`)·검증(`--verify`) 요청, 대상 프런트엔드 코드, 프로젝트 빌드·브라우저 환경.
- **산출물**: 범위 안의 프런트엔드 변경(`verify`는 무편집)과 모든 주장에 `static`, `rendered`, `not verified` 라벨을 붙이고 `Result:` 한 줄로 끝나는 `.hyper/frontend/<slug>/report.md`.

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
실제 콘텐츠를 담고 상태마다 같은 치수를 유지하며 안전하게 움직이고 브라우저에서 증명된 프런트엔드 변경을 전달합니다.
</purpose>

<routing_rule>
먼저 요청한 결과물을 확인하고 작업 방식을 정한 뒤 수정합니다.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 실제 콘텐츠를 담고 상태마다 같은 치수를 유지하며 안전하게 움직이고 브라우저에서 증명된 프런트엔드 변경을 전달합니다. |
| Trigger | 웹 화면을 구현하거나 시안 일치와 반응형 동작을 검증할 때 적용합니다. |
| Scope | 스택·토큰 감지, 모드(`build`, `fix`, `match`, `verify`) 선택, 스크롤 소유권·상태 매트릭스 정의, 최소 편집, 브라우저 확인, `.hyper/frontend/<slug>/report.md` 저장. 브랜드 방향, 의존성 추가, 배포, 커밋, 무관한 리팩터링은 범위 밖입니다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 각 주장에 [rules/rendered-verification.ko.md](rules/rendered-verification.ko.md)에 따라 `static`, `rendered`(뷰포트·테마·상태 명시), `not verified`를 붙입니다. |
| Tools | 파일 읽기·검색·편집, 프로젝트 빌드·테스트 명령, 이미 사용 가능한 브라우저 기능(없으면 렌더링 행을 `not verified` -> `delivered_unverified`로 두고 브라우저·드라이버를 설치하지 않음). |
| Loop | 제한된 수리 루프 1개(캡처 -> 실패 관계 특정 -> 최소 수정 -> 재캡처). 수리는 최대 2회이며 3회째 실패는 `blocked`로 끝냅니다. `verify` 모드는 편집도 루프도 없습니다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | 보고서 끝에 `delivered`, `delivered_unverified`, `awaiting_input`, `blocked` 중 하나를 `Result:`로 적습니다. 커밋·푸시는 하지 않습니다. |
</instruction_contract>

<activation_examples>
적용 예: 반응형 화면 구현과 브라우저 검증

제외 예: 네이티브 앱 화면 구현
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
제한된 수리 루프 1개(캡처 -> 실패 관계 특정 -> 최소 수정 -> 재캡처). 수리는 최대 2회이며 3회째 실패는 `blocked`로 끝냅니다. `verify` 모드는 편집도 루프도 없습니다.
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/layout-and-states.ko.md](rules/layout-and-states.ko.md)
- [rules/motion-and-interaction.ko.md](rules/motion-and-interaction.ko.md)
- [rules/rendered-verification.ko.md](rules/rendered-verification.ko.md)

선택한 작업에 필요한 자료

- [reference-fidelity.ko.md](references/reference-fidelity.ko.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 1입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
단계마다 실행 규칙의 `[현재 단계: …]` 표시를 출력합니다.
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 1 | 요청과 파일 | 도구와 방식을 확인합니다 → `stack` | 모드, 스택, 토큰 규칙이 기록됨 | 별도 스타일 체계를 새로 만들면 프로젝트 일관성이 깨짐 |
| 2 | `stack` | 주변 구성 요소를 읽습니다 → `patterns` | 편집 전 이웃 컴포넌트 패턴 메모 완료 | 주변 코드를 안 읽으면 이미 있는 컴포넌트를 중복 작성함 |
| 3 | `patterns` | 스크롤 영역과 상태를 정합니다 → `states` | 스크롤 주체와 상태별 모양이 정의됨 | 스크롤 주체와 상태 정의가 없으면 푸터 밀림과 레이아웃 흔들림이 생김 |
| 4 | `states` | 시안 제약을 정리합니다 → `reference` | 레퍼런스 계약 추출 완료(또는 비`match` 명시) | 눈대중으로만 베끼면 간격·계층·분기점이 어긋남 |
| 5 | `reference` | 수정 권한 안에서만 작업합니다 → `change` | 요청 없는 패키지 추가 없이 변경 저장(`verify`는 파일 무변경) | 범위 밖 리팩터나 레이아웃 속성 애니메이션이 회귀를 만듦 |
| 6 | `change` | 내용 변화와 정적 검사를 확인합니다 → `stress` | 타입 검사·테스트 통과 및 정적 스트레스 결과 기록 | 짧은 예시 문구만 넣으면 넘침과 잘림 버그를 놓침 |
| 7 | `stress` | 브라우저에서 조건별로 검사합니다 → `browser` | `rendered` 증거 확보(브라우저 부재 시 `not verified` 명시) | 소스 코드 읽기만으로는 실제 렌더링·포커스·CLS를 증명할 수 없음 |
| 8 | `browser` | 확인 수준과 한계를 기록합니다 → `report` | 증거 라벨과 유효한 `Result:` 줄이 담긴 `report.md` 저장 완료 | 라벨이나 `Result:`가 빠지면 정적 추측이 렌더링 검증처럼 둔갑함 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 마크업·스타일 작성 전에 이웃 컴포넌트, 기존 토큰, 스크롤 소유권, 상태 매트릭스를 먼저 정의했는가? (예/아니오) | 3단계 |
| 2 | 컨트롤이 상태 전환 시 같은 치수를 유지하고 호버 전용 동작이 없으며 `prefers-reduced-motion` 경로가 있는가? (예/아니오) | 5단계 |
| 3 | 요청받지 않은 패키지·브라우저 설치 없이 프로젝트 자체 타입 검사·빌드·테스트를 실행해 통과했는가? (예/아니오) | 6단계 |
| 4 | `report.md`의 모든 주장에 `static`, `rendered`(뷰포트·테마·상태 포함), `not verified`(브라우저 없으면 `delivered_unverified`) 라벨이 붙었는가? (예/아니오) | 7단계 |
| 5 | `verify` 모드 무편집과 기존 사용자 변경 보존을 지켰고 `.hyper/frontend/<slug>/report.md`가 유효한 `Result:` 한 줄로 끝나는가? (예/아니오) | 8단계 |
</workflow>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: JSX/CSS만 읽고 브라우저 확인 없이 "모바일·로딩 상태 정상(`delivered`)"으로 보고함 -> 좋은 예: 사용 가능한 브라우저에서 실제 뷰포트·상태를 측정해 `rendered`로 적거나, 브라우저가 없으면 `not verified`로 표시하고 `Result: delivered_unverified`로 끝냄.
- 나쁜 예: 버튼 문구가 `"저장"`에서 `"처리 중..."`으로 바뀔 때 너비가 흔들리게 둠 -> 좋은 예: 기본·로딩·비활성 상태 전반에 고정 치수를 잡아 두고 7단계 브라우저에서 박스 크기를 측정함.
- 나쁜 예: 검증하려고 `npx playwright install`을 돌리거나 새 모션 라이브러리를 설치함 -> 좋은 예: 이미 있는 프로젝트·브라우저 도구만 쓰고 CSS `transform`/`opacity`와 `prefers-reduced-motion`으로 구현한 뒤 빠진 기능은 정직하게 보고함.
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
