# 킷 도구 탐색, Task 대체 경로, 위임 라우팅

> §A 도구 탐색, §B Task 폴백, Codex·Hermes 위임 라우팅은 이 문서를 참조한다.
> 아래 절을 각 스킬에 복제하지 않는다 — 복제된 계약은 반드시 드리프트한다.
> 경로는 플러그인 루트 기준이다(소비자 프로젝트 cwd 기준이 아니다).

---

## §A. 킷 도구 탐색 규약

스킬이 부르는 도구(`tools/checklist.py` · `tools/feedback_ledger.py` · `hooks/stop-validator.py`
…)는 **플러그인 안**에 있다. 소비자 프로젝트에는 `scripts/` 가 없고, 플러그인이 어디에 풀리는지는
하네스마다 다르다. 그래서 **플러그인 루트**를 아래 순서로 찾는다(앞이 정확하고 뒤가 추정이다):

| 순서 | 출처 | 비고 |
| --- | --- | --- |
| ① | `$CLAUDE_PLUGIN_ROOT` | 비어 있거나 `tools/` 가 없으면 건너뛴다. 스킬의 Bash 컨텍스트에는 이 변수가 안 실리는 하네스가 있다(Codex 쉘에 없음) |
| ② | SKILL.md 기준 상대 경로 `../../` | 스킬이 로드될 때 하네스가 알려 준 그 SKILL.md 의 디렉토리를 `SKILL_DIR` 로 둔다. 플러그인 루트 = `$SKILL_DIR/../..` |
| ③ | `~/.claude/plugins/cache/*/hiway-kit/*/` | Claude Code 설치본. 여러 버전이면 **버전 디렉토리 이름**을 `sort -V` 한 마지막(마켓플레이스 이름이 아니다 — 경로 전체를 정렬하면 옛 버전이 이긴다, 실측) |
| ④ | `${CODEX_HOME:-$HOME/.codex}/plugins/cache/*/hiway-kit/*/` | Codex 설치본. 같은 규칙 |
| ⑤ | 위가 모두 실패 | **멈추고 사용자에게 플러그인 루트 경로를 묻는다.** 알게 되면 `python3 <루트>/tools/<도구>` 로 직접 부른다. `export_harness.py` 는 `--plugin-root <루트>` 로 받는다 |

③④는 "설치된 것 중 최신"이지 "지금 돌고 있는 것"이 아니다 — 여러 버전이 깔려 있으면 ①②가
맞을 때 ①②가 이긴다. **탐색 실패를 조용히 넘기지 않는다**: 못 찾았으면 "도구를 못 찾아 X 를
건너뛴다"고 한 줄 고지한다(건너뛰어도 되는 도구인지는 호출한 스킬이 정한다).

한 곳에만 두는 구현 — 쓰는 쪽은 이 함수를 그대로 붙여 쓰고 `kit_root` 만 호출한다:

```bash
# SKILL_DIR: 이 도구를 부르는 SKILL.md 가 있는 디렉토리(예: <루트>/skills/plan-task). 모르면 비워 둔다.
kit_root() {
  local r p
  for r in "${CLAUDE_PLUGIN_ROOT:-}" "${SKILL_DIR:+$SKILL_DIR/../..}"; do        # ① ②
    [ -n "$r" ] && [ -d "$r/tools" ] && { (cd "$r" && pwd); return 0; }
  done
  for p in "$HOME/.claude" "${CODEX_HOME:-$HOME/.codex}"; do                      # ③ ④
    # 마켓플레이스 디렉토리 이름이 아니라 버전 디렉토리 이름(끝 성분)으로 정렬한다.
    r=$(for d in "$p"/plugins/cache/*/hiway-kit/*/tools; do [ -d "$d" ] && echo "${d%/tools}"; done 2>/dev/null \
          | awk -F/ '{print $NF "\t" $0}' | sort -V -k1,1 | tail -1 | cut -f2)
    [ -n "$r" ] && { echo "$r"; return 0; }
  done
  echo "kit_root: 플러그인 루트를 찾지 못했다 — 사용자에게 경로를 물어라 (--plugin-root)" >&2   # ⑤
  return 1
}
# 사용:  KR=$(kit_root) && python3 "$KR/tools/checklist.py" show <plan_dir>
```

