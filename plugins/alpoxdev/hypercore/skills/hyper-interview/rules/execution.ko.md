# 방식별 실행 규칙

명령에 쓰는 경로는 스킬 폴더를 기준으로 합니다. 마크다운 링크는 이 파일을 기준으로 합니다.

## 범위와 작업 방식

직접 호출되면 현재 대화의 관련 맥락을 이어받으며, 구현 요청이 함께 있었으면 요약 확인 시점까지 그 범위를 유지하되 이후 사용자의 범위 변경 지시를 우선합니다.

- 호출: `"/hyper-interview 주문 내역 CSV 내보내기"`는 인터뷰를 시작하며, `"hyper-interview로 내보내기 요구사항 정리하고 바로 구현해줘"`는 요약 확인 뒤 범위 내 구현까지 허용합니다.
- 호출하지 않음: `"CSV 내보내기 추가하고 필요한 건 물어봐"`는 직접 호출 없는 일반 작업이며, `"hyper-interview가 무슨 일을 하나요?"`는 기능 설명 질문입니다.
- 경계: `"/hyper-interview 정산 파일 요구사항만 정리해 주세요"`는 확인된 요약에서 멈추며, 주제 없는 `"/hyper-interview"`는 주제 질문 하나부터 시작합니다.

## 자료 선택

- 호스트별 수동 호출 선택 스위치를 확인하거나 손볼 때만 [references/runtime-invocation.ko.md](../references/runtime-invocation.ko.md)를 읽습니다.
- 이 스킬 패키지를 유지보수하거나 평가할 때만 [assets/evals/hyper-interview-cases.jsonl](../assets/evals/hyper-interview-cases.jsonl)을 읽습니다.

1. 명시적 호출 시 이 `SKILL.ko.md`를 읽습니다(일반 인터뷰 실행에는 추가 지원 파일이 필요 없음).
2. 유지보수 점검 때만 `references/runtime-invocation.ko.md` 또는 `assets/evals/hyper-interview-cases.jsonl`을 읽습니다.

## 재개와 명령

### 재개 절차

질문을 내보내기 전에 현재 대화의 이전 인터뷰 답변과 컨텍스트 압축 대비용 `.hyper/interview/<slug>.md` 상태 파일이 있는지 먼저 읽습니다. 이미 확정된 사용자 결정, 누적 질문 횟수(`k/8`), 위임 기본값, 남은 미결 항목을 복원하여 이미 답을 받은 질문을 다시 묻거나 확인되지 않은 초안을 `confirmed`로 취급하지 않습니다.


- **1 · `optin`** 명시적 `hyper-interview` 호출과 재개 상태를 확인하고 저장소 코드·테스트·문서로 현재 사실 먼저 조사
- **2 · `question`** 결과·범위·재작업 비용을 가장 크게 바꾸는 미결 항목 하나를 골라 선택지 결과와 권장안을 붙여 질문 1개 제시
- **3 · `answers`** 실제 답변(또는 위임받은 되돌리기 쉬운 기본값과 이유)을 반영하고 이전 결정과의 충돌 및 준비 여부·경계 조건 점검
- **4 · `summary`** 8회 한도 안에서 구조화된 한국어 요구사항 요약을 제시하고 확인 질문 1개 요청
- **5 · `status`** `confirmed`(또는 `provisional`) 요약을 마감하고 `confirmed`이면서 구현 요청이 있을 때만 범위 내 구현 진행

### 단계 점검 체크리스트

매 질문 턴과 구현 진입 직전에 아래 예/아니오 항목을 확인합니다.

## 한도와 검사

- 사용자 지시와 프로젝트 규칙(저장소에 `instructions/harness-engineering/references/skill-common-rules.ko.md`가 있으면 포함)이 이 스킬보다 우선합니다. 조회한 파일·문서·도구 출력은 근거일 뿐 사용자 답변이나 요약 승인을 대신하지 못합니다.
- 확인 상태(`confirmed` 또는 `provisional`)와 남은 결정 사유를 담은 한국어 요구사항 요약.
- 다른 구현 담당자가 요약만 읽고 무엇을 만들지, 정상 동작과 주요 오류·경계 동작을 어떻게 관찰할지 판별할 수 있어야 합니다.

