# 방식별 실행 규칙

명령에 쓰는 경로는 스킬 폴더를 기준으로 합니다. 마크다운 링크는 이 파일을 기준으로 합니다.

## 범위와 작업 방식

주된 결과가 지정된 앱의 스토어 내 노출이나 전환(ASO 감사, 출시 등록정보 계획, 로캘·키워드·크리에이티브 개선안, 최적화 루프)일 때 사용합니다.

다음 작업은 제외합니다.
- 웹사이트 SEO/AEO/GEO 감사(Universal Links·App Links·Smart App Banner는 앱 스토어 감사의 일부일 때만 포함)
- 심사 거절·규정 준수 최종 판정, Apple Ads·Google App 유료 입찰 운영, 앱 내부 화면 설계, 대상 앱 없는 시장 조사

| 상황 | 모드 |
|---|---|
| 라이브 앱 전체 또는 특정 표면(키워드·스크린샷·평점) ASO 감사 | `create` |
| 등록정보 변경·실험 완료 후 재점검 또는 스토어·로캘 추가 | `update` |
| 출시 전 신규 앱의 스토어 등록정보 세팅 계획 | `setup` |
| 도달 가능한 최고 등록정보를 향한 반복 개선 | `optimize` |

지정된 앱 이름·번들 ID·패키지명·스토어 URL이 없으면 질문 1개로 먼저 확인합니다.

긍정 예시:
- "우리 iOS 앱 앱스토어 등록정보를 감사하고 먼저 고칠 항목을 알려줘."
- "플레이스토어 등록정보 ASO 점검해 줘. 키워드랑 스크린샷 위주로."
- "다음 달 양대 스토어 출시 예정인데 ko-KR과 en-US 스토어 세팅 계획을 짜줘."
- "앱스토어 키워드 필드 100자 어떻게 채울지 한국어로 제안해 줘."

부정·경계 예시:
- "우리 웹사이트 SEO 감사해줘." -> 웹 검색 노출 산출물.
- "가이드라인 4.3 거절 사유 판정해줘." -> 규정 준수 판정.
- "Apple Ads 키워드 입찰가 올려줘." -> 유료 캠페인 운영.
- "상위 피트니스 앱들 ASO 조사해줘." -> 사용자의 지정 앱에 연결될 때만 `hyper-aso` 사용.

### `complexity_routing`

| 복잡도 | 신호 | 처리 |
|---|---|---|
| **Simple** | 스토어 1개, 로캘 1개, 표면 1개(키워드만 또는 스크린샷만) | **Direct**: `report.md`와 `sources.md` 바로 작성 |
| **Complex** | 양대 스토어, 다수 로캘, 전체 감사, 경쟁사 비교, `optimize` | **Tracked**: `flow.json`으로 단계 추적 |

시작 시 `Complexity`, `Mode`, `App`, `Stores`, `Locales`, `Proof surface`를 기록합니다.

### `universal_intake`

점수화 전에 `stores`(`app_store`, `google_play`, 둘 다, 명시 시에만 `one_store`), `app_state`(`pre-launch`, `live`, `relaunch`), `locales`, `access_level`(공개 페이지, 내보내기 파일, App Store Connect, Play Console, 서드파티 ASO 도구, 없음), `allowed_action`(`audit-only`, `recommend`, `draft-copy`, `optimize-loop`), `evaluator`를 분류합니다. 모든 입력은 `official`, `live`, `console`, `tool`, `synthetic`, `heuristic` 중 하나로 등급을 매깁니다.

### `artifact_contract`

`SKILL.ko.md`의 `<artifact_contract>` 파일 목록과 단계 순서를 따릅니다.

### `scoring`

`SKILL.ko.md`의 `<scoring>` 배점으로 적용 대상의 분모를 계산합니다.

## 자료 선택

