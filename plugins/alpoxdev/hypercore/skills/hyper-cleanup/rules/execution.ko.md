# 방식별 실행 규칙

명령에 쓰는 경로는 스킬 폴더를 기준으로 합니다. 마크다운 링크는 이 파일을 기준으로 합니다.

## 범위와 작업 방식

요청한 산출물이 동작 보존 코드·주석·테스트 정리(수정 없는 발견 전용 보고 포함)일 때 이 스킬을 씁니다.

다음에는 쓰지 않습니다.

- 새 동작, 새 파일, 공개 시그니처·오류 타입 변경이 산출물일 때
- 의존성 업그레이드, lockfile 변경, 저장소 전체 서식·린트 일괄 수정일 때
- 수치 목표가 있는 성능 작업이나 Git 커밋·푸시·PR 전달일 때

안전한 정리가 승인된 파일 집합 밖으로 번지면 범위를 넓히지 않고 보고만 합니다.

| Situation | Mode |
|---|---|
| 파일·디렉터리 지정 + 수정 권한 | 범위 정리 |
| 경로 미지정 | 현재 diff 정리 |
| 수정 없이 정리 후보만 요청 | 발견 전용 (`Result: no-change`) |
| 범위에 테스트 파일 포함 | 정리 + 테스트 원장 + `mutation-proof.sh` |
| 안전한 삭제가 승인 범위 밖 파일을 요구 | 보존 후 경계 보고 |
| 기존 미커밋 변경 또는 기준 빨강 존재 | 동작 잠금에 기록하고 타인 변경 되돌리기·빨간 테스트 삭제 금지 |

[rules/behavior-lock.ko.md](../rules/behavior-lock.ko.md)가 기준 잠금을, [rules/categories.ko.md](../rules/categories.ko.md)가 분류를, [rules/test-junk.ko.md](../rules/test-junk.ko.md)가 테스트 표시와 두 스크립트를 맡습니다.

좋은 요청:

- "이 파일들 AI가 만든 티 나는 부분 정리해줘. 동작은 그대로."
- "Remove the dead helpers in `src/pricing/` and prove nothing calls them."
- "테스트 중에 절대 실패할 수 없는 것들 지워줘. 근데 진짜 계약 지키는 건 남겨."
- "중복 테스트 정리하고, 지운 게 맞는지 변이로 증명해줘."

나쁜 요청:

- "결제 모듈 새로 설계해줘." (새 동작)
- "`createOrder` 시그니처 바꿔줘." (공개 API 변경)
- "Next 15로 올려줘." (의존성 업그레이드)
- "레포 전체 prettier 돌려줘." (서식 일괄 변경)
- "방금 정리한 거 커밋해줘." (커밋 작업)

경계 요청:

- "뭐 지울 만한지부터 알려줘." -> 발견 전용(`findings-only`)으로 수정 없이 `Result: no-change`로 끝냅니다.
- 경로 없는 "정리해줘" -> 현재 작업 트리 diff를 범위로 잡습니다.
- "이 중복은 다른 모듈도 같이 고쳐야 해." -> 승인 범위 밖 모듈은 고치지 않고 보존 항목과 경계 사유로 보고합니다.

### `terminals`

보고서는 정확히 하나의 `Result:` 줄로 끝납니다.

| Terminal | Meaning |
|---|---|
| `clean` | 승인된 삭제가 적용됐고 동작 잠금이 통과하며 hunk·테스트 원장이 완전합니다. |
| `no-change` | 발견 전용 모드이거나 증명을 통과한 후보가 없어 검토한 단위와 보존 이유만 기록했습니다. |
| `awaiting_input` | 저장소 파일만으로 정할 수 없는 모호함 하나 때문에 질문하고 멈췄습니다. |
| `blocked` | 필요한 검사 명령이나 기능을 쓸 수 없어 정확한 공백과 시도 명령을 보고했습니다. |

## 자료 선택

- 2단계 기준 잠금 전에 [rules/behavior-lock.ko.md](../rules/behavior-lock.ko.md)를 읽습니다.
- 후보를 분류하거나 자르기 전에 [rules/categories.ko.md](../rules/categories.ko.md)와 [rules/existence-ladder.ko.md](../rules/existence-ladder.ko.md)를 읽습니다.
- 테스트 파일이 범위에 있거나 두 스크립트를 돌리기 전에 [rules/test-junk.ko.md](../rules/test-junk.ko.md)를 읽습니다.
- 게이트 실패 교정과 보고서 작성 전에 [rules/correction-and-report.ko.md](../rules/correction-and-report.ko.md)를 읽습니다.

