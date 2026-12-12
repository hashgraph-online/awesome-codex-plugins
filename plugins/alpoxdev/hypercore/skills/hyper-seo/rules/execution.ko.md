# 방식별 실행 규칙

명령에 쓰는 경로는 스킬 폴더를 기준으로 합니다. 마크다운 링크는 이 파일을 기준으로 합니다.

## 범위와 작업 방식

주된 산출물이 지정된 대상의 SEO/AEO/GEO/LLMO 감사, 최적화 리포트, 출시 검색 세팅 계획, 점수 개선 루프일 때 `hyper-seo`를 사용합니다.

다음 작업은 제외합니다.
- 랜딩 페이지나 제품 UI 디자인
- 대상 사이트나 콘텐츠 집합이 없는 시장·경쟁사·AI 검색 트렌드 조사
- 검색 노출 맥락 없는 배포 릴리스 게이트 판정이나 순수 백엔드 성능 튜닝

| 상황 | 모드 |
|---|---|
| 새 사이트·단일 페이지·기술/CWV·AEO/GEO 감사 | `create` |
| 개선 후 재점검 또는 기존 `.hyper/seo/[slug]/` 리포트에 분석 추가 | `update` |
| 도달 가능한 최고 점수를 향한 반복 개선 | `optimize` |
| 새 사이트·홈페이지 검색 및 AI 답변 엔진 출시 세팅 계획 | `setup` |

대상 사이트·페이지·콘텐츠 집합이 없으면 질문 1개로 먼저 확인합니다.

긍정 예시:
- "이 사이트의 SEO와 메타데이터·구조화 데이터를 점검해줘."
- "AI 검색엔진이 우리 콘텐츠를 인용하도록 최적화해줘."
- "SEO 점수가 최대한 높아질 때까지 감사하고 수정하고 재검증해줘."
- "다음 달 새 홈페이지 오픈 전에 SEO·GEO·AI 크롤러 설정을 잡아줘."

부정·경계 예시:
- "이 랜딩 페이지 디자인해줘." -> 페이지·제품 디자인 산출물.
- "경쟁사 시장 포지셔닝 조사해줘." -> 대상 사이트 감사가 없는 리서치.
- "이 페이지 성능 최적화해줘." -> SEO/Core Web Vitals 영향으로 평가할 때만 `hyper-seo` 사용.

### `complexity_routing`

| 복잡도 | 신호 | 처리 |
|---|---|---|
| **Simple** | 단일 페이지 점검, SEO 요소 하나, 빠른 메타데이터 감사 | **Direct**: `report.md`와 `sources.md` 바로 작성 |
| **Complex** | 전체 사이트 감사, 다수 페이지 기술+콘텐츠+CWV, 경쟁사 비교, `optimize` | **Tracked**: `flow.json`으로 단계 추적 |

시작 시 `Complexity: [simple/complex]`, `Mode: [create/update/optimize/setup]`, `Target: [site/page/path]`, `Proof surface: [channels]`를 기록합니다.

### `universal_intake`

점수화 전에 감사 맥락을 분류합니다.
- `target_type`: `live-url`, `local-static`, `nextjs`, `react-spa`, `docs-site`, `ecommerce`, `blog`, `app-with-marketing-pages`
- `access_level`: live URL, 로컬 파일만, Search Console, analytics, 필드 CWV, AI 인용 probe
- `allowed_action`: `audit-only`, `recommend`, `edit-code`, `optimize-loop`
- `measurement_confidence` 및 `evaluator`(비교 대상 집합, 루브릭, 도구·날짜)

모든 발견 사항을 `official`, `live`, `field`, `tool`, `lab`, `synthetic`, `heuristic` 중 하나로 분류하고 미확인 점검은 `unknown`, 비해당 점검은 `not-applicable`(분모 제외)로 기록합니다.

### `artifact_contract`

`SKILL.ko.md`의 `<artifact_contract>` 파일 목록과 단계 순서를 따릅니다.

### `audit_dimensions`

