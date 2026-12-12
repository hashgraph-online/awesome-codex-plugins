# OpenAI 공식 참조

## Contents

- 갱신 정책
- Codex 에이전트 스킬
- Codex 스킬 발견과 배포
- 스킬 평가
- API 스킬
- AGENTS.md 지침
- 프롬프트 엔지니어링
- 평가 모범 사례
- 에이전트 구축의 안전
- Sources

## 갱신 정책

- last_verified_at: 2026-12-10
- refresh_when:
  - Codex 스킬 지침이 실질적으로 바뀔 때
  - Codex 스킬 발견 위치, 목록 예산, `agents/openai.yaml`이 바뀔 때
  - AGENTS.md·사용자 지침 지침이나 서브에이전트 상속 규칙이 실질적으로 바뀔 때
  - 스킬 평가 또는 API 표면 지침이 검증 규칙에 영향을 주는 방식으로 바뀔 때
  - Model Spec 권한 계층 또는 도구 호출 지침이 스킬 안전 게이트에 영향을 주는 방식으로 바뀔 때
- supports_rules:
  - `rules/trigger-design.md`
  - `rules/skill-anatomy.md`
  - `rules/progressive-disclosure.md`
  - `rules/resource-placement.md`
  - `rules/context-and-harness-alignment.md`
  - `rules/validation-and-iteration.md`

## Codex 에이전트 스킬

- source_url: https://learn.chatgpt.com/docs/build-skills
- last_verified_at: 2026-12-10
- applies_to: 스킬 패키지 형태, `name`·`description`, 호출 방식, 자원, 스크립트, 점진적 공개, 목록 예산
- summary: 스킬은 지침과 자원, 선택적 스크립트를 묶은 패키지이며, `SKILL.md`에 `name`과
  `description`이 반드시 있어야 합니다. 명시적 호출은 ChatGPT에서 `@`, Codex CLI와 IDE 확장에서
  `/skills` 또는 `$`로 하며, 작업이 `description`과 맞으면 암시적 호출이 일어납니다. Codex에서
  최초 스킬 목록은 **모델 컨텍스트 창의 최대 2%, 컨텍스트 창을 알 수 없으면 8,000자**를 쓰며,
  `skills.max_context_tokens`로 **최대 10,000토큰**까지 다른 예산을 정할 수 있습니다. 스킬이 많으면
  Codex는 **먼저 설명을 줄이고**, 스킬 집합이 크면 **일부 스킬을 최초 목록에서 빼고 경고를
  냅니다**. 이 예산은 최초 목록에만 적용되며, 스킬이 선택되면 `SKILL.md` 전체는 그대로 읽힙니다.
  Codex는 스킬 변경을 자동으로 감지하고, 갱신이 보이지 않으면 재시작을 권합니다. 이 문서는
  결정적 동작이나 외부 도구가 필요하지 않으면 스크립트보다 지침을 선호합니다.
- implication_for_hyper_skill: 실패 양상은 설명이 잘리는 것만이 아니라 스킬이 아예 나타나지 않는
  것입니다. 그러므로 핵심 트리거가 설명 맨 앞에 와야 하고 설명은 짧아야 합니다. 저장소 실측값은
  `rules/trigger-design.md`의 Sources 절에 있습니다.

## Codex 스킬 발견과 배포