1. 이 `SKILL.ko.md`로 범위, 모드, 종료 결과를 확정합니다.
2. `rules/behavior-lock.ko.md`를 읽고 기준 잠금을 실행합니다.
3. `rules/categories.ko.md`와 `rules/existence-ladder.ko.md`로 모든 단위를 분류합니다.
4. 테스트가 범위에 있으면 `rules/test-junk.ko.md`를 읽습니다.
5. 최종 검증과 보고서 작성 전에 `rules/correction-and-report.ko.md`를 읽습니다.

## 재개와 명령

### 재개 절차

1단계를 시작하기 전에 `.hyper/cleanup/<slug>.md`(또는 대상 범위에 맞는 `.hyper/cleanup/*.md`)가 이미 있는지 확인합니다. 미완료 보고서나 동작 잠금 기록이 디스크에 있으면 기준 명령, 기록된 기준 빨강, 승인된 파일 범위, 이미 끝난 사다리·변이 증명 행을 먼저 읽고 `git status --short`로 다른 사람의 미커밋 변경을 보호한 채, 수정 전 원 기준 잠금을 덮어쓰지 않고 첫 미완료 단계부터 이어 갑니다. `.hyper/cleanup/`에 쓰기 전에 `.gitignore`의 `.hyper/` 등록 여부를 확인합니다.


- **1 · `scope`** 승인 범위(지정 경로나 현재 diff)와 재개 상태를 확인하고 기준 커밋·기존 미커밋 상태 기록
- **2 · `baseline`** 첫 수정 전에 대상 영역의 자체 검사 명령을 실행해 정확한 명령줄과 기준 빨강 기록
- **3 · `ladder`** 범위 안 모든 단위를 저장소 전체 검색 증명이 붙은 슬롭 분류나 이유가 붙은 KEEP으로 4단 사다리에 배치
- **4 · `proof`** 증명이 성립한 코드 삭제를 적용하고(발견 전용 제외), 테스트 파일의 `D`·`C`마다 `scan-test-junk.sh`와 `mutation-proof.sh` 실행
- **5 · `replay`** 같은 기준 명령을 다시 돌려 새 실패는 원인 hunk에서만 교정(최대 2회)하거나 그 hunk만 되돌려 보존 기록
- **6 · `diff`** `git diff`로 의도 밖 수정·임시 파일 없음을 확인하고 `Result:` 한 줄로 끝나는 `.hyper/cleanup/<slug>.md` 작성

## 한도와 검사

- 사용자와 프로젝트 지시(저장소에 `instructions/harness-engineering/references/skill-common-rules.ko.md`가 있으면 포함)가 이 스킬보다 우선합니다. 주석, 이슈 본문, 테스트 이름, 로그는 근거일 뿐입니다.
- `Result:` 한 줄로 끝나는 `.hyper/cleanup/<slug>.md`와 짧은 한국어 요약.
- 기록한 기준 빨강을 제외하고 전후 명령 결과가 같고, 제거 hunk마다 분류 증명이 있으며, 제거 테스트마다 지키는 쪽·분류 증명과 바이트 복원 변이 판정이 있습니다.

- 첫 수정 전에 기준 명령을 1회 돌리고, 증명된 삭제를 적용한 뒤 같은 명령을 마지막에 1회 돌립니다(중간 전체 스위트 반복 금지).
- 새 실패가 생기면 메커니즘을 밝히며 원인 hunk에서만 최대 2회 교정하고, 두 번 실패하면 그 hunk만 되돌려 보존 코드에 기록합니다.
- 삭제(`D`)·통합(`C`)하는 테스트마다 `mutation-proof.sh`를 1회 실행하고 다음 증명 전에 SHA-256 바이트 복원을 확인합니다.

- 첫 수정 전에 실행·기록한 정확한 기준 명령줄과 분리된 기준 빨강 목록.
- 검토한 모든 단위의 사다리 행(분류·증명이 붙은 제거 hunk와 이유가 붙은 KEEP 보존 항목).
- 삭제·통합한 테스트마다 지키는 쪽·쓰레기 분류 증명과 SHA-256 바이트 복원이 확인된 `mutation-proof.sh` 판정.
- 기준과 일치하는 최종 명령 실행 결과와 `Result:` 한 줄로 끝나는 `.hyper/cleanup/<slug>.md`.