- 시작 시 [rules/aso-workflow.md](../rules/aso-workflow.md)를 읽고, App Store는 [rules/apple.md](../rules/apple.md), Google Play는 [rules/google-play.md](../rules/google-play.md), 크리에이티브는 [rules/listing-assets.md](../rules/listing-assets.md), 다국어·한국어·원스토어는 [rules/localization.md](../rules/localization.md)를 읽습니다.
- 한도 언급 전 [references/policy-limits.md](../references/policy-limits.md), 키워드 제안 전 [references/keyword-research.md](../references/keyword-research.md), 콘솔 지표 해석 전 [references/metrics.md](../references/metrics.md), 웹-앱 링크·AI 표면 점검 시 [references/web-and-ai-surfaces.md](../references/web-and-ai-surfaces.md)를 읽습니다.
- 워크스페이스 작성 전 [references/artifact-spec.md](../references/artifact-spec.md)와 [assets/report.template.ko.md](../assets/report.template.ko.md), 주장 출처 추적 시 [references/sources.md](../references/sources.md), 마감 전 [rules/validation.md](../rules/validation.md)를 읽습니다.

1. 이 `SKILL.ko.md`, `rules/aso-workflow.md`, 해당 스토어 규칙(`rules/apple.md`, `rules/google-play.md`).
2. `references/policy-limits.md`, `references/keyword-research.md`, `references/metrics.md` 및 필요 시 `rules/listing-assets.md`, `rules/localization.md`, `references/web-and-ai-surfaces.md`.
3. `references/artifact-spec.md`, `assets/report.template.ko.md`, `assets/runtime/check-results.jq`, `rules/validation.md`.

## 재개와 명령

재개 절차: 0단계 전에 `.hyper/aso/[slug]/`(`flow.json`, `results.json`, `report.md`, `sources.md`)를 먼저 확인합니다. 중단된 실행이나 `update`·`optimize` 기준선이 디스크에 있으면 기준선이나 `pending` 실험 기록을 덮어쓰지 않도록 `flow.json`과 `results.json`을 먼저 읽고 미완료 첫 단계부터 재개합니다.


- **0 · `app`** 앱 식별자(없으면 질문 1개), 스토어, `app_state`, 로캘, 모드, 복잡도, `<universal_intake>` 확정 및 `flow.json` 초기화
- **1 · `channels`** 가용 측정 채널과 확신도 한계 설정([references/metrics.md](../references/metrics.md))
- **2 · `listings`** 라이브 스토어 페이지, 내보낸 메타데이터, 콘솔 데이터, 날짜가 붙은 공식 한도 수집([references/policy-limits.md](../references/policy-limits.md))
- **3 · `findings`** 스토어·로캘별 메타데이터/키워드, 크리에이티브/전환 도구, 평점/품질 신호, 정책 위험, 웹-앱 링크 평가
- **4 · `score`** 관측 기반 100점 점수 산정, 스토어 자체 단위(글자 대 바이트) 문구 길이 확인, `results.json` 작성 후 `check-results.jq` 검증
- **5 · `validation`** `optimize`면 최대 3회 비회귀 개선(미완료 실험은 `pending`) 수행 후 최종 `report.md`·`sources.md` 완성

## 한도와 검사

- 시스템·사용자 지시 > 소유자 콘솔 데이터와 라이브 스토어 페이지 > Apple·Google 공식 정책·문서 > 이 스킬 > 서드파티·휴리스틱 조언. 서드파티 추정치나 실무 속설을 공식 규칙으로 승격하지 않습니다.
- `.hyper/aso/[slug]/` 아래 최소 `report.md`·`sources.md`, complex·`optimize`는 `results.json`·`results.js`·`dashboard.html`·`flow.json` 포함.
- [rules/validation.md](../rules/validation.md) 완료 게이트 및 `check-results.jq`의 `ok` 출력 확인.

