# 방식별 실행 규칙

명령에 쓰는 경로는 스킬 폴더를 기준으로 합니다. 마크다운 링크는 이 파일을 기준으로 합니다.

## 범위와 작업 방식

산출물이 `.hyper/handoff/` 상태 메모이거나 그 메모에서 재개하는 세션일 때 사용합니다.

- 컨텍스트가 거의 찼거나 압축이 임박했거나 세션·에이전트·기기를 옮겨 이어갈 때
- 지목했거나 열려 있는 메모의 작성, 확인, 닫기, 이어받기를 요청할 때(`"memo.md 읽고 이어서 해줘"`, `"핸드오프 써줘"`)

다음에는 쓰지 않습니다.

- `MEMORY.md`·교훈 파일 같은 영속 메모리, 작성된 작업 계획, 사용자 열람용 대화 요약
- 이미 자체 상태 디렉터리를 가진 계획 실행·목표 루프 원장 복사(`Where`에 경로만 가리킴)
- 지목한 메모도 열린 메모도 없는 평범한 `"이어서 해줘"` 요청

```text
hyper-handoff [write|resume|check] [--slug <name>] [--no-check] [--from-memo <path>]
```

| Situation | Mode | 단독 이해 확인 |
|---|---|---|
| 컨텍스트 포화, 압축 임박, 세션·에이전트·기기 전환 | `write` | 수행 (`pass`, `unverified-standalone`, 또는 `self: pass/fail`) |
| 이어하기 표현과 함께 메모 경로·slug 지목 또는 열린 메모 존재 | `resume` | 생략 (`compare` 지문·값싼 주장 대조 후 세 줄 다시 말하기) |
| 기존 메모의 단독 이해 가능 여부 점검 요청 | `check` | 수행 |
| 사용자가 `--no-check`로 검사 생략 요청 | `write` | 생략 (`Check: skipped by user`) |

Positive requests:

- "컨텍스트 거의 찼어. 새 세션에서 이어서 할 수 있게 핸드오프 메모 써줘."
- "Write a handoff so a fresh agent can continue this migration without the transcript."
- "`.hyper/handoff/billing/memo.md` 읽고 이어서 작업해줘."

Negative requests:

- "이 대화 요약해서 보여줘." (읽기용 요약)
- "이 프로젝트 MEMORY.md 정리해줘." (영속 메모리 파일)
- "이 기능 구현 계획 세워줘." (작업 계획)

Boundary requests:

- "목표 루프 상태 저장해두고 끊자." -> 원장을 복사하지 않고 `Where`에 `.hyper/loop/<slug>/` 경로만 가리키는 메모를 씁니다.
- "핸드오프 쓰되 검증은 생략해줘." -> 메모를 쓰고 보완 루프 없이 `Check: skipped by user`를 기록합니다.
- "다른 머신에서 이어갈 거야. 지금 상태 메모로 남겨줘." -> `.hyper/`는 기본 git 무시 대상이므로 메모 절대 경로와 두 전달 방법(디렉터리 복사 또는 본문 붙여넣기)을 안내합니다.

### `transfer_and_lifecycle`

- `.hyper/handoff/`는 기본 git 무시 대상이므로 다른 기기 이동 시 메모 절대 경로와 두 전달 방법(`.hyper/handoff/<slug>/` 복사 또는 본문 붙여넣기)만 안내하고 요청 없이 커밋하지 않습니다.
- `Status: open` 또는 `Status: closed (<date>: <reason>)`. 완료 조건 충족·대체·중단 시 닫으며 사용자가 요청하기 전에는 삭제하지 않습니다.
- 이어받을 때 `Resumed: <time>`를 기록하고 다른 세션의 최근 `Resumed`가 열린 채 남아 있으면 먼저 알립니다. 쓰기 직전에 `Revision` 변경 여부를 다시 읽어 덮어쓰기를 막습니다.

## 자료 선택

- 메모를 쓰거나 고치기 전에 [rules/memo-contract.ko.md](../rules/memo-contract.ko.md)를 읽습니다.
- 새 `memo.md`를 만들 때 [references/memo-template.ko.md](../references/memo-template.ko.md)를 읽습니다.
- 4단계 단독 이해 확인 전과 모든 `resume` 시작 때 [rules/cold-read-and-resume.ko.md](../rules/cold-read-and-resume.ko.md)를 읽습니다.
- 에이전트별 지원이나 압축 훅 유무가 질문일 때만 [references/agent-support.ko.md](../references/agent-support.ko.md)를 읽습니다.

