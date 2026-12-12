---
name: hyper-debug
description: "오류나 간헐적 실패를 재현하고 원인을 검증할 때 사용합니다. 새 기능 기획 요청에는 쓰지 않습니다."
compatibility: "파일 읽기·검색·편집과 재현 및 런타임 자체 검사를 돌릴 셸 기능이 필요하다. 실패하는 프로그램이 이 환경에서 실행돼야 하며, 실행할 수 없으면 원인 대신 빠진 접근을 보고한다. 재현에 필요한 경우만 네트워크를 사용한다. 근거 검사는 jq 1.6 이상을 쓴다."
---

# Hyper Debug

- **목적**: 보고된 런타임 실패를 먼저 재현하고, 최소 두 개의 경쟁 가설을 런타임 관찰로 가른 뒤, 이긴 원인을 토글로 증명하며 명시적 허락이 있을 때만 최소 수정을 적용한다.
- **쓰지 않을 때**: 배포·컨테이너·호스팅 계층 장애 복구, UI 문구·배치 변경, 실패가 없는 새 기능 계획, 정상 코드 리뷰, git 커밋·푸시 요청.
- **입력**: 실패 보고(스택 트레이스, 실패 테스트, 잘못된 출력, 크래시, 멈춤, 간헐 증상)와 대상 코드베이스 및 런타임 실행 권한.
- **산출물**: `Result:` 종료 상태 한 줄로 끝나는 재실행 가능한 `.hyper/debug/<slug>.md` 일지, 한국어 요약 보고, 그리고 요청 시 red-to-green 증명이 붙은 최소 수정.

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
보고된 실패가 왜 일어나는지 밝히고, 재현과 토글로 증명하며, 허락받았을 때만 고친다.
</purpose>

<routing_rule>
먼저 요청한 결과물을 확인하고 작업 방식을 정한 뒤 수정합니다.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 보고된 실패가 왜 일어나는지 밝히고, 재현과 토글로 증명하며, 허락받았을 때만 고친다. |
| Trigger | 오류나 간헐적 실패를 재현하고 원인을 검증할 때 적용합니다. |
| Scope | 증상이 닿는 코드·로그·테스트·설정을 읽고, 최소 안전 재현을 만들고, probe를 돌리고, `.hyper/debug/<slug>.md`를 쓴다. 소스는 `minimal-fix` 모드에서 확정된 원인 지점만 고친다. 배포, 운영 쓰기, 데이터 삭제, 의존성 업그레이드, 커밋은 범위 밖이다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 런타임 값과 출력을 만든 명령과 함께 원문 인용한다. 코드 읽기는 런타임 관찰과 토글 전까지 가설이다. 모든 주장은 `path:line`, 명령, 로그 줄로 출처를 밝힌다. |
| Tools | 파일 읽기·검색·편집과 런처·테스트 러너·런타임 진단용 셸 기능. 빠진 기능은 영향과 함께 보고하고 관찰값을 지어내지 않는다. |
| Loop | 경계가 있는 가설 루프다. 재현·관찰 뒤 가설을 확정·반박·교체한다. 두 라운드 연속 실패 시 세 방향 재구성을 1회 실행하고, 그 뒤 두 라운드 더 실패하면 `unconfirmed`로 끝낸다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | 일지 `Result:` 줄에 종료 상태 하나(`confirmed`, `fixed`, `handoff`, `unconfirmed`, `awaiting_input`, `blocked`)를 적는다. |
</instruction_contract>

<activation_examples>
적용 예: 충돌 원인 확인 후 수정

제외 예: 새 기능 기획
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
실행 규칙에서 다음 항목을 먼저 대조합니다. `terminals`
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
경계가 있는 가설 루프다. 재현·관찰 뒤 가설을 확정·반박·교체한다. 두 라운드 연속 실패 시 세 방향 재구성을 1회 실행하고, 그 뒤 두 라운드 더 실패하면 `unconfirmed`로 끝낸다.
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/working-loop.ko.md](rules/working-loop.ko.md)
- [rules/hypotheses-and-escalation.ko.md](rules/hypotheses-and-escalation.ko.md)
- [rules/flaky-triage.ko.md](rules/flaky-triage.ko.md)
- [rules/fix-and-proof.ko.md](rules/fix-and-proof.ko.md)

선택한 작업에 필요한 자료