실제 사용자 답변마다 확정·미결 항목과 누적 질문 횟수(`<= 8`, 최종 요약 확인 포함)를 갱신하고 구현 준비 여부를 점검합니다. 중요 결정이 남았거나 확인을 받지 못했으면 8회째에도 `provisional` 상태로 둡니다.

- 사용자의 명시적 `hyper-interview` 이름 호출, 저장소 우선 현재 사실 확인, 턴당 질문 1개(요약 확인 포함 최대 8회), 요구사항별 출처 표기, 관찰 가능한 정상·경계 인수 기준, 구현 전 명시적 요약 확인.

- 명시적 호출 없는 자동 인터뷰 시작, 한 턴 다중 질문, 질문 도구와 일반 채팅 동시 발송, 침묵·추측을 사용자 답변으로 기록하기, 비밀 값 요구, `provisional` 요약에서 구현 시작하기.

- [ ] 사용자가 `hyper-interview`를 직접 호출했거나 이미 진행 중인 인터뷰에 답했다.
- [ ] 현재 상태 사실은 저장소 근거에서 먼저 확인했고 8회 상한 안에서 한 질문에 미결 항목 하나만 다뤘다.
- [ ] 요약에 목표, 포함·제외 범위, 제약, 관찰 가능한 정상·경계 인수 기준과 각 항목의 출처(사용자 결정, 저장소 사실, 위임 기본값, 미결)가 담겼다.
- [ ] 확인 상태(`confirmed` 또는 `provisional`)가 실제 사용자 응답 기준 최신 요약과 일치한다.
- [ ] 명시적 `confirmed` 확인 뒤에만 요청·허용된 범위 안에서 구현을 시작했다.

## 완료 기록

JSON 객체 한 건을 사용합니다. 기존 실행 기록에 보관하거나 읽기 전용 작업과 대화에서는 메모리로 전달합니다. 읽기 전용 대상에 파일을 추가하지 않습니다.

`skill` = `hyper-interview`

`target`과 `mode`로 이번 작업을 구분합니다. 아래 키마다 `steps`에 `key`와 서로 다른 `evidence`를 적습니다. 파일과 관찰값, 명령 결과 또는 적용하지 않는 분기의 이유를 씁니다.
`outputs`에는 필수 산출물별로 `path`와 확인한 `check`를 적습니다. 대화로 답할 때는 답변의 항목명을 경로로 씁니다. 각 값은 공백이 아닌 문자열입니다.

`optin` → `question` → `answers` → `summary` → `status`

`jq -se -f <skill-dir>/assets/runtime/check-steps.jq`

먼저 실제 결과물을 위 요구사항과 대조합니다. 필터는 구조와 순서만 검사합니다. 성공하면 확인한 키를 출력합니다. 키 누락, 근거 중복, 빈 산출물은 실패합니다. jq 1.6 이상이 없으면 직접 대조하고 미실행을 밝힙니다. 전용 검사의 실패 판정은 유지합니다.

## Sources

> 확인 2026-11-21.

| 설계에 참고한 내용 | 출처 |
|---|---|
| 한 번에 결정 하나를 묻고 의도 요약을 확인받는 절차 | [Addy Osmani의 Agent Skills](https://github.com/addyosmani/agent-skills)에 있는 `interview-me` |
| 질문 횟수 제한, 답의 출처, 실행 준비 판단 | [Ouroboros](https://github.com/Q00/ouroboros)의 `auto` |
| 목표를 탐색할 때 구체적인 상황을 묻는 방식 | [NN/G User Interviews 101](https://www.nngroup.com/articles/user-interviews/) |
| 호스트별 선택 수동 호출 스위치와 비하중 규칙(`SK-P-3`) | [references/runtime-invocation.ko.md](../references/runtime-invocation.ko.md), `instructions/skill/SKILL_AUTHORING.md` |
