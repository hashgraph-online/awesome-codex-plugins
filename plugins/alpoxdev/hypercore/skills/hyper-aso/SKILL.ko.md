---
name: hyper-aso
description: "특정 앱의 앱스토어와 구글 플레이 노출, 등록 정보나 전환 실험을 점검할 때 사용합니다. 앱 심사 통과 여부 판정 요청에는 쓰지 않습니다."
compatibility: "공개 스토어 페이지와 Apple·Google 공식 문서 접근, 선택적인 App Store Connect·Play Console 내보내기 파일 읽기, `.hyper/aso/[slug]/` 읽기·쓰기 권한이 있을 때 가장 잘 동작합니다. `results.json` 검증에는 jq 1.6 이상이 필요합니다."
---

# Hyper ASO

- **목적**: 지정된 앱의 증거 등급 기반 App Store·Google Play ASO 감사, 출시 전 등록정보 세팅 계획, 유한 키워드·전환 최적화 루프를 수행합니다.
- **쓰지 않을 때**: 웹사이트 SEO/GEO 감사, 스토어 심사·규정 준수 판정, 유료 광고 입찰 운영, 앱 UI 설계, 지정된 앱이 없는 시장 조사일 때.
- **입력**: 지정된 앱(이름, 번들 ID·패키지명 또는 스토어 URL), 대상 스토어·로캘, 선택 콘솔 내보내기 파일, 모드(`create`, `update`, `setup`, `optimize`).
- **산출물**: `.hyper/aso/[slug]/` 워크스페이스(`report.md`, `sources.md` 최소, complex·`optimize`는 `check-results.jq` 통과 `results.json`, `results.js`, `dashboard.html`, `flow.json` 포함).

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
지정된 앱의 증거 등급 기반 ASO 감사와 우선순위 실행안, 출시 전 스토어 세팅 계획, 또는 유한 최적화 루프를 만듭니다.
</purpose>

<routing_rule>
먼저 요청한 결과물을 확인하고 작업 방식을 정한 뒤 수정합니다.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 지정된 앱의 증거 등급 기반 ASO 감사와 우선순위 실행안, 출시 전 스토어 세팅 계획, 또는 유한 최적화 루프를 만듭니다. |
| Trigger | 특정 앱의 앱스토어와 구글 플레이 노출, 등록 정보나 전환 실험을 점검할 때 적용합니다. |
| Scope | 스토어·상태·로캘 분류, 측정 방법 선택, 메타데이터·키워드·크리에이티브·현지화·평점·전환 도구·품질 신호·정책 위험·웹 링크 평가, 점수화, 문구 제안, `.hyper/aso/[slug]/` 작성을 담당합니다. 라이브 등록정보 직접 편집·제출, 심사 판정, 유료 광고 운영은 범위 밖입니다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 모든 `critical`·`warning` 발견 사항에 스토어 URL·콘솔 내보내기·공식 문서를 인용하고 미확인은 `unknown`, 비해당은 `not-applicable`로 기록하며 순위·검색량·전환율·다운로드 수를 지어내지 않습니다. |
| Tools | 공개 스토어·공식 문서 열람, 내보내기 파일·스크린샷 로컬 읽기, `jq -r -f <skill-dir>/assets/runtime/check-results.jq <artifact-dir>/results.json` 검증을 사용합니다. |
| Loop | `optimize` 모드 전용 `audit -> 등록정보 변경/실험 계획 -> re-audit`(기본 3회) 루프로, 회귀나 정책 위험 증가 없이 비교 가능 카테고리가 개선될 때만 유지합니다(진행 중 스토어 실험은 `pending`). |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | 등급이 매겨진 증거와 미해결 critical 공백 없이 완료됐거나, `optimize` 모드가 목표·예산·정체·가드·소유자 콘솔 단계에 닿았을 때 멈춥니다. |
</instruction_contract>

<activation_examples>
적용 예: 스토어 노출 진단

제외 예: 앱 심사 통과 여부 판정
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
실행 규칙에서 다음 항목을 먼저 대조합니다. `complexity_routing`, `universal_intake`, `artifact_contract`, `scoring`
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
`optimize` 모드 전용 `audit -> 등록정보 변경/실험 계획 -> re-audit`(기본 3회) 루프로, 회귀나 정책 위험 증가 없이 비교 가능 카테고리가 개선될 때만 유지합니다(진행 중 스토어 실험은 `pending`).
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/aso-workflow.md](rules/aso-workflow.md)
- [rules/validation.md](rules/validation.md)

선택한 작업에 필요한 자료

