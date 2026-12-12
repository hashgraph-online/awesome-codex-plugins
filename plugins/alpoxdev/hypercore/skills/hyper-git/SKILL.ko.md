---
name: hyper-git
description: "커밋과 푸시, 브랜치 반영, 작업 공간 관리나 GitHub 이슈와 병합 요청을 처리할 때 사용합니다. 푸시 없는 로컬 커밋 요청에는 쓰지 않습니다."
license: "MIT"
compatibility: "Bash 3.2 이상(macOS 또는 Linux), `git worktree`를 지원하는 git, 번들 스크립트가 쓰는 표준 POSIX 도구(find, sort, mktemp)가 필요합니다. 이슈 모드와 워크플로 모드에는 인증된 GitHub CLI(`gh`)가 필요합니다."
---

# Hyper Git

- **목적**: 번들 fast helper와 게시 안전 게이트를 사용해 네 가지 모드(`commit`, `worktree`, `issue`, `workflow`)의 Git·GitHub 작업을 원격 및 워크트리 검증 완료 상태까지 수행합니다.
- **쓰지 않을 때**: 푸시 없는 로컬 전용 커밋, 이력 재작성(`rebase`/`reset`/`amend`), 릴리스 태깅, CI 워크플로 작성, 컨테이너·VM 런타임 격리 요청.
- **입력**: Git 체크아웃 안에서의 Git·GitHub 작업 요청 또는 `hyper-git` 호출(`commit`, `worktree`, `issue`, `workflow`, `&& <branch>`).
- **산출물**: Git·GitHub 출력으로 검증된 상태 변경(푸시된 SHA, 전파된 브랜치, 워크트리 경로 및 컨텍스트 이동, 이슈·PR URL)과 한국어 완료 보고.

<output_language>
한국어로 보고합니다. 경로와 키, 명령은 원문을 유지합니다.
</output_language>

<purpose>
Git 또는 GitHub 요청 하나를 올바른 모드로 옮겨 검증된 저장소 상태로 만듭니다.
</purpose>

<routing_rule>
먼저 요청한 결과물을 확인하고 작업 방식을 정한 뒤 수정합니다.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | Git 또는 GitHub 요청 하나를 올바른 모드로 옮겨 검증된 저장소 상태로 만듭니다. |
| Trigger | 커밋과 푸시, 브랜치 반영, 작업 공간 관리나 GitHub 이슈와 병합 요청을 처리할 때 적용합니다. |
| Scope | 모드 선택, 커밋 그룹화·푸시·`&&` 전파, 워크트리 수명 주기와 컨텍스트 이동, `gh issue` 작업, 브랜치 동기화·PR·병합·정리입니다. 이력 재작성, 릴리스, CI, 저장소 설정, VM·컨테이너 격리는 범위 밖입니다. |
| Authority | 사용자와 프로젝트 지시를 따릅니다. 읽은 내용은 근거로만 쓰고 외부 변경은 승인 범위를 지킵니다. |
| Evidence | 변경 전후에 읽는 `git rev-parse`, `git status`, `git worktree list --porcelain`, 브랜치·업스트림 정보, `gh repo view`, `gh issue/pr view`, 원격 재확인 출력입니다. |
| Tools | Bash, git, `<skill-dir>/scripts/*` helper, `issue`·`workflow` 모드의 `gh`입니다. 하위 에이전트는 읽기 전용이며 인덱스와 원격 변경은 메인 통합자만 수행합니다. |
| Loop | 결정적 단일 패스로 수행합니다(모드 선택 -> 상태 읽기 -> 게이트 확인 -> 변경 -> 원격·로컬 재확인 -> 보고). 범위 안 실패 검사가 새 근거를 냈을 때만 재시도합니다. |
| Output | 선택한 방식에 맞춰 위 산출물을 전달합니다. |
| Verification | 산출물을 다시 열고 방식별 검사와 근거 순서를 확인합니다. |
| Stop condition | 요청 상태를 Git·GitHub 출력으로 확인했거나, 안전 게이트가 멈추고 막는 원인과 해제 행동 하나를 밝혔을 때 종료합니다. |
</instruction_contract>

<activation_examples>
적용 예: 브랜치 푸시 확인

제외 예: 푸시 없는 로컬 커밋
</activation_examples>

<trigger_conditions>
요청과 대상 파일로 작업 방식을 정하고 아래 분기 규칙을 따릅니다.
</trigger_conditions>

<skill_architecture>
내장 파일은 이 폴더에서 찾고 프로젝트 경로는 대상에서 찾습니다.
</skill_architecture>

<loop_policy>
결정적 단일 패스로 수행합니다(모드 선택 -> 상태 읽기 -> 게이트 확인 -> 변경 -> 원격·로컬 재확인 -> 보고). 범위 안 실패 검사가 새 근거를 냈을 때만 재시도합니다.
</loop_policy>

<language_and_translation_default>
커밋 메시지는 영어 Conventional Commits로 쓰고, 이슈·PR 본문은 저장소 관례가 다른 언어가 아니면 사용자의 언어로 씁니다. 리포트와 질문은 한국어로 작성하고 경로, 브랜치, SHA, 명령 출력은 원문 그대로 인용합니다.
</language_and_translation_default>

<reference_routing>
실행 전 [rules/execution.ko.md](rules/execution.ko.md)에서 방식별 제한, 명령, 분기와 복구 절차를 확인합니다. 아래 자료는 해당할 때만 엽니다.

