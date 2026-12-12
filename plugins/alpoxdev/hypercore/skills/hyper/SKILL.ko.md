---
name: hyper
description: "hyper를 지정하거나 단계 하나를 지정하지 않고 개발 작업을 끝까지 맡길 때 사용합니다. 커밋과 푸시만 처리 요청에는 쓰지 않습니다."
compatibility: "대상 저장소의 파일 읽기·검색, `.hyper/workflows/` 쓰기 권한, 그리고 단계 스킬 열람 경로 하나(설치된 스킬 이름으로 불러오기 또는 이 스킬 폴더 옆의 `../<stage>/SKILL.md` 읽기)가 필요합니다. 어느 경로로도 단계 스킬에 닿지 않으면 흉내 내지 않고 고른 체인과 설치 명령을 보고합니다."
---

# Hyper

- **목적**: 요청과 저장소 근거로 가장 짧은 Hyper 단계 스킬 체인을 고르고, 디스크 상태 파일을 갱신하며 각 단계 산출물을 검증해 끝까지 실행합니다.
- **쓰지 않을 때**: 단일 단계 스킬을 직접 지정했거나, 한 곳 오타·문구·설정 수정, 커밋·푸시 단독 요청, PRD·와이어프레임 패키지, 다이어그램, 단순 질문일 때.
- **입력**: 사용자의 개발 작업 요청, 대상 저장소 파일, 선택적 재개 상태(`.hyper/handoff/`, `.hyper/workflows/<slug>/state.json`, `.hyper/execute/`).
- **산출물**: 한국어 라우팅·단계 선언 줄, `.hyper/workflows/<slug>/state.json` 및 `.hyper/workflows/<slug>.md`, 디스크에서 검증된 단계별 산출물, 한국어 마무리 보고.

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
근거 있는 가장 짧은 단계 스킬 체인을 끝까지 실행해 개발 요청 하나를 검증된 결과로 완결합니다.
</purpose>

<routing_rule>
요청한 결과물이 아래 단계 스킬 하나 이상을 거쳐야 끝나는 개발 결과이거나 사용자가 `hyper`를 이름으로 부르면 이 스킬을 씁니다. 사용자 지시에 따라 이 오케스트레이터는 아래 단계 표, `rules/workflow-routing.ko.md`, `rules/stage-handoff.ko.md`, Sources, 평가 라우트에서만 단계 스킬과 동반 스킬 이름을 씁니다.

