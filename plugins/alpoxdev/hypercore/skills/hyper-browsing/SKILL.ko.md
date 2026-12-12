---
name: hyper-browsing
description: "일반 조회가 실패하거나 자바스크립트가 필요한 페이지의 내용을 출처와 함께 가져올 때 사용합니다. 직접 만든 사이트 기능 시험 요청에는 쓰지 않습니다."
compatibility: "curl이 있는 셸과 `.hyper/browsing/` 쓰기 권한이 필요합니다. jq, curl_cffi가 있는 python3, yt-dlp, 브라우저 자동화 기능은 선택 사항이며 없는 기능이 필요한 tier는 흉내 내지 않고 사유와 함께 `skipped`로 기록합니다. 로그인, CAPTCHA 풀이, 프록시, 대량 수집은 정책 게이트로 제한합니다."
---

# Hyper Browsing

- **목적**: 403·WAF 차단, 빈 JS 껍데기, 플랫폼 API, 삭제된 페이지에서 Tier 0∼4 사다리로 본문을 확보하고 출처·SHA-256 증거와 함께 저장합니다.
- **쓰지 않을 때**: 일반 웹 검색, 평범한 요청으로 열리는 페이지, 개발 중인 로컬 웹앱 QA, 유료 벽·로그인 우회, 다중 출처 리서치 보고서 작성일 때.
- **입력**: 대상 URL·핸들·미디어 항목, 현재 페이지 필수 여부(사본 허용 여부), 단건·대량 범위.
- **산출물**: `.hyper/browsing/<slug>/content/` 본문 파일 + SHA-256 및 검증 종료 상태로 끝나는 한국어 `.hyper/browsing/<slug>/report.md`.

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
진짜 내용임이 증명된 페이지·플랫폼 본문을 출처 표시, SHA-256 다이제스트, 전체 시도 원장과 함께 전달합니다.
</purpose>

<routing_rule>
먼저 요청한 결과물을 확인하고 작업 방식을 정한 뒤 수정합니다.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 진짜 내용임이 증명된 페이지·플랫폼 본문을 출처 표시, SHA-256 다이제스트, 전체 시도 원장과 함께 전달합니다. |
| Trigger | 일반 조회가 실패하거나 자바스크립트가 필요한 페이지의 내용을 출처와 함께 가져올 때 적용합니다. |
| Scope | 대상 분류 및 권한 판정, [rules/access-ladder.ko.md](rules/access-ladder.ko.md) 단계 수행, 모든 시도 기록, `.hyper/browsing/<slug>/content/` 저장, 임시 프로필 정리, `.hyper/browsing/<slug>/report.md` 작성. 본인 세션의 명시 요청이 없는 게시·결제·계정 변경은 범위 밖입니다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 시도마다 방법·URL 변형·상태 코드·바이트·판정·신호를 기록하고, 채택 결과에는 파일 경로·SHA-256·4개 증명 층·출처 표시(`snapshot`은 시각 포함)를 남깁니다. |
| Tools | `curl`(Tier 0∼2), 선택 `jq`·`python3`(`curl_cffi`)·`yt-dlp`, 선택 브라우저 자동화(Tier 3∼4)를 쓰며 미가용 기능은 사유와 함께 `skipped`로 기록합니다. |
| Loop | Tier별 시도 상한([rules/access-ladder.ko.md](rules/access-ladder.ko.md)) 안에서 동일 시도를 반복하지 않고 재시도마다 축 1개만 바꾸며, `weak_ok`는 한도 내 1회 더 시도 후 최선 결과를 채택하거나 `fetched_partial`로 끝냅니다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | 증명을 통과한 첫 채택 결과, 허용 Tier 소진(`blocked`), 또는 사용자 행동이 필요한 정책 게이트(`needs_user`)에서 멈춥니다. |
</instruction_contract>

<activation_examples>
적용 예: 차단된 페이지 본문 확보

