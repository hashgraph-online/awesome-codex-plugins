---
name: hyper-cleanup
description: "동작을 보존하며 코드를 정리하거나 중복 시험을 제거할 때 사용합니다. 새 기능 추가 요청에는 쓰지 않습니다."
compatibility: "파일 읽기·검색·편집, 셸, 프로젝트 자체 테스트·검사 명령이 필요하다. 번들 스크립트는 bash 3.2+, jq, 바이트 복원 확인용 shasum이 필요하다."
---

# Hyper Cleanup

- **목적**: 이미 동작하는 코드베이스에서 관찰 가능한 동작을 바꾸지 않고 수정 전 기준 잠금과 바이트 복원 변이 증명으로 불필요한 코드·주석·중복 테스트를 정리합니다.
- **쓰지 않을 때**: 새 기능 추가, 공개 API 시그니처 변경, 의존성 업그레이드, 저장소 전체 일괄 포맷팅, 성능 목표 달성, 커밋·푸시에는 쓰지 않습니다.
- **입력**: 지정된 파일·디렉터리 또는 현재 작업 트리 diff(재개 시 기존 `.hyper/cleanup/<slug>.md` 잠금·보고서).
- **산출물**: 승인된 범위 안의 동작 보존 정리 수정과 `Result:` 종료 상태(`clean`, `no-change`, `awaiting_input`, `blocked`) 한 줄로 끝나는 `.hyper/cleanup/<slug>.md`.

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
관찰 가능한 동작을 그대로 유지한 채 기준 잠금과 변이 증명으로 검증된 불필요 코드·주석·테스트만 제거합니다.
</purpose>

<routing_rule>
먼저 요청한 결과물을 확인하고 작업 방식을 정한 뒤 수정합니다.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | 관찰 가능한 동작을 그대로 유지한 채 기준 잠금과 변이 증명으로 검증된 불필요 코드·주석·테스트만 제거합니다. |
| Trigger | 동작을 보존하며 코드를 정리하거나 중복 시험을 제거할 때 적용합니다. |
| Scope | 요청이 지정한 파일(없으면 현재 diff)만 수정합니다. 증명용으로 읽는 호출자·이웃 모듈·테스트는 읽기 전용 맥락입니다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 수정 전 기준 명령 출력, 저장소 전체 참조 검색, 제거 hunk별 분류 증명, 삭제·통합 테스트별 SHA-256 복원 변이 판정. |
| Tools | 기능 단위로만 요구합니다: 파일 읽기·검색·편집, 셸, 프로젝트 검사 명령, [scripts/scan-test-junk.sh](scripts/scan-test-junk.sh), [scripts/mutation-proof.sh](scripts/mutation-proof.sh). |
| Loop | 기준 실행 1회 -> 증명된 삭제 + 변이 증명 -> 최종 실행 1회. 새 실패는 원인 hunk에서만 최대 2회 고치고 안 되면 그 hunk만 되돌려 보존으로 적습니다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | 보고서 마지막 `Result:` 줄에 `clean`, `no-change`, `awaiting_input`, `blocked` 중 하나가 기록됩니다. |
</instruction_contract>

<activation_examples>
적용 예: 중복 시험 제거

제외 예: 새 기능 추가
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
실행 규칙에서 다음 항목을 먼저 대조합니다. `terminals`
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
기준 실행 1회 -> 증명된 삭제 + 변이 증명 -> 최종 실행 1회. 새 실패는 원인 hunk에서만 최대 2회 고치고 안 되면 그 hunk만 되돌려 보존으로 적습니다.
</loop_policy>