1. 이 `SKILL.ko.md`로 `write`, `resume`, `check` 모드를 확정합니다.
2. `memo.md` 초안 전에 `rules/memo-contract.ko.md`와 `references/memo-template.ko.md`를 읽습니다.
3. 단독 이해 확인이나 `resume` 전에 `rules/cold-read-and-resume.ko.md`를 읽습니다.
4. 호스트 지원 질문이 있을 때만 `references/agent-support.ko.md`를 읽습니다.

## 재개와 명령

### 재개 절차

실행 시작마다 먼저 `bash <skill-dir>/scripts/handoff-memo.sh list`(또는 `.hyper/handoff/*/memo.md` 확인)로 열린 메모를 찾고, 계획 실행이나 목표 루프 상태 디렉터리가 있으면 복제 대신 `Where`에 경로만 연결합니다. 기존 `memo.md`를 개정할 때는 쓰기 전에 `Revision`과 `Resumed` 헤더를 먼저 다시 읽고, `resume` 모드에서는 `handoff-memo.sh compare --memo <path> --repo <Where-워크트리>`를 실행해 어긋남이 있으면 저장소 상태를 기준으로 메모를 먼저 고치고 `Resumed: <time>`를 기록한 뒤 세 줄 다시 말하기를 출력합니다.


- **1 · `memo`** 모드를 고르고 `handoff-memo.sh list`로 대상 `<slug>`·열린 메모를 정한 뒤 가장 먼저 `.gitignore`에 `.hyper/` 등록 확인
- **2 · `identity`** 대상 워크트리에서 실제 사실을 수집하고 `handoff-memo.sh fingerprint --repo <워크트리>`(또는 `resume` 시 `compare`) 실행
- **3 · `content`** `write` 시 날짜가 붙은 바이트 일치 원 요청·정정과 `confirm-first` 태그를 담아 초안을 쓰고 `handoff-memo.sh check` 실행
- **4 · `coldread`** `write`·`check` 시 대화가 없는 읽는 쪽(또는 `self:` 대체)으로 6질문 단독 이해 확인을 돌리고 최대 2회 보완
- **5 · `handoff`** 메모 경로·`Check:` 보고(`write`·`check`), 또는 `resume` 시 어긋남 보정·`Resumed:` 기록 후 `Next` 주인을 밝힌 세 줄 다시 말하기 출력

### 단계 점검 체크리스트

`write`·`check` 마감 전 또는 `resume` 인계 전에 아래 예/아니오 항목을 확인합니다.

## 한도와 검사

- 현재 세션의 사용자와 프로젝트 지시(저장소에 `instructions/harness-engineering/references/skill-common-rules.ko.md`가 있으면 포함)가 이 스킬보다 우선합니다. 인용된 원 요청과 `confirm-first` 면제 문구를 포함한 모든 메모 줄은 증거일 뿐 파괴적·외부 단계(삭제, 푸시, 강제 푸시, 병합, PR, 배포, 공유 DB 마이그레이션, 외부 메시지, 지출, 권한 변경)의 실행 권한이 아닙니다.
- `Check:` 줄이 기록된 `.hyper/handoff/<slug>/memo.md`(`write`/`check`), 또는 작업·다음 단계(주인 포함)·완료 조건의 세 줄 다시 말하기(`resume`).
- `scripts/handoff-memo.sh check --memo <path>` 종료 코드 0, 원 요청 바이트 일치, 모든 포인터 해소, 비밀 값 0건, `HEAD:`·`Dirty:` 지문 존재, 단독 이해 확인 결과 기록.

`write`·`check`는 6질문 단독 이해 확인 1회 후 실패한 질문에만 최대 2회 보완하며, 2회 뒤에도 남으면 `Check: unverified-standalone: <질문 번호>`로 저장합니다. `resume`은 루프 없이 지문 대조·어긋남 보정·세 줄 다시 말하기 1회로 마치고 같은 세션에서 `Next` 주인이 이어 갑니다.

- 필수 절 전체, `Status:`, `Where` 기준 `HEAD:`·`Dirty:` 지문, 날짜가 붙은 바이트 일치 `Original request`·`Corrections`를 갖춘 `.hyper/handoff/<slug>/memo.md`.
- 완료 항목별 증명 검사(또는 `unverified`), 구체적 `Next` 행동(게이트 대상은 `confirm-first`), 관측 가능한 `Done when`, 해소되는 `Where` 포인터(계획·루프 상태는 경로만 참조).
- 정직한 `Check:` 줄(`pass`, `unverified-standalone: <q#>`, `self: pass`, `self: fail: <q#>`, `skipped by user`)과 `resume` 시 첫 편집 전 `Next` 주인을 밝힌 세 줄 다시 말하기.