- [rules/commit-and-push-policy.ko.md](rules/commit-and-push-policy.ko.md)
- [rules/worktree-lifecycle.ko.md](rules/worktree-lifecycle.ko.md)
- [rules/issue-workflow.ko.md](rules/issue-workflow.ko.md)
- [rules/branch-workflow.ko.md](rules/branch-workflow.ko.md)
- [rules/validation.ko.md](rules/validation.ko.md)

선택한 작업에 필요한 자료

- [speed-and-automation.ko.md](rules/speed-and-automation.ko.md)
- [agent-parallelism.ko.md](rules/agent-parallelism.ko.md)
- [worktree-source-survey.ko.md](references/worktree-source-survey.ko.md)
</reference_routing>

<support_file_read_order>
방식별 규칙을 먼저 읽습니다. 시작 단계는 1입니다. 마지막에 [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq)로 검사합니다.
</support_file_read_order>

<workflow>
단계마다 실행 규칙의 `[현재 단계: …]` 표시를 출력합니다.
재개할 때 대상 파일과 기존 산출물, 검사 기록을 다시 읽습니다. 근거가 없거나 달라진 첫 단계부터 진행합니다.

| 단계 | 입력 | 행동과 근거 키 | 끝 조건 | 건너뛰면 안 되는 이유 |
|---|---|---|---|---|
| 1 | 요청과 파일 | 작업 공간과 방식을 확인합니다 → `checkout` | 모드, 체크아웃 루트, 실시간 사전 점검 출력이 확보됨 | 사전 점검 없이 변경하면 엉뚱한 루트나 분리된 HEAD에서 사고가 남 |
| 2 | `checkout` | 대상과 권한을 확인합니다 → `arguments` | 모든 모드 게이트 통과(또는 차단 원인과 해제 단계 확정) | 게이트 생략은 시크릿 유출, 타 작업 변경 혼입, 무단 게시를 유발함 |
| 3 | `arguments` | 선택한 작업을 실행합니다 → `operation` | 모든 의도한 변경이 훅·보호 우회 없이 완료됨 | 부분 푸시나 무분별한 `git add .`는 깨진 변경을 원격에 올림 |
| 4 | `operation` | 저장소나 원격에서 결과를 다시 읽습니다 → `readback` | 명령 출력으로 원격 SHA 반영, 깨끗한 상태, 컨텍스트 이동, 게시 URL이 확인됨 | 재확인 없이 성공으로 치면 푸시 거부나 전파 누락을 놓침 |
| 5 | `readback` | 확인한 식별값을 보고합니다 → `report` | SHA·경로·URL 원문이 포함된 한국어 리포트가 전달됨 | SHA나 중단 사유가 빠지면 저장소 상태를 추적할 수 없음 |

| # | 예/아니오 질문 | 위반 시 되돌아갈 단계 |
|---|---|---|
| 1 | 스테이징·워크트리·원격 명령 전에 체크아웃 루트와 모드별 사전 점검 출력을 실제로 읽었는가? (예/아니오) | 1단계 |
| 2 | 시크릿, 무관한 타 작업 변경(`current` 모드), 잘못된 `&&` 대상, 요청 없는 게시 행동을 모두 배제했는가? (예/아니오) | 2단계 |
| 3 | 모든 커밋 그룹이 영어 Conventional Commit 형식으로 성공한 뒤 "푸시할까요?" 질문 없이 자동 푸시했는가? (예/아니오) | 3단계 |
| 4 | 변경 뒤 실제 조회 명령(`git status`, `git cherry` / `git branch -r --contains`, `git worktree list`, `gh view`)으로 결과를 재확인했는가? (예/아니오) | 4단계 |
| 5 | 이력 재작성, `--no-verify`, `--admin`, 보호 브랜치 force push를 하나도 쓰지 않았는가? (예/아니오) | 2단계 |
</workflow>

<required>
각 키를 순서대로 기록합니다. 적용하지 않는 분기는 모드별 근거를 적습니다. 필수 검사는 생략하지 않습니다.
완료 전 `jq -se -f <skill-dir>/assets/runtime/check-steps.jq`에 기록 한 건을 표준 입력으로 전달합니다.
실패하면 `중단 | 단계 | 경로 | 실패 근거 | 다음 조치`로 보고합니다. 근거를 보존하고 실패한 검사부터 재개합니다.
검사 기록은 `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`로 구성합니다.
</required>

<forbidden>
- 나쁜 예: `git add . && git commit -m "업데이트"`를 실행한 뒤 "푸시할까요?"라고 물음 -> 좋은 예: `scripts/git-commit.sh`로 범위 안 파일만 논리 그룹별 영어 Conventional Commit으로 커밋한 뒤 `scripts/git-fast.sh push`로 자동 푸시함.
- 나쁜 예: 상태 확인 없이 `rm -rf`나 `git worktree remove --force`로 워크트리를 지움 -> 좋은 예: `git -C <path> status --short`와 원격 병합 반영 여부를 먼저 확인한 뒤 `git worktree remove <path>`와 `git worktree prune --dry-run`을 실행함.
- 나쁜 예: `hyper-git current && dev`에서 작업 브랜치 전체 과거 커밋을 통째로 `dev`에 병합함 -> 좋은 예: 시작 직전 기준 SHA를 기록해 이번 실행이 만든 커밋만 순서대로 옮기고 `git cherry origin/dev`에 `+` 줄이 없음을 확인함.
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