**각 Bash 호출은 새 셸이다** — `kit_root` 정의를 쓰는 호출마다 같은 블록에 붙인다(앞 호출에서 정의한
함수는 다음 호출에 남지 않는다).

`KR=$(kit_root)` 가 rc 1 이면 `&&` 뒤가 실행되지 않는다 — 실패를 빈 문자열 경로(`/tools/…`)로
흘리지 않는다.

---

## §B. Task 도구 부재 시 대체 경로 (fail-open)

### 문제

세 스킬 모두 진입 직후 호스트 태스크 도구(Claude Code: `ToolSearch("select:TaskCreate,TaskUpdate,TaskList")`)를
로드한다. 그런데 **Task 계열 도구는 모든 호스트/세션에 있는 것이 아니다**(실측 2026-08-22:
`ToolSearch` 가 `No matching deferred tools found`). 존재를 전제하는 필수 단계는 consumer-first
위반이다 — 이 킷은 설치되는 플러그인이지 이 레포 전용 도구가 아니다.

### 규율

**Task 도구 로드는 시도하되, 부재를 실패로 취급하지 않는다.** 도구가 있으면 원래 절차대로
쓰고, 없으면 사용자에게 한 줄 고지한 뒤 **아래 대체 경로로 계속 진행**한다.

### 대체 경로: 단계마다 추적 수단이 다르다

`checklist.py` 는 항목마다 `id · description · acceptance · verify` 네 필드가 **필수**이고
`verify` 는 비어 있지 않은 **셸 명령**이다(`_REQUIRED_FIELDS`; 빈 verify 는 `init` 이 rc 2 로
거부한다). 의존 순서(`blockedBy`)를 담을 필드는 없고, 정의 밖의 키는 `init` 이 버린다.
그래서 **verify 명령으로 증명할 수 있는 단계만 checklist 에 건다.** 증명할 명령이 없는 단계를
억지로 넣으면 `true` 같은 가짜 verify(게이트 착시)가 된다.

| 단계 | Task 도구가 있을 때 | **없을 때** |
| --- | --- | --- |
| `[Brainstorm]` · `[Planning]` (brainstorming · plan-task) | `TaskCreate/Update` | **대화창 진행표** + 산출물은 `docs/specs/…` · `plan.md` 의 절 |
| `[Dev]` (auto-dev) | `TaskCreate` + `addBlockedBy` | **checklist** (`## 완료 조건` 명령 = `verify`) · 순서는 아래 |
| `[Validation]` T-spec · T-review · T-security · T-merge | `TaskCreate/Update` | **대화창 진행표** + 결과(명령·rc)는 `plan.md` `## 검증 결과` |
| 마감 시 `TaskList` 잔존 확인 | 잔존 in_progress/pending 정리 | **해당 없음** — 진행표 마지막 상태를 보고에 싣는다 |

**대화창 진행표** — 한 번 만들고 단계가 바뀔 때마다 같은 형식으로 갱신해 다시 출력한다.
완료 칸에는 판단이 아니라 **근거(실행한 명령과 rc, 또는 산출 파일 경로)** 를 적는다:

```
| 단계 | 상태 | 선행 | 근거 |
| --- | --- | --- | --- |
| [Planning] 요구사항 | done | - | plan.md `## 요구사항` 작성 |
| [Planning] 구현 계획 | in-progress | 요구사항 | - |
```

**영속은 진행표가 아니라 파일이 한다.** 진행표는 세션을 넘지 못하므로 재개 지점은 항상
`plan.md` 의 `status`·채워진 절과 `checklist.json` 에서 읽는다(`auto-dev` 의 "재개 위치").
Validation 은 checklist 에 항목이 없으므로, `## 검증 결과` 가 비어 있으면 **T-spec 부터 다시**
돌린다(멱등).

