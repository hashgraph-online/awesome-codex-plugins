---
name: hyper-issue
description: "구현용 이슈를 등록하거나 지정한 이슈를 작업 범위별로 묶을 때 사용합니다. 이슈 댓글만 작성 요청에는 쓰지 않습니다."
compatibility: "이슈 읽기·쓰기용 인증된 트래커 CLI(예: GitHub CLI), 증거 수집용 파일 읽기·검색, `.hyper/issues/` 쓰기 권한이 필요합니다. 레인 인계는 `hyper`를 이름으로 불러오거나 이 스킬 폴더 옆의 `../hyper/SKILL.md`를 읽으며, 쓰기 가능한 트래커가 없으면 `.hyper/issues/<slug>/drafts/`에 초안을 저장합니다."
---

# Hyper Issue Skill

- **목적**: 새 세션 에이전트가 대화 없이 구현할 수 있는 영어 이슈(`hyper:` 범위 블록 포함)를 작성하고, 고정 이슈 묶음을 쓰기 경로가 겹치지 않는 레인 명세(`.hyper/issues/<slug>/batch.md`)로 묶어 필요 시 `hyper`에 넘깁니다.
- **쓰지 않을 때**: 배치 없는 단일 이슈 코드 직접 구현, 계획 파일·README·일반 문서 작성, 새 기록 없는 단순 이슈 조회·댓글·닫기일 때.
- **입력**: 확인된 결함·결정된 작업 설명, 열린 이슈 조건식, 또는 이슈 번호(`#1~3`)와 선택 플래그(`--draft-only`, `--no-write`, `--no-run`, `--from-hyper`).
- **산출물**: 검증된 영어 트래커 이슈(또는 `.hyper/issues/<slug>/drafts/` 초안), `.hyper/issues/<slug>/batch.md` 레인 명세, 조건 충족 시 `hyper` 인계.

<output_language>
새 세션 에이전트가 바로 읽도록 이슈 제목과 본문은 평이한 명령형 영어로 작성하며(`##` 제목과 `hyper:` YAML 키 원문 유지), 사용자에게 보이는 보고서·배치 명세·실행 메모·질문은 기본으로 한국어로 작성합니다(`instructions/harness-engineering/references/skill-common-rules.ko.md`).
</output_language>

<purpose>
구현 가능한 항목별 자기완결 영어 이슈와 겹치지 않는 레인 배치 명세를 만들고 필요 시 `hyper`로 인계합니다.
</purpose>

<routing_rule>
먼저 요청한 결과물을 확인하고 작업 방식을 정한 뒤 수정합니다.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 구현 가능한 항목별 자기완결 영어 이슈와 겹치지 않는 레인 배치 명세를 만들고 필요 시 `hyper`로 인계합니다. |
| Trigger | 구현용 이슈를 등록하거나 지정한 이슈를 작업 범위별로 묶을 때 적용합니다. |
| Scope | 읽기 전용 저장소 조사, 중복 검색, 영어 본문 작성, 트래커 기록·재확인, `.hyper/issues/<slug>/batch.md` 저장, `hyper` 호출까지 맡습니다. 구현·커밋·푸시·PR은 후속 단계 몫입니다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 실제 읽은 `path:line`, 읽기 전용 재현 출력, 기록된 중복 질의, 쓰기 후 다시 읽은 이슈 URL입니다. 미확정 원인은 `Assumption:`으로 적습니다. |
| Tools | 트래커 CLI, 파일 읽기·검색, 읽기 전용 셸, 인계용 `../hyper/SKILL.md`(또는 런타임 스킬 로더)를 씁니다. |
| Loop | 후보당 1회 패스입니다. 쓰기 성공 여부가 불확실하면 재시도 전 트래커를 먼저 조회해 중복 생성을 막고 `hyper` 인계는 최대 1회만 합니다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | 모든 후보가 등록·초안·차단 사유와 함께 정리되고 요청된 명세가 저장됐으며 조건에 맞게 `hyper`를 호출(또는 생략)했을 때 종료합니다. |
</instruction_contract>

<activation_examples>
적용 예: 구현 이슈 등록