| Stage skill | What the stage produces |
|---|---|
| `hyper-research` | `.hyper/research/` 아래 출처가 검증된 리서치 보고서 |
| `hyper-issue` | `hyper:` 블록을 담아 영어로 등록한 이슈와 `.hyper/issues/<slug>/` 레인 배치 명세 |
| `hyper-seo` | `.hyper/seo/<slug>/` 아래 검색 노출 감사, 보고서, 횟수 제한 최적화 루프 |
| `hyper-google-analytics` | `.hyper/google-analytics/<slug>/report.md`에 남기는 GA4 감사·설치·속성 변경·분석·수정 |
| `hyper-google-tagmanager` | `.hyper/gtm/<slug>/report.md`에 남기는 GTM 감사·설치·컨테이너 변경·발화 검증·진단 수정 |
| `hyper-architecture` | 스택 맞춤 아키텍처·도구 셋업·성능 점검 결과, 마지막 단계일 때는 직접 수정 |
| `hyper-database` | `.hyper/database/<slug>/` 점검·브리프, 마지막 단계일 때는 검증된 스키마·무중단 마이그레이션·쿼리·운영 변경 |
| `hyper-mcp` | `.hyper/mcp/<slug>/` 점검 결과, 마지막 단계일 때는 MCP Inspector로 검증한 서버·클라이언트·호스트 변경 |
| `hyper-decision` | `.hyper/decision/<topic>/` 아래 decision API 계약, 질문, 호출 코드, 템플릿, 평가 계획, 감사, 경로 설정 |
| `hyper-design` | 정석 수치 기준과 독립 검토를 거친 UI 디자인·리디자인·연출 화면 또는 `.hyper/design/<slug>/` 브리프·점검 |
| `hyper-frontend` | 실제 브라우저에서 증명한 웹 UI 구현·수정·레퍼런스 매칭 또는 `.hyper/frontend/<slug>/report.md` 점검 보고서 |
| `hyper-feedback` | 제품 언어 변경 요청을 항목별로 반영·검증한 `.hyper/feedback/<slug>/` 보고서(`handoff` 시 `brief.md` 포함) |
| `hyper-debug` | `.hyper/debug/<slug>.md`에 재현과 토글 증명으로 확정한 원인 및 최소 red-to-green 수정(또는 다중 파일 `handoff` 브리프) |
| `hyper-review` | `.hyper/review/<slug>.md`에 내용 정체성으로 묶은 QA 매트릭스, 독립 리뷰 영수증, `passed`·`failed`·`inconclusive`·`fixed` 판정 |
| `hyper-cleanup` | 동작 잠금과 복원 변이 증명을 거친 코드·테스트·주석 정리 보고서 `.hyper/cleanup/<slug>.md` |
| `hyper-data` | 데이터셋 계산 답과 쿼리·행 수·소요 시간·입력 digest를 담은 `.hyper/data/<slug>/report.md` |
| `hyper-handoff` | 단독 이어받기 상태 메모 `.hyper/handoff/<slug>/memo.md`(쓰기·확인 시 단독 꼬리, 이어받기 시 체인 수 제외 재진입) |
| `hyper-imagegen` | 생성·편집한 이미지 한 장 또는 즉시 사용 프롬프트 하나와 `.hyper/imagegen/<topic>/` 검사 기록 |
| `hyper-plan` | `.hyper/plans/<slug>.md`의 의사결정 완결 계획(스스로 실행 단계로 이어짐) |
| `hyper-debate` | 다섯 관점 세 라운드 영수증(`.hyper/debate/<slug>/`)과 1회 승인으로 `.hyper/plans/<slug>.md`를 쓰는 대립형 계획. `hyper-plan`을 대신하며 둘을 한 체인에 넣지 않습니다 |
| `hyper-execute` | 기존 계획을 웨이브별로 실행하고 `.hyper/execute/<slug>/state.json`과 완료 블록으로 마감 |
| `hyper-mass` | 의존 순서가 있는 작업을 `.hyper/mass/<run-key>/` 그래프로 실행 |
| `hyper-loop` | 작업 트리 지문에 묶인 증거와 `final-gate.json`으로 여러 의존 목표를 완주하는 `.hyper/loop/<slug>/` |
| `hyper-skill` | 자체 검증기를 통과한 `skills/<name>/` 스킬 폴더 생성·리팩터링 |
| `hyper-documentation` | 요청 경로의 README, `AGENTS.md`, AI 친화 문서, 런북, 규칙 팩, 프롬프트 산출물과 검증 handoff |
| `hyper-git` | 전달하지 않는 꼬리 뒤에서 커밋 푸시·브랜치 전파·병합을 수행하고 원격 반영을 확인하는 전달 단계 |
| `hyper-deploy` | 준비 판정, 첫 구성, 헬스 체크로 검증된 배포, 설정 변경, 진단 재배포를 남기는 `.hyper/deploy/<slug>/report.md` |

동반 스킬: `hyper-browsing`은 웹 조사형 `hyper-research` 안에서 막힌 출처를 열며(`rules/workflow-routing.ko.md` §3) 체인 칸을 쓰지 않습니다.

쓰지 않을 때: 단계 스킬 하나를 직접 지정한 경우, 한 곳 오타·문구·설정 수정, 커밋·푸시·병합·PR 단독 요청, PRD·와이어프레임(`hyper-prd`), 다이어그램(`hyper-diagram`), 단순 질문.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 근거 있는 가장 짧은 단계 스킬 체인을 끝까지 실행해 개발 요청 하나를 검증된 결과로 완결합니다. |
| Trigger | hyper를 지정하거나 단계 하나를 지정하지 않고 개발 작업을 끝까지 맡길 때 적용합니다. |
| Scope | 작업 분류, 체인 선택, `.hyper/workflows/<slug>/state.json`·`.md` 관리, `../<stage>/SKILL.md`(또는 런타임 스킬 로더) 열기, 디스크 산출물 확인·전달, 보고만 맡습니다. 코드 수정·커밋은 단계 몫입니다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 다음 단계 진입 전 디스크에서 비어 있지 않음을 확인한 산출물과 각 단계를 고른 요청 문구·파일입니다. |
| Tools | [references/runtime-tool-map.ko.md](references/runtime-tool-map.ko.md)에 정의된 중립 능력(파일 읽기·쓰기·검색, `bash <skill-dir>/scripts/hyper-workflow-state.sh` 등 셸 실행, 질문, `../<stage>/SKILL.md` 불러오기)을 씁니다. |
| Loop | 각 단계는 1회 실행하며 내부 반복은 단계가 소유합니다. 결과물 형태 불일치 정지 시 1회만 재라우팅합니다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | 마지막 단계 완료 근거 확인, 단계 정지 시 사유와 해제 행동 1개 보고, 미설치 단계 발견 시 `npx skills add alpoxdev/hypercore --skill <stage>` 보고 시 멈춥니다. |
</instruction_contract>