**`[Dev]` 항목의 checklist 화** (계획 디렉토리 `<plan_dir>` = `docs/plans/<YYYY-MM-DD>-<slug>/`):

- `verify` 는 `## 완료 조건` 의 명령에서 **파생**한다(실행자가 새로 지어내지 않는다). 항목에
  걸 완료 조건 명령이 없으면 그 항목은 checklist 에 넣지 말고 진행표에서 근거와 함께 추적한다.
- **선행 관계**는 필드가 없으므로 (a) `id` 를 실행 순서대로(`D1`, `D2` …) 붙이고 (b) 선행이
  있으면 `description` 첫머리에 `(선행: D1)` 로 적는다. 의존 순서의 정본은 `plan.md` `## 구현 계획`
  의 번호다. 선행이 미완이면 후행 항목의 `complete` 를 부르지 않는다(도구가 강제하지 않는다 —
  호출하는 쪽의 규율이다).
- **완료 게이트 자체를 항목으로 넣지 않는다** — 아래 금지 절.

```bash
# kit_root 는 §A 의 함수. 실패(rc 1)하면 CL 이 비므로 아래 명령을 실행하지 않고 진행표로 내려간다.
CL=""; KR=$(kit_root) && CL="$KR/tools/checklist.py"
python3 "$CL" init <plan_dir> '[{"id":"D1","description":"...","acceptance":"...","verify":"<셸 명령>"},
                                {"id":"D2","description":"(선행: D1) ...","acceptance":"...","verify":"<셸 명령>"}]'
python3 "$CL" show     <plan_dir>   # 현황
python3 "$CL" complete <plan_dir> D1  # verify 실행 → exit 0 일 때만 완료 전환 (아니면 rc 1)
python3 "$CL" status   <plan_dir>   # 0=전부 완료 1=미완·손상 3=원장 없음
python3 "$CL" verify   <plan_dir>   # 전 항목 재증명(opt-in)
```

`verify` 는 **셸 명령**이어야 한다. "확인했다"는 완료 전환의 근거가 아니다(definition-of-done:
완료는 판단이 아니라 명령의 출력). `checklist.py` 를 못 찾으면(§A ⑤) 위 표의 "대화창 진행표"로
내려가되, `[Dev]` 항목도 근거 칸에 명령과 rc 를 남긴다.

### 계획 파일도 없는 경우 (Small)

Small 작업은 계획 디렉토리가 없어 checklist 도 걸 곳이 없다. **대화창 진행표만** 유지하고, 각
항목의 완료 근거로 실행한 명령과 그 출력을 남긴다(`auto-dev` Step 4). 추적 수단이 없다는 이유로
게이트를 면제하지 않는다.

### 금지

- Task 도구 부재를 이유로 파이프라인을 중단하는 것
- 부재를 조용히 무시하고 **아무 추적 없이** 진행하는 것 (둘 다 결함이다)
- checklist 항목의 `verify` 에 `true` 같은 무조건 통과 명령을 넣는 것 — 게이트 착시. Planning ·
  Brainstorm · Validation 단계를 checklist 에 넣으려고 만든 가짜 verify 가 대표적이다
- **완료 게이트 자체를 항목으로 넣는 것** — 프로젝트의 완료 게이트가 "활성 계획의 checklist
  전항목 완료"를 요구하면(이 킷 레포의 게이트가 그렇다), 게이트를 `verify` 로 둔 항목은 자기참조
  데드락이 된다(게이트가 그 항목을 기다리고, 그 항목이 게이트를 기다린다). 게이트는
  checklist **밖**의 마지막 단계다.

---

## Codex 및 Hermes 위임 라우팅