제외 예: 이슈 댓글만 작성
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
후보당 1회 패스입니다. 쓰기 성공 여부가 불확실하면 재시도 전 트래커를 먼저 조회해 중복 생성을 막고 `hyper` 인계는 최대 1회만 합니다.
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/issue-contract.ko.md](rules/issue-contract.ko.md)
- [rules/batch-selection.ko.md](rules/batch-selection.ko.md)

선택한 작업에 필요한 자료

- [issue-body-template.ko.md](references/issue-body-template.ko.md)
- [batch-manifest.ko.md](references/batch-manifest.ko.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 0입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 0 | 요청과 파일 | 등록과 묶음을 구분합니다 → `mode` | 모드, 트래커 상태, 인계 여부가 기록됨 | 중복 이슈 생성이나 `--from-hyper` 상태의 재귀 `hyper` 호출을 막음 |
| 1 | `mode` | 기대 동작과 관찰을 정리합니다 → `facts` | 기대·관측 동작, `touches` 경로, `verify` 명령 확보 | 추측한 파일 경로는 배치 실행 시 병렬 레인 충돌을 일으킴 |
| 2 | `facts` | 중복과 게시 권한을 확인합니다 → `duplicates` | 중복 질의 로그와 후보별 쓰기 방식 확정 | 중복 확인 없이 생성하면 열린 이슈와 겹치는 중복 티켓이 쌓임 |
| 3 | `duplicates` | 영어 초안을 검사합니다 → `draft` | 영어 본문과 유효한 `hyper:` 블록 준비(또는 `--draft-only` 시 `drafts/` 저장) | 범위·검증 명령·`hyper:` 블록이 깨지면 새 세션 구현자가 착수할 수 없음 |
| 4 | `draft` | 등록 결과를 다시 읽습니다 → `tracker` | 트래커 출력에서 이슈 번호·URL 및 본문 반영 재확인 완료 | 쓰기 후 다시 읽지 않으면 잘림이나 조용한 실패를 놓침 |
| 5 | `tracker` | 겹치는 경로를 분리합니다 → `batch` | 레인 표와 제외 사유가 담긴 비어 있지 않은 `batch.md` 디스크 확인 | 병렬 레인의 쓰기 집합이 겹치면 웨이브 실행 중 충돌이 남 |
| 6 | `batch` | 확인한 목록을 인계합니다 → `handoff` | `batch.md` 기반 `hyper` 1회 시작 또는 한국어 완료 보고 출력 | `batch.md` 생성 전 인계나 `--from-hyper` 재호출은 무한 루프와 누락을 부름 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 이슈를 만들기 전에 기존 `.hyper/issues/` 파일 확인과 트래커 중복 검색 로그 기록을 마쳤는가? (예/아니오) | 0단계 |
| 2 | 모든 새 이슈 본문이 영어이며 필수 절, 미확정 원인의 `Assumption:`, 실제 `path:line`에서 뽑은 유효한 `hyper:` 블록을 갖췄는가? (예/아니오) | 3단계 |
| 3 | 생성·갱신한 모든 트래커 이슈를 다시 읽어 번호, URL, `hyper:` 블록 보존을 확인했는가? (예/아니오) | 4단계 |
| 4 | `.hyper/issues/<slug>/batch.md`가 디스크에 존재하며 병렬 레인 간 `touches` 경로가 전혀 겹치지 않는가? (예/아니오) | 5단계 |
| 5 | 운영 코드를 수정하지 않았고 `--from-hyper`·`--no-run`·`--draft-only`일 때 `hyper` 호출을 건너뛰었는가? (예/아니오) | 6단계 |
</workflow>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: 저장소를 열지 않고 `touches: [src/auth/*]`를 추측 기재 -> 좋은 예: 1단계에서 실제 파일을 확인해 구체 경로만 `hyper:`에 기록.
- 나쁜 예: 타임아웃 직후 트래커 조회 없이 곧바로 `gh issue create` 재실행 -> 좋은 예: 트래커 목록을 먼저 다시 읽어 중복 생성 방지.
- 나쁜 예: 둘 다 `package.json`을 수정하는 두 이슈를 서로 다른 병렬 레인에 배치 -> 좋은 예: 같은 레인에 순서대로 넣거나 `depends_on`으로 분리.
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