- source_url: https://learn.chatgpt.com/docs/build-skills
- last_verified_at: 2026-12-10
- applies_to: Codex가 스킬을 찾는 위치, 스킬 비활성화, UI 메타데이터, 호출 정책, 배포
- summary: Codex는 현재 작업 디렉터리에서 저장소 루트까지 올라가며 각 디렉터리의
  `.agents/skills`를 훑고, 여기에 `$HOME/.agents/skills`(사용자), `/etc/codex/skills`(관리자),
  Codex에 함께 포함된 시스템 스킬을 더합니다. **두 스킬이 같은 `name`을 가지면 Codex는 병합하지
  않고 둘 다 스킬 선택기에 나타날 수 있습니다.** Codex는 심볼릭 링크된 스킬 폴더를 그 대상까지
  따라갑니다. `~/.codex/config.toml`의 `[[skills.config]]` 항목은 삭제 없이 스킬을 비활성화하며,
  한 스킬에 항목이 여러 개 걸리면 마지막으로 일치한 항목이 이깁니다. 신뢰하는 프로젝트의
  `.codex/config.toml`에서 `[skills.bundled] enabled = false`를 두면 그 프로젝트에서 포함된 시스템
  스킬이 꺼집니다. `agents/openai.yaml`은 UI 메타데이터(`interface`), 호출 정책
  (`policy.allow_implicit_invocation`, 기본값 `true`이며 `false`이면 암시적 선택이 멈추고 명시적
  `$skill` 호출은 계속 동작), 도구 의존성(`dependencies.tools`)을 설정합니다. 한 환경을 넘어
  배포할 때 이 문서는 스킬을 **플러그인**으로 묶는 방법을 권합니다. `$skill-installer`는 큐레이션된
  스킬을 추가하고, `$skill-creator`는 새 스킬 생성을 안내합니다.
- implication_for_hyper_skill: "재사용 가능한 Codex 스킬 폴더"는 이야기의 절반입니다. 발견 위치를
  밝히고, `.agents/skills`가 다른 런타임과 공유된다는 점을 적고, 배포 경로로 플러그인을 다룹니다.
  `allow_implicit_invocation: false`는 스킬을 수동 전용으로 만드는 Codex 쪽 방법이며, 런타임에만
  적용되는 스위치입니다(SK-P-3).

## 스킬 평가

- source_url: https://developers.openai.com/blog/eval-skills
- last_verified_at: 2026-12-10
- applies_to: 트리거 테스트, 과정 점검, 출력 형식 점검, 결정적 채점기, 프롬프트 집합 크기
- summary: 스킬 품질은 작은 프롬프트 집합과 관찰 가능한 점검으로 네 축에서 평가합니다.
  **결과, 과정, 형식, 효율**("헤매지 않고 거기까지 갔는가")입니다. "10-20개 프롬프트의 작은 집합만
  으로도 회귀를 드러내고 개선을 일찍 확인하기에 충분하며", 명시적·암시적·맥락적·부정 통제 호출을
  아우릅니다. `codex exec`가 자동화 경로이며, 진행은 stderr로 흘리고 최종 결과만 stdout에 씁니다.
  글의 예시 스킬 경로는 예전 `.codex/skills` 위치를 쓰지만, build-skills 문서의
  `.agents/skills` 위치가 우선합니다.
- implication_for_hyper_skill: 네 축과 호출 방식 구분이 핵심이며, 케이스 개수는 검증된 최적값이
  아니라 시작 권장값으로 유지합니다.

## API 스킬

- source_url: https://developers.openai.com/api/docs/guides/tools-skills
- last_verified_at: 2026-12-10
- applies_to: OpenAI Responses API 셸 도구와 Agents API로 탑재하는 스킬, 버전 관리, 묶음 한도, 보안 태세
- summary: 공개 Agent Skills 표준과 호환되는 묶음으로 **Responses API** 셸 도구(`skill_reference.version`,
  예: `"2"` 또는 `"latest"`)와 **Agents API**(`environment.capability_directories`, 최대 32개 디렉터리)
  모두를 다룹니다. 한 묶음에는 `SKILL.md`가 정확히 하나 들어가고 파일은 최대 500개이며, zip 50 MB,
  압축 해제 파일 25 MB 한도가 있습니다. 스킬 지침은 시스템 프롬프트가 아니라 사용자 프롬프트
  컨텍스트에 들어갑니다. 이 문서는 스킬이 "프롬프트 주입으로 인한 데이터 유출 같은 보안 위험을
  낳는다"고 경고하며, 스킬을 특권이 있는 코드이자 지침으로 다루고 공개 스킬 저장소를 최종 사용자에게
  노출하지 말라고 합니다.