스킬과 프로젝트가 허용한 위임에서 Codex의 `spawn_agent` 또는 Hermes의 `delegate_task`를
사용할 때 적용한다. `AGENT`에는 킷 에이전트 파일명의 확장자를 뺀 이름을 넣는다.
라우터는 로드한 패키지에서 먼저 찾는다. 하네스가 알려 준 스킬 디렉토리를 `SKILL_DIR`로 둔다.
그 경로를 모르지만 로드한 패키지의 루트를 확인했다면 `LOADED_KIT_ROOT`로 둔다.
두 위치를 모두 모르면 두 변수를 비워 둔다. 로드한 패키지로 찾을 수 없을 때 Codex만
Codex 캐시를 탐색한다. `plugins`가 공유 스토어를 가리키면 그 실제 경로를 한 번 확정한다.
캐시와 그 아래에서 탐색하는 디렉터리의 실제 경로가 모두 스토어 안에 있어야 한다.
확정한 설치본 경로에 라우터·해석기·정책·요청한 에이전트의 정규 파일이 모두 있는 후보
중 버전이 가장 높은 설치본을 고른다. §A의 `kit_root`는 다른 킷 도구의 탐색 순서를 담당한다.

```bash
route_kit_root() {
  local host=$1 agent=$2 root
  [[ $agent =~ ^[a-z0-9]+(-[a-z0-9]+)*$ ]] || return 1
  for root in "${SKILL_DIR:+$SKILL_DIR/../..}" "${LOADED_KIT_ROOT:-}"; do
    if [[ -n $root && -f "$root/tools/model_route.py" && -f "$root/agents/$agent.md" ]]; then
      (CDPATH= cd -P -- "$root" && pwd -P)
      return
    fi
  done
  [[ $host == codex ]] || return 1
  root=$(python3 -I -B -c '
import sys
from pathlib import Path

try:
    store = Path(sys.argv[1]).resolve(strict=True)
except (OSError, RuntimeError):
    sys.exit(1)

def in_store(path):
    try:
        resolved = path.resolve(strict=True)
        resolved.relative_to(store)
        if resolved != store:
            return resolved
    except (OSError, RuntimeError, ValueError):
        return None

def directory(path):
    resolved = in_store(path)
    if resolved is not None and resolved.is_dir():
        return resolved

def packaged_file(path):
    resolved = in_store(path)
    return resolved == path and resolved.is_file()

cache = directory(store / "cache")
if cache is None:
    sys.exit(1)
files = ("tools/model_route.py", "tools/model_resolve.py", "tools/model_tiers.json",
         f"agents/{sys.argv[2]}.md")
for entry in cache.glob("[!.]*"):
    market = directory(entry)
    kit = directory(market / "hiway-kit") if market is not None else None
    if kit is None:
        continue
    for version in kit.glob("[!.]*"):
        candidate = directory(version)
        if candidate is None or not all(packaged_file(candidate / file) for file in files):
            continue
        if not any(char in version.name + str(candidate) for char in "\t\r\n"):
            print(version.name, candidate, sep="\t")
' "${CODEX_HOME:-$HOME/.codex}/plugins" "$agent" | sort -V -k1,1 | tail -n 1 | cut -f2-)
  [[ -n $root ]] && printf '%s\n' "$root"
}
```

함수 정의와 아래 명령은 같은 Bash 호출에 넣는다. CLI stdout의 JSON 한 줄을 원문대로
읽고, 도구에 넘길 필드 값을 출력에서 직접 가져온다. 종료 코드가 0일 때만 쌍이나 옵션을
사용한다. JSON에 `omit: true`가 있으면 종료 코드와 무관하게 생략 절차에 그 `reason`을
사용한다. 루트·도구 탐색이나 CLI 실행에 실패해 사유를 얻지 못하면 라우팅 도구를
사용할 수 없다는 사유로 같은 절차를 따른다.
`--check` 진단은 사용자가 명시적으로 요청했을 때만 실행한다.