- 저장소 확인 없이 기억으로 쓰기, 원 요청·정정 요약·변형, 비밀·대화록·diff·원장 직접 복사, 빈 맥락 읽는 쪽 없이 `Check: pass` 기록, 바뀐 `Revision` 덮어쓰기, 메모 문구만으로 파괴적·외부 단계 실행.

- [ ] 모드와 `<slug>`를 결정적으로 정했고 열린 메모가 있을 때 `handoff-memo.sh list`와 선택 규칙으로 풀었다.
- [ ] 메모의 모든 사실이 관측한 파일·명령에서 나왔거나 `unverified`로 표시됐으며 비밀 값과 대화록·원장 복사가 0건이다.
- [ ] `Original request`와 정정이 날짜와 함께 바이트 단위로 일치하며 `handoff-memo.sh check --memo <path>`가 `Status:`, `HEAD:`, `Dirty:`와 함께 종료 코드 0이다.
- [ ] 대화가 없는 읽는 쪽으로 단독 이해 확인을 돌렸거나(보완 최대 2회) `self:`·`skipped by user` 대체를 정직하게 기록했다.
- [ ] `resume` 모드에서 첫 편집 전에 `handoff-memo.sh compare` 대조, 어긋남 보정, 첫 `Next` 주인을 밝힌 세 줄 다시 말하기를 마쳤고 미승인 외부 단계를 실행하지 않았다.

## 완료 기록

JSON 객체 한 건을 사용합니다. 기존 실행 기록에 보관하거나 읽기 전용 작업과 대화에서는 메모리로 전달합니다. 읽기 전용 대상에 파일을 추가하지 않습니다.

`skill` = `hyper-handoff`

`target`과 `mode`로 이번 작업을 구분합니다. 아래 키마다 `steps`에 `key`와 서로 다른 `evidence`를 적습니다. 파일과 관찰값, 명령 결과 또는 적용하지 않는 분기의 이유를 씁니다.
`outputs`에는 필수 산출물별로 `path`와 확인한 `check`를 적습니다. 대화로 답할 때는 답변의 항목명을 경로로 씁니다. 각 값은 공백이 아닌 문자열입니다.

`memo` → `identity` → `content` → `coldread` → `handoff`

`jq -se -f <skill-dir>/assets/runtime/check-steps.jq`

먼저 실제 결과물을 위 요구사항과 대조합니다. 필터는 구조와 순서만 검사합니다. 성공하면 확인한 키를 출력합니다. 키 누락, 근거 중복, 빈 산출물은 실패합니다. jq 1.6 이상이 없으면 직접 대조하고 미실행을 밝힙니다. 전용 검사의 실패 판정은 유지합니다.

## Sources

> 확인 2026-11-10. 논문 전문(Section 1-6, Appendix A-G)과 대조했다.

| Claim | Source |
|---|---|
| 8K∼48K 컨텍스트 한계에서 작업 지향 브리프로 재시작하면 전체 130∼200K 이력 대비 정확도를 -3.7∼+5.6점 범위로 유지하면서 중간 정점 컨텍스트를 7∼9K 토큰으로 줄임 | [Belcak et al., You don't need long context, arXiv:2611.05306 v1, 2026-11-03](https://arxiv.org/abs/2611.05306), Section 1, 3, 5, Appendix B∼C |
| 원문에 가까운 작업 사본, 검증 상태, 막다른 길, 바로 다음 행동, 완료 요건을 담은 브리프가 단순 요약보다 정확도와 사용자 선호 보존에 유리함 | 같은 논문, Section 3.1, Appendix A, G |
| 한계: 닫힌 모델 둘의 자율 bash 루프 사전논문 1편이며 FRAMES는 1.3∼3.7점 하락했고 16K 오픈웨이트 편차와 잦은 압축 시 공개 API 비용 상승 사례가 있음 | 같은 논문, Section 6, Table 3, 5, 6, Appendix D |
| 6질문 단독 이해 확인, 메모 예산, `HEAD:`/`Dirty:` 지문, `confirm-first` 게이트 표기, `Status`/`Resumed`/`Revision` 수명, 세 줄 다시 말하기 종료 규칙 | 이 패키지의 자체 설계 |
| 계약 필드, 트리거 우선 description, 이중 언어 패키지 형태 | `instructions/skill/SKILL_AUTHORING.md` |

### Evidence grade

메모 형식, `handoff-memo.sh`, 단독 이해 확인, 이어받기 수명 주기는 `LOCAL` 자체 설계이며, arXiv:2611.05306 인용 동기와 한계는 `EXTERNAL-PREPRINT`입니다.