- [apple.md](rules/apple.md)
- [google-play.md](rules/google-play.md)
- [listing-assets.md](rules/listing-assets.md)
- [localization.md](rules/localization.md)
- [keyword-research.md](references/keyword-research.md)
- [metrics.md](references/metrics.md)
- [web-and-ai-surfaces.md](references/web-and-ai-surfaces.md)
- [artifact-spec.md](references/artifact-spec.md)
- [sources.md](references/sources.md)
- [report.template.ko.md](assets/report.template.ko.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 0입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 0 | 요청과 파일 | 앱과 스토어, 언어를 정합니다 → `app` | 실행 브리프 기록 완료 | 잘못된 스토어프런트·로캘·출시 상태로 감사하는 오류를 막음 |
| 1 | `app` | 측정 수단을 기록합니다 → `channels` | `measurement_methods` 기록 완료 | 서드파티 `tool` 추정치가 `console` 실측치로 둔갑하는 일을 막음 |
| 2 | `channels` | 실제 등록 정보와 출처를 수집합니다 → `listings` | 근거 로그와 `sources.md` 작성 시작 | 글자 수·바이트 한도를 추측하면 제출 시 거부되는 문구가 나옴 |
| 3 | `listings` | 항목별로 근거를 분류합니다 → `findings` | 증거 등급(`official`∼`heuristic`)이 붙은 발견 사항 기록 | 일부 표면만 보면 정책 위반 위험과 전환 병목을 놓침 |
| 4 | `findings` | 관찰한 점수와 파일을 검사합니다 → `score` | `check-results.jq`가 `ok` 출력 및 산출물 생성 | 스키마 누락과 스토어 필드 한도 초과를 납품 전에 차단함 |
| 5 | `score` | 산출물과 실행한 실험을 검증합니다 → `validation` | [rules/validation.md](rules/validation.md) 통과 | 근거 없는 순위·설치 약속과 무허가 콘솔 수정을 막음 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 시작·재개 시 `.hyper/aso/[slug]/`를 확인하고 점수화 전에 앱 식별자, 스토어, 로캘, 모드, 복잡도, `<universal_intake>`를 기록했는가? (예/아니오) | 0단계 |
| 2 | 모든 글자 수·바이트·에셋 한도가 [references/policy-limits.md](references/policy-limits.md) 등 날짜가 붙은 공식 출처를 인용하며 제안 문구가 스토어 단위에 맞는가? (예/아니오) | 2단계 |
| 3 | 모든 `critical`·`warning` 발견 사항이 구체적 근거와 정확한 `evidence_grade`를 가지며 서드파티 추정치나 속설을 `official`로 적지 않았는가? (예/아니오) | 3단계 |
| 4 | `unknown`·`not-applicable`을 분모에서 제외했고 `jq -r -f <skill-dir>/assets/runtime/check-results.jq <artifact-dir>/results.json`이 `ok`를 출력했는가? (예/아니오) | 4단계 |
| 5 | 순위·추천·승인·설치 증가 약속이나 라이브 콘솔 무단 수정 없이 `report.md`와 `sources.md`를 저장했는가? (예/아니오) | 5단계 |
</workflow>

<artifact_contract>
```text
.hyper/aso/[slug]/
├── dashboard.html      # 브라우저용 대시보드
├── results.json        # 구조화된 감사 결과 (check-results.jq 검증 필수)
├── results.js          # results.json에서 생성한 file:// 폴백
├── report.md           # 한국어 마크다운 리포트 또는 세팅 계획
├── sources.md          # 출처와 근거 원장
└── flow.json           # complex·optimize 모드 단계 추적기
```

`results.json` 작성 직후 `jq -r -f <skill-dir>/assets/runtime/check-results.jq <artifact-dir>/results.json`(`ok` 필수)으로 게이트한 뒤 `results.js`, `dashboard.html`, [assets/report.template.ko.md](assets/report.template.ko.md) 기반 `report.md`, `sources.md`를 작성합니다.
</artifact_contract>

<scoring>
근거가 충분할 때 투명한 100점 점수를 씁니다.

- 메타데이터와 키워드: 25
- 크리에이티브 에셋: 20
- 평점과 리뷰: 15
- 현지화: 10
- 전환 도구(맞춤 페이지, 실험, 이벤트, 프로모션 콘텐츠): 10
- 품질 신호(안정성, 크기, 스토어 경고): 10
- 정책 위험: 5
- 웹-앱 연결: 5

`unknown`과 `not-applicable` 카테고리는 분모에서 제외하며 스키마는 [references/artifact-spec.md](references/artifact-spec.md)에 있습니다.
</scoring>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: "iOS 설명문이 키워드 색인된다"거나 스크린샷 OCR 속설을 Apple `official` 규칙으로 단정 -> 좋은 예: 실무 가설은 `heuristic`으로 분리하고 `references/policy-limits.md`의 공식 문서를 인용.
- 나쁜 예: iOS 키워드 필드를 100자/바이트 넘게 작성하거나 경쟁사 앱 이름·순위 문구를 삽입 -> 좋은 예: 각 스토어 단위 길이를 정확히 세고 정책 위험 표현을 배제.
- 나쁜 예: 아직 끝나지 않은 스토어 실험을 `optimize`에서 `kept` 개선으로 계산 -> 좋은 예: 콘솔 통계가 끝날 때까지 `pending`으로 기록.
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