[rules/seo-workflow.md](../rules/seo-workflow.md), [references/seo-checklist.md](../references/seo-checklist.md), [references/seo-fundamentals.md](../references/seo-fundamentals.md), [references/aeo-geo-guide.md](../references/aeo-geo-guide.md)에 따라 기술 SEO(크롤·색인, canonical, sitemap, robots, 응답·리다이렉트), 플랫폼 정책(Googlebot, Google-Extended, OAI-SearchBot, GPTBot, ChatGPT-User, Claude-SearchBot, ClaudeBot, PerplexityBot, WAF 규칙, snippet·X-Robots-Tag, 대상 포함 시 Naver `Yeti`/서치어드바이저 및 Bing/IndexNow), 온페이지 SEO, 콘텐츠 SEO, Core Web Vitals(LCP, INP, CLS), 구조화 데이터(JSON-LD 정합성 및 Google FAQPage 리치 결과 자격과 보이는 FAQ 본문 구분), AEO, GEO/LLMO(`llms.txt`, 출처 통계, 엔터티 명확성, 최신성)를 감사합니다. Google AI 기능은 일반 SEO 기본기로 평가합니다.

### `scoring`

`SKILL.ko.md`의 `<scoring>` 배점으로 적용 대상의 분모를 계산합니다.

## 자료 선택

- 시작 시 [rules/seo-workflow.md](../rules/seo-workflow.md)를, 완료 전 [rules/validation.md](../rules/validation.md)를 읽습니다.
- 점검 중 [references/seo-fundamentals.md](../references/seo-fundamentals.md)(E-E-A-T·CWV·스키마), [references/aeo-geo-guide.md](../references/aeo-geo-guide.md)(AEO·GEO·LLMO·`llms.txt`), [references/seo-checklist.md](../references/seo-checklist.md)를 읽고, `setup` 모드에서만 [references/site-setup.md](../references/site-setup.md)를 읽습니다.
- 워크스페이스 작성 전 [references/artifact-spec.md](../references/artifact-spec.md), 리포트 작성 시 [assets/report.template.ko.md](../assets/report.template.ko.md)(영어 요청 시 [assets/report.template.md](../assets/report.template.md)), 대시보드 렌더 시 [assets/dashboard-template.html](../assets/dashboard-template.html)을 읽습니다.

1. 이 `SKILL.ko.md`와 `rules/seo-workflow.md`.
2. `references/seo-fundamentals.md`, `references/aeo-geo-guide.md`, `references/seo-checklist.md`(`setup`은 `references/site-setup.md`).
3. `references/artifact-spec.md`, `assets/report.template.ko.md`, `assets/dashboard-template.html`, `rules/validation.md`.

## 재개와 명령

재개 절차: 0단계 전에 `.hyper/seo/[slug]/`(`flow.json`, `results.json`, `report.md`, `sources.md`)를 먼저 확인합니다. 중단된 실행이나 `update`·`optimize` 이력이 있으면 기준선을 덮어쓰지 않도록 디스크의 `flow.json`과 `results.json`을 먼저 읽고 미완료 첫 단계부터 재개합니다.


- **0 · `scope`** `Complexity`, `Mode`, `Target`, `Proof surface`와 `<universal_intake>` 기록 및 complex/`optimize`용 `flow.json` 초기화
- **1 · `channels`** 가용 측정 방법과 확신도 한계 설정
- **2 · `sources`** 로컬 코드, 렌더 페이지, 응답 헤더·robots, 공식 문서에서 근거 수집
- **3 · `dimensions`** 기술 SEO, 크롤러·플랫폼 정책, 온페이지, 콘텐츠, CWV, 구조화 데이터, AEO, GEO/LLMO 감사
- **4 · `grades`** 모든 발견 사항에 증거 등급(`official`∼`heuristic`) 부여 및 우선순위 산정
- **5 · `artifacts`** `results.json` 작성, `scripts/render-dashboard.sh` 실행(complex/`optimize`), `report.md`·`sources.md` 저장
- **6 · `iteration`** `optimize`면 최대 3회 수정·재감사로 비회귀 개선분만 유지하고 점수·한계·다음 행동 요약

## 한도와 검사

- 시스템·사용자 지시 > 감사 대상 파일과 라이브 관측 > 공식 플랫폼 문서 > 이 스킬 > 휴리스틱 선호. tool·lab·synthetic·heuristic 관측을 공식 요구사항으로 승격하지 않습니다.
- `.hyper/seo/[slug]/` 아래 최소 `report.md`·`sources.md`, complex·`optimize` 모드는 `results.json`·`results.js`·`dashboard.html`·`flow.json` 포함.
- [rules/validation.md](../rules/validation.md) 완료 게이트 및 `render-dashboard.sh`의 `results.json` 스키마 검증.