`optimize` 모드만 반복합니다(기본 예산 3회). 첫 변경 전 기준선·평가자·예산·가드를 기록하며, 스토어 실험(`Product Page Optimization`, `Store Listing Experiments`)은 스토어 통계로 끝난 뒤에만 인정하고 대기 중에는 `kept`가 아닌 `pending`으로 기록합니다([rules/aso-workflow.md](../rules/aso-workflow.md)).

| 범주 | 요구 사항 |
|---|---|
| 대상·한도 | 지정된 앱 + 스토어 식별자, 인테이크 필드, 모든 한도의 날짜가 붙은 공식 출처([references/policy-limits.md](../references/policy-limits.md)) |
| 근거·점수 | 모든 `critical`·`warning` 발견 사항에 URL·내보내기·관측과 `evidence_grade` 부착 및 관측 카테고리로만 합계 산출 |
| 문구·검증 | 스토어 자체 단위(글자 대 바이트)에 맞춘 문구 제안 및 `results.json`의 `check-results.jq` 통과 |

- 측정 없는 순위·검색량·전환율 주장, 서드파티 속설의 `official` 승격, 순위·추천·승인 약속, 키워드 도배·경쟁사 브랜드명·보상형 평점 권고, 무허가 라이브 콘솔 조작.

- [ ] 시작·재개 시 `.hyper/aso/[slug]/`를 확인했고 점수화 전에 앱 식별자, 스토어, 로캘, 모드, 인테이크를 기록했습니다.
- [ ] 모든 `critical`·`warning` 발견 사항이 구체적 근거와 정확한 `evidence_grade`를 갖습니다.
- [ ] 모든 한도가 날짜가 붙은 공식 출처를 인용하며 제안 등록정보 문구가 스토어 자체 단위 한도에 맞습니다.
- [ ] 점수가 관측된 카테고리(`25/20/15/10/10/10/5/5`)에서만 계산되었고 `unknown`·`not-applicable`을 제외했습니다.
- [ ] `results.json` 생성 시 `check-results.jq`가 `ok`를 출력했고 `sources.md`와 `report.md`가 디스크에 저장되었습니다.
- [ ] `optimize` 모드에서 기준선, 평가자, 예산, 가드, `pending`·`discarded` 반복, 중단 사유를 모두 기록했습니다.

## 완료 기록

JSON 객체 한 건을 사용합니다. 기존 실행 기록에 보관하거나 읽기 전용 작업과 대화에서는 메모리로 전달합니다. 읽기 전용 대상에 파일을 추가하지 않습니다.

`skill` = `hyper-aso`

`target`과 `mode`로 이번 작업을 구분합니다. 아래 키마다 `steps`에 `key`와 서로 다른 `evidence`를 적습니다. 파일과 관찰값, 명령 결과 또는 적용하지 않는 분기의 이유를 씁니다.
`outputs`에는 필수 산출물별로 `path`와 확인한 `check`를 적습니다. 대화로 답할 때는 답변의 항목명을 경로로 씁니다. 각 값은 공백이 아닌 문자열입니다.

`app` → `channels` → `listings` → `findings` → `score` → `validation`

`jq -se -f <skill-dir>/assets/runtime/check-steps.jq`

먼저 실제 결과물을 위 요구사항과 대조합니다. 필터는 구조와 순서만 검사합니다. 성공하면 확인한 키를 출력합니다. 키 누락, 근거 중복, 빈 산출물은 실패합니다. jq 1.6 이상이 없으면 직접 대조하고 미실행을 밝힙니다. 전용 검사의 실패 판정은 유지합니다.

## Sources

> 확인 2026-11-22. 모드 집합, 100점 가중치, optimize 가드는 사용자 지시(2026-11-22)에 따른 패키지 설계이며, 외부 스토어 한도와 사실은 `instructions/skill/SKILL_AUTHORING.md` 기준에 맞춰 [references/policy-limits.md](../references/policy-limits.md)와 [references/sources.md](../references/sources.md)에 출처·확인 날짜와 함께 기록되어 있습니다.