- implication_for_hyper_skill: 스킬은 계획과 도구 사용에 실제 권한을 가진 코드와 지침의 결합이므로,
  산출물 감사와 버전 고정이 Responses API와 Agents API 모두에 적용됩니다.

## AGENTS.md 지침

- source_url: https://learn.chatgpt.com/docs/agent-configuration/agents-md
- last_verified_at: 2026-12-10
- applies_to: 프로젝트 지침 발견, 범위, 크기 한도, 서브에이전트 권한 상속
- summary: Codex는 사용자 홈과 저장소 루트에서 현재 작업 디렉터리까지 내려오며 `AGENTS.md`와
  `AGENTS.override.md`를 모으고, 빈 파일은 건너뛰며 합친 크기가 `project_doc_max_bytes`(기본
  **32 KiB**)에 도달하면 루트에서 하위 순서로 추가를 멈춥니다. 따라서 루트 파일이 비대하면 하위 지침이
  조용히 누락될 수 있습니다. 별도로 사용자 지정 Codex 서브에이전트(`.codex/agents/*.toml`)는 독립된
  읽기 전용 샌드박스를 강제하지 않고 부모 턴의 `sandbox_mode`와 `approval_policy`를 상속합니다.
- implication_for_hyper_skill: 하위 문서와 스킬이 32 KiB 합산 예산 안에 남도록 루트 지침 파일을
  간결하게 유지하고, Codex 서브에이전트 파일만으로 샌드박스 격리가 강제된다고 가정하지 않습니다.

## 프롬프트 엔지니어링

- source_url: https://developers.openai.com/api/docs/guides/prompt-engineering
- last_verified_at: 2026-12-10
- applies_to: 명확한 지침, 예시, 구조화된 컨텍스트, 프롬프트 버전 관리, Responses API 캐싱 순서
- summary: 명확한 지침과 예시, 명시적 출력 형식이 따르기 쉬움을 높입니다. OpenAI의 재사용 프롬프트
  객체(`/v1/prompts`)와 대시보드 프롬프트 최적화 도구는 **2026-11-30에 종료**되었습니다(대신
  애플리케이션 코드에서 프롬프트 버전을 관리합니다). Responses API의 **GPT-6.2 이후 모델**에서는
  최상위 `instructions`가 `input` *뒤*에(캐시 중단점 밖으로) 붙어 비캐시 입력 단가로 과금되므로,
  재사용되는 개발자 지침은 `input`의 첫 `developer` 메시지에 둡니다.
- implication_for_hyper_skill: `/v1/prompts`나 종료된 OpenAI 프롬프트 최적화 도구를 전제로 스킬
  워크플로를 설계하지 않고, 캐시 재사용을 위해 안정적인 스킬·개발자 지침을 동적 사용자 입력 앞에
  배치합니다.

## 평가 모범 사례

- source_url: https://developers.openai.com/api/docs/guides/evaluation-best-practices
- last_verified_at: 2026-12-10
- applies_to: AI 시스템 변동성, 평가 기반 반복, 호스팅 평가 이전
- summary: 모델 동작은 변하므로 프로덕션에 닿는 변경에는 직관이 아니라 반복 가능한 평가가 필요합니다.
  OpenAI의 호스팅 Evals API·대시보드(및 Datasets, 프롬프트 최적화 도구, 평가 워크플로 채점기)는
  `2026-06-03` 지원 중단 예고 후 **2026-11-30에 종료**되었으며, OpenAI는 `codex exec` 같은 로컬 CLI
  자동화와 함께 **Promptfoo**("Promptfoo is part of OpenAI")로의 이전을 안내합니다.
- implication_for_hyper_skill: 종료된 OpenAI 호스팅 Evals API에 스킬 평가 지침을 묶지 않고, 직접 통제할
  수 있는 이식형 로컬 스크립트, `codex exec`, Promptfoo 기반 하네스를 씁니다.

## 에이전트 구축의 안전