`optimize` 모드만 반복합니다(기본 예산 3회). 첫 변경 전 기준선·평가자·예산·가드를 기록하고, 비교 가능 카테고리가 회귀와 증거 등급 승격 없이 개선될 때만 유지하며 실패 반복은 `discarded`로 기록합니다([rules/seo-workflow.md](../rules/seo-workflow.md)).

| 범주 | 요구 사항 |
|---|---|
| 대상·인테이크 | 점수화 전에 지정된 대상, 모드, 복잡도, 증명 표면, `<universal_intake>` 기록 |
| 근거 | 모든 `critical`·`warning` 발견 사항에 명령·URL·파일 경로·probe 결과와 `evidence_grade`, `source_tier` 기재 |
| 점수 | `unknown`과 `not-applicable`을 제외하고 관측된 카테고리로만 합계 산출 |
| 산출물 | 모드별 `.hyper/seo/[slug]/` 산출물, `render-dashboard.sh` 검증 통과, `sources.md` 출처 원장 |

- 측정 없는 점수·순위·인용 주장, 합계를 맞추기 위한 `unknown` 임의 채움, 휴리스틱·lab 점수의 `official` 승격, 순위·AI 인용 보장, 감사 대상 밖 무단 수정.

- [ ] 시작·재개 시 `.hyper/seo/[slug]/`를 확인했고 점수화 전에 대상, 모드, 복잡도, 인테이크 필드를 기록했습니다.
- [ ] 모든 `critical`·`warning` 발견 사항에 구체적 근거, `evidence_grade`, `source_tier`, 담당 표면, 실행 가능한 개선안이 있습니다.
- [ ] 점수가 관측된 근거(`20/20/15/15/10/10/10` 가중치)에서만 계산되었고 `unknown`·`not-applicable`을 명시적으로 제외했습니다.
- [ ] Google AI 기능을 일반 SEO 기본기로 서술했고 FAQPage 권장 시 리치 결과 자격과 보이는 FAQ 본문을 구분했습니다.
- [ ] `sources.md`에 URL·날짜·주장·증거 등급·한계를 적었고 complex·`optimize` 실행에서 `render-dashboard.sh`가 `0`으로 통과했습니다.
- [ ] `optimize` 모드에서 기준선, 평가자, 유한 예산, 가드, 재감사 근거, 폐기한 반복, 중단 사유를 모두 기록했습니다.

## 완료 기록

JSON 객체 한 건을 사용합니다. 기존 실행 기록에 보관하거나 읽기 전용 작업과 대화에서는 메모리로 전달합니다. 읽기 전용 대상에 파일을 추가하지 않습니다.

`skill` = `hyper-seo`

`target`과 `mode`로 이번 작업을 구분합니다. 아래 키마다 `steps`에 `key`와 서로 다른 `evidence`를 적습니다. 파일과 관찰값, 명령 결과 또는 적용하지 않는 분기의 이유를 씁니다.
`outputs`에는 필수 산출물별로 `path`와 확인한 `check`를 적습니다. 대화로 답할 때는 답변의 항목명을 경로로 씁니다. 각 값은 공백이 아닌 문자열입니다.

`scope` → `channels` → `sources` → `dimensions` → `grades` → `artifacts` → `iteration`

`jq -se -f <skill-dir>/assets/runtime/check-steps.jq`

먼저 실제 결과물을 위 요구사항과 대조합니다. 필터는 구조와 순서만 검사합니다. 성공하면 확인한 키를 출력합니다. 키 누락, 근거 중복, 빈 산출물은 실패합니다. jq 1.6 이상이 없으면 직접 대조하고 미실행을 밝힙니다. 전용 검사의 실패 판정은 유지합니다.

## Sources

> 확인 2026-11-09. 모드 집합, 100점 가중치, optimize 가드는 사용자 지시(2026-08-20) 및 [rules/seo-workflow.md](../rules/seo-workflow.md) 설계를 따르며, 외부 플랫폼 사실은 `instructions/skill/SKILL_AUTHORING.md` 기준에 따라 각 `references/*.md`에 확인 날짜와 함께 기록되어 있습니다.
