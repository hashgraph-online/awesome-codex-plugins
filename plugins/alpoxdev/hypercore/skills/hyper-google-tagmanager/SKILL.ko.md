---
name: hyper-google-tagmanager
description: "Google 태그 관리자 컨테이너, dataLayer, 동의 규칙을 설정하거나 태그 실행을 확인할 때 사용합니다. GA4 속성 통계 해석 요청에는 쓰지 않습니다."
compatibility: "파일 읽기·검색·편집과 bash 3.2+, jq 1.6+, curl이 있는 셸이 필요합니다. 렌더링 페이지 검증에는 가용 브라우저 자동화 기능을, Tag Manager API 호출에는 사용자가 제공한 자격 증명을 쓰며 없으면 해당 단계에서 정직하게 멈춥니다."
---

# Hyper Google Tag Manager

- **목적**: 결정적 감지 스크립트, 요청 수준 발화 증거, 게시 승인 게이트를 바탕으로 GTM 점검·설치·컨테이너 구성·검증·진단·분석을 수행합니다.
- **쓰지 않을 때**: 컨테이너 없는 GA4 단독 관리·리포트, 직접 단 `gtag/js`(`G-`) 단독 작업, 광고 캠페인 입찰 설정, GTM 없는 타사 분석 SDK 설치, 문서 전용 추적 계획일 때.
- **입력**: 대상 저장소·URL, 컨테이너 ID(`GTM-...`) 또는 내보낸 JSON, 환경, 모드(`audit`, `install`, `configure`, `verify`, `diagnose`, `analyze`).
- **산출물**: 범위 내 사이트 코드 수정, `.hyper/gtm/<slug>/` 아래 작업공간 초안·가져오기 JSON, 한국어 `.hyper/gtm/<slug>/report.md`.

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
검증된 GTM 점검, 설치, 컨테이너 초안·변경, 태그 발화 검증, 추적 진단, 또는 상태 분석을 `.hyper/gtm/<slug>/report.md`와 함께 전달합니다.
</purpose>

<routing_rule>
먼저 요청한 결과물을 확인하고 작업 방식을 정한 뒤 수정합니다.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 검증된 GTM 점검, 설치, 컨테이너 초안·변경, 태그 발화 검증, 추적 진단, 또는 상태 분석을 `.hyper/gtm/<slug>/report.md`와 함께 전달합니다. |
| Trigger | Google 태그 관리자 컨테이너, dataLayer, 동의 규칙을 설정하거나 태그 실행을 확인할 때 적용합니다. |
| Scope | 번들 스크립트 실행, 저장소·응답 페이지·컨테이너 JSON·API 확인, GTM 로더·`dataLayer`·동의·CSP 사이트 코드만 편집, 작업공간 초안·가져오기 JSON 작성, 태그 검증, `report.md` 저장. 컨테이너 게시·삭제·권한 변경·실서비스 동의 변경·CMP 벤더 선정·유료 서버 태깅은 명시적 승인 전 범위 밖입니다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 저장소 `file:line`, 번들 스크립트 JSON(`gtm-detect.sh`, `gtm-site-check.sh`, `gtm-container-audit.sh`), `gtm.js` 응답, 동의 상태가 붙은 Preview/Tag Assistant 또는 `/g/collect` 요청 증명, 컨테이너 지문을 인용하며 미확인 태그는 `not verified`로 표기합니다. |
| Tools | 파일 읽기·검색·편집, 번들 스크립트용 셸·`curl`, 선택 브라우저 자동화, 선택 Tag Manager API·컨테이너 내보내기를 사용합니다. |
| Loop | `diagnose`는 근본 원인당 최대 3회 시도하며 기존 통과 태그와 동의 규칙을 깨지 않고 요청·디버그 이벤트·스크립트 출력으로 검증합니다(3번째 실패 시 `exhausted`). 다른 모드는 1회 실행하며 실패 태그만 `diagnose`로 넘깁니다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | 모드 완료 근거 확보, 승인·자격 증명·기능 게이트 도달(정확한 제안 동작 명시), 또는 근본 원인 `exhausted`에서 멈춥니다. |
</instruction_contract>

<activation_examples>
적용 예: 태그 관리자 게시 준비