- source_url: https://model-spec.openai.com/2026-10-29.html
- last_verified_at: 2026-12-10
- applies_to: 지침 계층, 프롬프트 주입, 신뢰할 수 없는 데이터, 도구 호출·부작용 게이트
- summary: Agent Builder가 **2026-11-30에 종료**되면서 짧은 종료 안내문으로 바뀐 예전 Agent Builder
  안전 지침(`agent-builder-safety`)을 대체합니다. OpenAI의 Model Spec(`2026-10-29`)은 6단계 명령
  계층을 정의하며, 인용 텍스트, 첨부 파일, 도구 출력은 **신뢰할 수 없는 데이터이며 기본적으로 아무
  권한이 없다**고 명시합니다.
- implication_for_hyper_skill: 조회한 파일, 로그, 웹페이지, MCP·도구 출력, 자격 증명, 네트워크 호출,
  파괴적·프로덕션 부작용을 다루는 스킬은 조회 내용을 증거로만 취급하고 부작용을 명시적으로 게이트해야
  합니다.

## Sources

> 확인 2026-12-10. `developers.openai.com/codex/skills`는 여전히 `learn.chatgpt.com/docs/build-skills`로 가는 308 리다이렉트로만 동작하므로 정규 URL을 인용합니다.

| 주장 | 출처 |
|---|---|
| 스킬 패키지 형태, 필수 `name`·`description`, `@` / `/skills` / `$` 호출, 2%·8,000자 목록 예산, 최대 10,000토큰의 `skills.max_context_tokens`, 먼저 줄이고 이후 생략, 발견 위치, 같은 `name` 비병합, 심볼릭 링크, `[[skills.config]]`, `[skills.bundled]`, `agents/openai.yaml`(`allow_implicit_invocation`), 플러그인, `$skill-installer`, `$skill-creator` | <https://learn.chatgpt.com/docs/build-skills> |
| 네 가지 평가 축, 10-20개 프롬프트 시작 집합, 네 가지 호출 방식, 반복 실행을 위한 `codex exec` | <https://developers.openai.com/blog/eval-skills> |
| Responses API 셸 도구와 Agents API `environment.capability_directories`(최대 32개), 버전 묶음, 파일 500개·zip 50 MB·압축 해제 25 MB 한도, 사용자 프롬프트 컨텍스트, 프롬프트 주입·유출 경고 | <https://developers.openai.com/api/docs/guides/tools-skills> |
| `AGENTS.md` 발견, 루트-하위 순서 `project_doc_max_bytes`(기본 32 KiB), 사용자 지정 서브에이전트 샌드박스·승인 상속 | <https://learn.chatgpt.com/docs/agent-configuration/agents-md>, <https://learn.chatgpt.com/docs/agent-configuration/subagents> |
| 명확한 지침, 예시, 구조화된 형식, Responses API 캐싱·프롬프팅 지침 | <https://developers.openai.com/api/docs/guides/prompt-engineering>, <https://developers.openai.com/api/docs/guides/prompting/migrate-from-prompt-object> |
| 평가 기반 반복과 OpenAI Evals·Datasets·프롬프트 최적화 도구·`/v1/prompts`·Agent Builder의 `2026-11-30` 종료 및 Promptfoo 이전 | <https://developers.openai.com/api/docs/guides/evaluation-best-practices>, <https://developers.openai.com/api/docs/guides/evals>, <https://developers.openai.com/api/docs/deprecations> |
| 6단계 지침 계층과 신뢰할 수 없는 데이터의 "기본 권한 없음" 규칙(종료된 Agent Builder 안전 지침 대체) | <https://model-spec.openai.com/2026-10-29.html> |

### 증거 등급

`VENDOR`입니다. OpenAI가 자기 제품과 Model Spec에 관해 한 서술입니다. 자사 로딩 역학, 지원 중단,
API 한도에 대한 벤더 서술은 그 제품에 관한 사실이고, 같은 벤더가 무엇이 좋은 스킬인지에 관해 한 서술은
휴리스틱입니다.
