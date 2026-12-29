# 하네스별 컨텍스트 로드 규칙·상한

**이 표는 낡는다.** 하네스는 몇 주 단위로 로드 규칙과 상한을 바꾼다. 판정에 쓰기 전에 각 행의 출처를
호스트 공식 문서에서 다시 열어 보고, 표와 다르면 문서를 따른다. 출처를 다시 열 수 없으면 그 행의 결론은
«미확인»으로 보고한다. 「확인」 열은 이 표를 적은 날 공식 문서에서 그 문장을 직접 읽었는지를 뜻한다.

## 지침 파일

| 하네스 | 파일·위치 | 범위·로드 조건 | 상한·버려지는 조건 | 출처 | 확인 |
| --- | --- | --- | --- | --- | --- |
| Claude Code | `CLAUDE.md`·`.claude/CLAUDE.md`·`CLAUDE.local.md` | 작업 디렉토리와 그 상위는 시작 시, 하위 디렉토리 것은 그 안의 파일을 다룰 때. 전부 이어 붙인다(덮어쓰지 않음) | 4 MiB 초과 파일은 건너뛴다. 200줄은 권고(넘으면 준수율 저하). **나중에 실리는 파일**(하위 디렉토리의 것과 그 import)은 파일당 상한이 더 작아 앞부분만 실린다: 200K 창 40,000자, 1M 창 150,000자(Opus 4.6·Sonnet 4.6 은 200,000자), v2.1.309+ | https://code.claude.com/docs/en/memory | 2026-12-22 |
| Claude Code | `.claude/rules/**/*.md`(하위 디렉토리의 `.claude/rules/` 포함) | frontmatter 없으면 시작 시 로드. `paths:` 가 있으면 일치하는 파일을 다룰 때만. 하위 디렉토리의 것은 그 안의 파일을 다룰 때 | `paths` 밖의 frontmatter 필드는 오류 없이 무시. `paths:` 규칙과 하위 디렉토리의 규칙에는 위의 작은 상한이 적용된다. 압축(compaction) 뒤에는 다시 필요할 때 실린다 | https://code.claude.com/docs/en/memory | 2026-12-22 |
| Claude Code | `AGENTS.md`·`.claude/AGENTS.md` | 기본 설정에서는 작업 디렉토리와 상위에 `CLAUDE.md`·`.claude/CLAUDE.md`·`CLAUDE.local.md` 가 **하나도 없을 때만**(v2.1.277+). 하위 디렉토리의 것은 그에 더해 자기 디렉토리에도 그 셋이 없어야 하고, 그 안의 파일을 읽을 때 실린다. 사용자 설정 *Project instructions* 를 `claude-md-and-agents-md` 로 두면 둘 다 읽는다. `AGENTS.override.md`·`AGENTS.local.md`·`.agents/` 는 읽지 않는다 | `CLAUDE.md` 가 있으면 가려진다. 그 `CLAUDE.md` 가 `@AGENTS.md` 로 import 하거나 심링크면 내용은 실린다 | https://code.claude.com/docs/en/memory | 2026-12-22 |
| Claude Code | 자동 메모리 색인 `MEMORY.md` | 자동 메모리가 켜져 있으면 시작 시 | 앞 200줄 또는 25 KB 중 먼저 닿는 곳까지만 | https://code.claude.com/docs/en/memory | 2026-12-22 |
| Claude Code | 스킬 목록(이름+description) | 매 세션. `disable-model-invocation: true` 인 스킬은 자동 선택 대상이 아니다 | 목록 예산은 컨텍스트 창의 1%. 넘치면 덜 쓰는 스킬의 description 부터 뺀다. 항목당 description+`when_to_use` 1,536자. `name` 은 선택(기본: 폴더 이름), `description` 은 권장. YAML 이 깨지면 필드 없이 실린다 | https://code.claude.com/docs/en/skills | 2026-12-22 |
| Codex | `.agents/skills/<이름>/SKILL.md` | 현재 디렉토리~레포 루트의 각 수준. 목록은 매 세션, 본문은 고를 때 | `name`·`description` 필수. 목록은 컨텍스트 창의 2%(창을 모르면 8,000자), 넘치면 description 부터 줄인다 | https://learn.chatgpt.com/docs/build-skills | 2026-12-22 |
| Antigravity | `.agents/skills/<이름>/SKILL.md` | 이름·description 이 대화 시작 때 목록에, 본문은 고를 때 | `description` 필수, `name` 은 선택(기본: 폴더 이름) | https://antigravity.google/docs/skills | 2026-12-22 |
| Codex | `~/.codex/AGENTS.override.md` 또는 `AGENTS.md`(`CODEX_HOME`) | 전역. 비어 있지 않은 첫 파일 하나만 | 아래 합산 상한에 포함 | https://learn.chatgpt.com/docs/agent-configuration/agents-md | 2026-12-22 |
| Codex | 디렉토리마다 `AGENTS.override.md` → `AGENTS.md` → `project_doc_fallback_filenames` | 프로젝트 루트(보통 git 루트)부터 현재 디렉토리까지, 디렉토리당 하나. 루트부터 이어 붙인다 | 합산 `project_doc_max_bytes`(기본 32 KiB)에 닿으면 그 뒤는 붙이지 않는다. 빈 파일은 건너뛴다 | https://learn.chatgpt.com/docs/agent-configuration/agents-md | 2026-12-22 |
| Antigravity | 작업 폴더~레포 루트의 `AGENTS.md`·`GEMINI.md`(`.agents/` 안의 것 포함), `.agents/rules/*.md`(구 `.agent/rules/`) | 각 수준에서 로드. 작업 폴더 **아래** 폴더의 것은 그 파일을 다뤄도 읽지 않는다. `.agents/rules/` 는 바로 아래 `.md` 만(하위 폴더는 `rules.json` 으로) | 파일당 24,000 bytes(`@[이름](경로)` 를 펼친 뒤) 초과분 잘림. 전역+상시 규칙 합산 20,000 토큰 넘으면 큰 파일부터 포인터로 강등 | https://antigravity.google/docs/rules | 2026-12-22 <!-- doc-ref-ok: 소비자 프로젝트의 하네스 경로 --> |
| Antigravity | 같은 수준의 `AGENTS.md` 와 `GEMINI.md` | **둘 다** 로드한다(덮어쓰지 않음) — 내용이 같으면 두 번 실린다. 하나가 다른 하나의 심링크면 한 번만 실린다(agy 1.6.1 내장 문서, 2026-12-22) | 각 파일이 위 24,000 bytes·합산 예산에 따로 잡힌다 | 킷 레포 `packaging/targets.json` antigravity `entrypoints` 실측(agy 1.2.17, n=1)·`docs/harnesses.md`, agy 1.5.30 재확인(평의회 보정, 2026-12-14). 공식 문서는 두 파일을 모두 로드 대상으로만 적고 동시 존재 시 순서는 적지 않는다 | 2026-12-14 (실측) |
| Antigravity | `.agents/rules/*.md`·플러그인 `rules/*.md` 의 frontmatter | 모든 규칙 파일은 `trigger: always_on`·`model_decision`(+`description` 필수)·`glob`(+`globs` 필수, 쉼표로 구분한 문자열 — YAML 목록 아님, `*` 로 시작하면 따옴표 필요)·`manual` 중 하나로 시작해야 한다. `manual` 은 @언급 때만이고 CLI 는 규칙 언급을 지원하지 않는다 | frontmatter 가 없거나 trigger 가 틀리면(`alwaysOn` 같은 camelCase 포함) **조용히 버린다**. `AGENTS.md`·`GEMINI.md` 는 frontmatter 없이 상시 활성 | https://antigravity.google/docs/rules · agy 1.5.30 `plugin validate`(2026-12-14): *"no valid trigger in the frontmatter, so the rule never applies"* | 2026-12-22 |
| Cursor(현 Grok Build) — 에디터·Agents Window | `.cursor/rules/**/*.mdc` | `alwaysApply: true` 매 세션 / `globs` 일치 파일이 컨텍스트에 있을 때 / `description` 만 있으면 에이전트 판단 / 아무것도 없으면 @언급 때만 | `.cursor/rules/` 안의 `.md`(확장자 다름)는 무시된다 | https://docs.grok.com/build/agents-window/rules | 2026-12-22 <!-- doc-ref-ok: 소비자 프로젝트의 하네스 경로 --> |
| Cursor(현 Grok Build) — 에디터·Agents Window | `AGENTS.md`(루트·하위) | 하위 것은 그 디렉토리의 파일을 다룰 때 | 문서에 크기 상한 없음 | https://docs.grok.com/build/agents-window/rules | 2026-12-22 |
| Grok Build Terminal UI(`grok`) | 디렉토리마다 `AGENTS.md`·`AGENT.md`·`CLAUDE.md`·`CLAUDE.local.md` 를 **모두**, `.grok/rules/*.md`, 호환용 `.claude/rules/*.md`·`.cursor/rules/*.md`·`.mdc` | 저장소 루트부터 작업 디렉토리까지 매 세션. 호환 폴더의 `.md` 는 frontmatter 를 떼고 통째로, `.mdc` 는 `alwaysApply: true` 만 통째로·`globs`/`description` 은 포인터로 | 크기 상한 없음. `.gitignore` 된 파일과 호환 폴더의 하위 폴더는 건너뛴다. `AGENTS.md` 와 `CLAUDE.md` 가 같은 내용이면 두 번 실릴 수 있다(문서에 중복 제거 언급 없음) | https://docs.grok.com/build/features/project-rules | 2026-12-22 <!-- doc-ref-ok: 소비자 프로젝트의 하네스 경로 --> |
| Cursor | `.cursorrules`(구형) | — | — | — | 미확인 |
| Hermes | 프로젝트 지침 한 종류만: `.hermes.md`(또는 `HERMES.md`) → `AGENTS.override.md` → `AGENTS.md` → `CLAUDE.md` → `.cursorrules`(`.cursor/rules/*.mdc` 포함) 중 첫 일치. `SOUL.md` 는 `HERMES_HOME` 에서만 따로 | 세션 시작. git 저장소면 `AGENTS.md` 는 git 루트부터 작업 디렉토리까지 이어 붙인다(같은 사본은 한 번). 그 밖의 하위 디렉토리 지침은 도구 호출이 그 경로를 건드릴 때(상위 5단계까지) | 시작 파일: `context_file_max_chars` 또는 컨텍스트 창 비례(최소 20,000자, 최대 500,000자). 넘으면 앞 70%·뒤 20% 만 남긴다. 하위 힌트: 32,000자 고정. 주입 의심 문구가 있는 파일은 통째로 막는다 | https://hermesagent.com/docs/user-guide/features/context-files | 2026-12-22 |
| Hermes | 프로젝트 밖(git 루트, 없으면 작업 디렉토리)을 가리키는 파일·심링크 | 건너뛴다 | — | https://hermesagent.com/docs/user-guide/features/context-files | 2026-12-22 |