제외 예: GA4 속성 통계 해석
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
`diagnose`는 근본 원인당 최대 3회 시도하며 기존 통과 태그와 동의 규칙을 깨지 않고 요청·디버그 이벤트·스크립트 출력으로 검증합니다(3번째 실패 시 `exhausted`). 다른 모드는 1회 실행하며 실패 태그만 `diagnose`로 넘깁니다.
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/gtm-workflow.md](rules/gtm-workflow.md)
- [rules/safety-gates.md](rules/safety-gates.md)
- [rules/validation.md](rules/validation.md)

선택한 작업에 필요한 자료

- [report-template.md](references/report-template.md)
- [install-recipes.md](references/install-recipes.md)
- [container-design.md](references/container-design.md)
- [consent.md](references/consent.md)
- [verification.md](references/verification.md)
- [api-and-analysis.md](references/api-and-analysis.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 0입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 0 | 요청과 파일 | 사이트와 컨테이너를 확인합니다 → `target` | 한국어 대상 줄 초안 확정 | 가짜 `GTM-` ID 생성이나 기존 `G-` 태그와의 중복 설치를 막음 |
| 1 | `target` | 기존 설치 상태를 점검합니다 → `signals` | 보고서 인용용 스크립트 JSON 확보 | 추측 대신 실제 로더·중복·동의 상태를 결정적으로 파악함 |
| 2 | `signals` | 작업 방식과 이벤트 계획을 정합니다 → `plan` | 모드 줄과 이벤트 계획 표 기록 | 계획 없는 태그는 매개변수 불일치와 동의 누락을 유발함 |
| 3 | `plan` | 변경 초안을 준비합니다 → `draft` | 변경 파일·컨테이너 초안·발견 사항 준비 | 운영 게시 전에 변경안을 안전하게 검증 가능하게 묶음 |
| 4 | `draft` | 해당 이벤트를 검증합니다 → `verification` | 검증 표 기록(미실행 시 `not verified`) | 존재하지 않는 `GTM-` ID도 `gtm.js`에 HTTP `200` 빈 컨테이너를 반환함 |
| 5 | `verification` | 게시 권한을 따로 확인합니다 → `publish` | 제안 동작 또는 게시 버전·롤백 버전 ID 기록 | 미승인 태그·동의 변경이 실서비스에 바로 나가는 사고를 막음 |
| 6 | `publish` | 초안이나 버전을 기록합니다 → `report` | 디스크에 `report.md` 저장 및 검증 통과 | 스크립트 근거, 발화 증명, 롤백 경로를 재현 가능하게 남김 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 시작 시 `.hyper/gtm/<slug>/` 확인과 해당 번들 `gtm-*.sh` 스크립트를 실행했고 지어내지 않은 실제 컨테이너 ID로 대상 줄을 밝혔는가? (예/아니오) | 1단계 |
| 2 | 생성·변경한 모든 태그에 이벤트 계획 행이 있고, 동의 기본값이 측정 명령보다 앞서며, 중복 컨테이너나 중복 `gtag('config')`가 없는가? (예/아니오) | 2단계 |
| 3 | 작동한다고 보고한 모든 태그가 `gtm.js` HTTP `200` 단독이 아닌 요청 수준 또는 Preview/Tag Assistant 증거를 갖췄는가? (예/아니오) | 4단계 |
| 4 | 컨테이너 게시·항목 삭제·권한 변경·실서비스 동의 변경을 이번 실행의 명시적 승인 뒤에만 실행(롤백 버전 ID 포함)했거나 제안으로 멈췄는가? (예/아니오) | 5단계 |
| 5 | OAuth 토큰·`api_secret`·전체 `gtm_auth`·PII 노출이 0건이며 `.hyper/gtm/<slug>/report.md`가 실행과 일치하는가? (예/아니오) | 6단계 |
</workflow>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: `googletagmanager.com/gtm.js?id=GTM-XXXX`의 HTTP `200`만 보고 설치 검증 완료 선언 -> 좋은 예: `gtm-site-check.sh`로 빈 컨테이너가 아닌지 확인하고 `/g/collect`나 Preview 이벤트로 각 태그 발화를 증명.
- 나쁜 예: 명시적 승인 없이 컨테이너 새 버전을 바로 실서비스에 게시 -> 좋은 예: Preview에서 초안을 검증하고 버전 변경점과 롤백 버전 ID를 밝힌 뒤 승인 대기.
- 나쁜 예: GTM으로 전환하면서 페이지의 기존 `gtag('config', 'G-...')` 코드를 그대로 두기 -> 좋은 예: 페이지당 컨테이너 1개 원칙을 지키고 같은 목적지 직접 태그를 정리해 중복 집계를 차단.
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