제외 예: 직접 만든 사이트 기능 시험
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
Tier별 시도 상한([rules/access-ladder.ko.md](rules/access-ladder.ko.md)) 안에서 동일 시도를 반복하지 않고 재시도마다 축 1개만 바꾸며, `weak_ok`는 한도 내 1회 더 시도 후 최선 결과를 채택하거나 `fetched_partial`로 끝냅니다.
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/access-ladder.ko.md](rules/access-ladder.ko.md)
- [rules/access-policy.ko.md](rules/access-policy.ko.md)
- [rules/evidence-and-report.ko.md](rules/evidence-and-report.ko.md)

선택한 작업에 필요한 자료

- [block-signals.ko.md](references/block-signals.ko.md)
- [headless-recipes.ko.md](references/headless-recipes.ko.md)
- [public-endpoints.ko.md](references/public-endpoints.ko.md)
- [browser-tier.ko.md](references/browser-tier.ko.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 0입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 0 | 요청과 파일 | 허용된 접근 범위를 확인합니다 → `authority` | 분류 줄 및 권한 판정 기록 | 무권한 유료 벽·로그인·대량 요청을 네트워크 호출 전에 차단함 |
| 1 | `authority` | 허용된 출처를 고릅니다 → `tier` | 한국어 경로 줄 출력 완료 | 상승 근거를 투명하게 남기고 무거운 브라우저 선사용을 막음 |
| 2 | `tier` | 시도를 하나씩 남깁니다 → `attempts` | 실패·`skipped` 포함 원장 행 기록 | 기록 없는 재시도는 실패한 지문을 반복하고 차단 신호를 숨김 |
| 3 | `attempts` | 본문과 요청을 대조합니다 → `body` | `strong_ok` / `weak_ok` / `blocked` / `needs_user` 확정 | HTTP `200`이라도 챌린지 화면·빈 껍데기·짤린 스텁일 수 있음 |
| 4 | `body` | 채택한 본문의 해시를 확인하고 정리합니다 → `digest` | 본문 파일·SHA-256 확인 및 임시 파일 삭제 기록 | 재현 가능한 본문을 남기면서 세션 정보 잔류를 막음 |
| 5 | `digest` | 출처와 상태를 기록합니다 → `report` | `report.md` 저장 및 요약 보고 완료 | 아카이브 사본이나 부분 추출본이 실시간 전문으로 오인되는 일을 막음 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 첫 요청 전에 `.hyper/browsing/<slug>/` 확인, [rules/access-policy.ko.md](rules/access-policy.ko.md) 경계 판정, `경로: tier <n> ...` 출력을 마쳤는가? (예/아니오) | 0단계 |
| 2 | 실행한 모든 시도와 건너뛴 Tier에 방법·URL 변형·상태·바이트·판정·신호가 기록되었고 동일 재시도가 0건인가? (예/아니오) | 2단계 |
| 3 | 채택한 시도가 4개 증명 층을 모두 통과했는가(또는 누락 층을 밝히고 `fetched_partial`로 낮췄는가)? (예/아니오) | 3단계 |
| 4 | `.hyper/browsing/<slug>/content/` 파일의 SHA-256이 보고서와 일치하며 작업용 임시 브라우저 프로필·쿠키를 삭제했는가? (예/아니오) | 4단계 |
| 5 | `report.md`에 정확한 출처 표시(`snapshot`은 아카이브 시각 포함)와 6개 종료 상태 중 하나가 기록되었는가? (예/아니오) | 5단계 |
</workflow>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: HTTP `200` 코드만 보고 본문 검사 없이 `fetched_live`로 완료 처리 -> 좋은 예: 4개 증명 층으로 챌린지 문구·빈 SPA 껍데기·스텁 여부를 모두 대조한 뒤 채택.
- 나쁜 예: 아카이브 사본을 현재 실시간 페이지인 것처럼 전달 -> 좋은 예: 출처를 `snapshot`과 아카이브 시각으로 명시하고 `fetched_snapshot`으로 보고.
- 나쁜 예: CAPTCHA·봇 확인 버튼을 직접 누르거나 사용자 브라우저 프로필에서 쿠키를 빼내기 -> 좋은 예: 즉시 멈추고 마지막 신호와 필요한 사용자 행동 1가지를 적어 `needs_user` 또는 `blocked`로 보고.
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