<language_and_translation_default>
결과물별 지정 언어와 기계 판독용 표기를 유지합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/categories.ko.md](rules/categories.ko.md)
- [rules/existence-ladder.ko.md](rules/existence-ladder.ko.md)
- [rules/behavior-lock.ko.md](rules/behavior-lock.ko.md)
- [rules/test-junk.ko.md](rules/test-junk.ko.md)
- [rules/correction-and-report.ko.md](rules/correction-and-report.ko.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 1입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 1 | 요청과 파일 | 수정 범위를 정합니다 → `scope` | 승인 파일 목록, 읽기 전용 맥락 목록, 초기 작업 트리 상태가 기록됨 | 범위를 잠그지 않고 자르면 타인의 미커밋 수정이나 범위 밖 모듈을 훼손함 |
| 2 | `scope` | 기준 검사를 실행합니다 → `baseline` | 동작 잠금에 명령줄, 종료 코드, 기존 실패 테스트 목록이 남음 | 수정 전 기준이 없으면 기존 빨강과 정리 회귀를 구분할 수 없음 |
| 3 | `baseline` | 제거와 유지 근거를 분류합니다 → `ladder` | 삭제 후보와 보존 항목 모두 사다리 표에 기록됨 | 분류·참조 검색 없이 지우면 공개 export나 경계 가드가 잘려 나감 |
| 4 | `ladder` | 삭제 근거를 확인하고 변형을 복원합니다 → `proof` | 제거 hunk마다 분류 증명이 있고 삭제·통합 테스트마다 SHA-256 복원이 확인된 변이 판정이 있음 | 변이 증명 없이 테스트를 지우면 실제 회귀 방어망이 조용히 사라짐 |
| 5 | `proof` | 기준 검사를 반복합니다 → `replay` | 파일 단위 `git checkout`·`restore` 없이 최종 검사 결과가 기준 잠금과 일치함 | 파일 전체 되돌리기는 유효한 정리 hunk나 기존 사용자 변경까지 날림 |
| 6 | `replay` | 최종 변경을 검토합니다 → `diff` | 잠금, 사다리, 제거 hunk, 테스트 원장, 보존 코드, `Result:` 줄이 담긴 보고서가 디스크에 저장됨 | 기록 없는 삭제는 검토자가 안전성을 재현할 수 없음 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 첫 수정 전에 정확한 기준 명령을 실행·기록했고 기존 미커밋 변경과 기준 빨강을 분리했습니까? (예/아니오) | 2단계 |
| 2 | 제거한 모든 hunk가 승인된 파일 집합 안에 있으며 공개 API 변경 없이 분류와 저장소 전체 참조 증명을 갖췄습니까? (예/아니오) | 3단계 |
| 3 | 삭제(`D`)·통합(`C`)한 모든 테스트에 지키는 쪽·분류 증명과 SHA-256 바이트 복원이 확인된 `mutation-proof.sh` 판정이 있습니까? (예/아니오) | 4단계 |
| 4 | 기준 빨강 삭제나 단언 약화 없이 동일 기준 명령의 최종 실행 결과가 기준 잠금과 일치합니까? (예/아니오) | 5단계 |
| 5 | `.hyper/cleanup/<slug>.md`를 디스크에서 다시 읽어 유효한 `Result:` 한 줄로 끝나는지 확인했습니까? (예/아니오) | 6단계 |
</workflow>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: `src/pricing/` 폴더 안만 검색해보고 안 쓴다며 도우미 함수를 삭제함. -> 좋은 예: 저장소 전체 참조 검색으로 호출자가 0건이고 공개 export가 아님을 증명한 뒤에만 삭제함.
- 나쁜 예: 원래부터 실패하던 테스트를 지우거나 정리가 바꾼 출력에 맞춰 테스트 단언을 넓힘. -> 좋은 예: 기준 빨강은 잠금에 그대로 기록해 보존하고 단언이 깨지면 해당 정리 hunk를 되돌림.
- 나쁜 예: 실패한 hunk 하나를 취소하려고 `git restore src/foo.ts`로 파일 전체를 덮어씀. -> 좋은 예: 실패 원인 hunk만 정밀 편집으로 되돌려 다른 유효 hunk와 기존 사용자 수정을 보존함.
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