<activation_examples>
적용 예: 여러 단계 개발 작업을 이어서 완료

제외 예: 커밋과 푸시만 처리
</activation_examples>

<trigger_conditions>
결정적 체인 선택 결정표(위에서 아래로 판정하며 세부 신호는 `rules/workflow-routing.ko.md` 참조):

| # | 요청 신호 | 선택 체인 | 전달 및 상한 규칙 |
|---|---|---|---|
| 1 | `"이어서"` / `"continue"` + 열린 메모·워크플로 상태·실행 상태 존재 | 재개 탐색 순서(`memo` -> `workflows/<slug>/state.json` -> `execute/<slug>/state.json`) | `done`·`skipped` 아닌 첫 단계부터 재시작 |
| 2 | 단일 도메인 완결 작업(DB, MCP, Decision, Design, Frontend, GA4, GTM, Data, Cleanup, Review, Skill, Docs, Imagegen, Deploy, Handoff 쓰기·확인) | `[hyper-research ->]` `<도메인 단계>` `[-> hyper-git]` `[-> hyper-deploy]` | 전달 안 하는 꼬리에 커밋·푸시·병합 단어가 있을 때만 `hyper-git` 추가 |
| 3 | 런타임 실패·간헐 테스트("왜 실패", "에러 원인") | `[hyper-research ->]` `hyper-debug` `[handoff 시 -> hyper-plan]` | `fixed` + 커밋·푸시 단어가 있을 때만 `hyper-git` |
| 4 | 제품 언어 피드백("피드백 반영", "기획 수정") | `[hyper-research ->]` `hyper-feedback` `[handoff 시 -> hyper-plan]` | `hyper-plan` 추가 시 예정된 `hyper-git` 제거 |
| 5 | 이슈 등록 또는 `#1~3` 번호 배치 | `[hyper-research ->]` `hyper-issue`(`--from-hyper`) `-> hyper-plan`(`-> hyper-execute`) | `"등록만"`·`"명세만"`일 때만 `hyper-issue`에서 종료 |
| 6 | 명시적 의존성 그래프("의존성 그래프", "단계별 병렬") 또는 다중 목표 루프("목표 다 끝날 때까지") | `[상류 ->]` `hyper-mass` 또는 `hyper-loop` `[-> hyper-git]` | `hyper-plan`과 한 체인에 넣지 않음 |
| 7 | 명시적 대립형 계획("찬반으로 붙여서 계획", "red team this plan") | `[상류 ->]` `hyper-debate`(`-> hyper-execute`) `[-> hyper-deploy]` | `hyper-plan`을 대체하며 둘을 한 체인에 넣지 않습니다 |
| 8 | 여러 파일 기능·리팩터링·마이그레이션 | `[hyper-research ->]` `[감사·리뷰 단계 ->]` `hyper-plan`(`-> hyper-execute`) `[-> hyper-deploy]` | 핵심 단계 최대 4개, `--plan-only`면 계획 뒤 종료 |
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
각 단계는 1회 실행하며 내부 반복은 단계가 소유합니다. 결과물 형태 불일치 정지 시 1회만 재라우팅합니다.
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/workflow-routing.ko.md](rules/workflow-routing.ko.md)
- [rules/stage-handoff.ko.md](rules/stage-handoff.ko.md)
- [references/runtime-tool-map.ko.md](references/runtime-tool-map.ko.md)
- [references/routing-examples.ko.md](references/routing-examples.ko.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 0입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 0 | 요청과 파일 | 진행 중인 기록을 대조합니다 → `resume` | 재개 지점을 디스크에서 확인했거나 작업 종류를 확정함 | 컨텍스트 압축 뒤 완료된 단계를 중복 실행하거나 상태를 잃는 일을 막음 |
| 1 | `resume` | 근거가 있는 최소 단계를 고릅니다 → `route` | 핵심 단계 4개 이하 체인과 단계별 선택 신호 1개씩 확정 | 근거 없는 단계 추가와 `hyper-plan`·`hyper-debate` 동시 실행을 막음 |
| 2 | `route` | 전달 조건을 정합니다 → `delivery` | 요청하지 않은 배포·푸시 플래그 없이 전달 방식 확정 | 승인 없는 원격 푸시·PR 생성이나 조기 실행을 차단함 |
| 3 | `delivery` | 상태 파일 두 개를 만듭니다 → `state` | 두 상태 파일이 디스크에 생성되고 `[라우팅: ...]` 줄 출력 완료 | 1단계가 작업 트리를 건드리기 전에 복구 기준점을 디스크에 남김 |
| 4 | `state` | 단계에 들어가 지침을 읽습니다 → `stage` | 오케스트레이터 직접 코드 수정 없이 단계가 자체 종료 상태 도달 | 기억만으로 단계 규칙을 흉내 내면 단계별 검증 게이트가 누락됨 |
| 5 | `stage` | 넘길 파일을 확인하고 진행합니다 → `artifact` | 디스크 상태 갱신 및 `hyper-plan` 자동 실행 대조 완료(중복 `hyper-execute` 호출 없음) | 파일 없이 채팅 완료 주장만 믿고 넘기면 다음 단계 입력이 깨짐 |
| 6 | `artifact` | 전체 실행을 검증하고 보고합니다 → `final` | 모든 산출물 경로와 완료 근거를 담은 마무리 보고 출력 | 중간 단계 누락이나 미확인 원격 전달 상태로 완료 선언하는 일을 막음 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 시작할 때 디스크의 기존 핸드오프·워크플로·실행 상태 파일을 먼저 확인했는가? (예/아니오) | 0단계 |
| 2 | 모든 단계가 요청 문구나 읽은 파일을 인용하며 핵심 4단계 이하이고 `hyper-plan`과 `hyper-debate`를 함께 넣지 않았는가? (예/아니오) | 1단계 |
| 3 | 모든 단계 진입·종료마다 `.hyper/workflows/<slug>/state.json`과 `.md`를 갱신하고 `[현재 단계: k/N ...]` 줄을 출력했는가? (예/아니오) | 3단계 |
| 4 | 단계 규칙을 기억으로 처리하지 않고 각 단계의 `SKILL.md`를 실제로 열어 `name` 일치를 확인했는가? (예/아니오) | 4단계 |
| 5 | 완료된 모든 단계의 산출물이 디스크에 비어 있지 않으며 `hyper-plan` 뒤 `hyper-execute`를 중복 호출하지 않았는가? (예/아니오) | 5단계 |
| 6 | 전달 동작이 사용자의 명시적 전달 단어와 일치하며 `hyper-git`·`hyper-deploy` 실행 시 원격 반영까지 확인했는가? (예/아니오) | 5단계 |

출력 템플릿(한국어):

```text
[라우팅: <stage-1> -> <stage-2> | 전달: <mode> | 상태 파일: .hyper/workflows/<slug>/state.json]
[현재 단계: 1/N <stage-1> — 진행 중]
[현재 단계: 1/N <stage-1> — 완료 | 산출물: <artifact-path> | 다음: <stage-2|없음>]
[체크리스트: 1=예 2=예 3=예 4=예 5=예 6=예]
## 마무리 보고
- 실행 체인 및 상태: <단계별 최종 상태>
- 단계별 산출물 및 완료 근거: <디스크 확인 경로와 종료 상태 줄>
- 전달 결과 / 남은 제약: <로컬 커밋 | PR URL | 원격 SHA | 정지 사유와 해제 행동 1개>
```
</workflow>

<required>
- 1단계 전에 `[라우팅: ...]` 줄을, 매 단계 진입·종료마다 `[현재 단계: k/N <stage> — ...]` 줄을 출력합니다.
- 모든 전이마다 `.hyper/workflows/<slug>/state.json`과 `.hyper/workflows/<slug>.md`를 함께 갱신합니다.
- 다음 단계 진입 전에 앞 단계 산출물이 디스크에 비어 있지 않은 상태로 존재하는지 확인합니다.
- 전달 단어와 보고 전용 단어를 소유 단계에 그대로 넘기고 조기 정지 시 해제 행동 하나를 명시합니다.
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: `hyper-research`가 채팅으로 끝났다고 하자마자 `.hyper/research/` 파일 확인 없이 `hyper-plan` 진입 -> 좋은 예: `bash <skill-dir>/scripts/hyper-workflow-state.sh complete`로 디스크 보고서가 비어 있지 않음을 확인한 뒤 진입.
- 나쁜 예: `hyper-plan`이 `Auto-execute: yes`로 실행까지 마쳤는데 오케스트레이터가 `hyper-execute`를 또 호출 -> 좋은 예: `.hyper/execute/<slug>/state.json`만 대조해 완료 처리.
- 나쁜 예: `../hyper-architecture/SKILL.md`가 없는데 기억으로 아키텍처 점검 수행 -> 좋은 예: 즉시 멈추고 `npx skills add alpoxdev/hypercore --skill hyper-architecture` 보고.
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