## 스킬 수동 호출 전용(`disable-model-invocation: true`)이 지켜지는가

| 하네스 | 근거 | 확인 |
| --- | --- | --- |
| Claude Code | 공식 문서: 켜면 description 이 컨텍스트에 실리지 않고 호출할 때만 로드 — https://code.claude.com/docs/en/skills | 2026-12-22 |
| Codex | 이 키를 읽지 않는다(킷 기록, 2026-10-05). 킷은 생성물 `agents/openai.yaml` 의 `policy.allow_implicit_invocation: false` 로 대응한다 — https://learn.chatgpt.com/docs/build-skills | 2026-12-22 (대응 방식만) |
| Antigravity | 플러그인 문서가 선택 필드로 적는다: true 면 자동 호출을 막고 `/<name>` 으로만 — https://antigravity.google/docs/build-plugins. agy 1.5.30 의 모델 목록에서 킷의 수동 전용 스킬 3종이 빠졌다(실측 2026-12-14) | 2026-12-22 (문서) |
| Hermes | 읽지 않는다(킷 `docs/harnesses.md`) — 그래서 Hermes 판에는 이 스킬을 싣지 않는다 | 킷 기록 |

## 이 표가 다루지 않는 것

MCP 서버 목록·훅·모델 설정의 **로드 방식**은 하네스마다 설정 파일 형식이 달라 행으로 고정하지 않는다.
설정 파일은 키 이름과 서버 이름만 본다(값은 출력하지 않는다). 지원 모델 ID 는 호스트의 모델 문서로
확인한다 — 이 표에 적으면 가장 먼저 낡는다.