- [runtime-evidence.ko.md](references/runtime-evidence.ko.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 1입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
단계마다 실행 규칙의 `[현재 단계: …]` 표시를 출력합니다.
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 1 | 요청과 파일 | 증상과 권한을 적습니다 → `scope` | 일지 머리말에 증상, 모드, 런타임, 런처가 기록됨 | 모드 고정 없이 건드리면 허락 없는 소스 편집이 발생함 |
| 2 | `scope` | 한 번 재현합니다 → `repro` | 실패 명령, 작업 폴더, 입력, 실패 출력이 일지에 기록됨 | 재현이 없으면 무엇이 고쳐졌는지 증명할 수 없음 |
| 3 | `repro` | 반복 여부를 봅니다 → `class` | 결정적 실패 여부 또는 간헐 분류가 일지에 기록됨 | 간헐 실패를 분류 없이 추측하면 sleep·retry로 가리게 됨 |
| 4 | `class` | 대안 가설을 비교합니다 → `hypotheses` | 일지 가설 표에 직교 가설 2개 이상이 기록됨 | 단일 가설만 세우면 확증 편향으로 오진하게 됨 |
| 5 | `hypotheses` | 가설별로 구분되는 검사를 실행합니다 → `probe` | 열린 가설이 확정·반박되거나 라운드 상한에 도달함 | 기록 없는 probe나 요약 인용은 잔여 코드와 오판을 남김 |
| 6 | `probe` | 원인 조건을 켜고 끕니다 → `toggle` | 토글 전후 출력이 원문 그대로 일지에 기록됨 | 코드 읽기나 상관관계만으로는 인과 증명이 되지 않음 |
| 7 | `toggle` | 승인 범위만 고칩니다 → `fix` | 전후 Red/Green 출력 또는 `handoff` 브리프가 기록됨(`findings-only`는 무편집 유지) | 토글 증명 전 수정이나 범위 확대는 새 회귀를 만듦 |
| 8 | `fix` | 진단용 코드를 제거합니다 → `cleanup` | 트리에 계측 잔여물이 0개이고 허락된 변경만 남음 | 남은 `console.log`·`print`·`dbg!`가 운영 diff를 오염시킴 |
| 9 | `cleanup` | 진단 기록을 마칩니다 → `result` | 유효한 `Result:` 줄이 적힌 일지가 저장되고 한국어 요약이 출력됨 | 일지나 종료 상태가 빠지면 재실행과 후속 인계가 끊김 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 원인을 세우거나 확정하기 전에 실패하는 재현 명령과 원문 출력을 일지에 남겼는가? (예/아니오) | 2단계 |
| 2 | 서로 다른 런타임 관찰을 예측하는 경쟁 가설이 최소 2개 기록되었는가? (예/아니오) | 4단계 |
| 3 | 이긴 원인을 토글로 증명했는가(불가능할 때 `Assumption:`과 함께 `unconfirmed`로 내렸는가)? (예/아니오) | 6단계 |
| 4 | 네 가지 금지 수정(재시도 래퍼, 더 긴 대기, 격리, 테스트 삭제)을 하나도 쓰지 않았는가? (예/아니오) | 7단계 |
| 5 | `git diff`에 계측 잔여물과 무허가 편집이 없고 `.hyper/debug/<slug>.md`가 `Result:` 한 줄로 끝나는가? (예/아니오) | 8단계 |
</workflow>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: `checkout.ts:88`만 읽고 재현·토글 없이 곧바로 `item?.id`를 패치함 -> 좋은 예: 정확한 `TypeError`를 먼저 재현하고 왜 `item`이 `undefined`인지 경쟁 가설 2개를 세워 토글로 증명한 뒤 허락된 수정을 적용함.
- 나쁜 예: 간헐 테스트를 통과시키려고 `sleep(1000)`을 늘리거나 `@retry(3)`를 붙임 -> 좋은 예: `rules/flaky-triage.ko.md`에 따라 경합·순서 의존·실제 경쟁을 먼저 분류하고 동기화나 상태 누수를 고침.
- 나쁜 예: `console.log("DBG", payload)`를 파일에 남기거나 `.hyper/debug/<slug>.md` 작성을 생략함 -> 좋은 예: 추가한 probe를 모두 일지에 기록한 뒤 8단계에서 완전히 지우고(`git diff` 확인) `Result:` 줄로 일지를 마감함.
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