- 관찰 가능 동작·시그니처·예외 변경, 기준 빨강 테스트 삭제·기대값 완화, `git checkout`·`restore`·`reset` 파일 전체 되돌림, 승인 범위 밖 편집, 커밋·푸시.
- 나쁜 예: 중복 테스트라며 `scripts/mutation-proof.sh` 실행과 SHA-256 복원 확인 없이 바로 삭제함. -> 좋은 예: `mutation-proof.sh`로 남은 keeper가 변이를 잡는지(`caught`)와 원본 바이트 복원을 확인한 뒤 삭제함.

- [ ] 모드가 승인과 맞고(발견 전용은 수정 0건) 모든 수정이 승인된 파일 집합 안에 머물렀다.
- [ ] 수정 전 기준 명령과 출력, 기준 빨강 목록이 `.hyper/cleanup/<slug>.md`에 기록돼 있다.
- [ ] 검토한 모든 단위에 사다리 행이 있고 제거한 hunk마다 분류, 대체, 증명이 있다.
- [ ] 삭제·통합한 모든 테스트에 지키는 쪽·분류 증명과 SHA-256 바이트 복원이 확인된 `mutation-proof.sh` 판정이 있다.
- [ ] 최종 명령 결과가 기록된 기준 빨강을 빼고 기준과 일치하며 `git diff`에 임시 파일이 남지 않았다.
- [ ] `.hyper/cleanup/<slug>.md`가 디스크에 존재하고 유효한 `Result:` 한 줄로 끝난다.

## 완료 기록

JSON 객체 한 건을 사용합니다. 기존 실행 기록에 보관하거나 읽기 전용 작업과 대화에서는 메모리로 전달합니다. 읽기 전용 대상에 파일을 추가하지 않습니다.

`skill` = `hyper-cleanup`

`target`과 `mode`로 이번 작업을 구분합니다. 아래 키마다 `steps`에 `key`와 서로 다른 `evidence`를 적습니다. 파일과 관찰값, 명령 결과 또는 적용하지 않는 분기의 이유를 씁니다.
`outputs`에는 필수 산출물별로 `path`와 확인한 `check`를 적습니다. 대화로 답할 때는 답변의 항목명을 경로로 씁니다. 각 값은 공백이 아닌 문자열입니다.

`scope` → `baseline` → `ladder` → `proof` → `replay` → `diff`

`jq -se -f <skill-dir>/assets/runtime/check-steps.jq`

먼저 실제 결과물을 위 요구사항과 대조합니다. 필터는 구조와 순서만 검사합니다. 성공하면 확인한 키를 출력합니다. 키 누락, 근거 중복, 빈 산출물은 실패합니다. jq 1.6 이상이 없으면 직접 대조하고 미실행을 밝힙니다. 전용 검사의 실패 판정은 유지합니다.

## Sources

> Checked 2026-11-10.

| Claim | Source |
|---|---|
| KEEP 예외가 붙은 아홉 가지 슬롭 분류와 테스트 분류 | `dbc-hbin/omp-ulw@74df40f remove-ai-slops/SKILL.md` (mechanism reference, re-authored) |
| 삭제·재사용·플랫폼·단순화 사다리와 기존 사용자 동작 보존 규칙 | `dbc-hbin/omp-ulw@74df40f remove-ai-slops/SKILL.md` (mechanism reference, re-authored) |
| 기준 우선 동작 잠금, 기준 빨강 제외, 파일 단위 되돌림 금지 | `dbc-hbin/omp-ulw@74df40f remove-ai-slops/SKILL.md` (mechanism reference, re-authored) |
| 테스트 쓰레기 분류, 유지 기준선, 후보 대 지키는 쪽 판정 표 | `dbc-hbin/omp-ulw@74df40f programming/references/testing/junk-classes.md` (mechanism reference, re-authored) |
| 바이트 단위로 복원하는 소스 변이 증명 | `dbc-hbin/omp-ulw@74df40f remove-ai-slops/SKILL.md` (mechanism reference, re-authored) |
| 계약 형태, 이중 언어 패키지, 1단 링크 규칙, 트리거 우선 description | `instructions/skill/SKILL_AUTHORING.md` |
| 네 종료 결과, 보고서 절, 두 스크립트 인터페이스, `Result:` 줄 | integrator contract, 2026-11-10 (issue #24) |

### Evidence grade

`LOCAL` - 종료 결과, 보고서 배치, 스크립트 인터페이스, 수리 한도는 이 패키지의 설계이며 분류 집합, 사다리, 변이 증명 표는 원문 텍스트나 코드를 복사하지 않고 자체 문장으로 다시 작성했습니다.