**기본 경로와 생략** — 기본 경로는 사용자나 프로젝트가 이번 위임에 특정 모델·effort 쌍이나
특정 pin 쌍을 쓰라고 명시한 경우에만 금지된다. opt-in과 pin이 있어도 이번 위임에 그런 명시
지시가 없으면 기본 경로가 허용된다. opt-in pin을 명시적 요청으로 보는 판단은 Codex
`spawn_agent`의
[`model` 생략 지침](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/tools/handlers/multi_agents_spec.rs#L733-L736)에만
적용된다. 사용자가 이번 위임에 직접 지정한 모델도 그 지침의 명시적 요청에 해당한다.

위임마다 이 판정을 한 번 내리고 꺼짐, pin 누락, 스키마 필드 미지원, 도구 오류,
자식 생성 전 쌍 검증 오류와 재시도에 공통으로 적용한다. 기본 경로가 허용되면 사유를
보고하고 라우팅 인자를 모두 생략한다. 허용되지 않으면 사유를 보고하고 위임을 보류한다.
티어 라우팅의 기본값은 꺼짐이다. 기본 경로가 허용되고 사용자 지정 쌍이 없을 때만
`omit: true`의 `reason`이
`Codex tier routing is disabled.` 또는 `Hermes tier routing is disabled.`와 정확히
일치하는 생략을 알림 없이 진행한다.

**Codex** — 이번 위임에 직접 지정된 모델과 effort는 일반 opt-in pin 쌍보다 우선한다.

**필수 쌍과 역할** — 기본 경로가 금지되는 모든 필수 쌍에 적용한다. 여기에는 사용자가
직접 지정한 쌍, 프로젝트가 지정한 특정 쌍, 사용자나 프로젝트가 이번 위임에 요구한 pin 쌍이
포함된다. 현재 세션에 적용되는 `default` 역할이 두 값을 유지하는지 확인한 뒤에만 호출한다.
사용자·프로젝트의 `agents/` 또는 `config.toml` 역할 설정에서 결정된 역할을 기준으로 확인한다.
충돌하거나 확인할 수 없으면 사유를 보고하고 위임을 보류한다. 기본 경로가 허용되는 일반
opt-in pin에는 기존 역할 우선순위가 적용된다.

모델과 effort 중 하나만 지정했다면 지정된 값은 그대로 유지하고, 빠진 값을 사용자에게
확인한 뒤 두 값을 함께 넘긴다. 답을 받을 때까지 위임을 보류한다.

이번 위임에 직접 지정된 쌍이 없으면 스키마를 확인하기 전에 먼저
`KR=$(route_kit_root codex "$AGENT") && python3 -B "$KR/tools/model_route.py" --agent "$AGENT"`를
실행한다.
사용자가 `HIWAY_TIER_ROUTING`에 `codex`를 넣거나 `~/.config/hiway-kit/tier-routing.json`에서
`codex`를 `pinned`로 지정해 동의하고, 해당 계열에 유효한 pin을 정하면 `tools/model_route.py`가
쌍을 반환한다. `verified_by`는 CLI 결과의 메타데이터이며 값이
`spawn`이면 검증 전 상태다. 그 쌍은 `spawn_agent`가 호출 시점에 검증한다.

- 직접 지정한 쌍과 pin 쌍 모두 이번 세션의 `spawn_agent` 스키마에 `model`,
  `reasoning_effort`, `fork_turns`가 있을 때 두 값과 `fork_turns: "none"`을 함께 보낸다.
  킷의 자기완결 작업 브리프를 새 맥락에 전달하기 위해 `none`을 쓴다. 기본값인
  [`all`은 부모 이력을 상속한다](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/tools/handlers/multi_agents_v2/spawn.rs#L221-L233).
  `all`의 쌍 적용 결과는 미측정이다. `fork_turns`가 없는 표면에는 V1 다중 에이전트 도구가 해당한다.
  기능 설정에서 버전을 덮어쓰지 않으면 부모 모델의 카탈로그가 V1을 선언할 때 V1이 적용된다.
  공급자 모델에 해당 메타데이터가 없으면 기본 기능 설정도 V1을 고른다.
  [버전 선택](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/config/mod.rs#L1803-L1810) ·
  [기능 기본값](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/features/src/lib.rs#L1712-L1721)
  V1에서 [`fork_context` 생략](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/tools/handlers/multi_agents_spec.rs#L627-L631)과
  쌍을 함께 쓰는 경로는 미측정이다. `fork_turns`가 없으면 이 절차로 쌍을 전달할 수 없으므로
  생략 규칙을 따른다. 쌍을 얻지 못했거나 필수 쌍과 다르거나 필요한 스키마 필드가 빠졌을
  때도 같은 생략 규칙을 적용한다.
- 자식 생성 전 쌍 검증 오류는 사용자에게 보고한다. 기본 경로가 허용될 때만 한 번 재시도한다.
  재시도는 `model`과 `reasoning_effort`를 모두 생략한다. 기본 경로가 허용되지 않으면
  위임을 보류한다.
  자식 시작 뒤 `model_not_found`는 보고하고 재시도하지 않는다.
- 위임 권한은 모델 쌍의 적용 여부와 별개로 판단한다. 필수 제한은 스킬 본문, 스킬이
  참조하는 규범, 프로젝트 지시, 사용자 지시에서 이번 작업에 적용되는 제한과 에이전트
  정의가 결과의 신뢰 전제로 명시한 제한이다. 예를 들어 파일을 수정하는 작업자는
  순차로 위임해도 실제 격리가 필요하고, 독립 코드 리뷰는 읽기 전용 보장이 필요하다.
  [격리 규범](../../../rules/parallel-worktree.md#격리-수단은-호스트가-정한다--규범이-지정하지-않는다) · [리뷰 역할](../../../agents/review-code.md#검증-독립성-adversarial-세션-분리)
- 필수 제한을 확보할 수 있을 때만 네이티브 `spawn_agent`를 사용한다. 확보할 수 없으면
  스킬과 프로젝트가 허용한 격리 위임 수단 또는 스킬에 명시된 강등 경로를 사용한다.
- 자식 메시지에 확인한 설치 루트의 `agents/<이름>.md` 절대 경로를 넣어 본문을 읽고
  따르라고 지시하고, 스킬의 작업별 브리프도 함께 전달한다. 에이전트 정의의 도구 목록·
  격리·재위임 금지는 강등 경로 ②와 같이 자식 메시지에 지시로 전달한다. 이번 위임의
  결과가 해당 제한의 집행을 전제하지 않으면 이 지시와 사용자 통지로 네이티브 위임할 수
  있다. 역할 없는 Codex 자식에게 지시가 강제되지 않는다는 통지는 이 세션의 첫 해당
  위임 전에 한 번 한다. 킷 에이전트 이름으로 역할을 지정하거나 역할 TOML을 만들지 않는다.

파일을 수정하는 에이전트(implement-code·fix-bugs·write-tests·sync-docs)는 같은 작업 트리에서
병렬로 띄우지 않는다(`rules/parallel-worktree.md`).

### Codex 위임 지점 판정

아래 표는 역할 없는 `spawn_agent`에 별도 제한 집행이 없는 경우를 기준으로 한다. 네이티브
가능인 지점에서도 현재 세션의 도구와 프로젝트·사용자 제한을 위임 전에 확인한다.

| 위임 지점 | 판정 | 근거 |
| --- | --- | --- |
| auto-dev · Development 구현 | 격리 수단 필요 | 수정 작업자의 격리와 반환·통합을 요구한다. [구현 역할](../../auto-dev/SKILL.md#step-2-development-실행) · [수정 작업자 격리](../../../rules/parallel-worktree.md#격리-수단은-호스트가-정한다--규범이-지정하지-않는다) |
| auto-dev · Small에서 선택적으로 위임하는 구현 | 격리 수단 필요 | 선택 위임도 파일 수정이므로 실제 격리가 필요하다. 확보하려면 허용된 수단을 쓰고, 직접 실행 경로도 있다. [Small 구현의 선택 위임](../../auto-dev/SKILL.md#step-4-small--계획-파일-없이) · [수정 작업자 격리](../../../rules/parallel-worktree.md#격리-수단은-호스트가-정한다--규범이-지정하지-않는다) |
| auto-dev · T-review | 강등 경로 | 리뷰의 호출 규칙과 독립 읽기 전용 조건을 따른다. 보장을 갖춘 위임 수단 또는 리뷰의 직접 수행 경로를 쓴다. [리뷰 호출 규칙](../../auto-dev/SKILL.md#t-spec-스펙-준수-확인-선행-실행) · [리뷰의 독립성](../../../agents/review-code.md#검증-독립성-adversarial-세션-분리) · [위임 수단이 없을 때](../../review/SKILL.md#위임-수단이-없는-하네스--강등-경로) |
| auto-dev · T-security | 강등 경로 | 읽기 전용 스캔이 검사한 변경분에 대해 통합 판정을 내린다. 읽기 전용을 확보한 스캔 경로를 쓴다. [보안 스캔 호출](../../auto-dev/SKILL.md#t-spec-스펙-준수-확인-선행-실행) · [보안 스캔 결과 확인](../../auto-dev/SKILL.md#iron-law--완료-주장-전-필수-실행) · [읽기 전용 스캔 역할](../../../agents/security-scan.md#역할-보안-스캔-전문가) · [위임 수단이 없을 때](../../review/SKILL.md#위임-수단이-없는-하네스--강등-경로) |
| debug · Phase 1–2 진단 전용 | 네이티브 가능(지시+통지) | 수정 금지를 지시하고 재현 명령·원인 근거만 받는다. 이 단계의 수정은 산출물에 반영하지 않으며 진단은 재현 근거로 판단한다. [진단 전용 호출](../../debug/SKILL.md#phase-1-2-재현-및-격리-reproduce--isolate) · [진단 결과 형식](../../debug/SKILL.md#phase-1-2-재현-및-격리-reproduce--isolate) |
| debug · Phase 3 수정 | 격리 수단 필요 | 수정은 격리 트리에서 반환하고 반영한 뒤 검증한다. [수정 역할 호출](../../debug/SKILL.md#phase-3-수정-fix) · [격리 트리 수정 반영](../../debug/SKILL.md#phase-3-수정-fix) |
| debug · Phase 4 검증 | 강등 경로 | 반영한 코드를 검증 대상으로 유지하고 프로젝트 명령으로 결과를 확인해야 한다. 이를 확보한 수단 또는 부모의 직접 검증을 쓴다. [격리 트리 수정 반영](../../debug/SKILL.md#phase-3-수정-fix) · [검증 역할 호출](../../debug/SKILL.md#phase-4-검증-verify) · [읽기 전용 검증 역할](../../../agents/verify-code.md#역할-코드-검증-전문가) · [위임 수단이 없을 때](../../debug/SKILL.md#위임-수단이-없는-하네스--강등-경로) |
| review · 2단계 코드 리뷰 | 강등 경로 | 판정의 독립성은 작성자와 분리된 읽기 전용 리뷰에 의존한다. 이를 확보한 수단 또는 직접 수행 경로를 쓴다. [코드 리뷰 호출](../../review/SKILL.md#2단계-코드-리뷰-실행) · [리뷰의 독립성](../../../agents/review-code.md#검증-독립성-adversarial-세션-분리) · [위임 수단이 없을 때](../../review/SKILL.md#위임-수단이-없는-하네스--강등-경로) |
| review · 3단계 조건부 보안 검토 | 강등 경로 | 읽기 전용으로 검사해야 스캔 대상과 보고 대상이 같다. 제한을 확보한 수단 또는 직접 수행 경로를 쓴다. [보안 스캔 조건](../../review/SKILL.md#3단계-보안-검토-조건부) · [읽기 전용 스캔 역할](../../../agents/security-scan.md#역할-보안-스캔-전문가) · [위임 수단이 없을 때](../../review/SKILL.md#위임-수단이-없는-하네스--강등-경로) |
| test · 3단계 실패 수정 | 격리 수단 필요 | 격리 트리의 수정본을 반영한 다음에만 다시 테스트한다. [실패 수정 및 반영](../../test/SKILL.md#3단계-실패-시-버그-수정) · [수정 역할 호출](../../test/SKILL.md#3단계-실패-시-버그-수정) |
| multi-perspective-review · Round 1 관점 | 강등 경로 | 관점 분리와 재위임 금지를 지키는 수단이 필요하다. 확보하지 못하면 B의 순차 경로를 쓴다. [관점별 독립 의견](../../multi-perspective-review/SKILL.md#워크플로우-3-round-deliberation) · [관점별 호출](../../multi-perspective-review/SKILL.md#a-서브에이전트가-있는-하네스-예-claude-code) · [재위임 금지](../../multi-perspective-review/SKILL.md#a-서브에이전트가-있는-하네스-예-claude-code) |
| multi-perspective-review · Round 2 재검토 | 강등 경로 | 재검토를 순차 배정하고 추가 위임을 막는 조율은 메인 세션에 있다. [재검토 배정](../../multi-perspective-review/SKILL.md#a-서브에이전트가-있는-하네스-예-claude-code) · [재위임 금지](../../multi-perspective-review/SKILL.md#a-서브에이전트가-있는-하네스-예-claude-code) |
| multi-perspective-review · Round 2 마지막 반대자 | 강등 경로 | 별도 반대자에게도 재위임 금지가 적용되며 B에는 별도 반대 블록이 있다. [마지막 반대자 배정](../../multi-perspective-review/SKILL.md#a-서브에이전트가-있는-하네스-예-claude-code) · [재위임 금지](../../multi-perspective-review/SKILL.md#a-서브에이전트가-있는-하네스-예-claude-code) · [순차 경로의 반대자](../../multi-perspective-review/SKILL.md#b-서브에이전트를-사용할-수-없는-세션--순차-경로) |
| multi-perspective-review · Round 3 영향 확인 | 강등 경로 | 영향 확인은 읽기 전용 분석이다. 보장을 확보하지 못하면 메인 세션이 직접 검색하고 종합한다. [Round 3 영향 범위](../../multi-perspective-review/SKILL.md#워크플로우-3-round-deliberation) · [읽기 전용 의존성 분석](../../../agents/analyze-dependencies.md#역할-의존성-및-영향도-분석-전문가) · [직접 검색 경로](../../multi-perspective-review/deliberation-pattern.md#3-2-영향도-분석) |
| plan-task · T1 요구사항 명확화 | 네이티브 가능(지시+통지) | 누락된 결정과 질문 후보를 받는 분석을 위임할 수 있다. P0 질문과 답 기록은 호출자가 맡는다. [명확화 위임](../SKILL.md#step-1-t1--요구사항-명확화) · [P0 질문 절차](../SKILL.md#step-1-t1--요구사항-명확화) · [요구사항 분석 범위](../../../agents/clarify-requirements.md#범위) |
| plan-task · T2 구현 계획 | 강등 경로 | 설계 단계는 읽기 전용이며 구현은 승인 뒤에 시작한다. 읽기 전용을 확보하지 못하면 부모가 계획을 작성한다. [구현 계획 위임](../SKILL.md#step-2-t2--구현-계획-수립) · [구현 시작 조건](../SKILL.md#step-3-planning-완료-처리) · [계획 작성 역할](../../../agents/plan-implementation.md#역할-구현-계획-수립-전문가) |

**Hermes** — 이번 세션의 `delegate_task` 스키마에 `deep`, `standard`, `fast` 중
하나 이상의 값이 `tasks[n].option`의 enum에 있는지 확인한다.
`KR=$(route_kit_root hermes "$AGENT") && python3 -B "$KR/tools/model_route.py" --agent "$AGENT" --host hermes`는
`HIWAY_TIER_ROUTING`에 `hermes`가 있거나 같은 설정 파일의 `hermes`가
`named-options`일 때 킷 티어의 `option`을 반환한다. 그 값이 현재 enum에 있을 때만
해당 작업의 `tasks[n].option`에 넣는다. 예를 들어 첫 작업의 경우 호출 구조는
`{"tasks":[{"goal":"검토","option":"<CLI가 반환한 값>"}]}`이다. 스키마에 필드나 해당 값이
없거나 옵션을 얻지 못하면 위 생략 규칙을 적용한다. `option`을 생략한 호출에는 백엔드 기본값
또는 부모 경로가 적용된다. 선택한 백엔드가 없어서 호출이 실패하면 위임 전체의 오류로
보고한다.
