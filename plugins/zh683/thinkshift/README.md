<p align="center">
  <a href="https://zh683.github.io/thinkshift/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./assets/banner-dark.svg" />
      <source media="(prefers-color-scheme: light)" srcset="./assets/banner-light.svg" />
      <img alt="ThinkShift · Automatic routing and independent review" src="./assets/banner-dark.svg" width="100%" />
    </picture>
  </a>
</p>

<p align="center">
  <a href="https://zh683.github.io/thinkshift/#replay"><strong>Interactive replay</strong></a> ·
  <a href="https://zh683.github.io/thinkshift/#examples">Examples</a> ·
  <a href="https://zh683.github.io/thinkshift/#install">Install</a> ·
  <a href="./CONTRIBUTING.md">Contribute</a> ·
  <a href="./README.zh-CN.md">简体中文</a>
</p>

# Let your agent daydream cheap, then hire a fresh skeptic

<p align="left">
  <a href="https://github.com/zh683/thinkshift/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/zh683/thinkshift/ci.yml?branch=main&amp;style=flat-square&amp;label=CI&amp;labelColor=121316&amp;color=18181b" /></a>
  <a href="https://github.com/zh683/thinkshift/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/zh683/thinkshift?style=flat-square&amp;label=release&amp;labelColor=121316&amp;color=ff5a26" /></a>
  <a href="#3-install-the-skill-only"><img alt="Works with 12 agents" src="https://img.shields.io/badge/works_with-12_agents-18181b?style=flat-square&amp;labelColor=121316" /></a>
  <a href="https://zh683.github.io/thinkshift/"><img alt="Interactive Replay" src="https://img.shields.io/badge/replay-live-18181b?style=flat-square&amp;labelColor=121316" /></a>
  <a href="./LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-fafafa?style=flat-square&amp;labelColor=121316" /></a>
  <a href="https://github.com/zh683"><img alt="Crafted by Zeno (@zh683)" src="https://img.shields.io/badge/by-Zeno_%28%40zh683%29-18181b?style=flat-square&amp;labelColor=121316" /></a>
</p>

> **Why ThinkShift exists:** Max reasoning on every turn is slow, pricey, and grinds creative ideas into safe clichés (*diversity collapse*). Same-thread self-review rationalizes its own mistakes — or rewrites the whole draft and breaks lines that already worked. **ThinkShift** lets your agent **diverge at low effort**, sends the draft to a **fresh zero-history skeptic (`high`)**, and **surgically patches only what failed**.

> **Before you install:** ThinkShift runs inside your host agent — **12 hosts supported** (Codex, Claude Code, Cursor, Antigravity, Gemini CLI, OpenCode, GitHub Copilot CLI, Windsurf, Kiro, Trae, Qwen Code, Kimi Code) — and needs native subagents enabled. It uses your existing plan quota (default max 8 child calls per task); "no extra API key" does not mean free. Simple tasks stay local.

<p align="center">
  <a href="https://zh683.github.io/thinkshift/#replay">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./assets/compare-dark.svg" />
      <source media="(prefers-color-scheme: light)" srcset="./assets/compare-light.svg" />
      <img alt="Without ThinkShift vs With ThinkShift — recorded 5-call Codex run where only broken line B changes while A and C stay verbatim" src="./assets/compare-dark.svg" width="100%" />
    </picture>
  </a>
</p>

### Four verb modes you can invoke right in chat

| Verb | What happens |
| --- | --- |
| `diverge` | Explore distinct creative/design angles at `low` effort first, then select and refine with a fresh `high` reviewer. |
| `review` | Skip drafting and repairs; run a fresh zero-history `high` reviewer and return concrete findings by ID only. |
| `patch` | Fix only flagged IDs against rules and findings; keep every passing item verbatim and recheck fresh. |
| `auto` | Default adaptive gate: keep trivial edits local; split multi-part or constraint-heavy tasks across native subagents. |

**ThinkShift** is an [Agent Skill](./.agents/skills/thinkshift/SKILL.md) for code, research, writing and planning. It runs in your current chat with **no separate model API key**. With automatic routing enabled in Codex, simple edits stay local. For complex tasks, Codex can split the work among native subagents, choose reasoning effort by role and ask a fresh reviewer to check the result.

[![Real ThinkShift CLI hands-on demo: thinkshift install --list across 12 hosts, followed by thinkshift demo release-notes showing isolated HIGH review flagging lines[1] and surgical 1/3 patch diff.](./assets/replay.gif)](https://zh683.github.io/thinkshift/#replay)

<p align="center">
  <a href="https://zh683.github.io/thinkshift/#replay"><strong>Interactive 4-wave replay</strong></a> ·
  <a href="https://zh683.github.io/thinkshift/thinkshift-demo.mp4">Watch full CLI recording (MP4)</a> ·
  <sub>Real terminal output · mock self-check demo</sub>
</p>

**Five calls, one line changed.** In this [recorded Codex run](./examples/native-review/), a fictional app’s release notes promised offline access to everyone. The reviewer flagged line B, and one agent corrected it to “Only Pro users get offline access.” The search headline and export instructions stayed unchanged.

[Step through the run](https://zh683.github.io/thinkshift/#replay) · [Inspect the five results](./examples/native-review/record.json) · [Compare three scripted examples](https://zh683.github.io/thinkshift/#examples)

## Try it first · v0.6.0 — no global config changes

Start with whichever step matches how much you want to commit. None of these three changes your user-wide agent instructions.

### 1. One task, no install

Give an agent with repository access this instruction, followed by your draft and rules. If it cannot open links, paste the [skill text](./.agents/skills/thinkshift/SKILL.md) into the chat.

> Read https://github.com/zh683/thinkshift/blob/main/.agents/skills/thinkshift/SKILL.md and apply it here. Check my draft against the brief, fix only failing items and tell me what changed.

**Success looks like:** the agent reports what it checked, changes only the items that failed your rules, and leaves passing items verbatim — or says plainly if it could only self-check.

### 2. Deterministic demo — scripted data, no key, no quota

With [uv](https://docs.astral.sh/uv/), run the built-in release-notes demo. It uses scripted mock data, so it costs no model quota and always behaves the same way:

```sh
uvx --from git+https://github.com/zh683/thinkshift@v0.6.0 thinkshift demo release-notes
```

**Success looks like:** the reviewer flags the line promising offline access to everyone, the patch diff shows `1/3 touched` (only that line changes to "available only on Pro"), and the second review gate shows `PASS`. The costs and timings printed are simulated, not real model usage.

### 3. Install the skill only

**One-line auto-detect across 12 hosts** (scans your machine for Codex, Claude Code, Cursor, Antigravity, Gemini CLI, OpenCode, Copilot CLI, Windsurf, Kiro, Trae, Qwen Code, Kimi Code — never edits global instructions):

```sh
uvx --from git+https://github.com/zh683/thinkshift@v0.6.0 thinkshift install
```

Preview first with `--dry-run`, inspect all 12 hosts with `--list`, or target specific hosts (`--host codex --host claude`).

**Or from a ZIP** · [Download the v0.6.0 skill](https://github.com/zh683/thinkshift/releases/download/v0.6.0/thinkshift-skill-v0.6.0.zip), extract it and place the whole `thinkshift` folder in [your agent's skills directory](./integrations/codex/README.md). Direct use requires no Python or uv.

**Or per-host setup command**:

```sh
uvx --from git+https://github.com/zh683/thinkshift@v0.6.0 thinkshift setup codex --install
uvx --from git+https://github.com/zh683/thinkshift@v0.6.0 thinkshift setup claude --install
uvx --from git+https://github.com/zh683/thinkshift@v0.6.0 thinkshift setup cursor --install
uvx --from git+https://github.com/zh683/thinkshift@v0.6.0 thinkshift setup antigravity --install --skill-only
```

**Success looks like:** the command prints `Installed ThinkShift skill in <path>`. Then start a **new chat** and invoke it explicitly — `$thinkshift` in Codex or `/thinkshift` in Claude Code — with a task that has several deliverables or interacting rules. A simple edit staying local without subagents is normal, not a failed install. Run the same setup command to upgrade an unmodified v0.3.0 or v0.4.0 installation; back up custom edits first. [Install paths and troubleshooting](./integrations/codex/README.md)

## Advanced: automatic routing in Codex

Once the skill works for you, you can let Codex decide on its own when to split work. This step **does** change user-wide configuration: it installs the skill and adds a removable, marker-delimited instruction block to `$CODEX_HOME/AGENTS.md` (usually `~/.codex/AGENTS.md`, or its active override file). Your other instructions are left untouched.

```sh
uvx --from git+https://github.com/zh683/thinkshift@v0.6.0 thinkshift setup codex --install --auto
```

**Verify it took effect** — this status command only reads the configuration:

```sh
uvx --from git+https://github.com/zh683/thinkshift@v0.5.0 thinkshift setup codex --auto-status
```

Success prints `Automatic routing enabled in <path>/AGENTS.md`. If it prints `disabled`, routing is off and only explicit `$thinkshift` invocation applies.

Then start a **new chat** and describe a complex task in your own words, without a `$thinkshift` prefix:

> Write a headline, a front desk checklist and boundary tests for room bookings. Only members can book, for up to two hours a day. Offline requests record interest only. Correct the old promise that offline bookings are guaranteed. Keep "Bring your membership card." exactly as written.

Simple tasks not spawning subagents is expected behavior. To confirm routing actually triggers, use a task like the one above — several independent deliverables plus interacting rules — and look for the coordinator reporting delegated calls or, if the host blocks delegation, disclosing a labeled self-check.

**Turn it off:** replace `--install --auto` with `--no-auto` to remove the routing block and keep the skill. To uninstall completely, also delete the installed `thinkshift` skill folder (for Codex, `~/.agents/skills/thinkshift`). [Scope, overrides and limits](./integrations/codex/README.md#automatic-routing-in-codex)

## What can you check?

| Work | Ask your agent |
| --- | --- |
| Code review | “Check that deleting a record requires confirmation in both the UI and the API. Report findings only.” |
| Migration plan | “Find steps without rollback instructions. Keep approved owners and dates.” |
| Research report | “Check each claim against the supplied evidence. Flag unsupported claims without inventing citations.” |
| Product spec | “Each requirement needs a testable acceptance criterion. Fix only vague ones.” |
| Storyboard | “Keep the brass lantern in every shot. Preserve the approved dialogue.” |

[Share an example](https://github.com/zh683/thinkshift/issues/new?template=share_example.yml) with a prompt, one rule and the result you saw. Replace private details first.

## How It Works

1. **Choose the split.** Independent deliverables can run together. When several rules interact, the coordinator can request a separate check even for one deliverable. Ask for solo work to opt out, or for review only to receive findings without edits.
2. **Match effort to the job.** A short headline might get `low`, drafting `medium` and review `high`. The skill checks the current model’s supported settings, including `xhigh`, `max` and `ultra` where available. If it cannot verify them, it uses host defaults. Actual usage depends on the host.
3. **Review the whole result.** A new reviewer sees the brief, sources, rules and merged work. The coordinator checks the diff, keeps accepted items verbatim and asks another fresh reviewer to check the result after each repair.

By default, the skill allows **two concurrent workers, eight calls total and two repair rounds**. Stricter host and user limits take priority. Without delegation, expect a labeled self-check. Reviews that share context are disclosed. A required independent review stays unresolved if the host cannot provide it.

<a id="research-foundations-why-not-just-run-high-effort-everywhere"></a>

[Read the routing rules](./.agents/skills/thinkshift/SKILL.md) · [Replay the record offline with Python 3.11+](./examples/native-review/#reproduce-or-inspect) · [Research behind the design](./docs/research.md) · [Changelog](./CHANGELOG.md)


## Evidence and current status

The [recorded Codex run](./examples/native-review/) and the [auto-routing test](./examples/auto-routing/) are real run records; in the auto-routing test the host blocked access to the skill file, so it ran on the user instructions alone. They demonstrate the mechanism, not a measured saving: there is no controlled comparison yet showing ThinkShift beats running everything at low or high effort on cost or quality. The bundled benchmark is a scripted mock self-check of the harness and should not be quoted as a result (see the simulated benchmark below). The [evidence index](./docs/evidence.md) separates real run records, scripted examples, and the mock benchmark, and states what each layer can and cannot prove.

## Optional Python and MCP tools

Use the Python 3.11+ runtime for repeatable YAML pipelines, explicit provider settings, usage tracking or trace exports. The native skill works independently of these tools.

<details>
<summary>Try the CLI demos and install model providers</summary>

### See the Python workflow

The CLI demos use scripted data by default. They show the repair loop and simulated usage. Use the skill above for your own draft.

```sh
uvx --from git+https://github.com/zh683/thinkshift@v0.5.0 thinkshift demo release-notes
uvx --from git+https://github.com/zh683/thinkshift@v0.5.0 thinkshift demo api-spec --async
uvx --from git+https://github.com/zh683/thinkshift@v0.5.0 thinkshift demo storyboard --async
```

<p align="center">
  <img alt="Scripted storyboard demo showing the review and revised shots" src="./assets/demo-terminal.gif" width="820" />
</p>

Run with live cloud or local models:

```bash
# Google Gemini (Interactions API thinking_level)
GEMINI_API_KEY=... uvx --from "thinkshift[gemini] @ git+https://github.com/zh683/thinkshift.git@v0.5.0" thinkshift demo release-notes --provider gemini --async

# DeepSeek (NONE/LOW/MED -> deepseek-flash, HIGH/MAX -> deepseek-v4-pro)
DEEPSEEK_API_KEY=... uvx --from "thinkshift[openai] @ git+https://github.com/zh683/thinkshift.git@v0.5.0" thinkshift demo release-notes --provider deepseek --async

# Local Ollama (zero API cost: qwen3:8b -> deepseek-r1:14b)
uvx --from "thinkshift[openai] @ git+https://github.com/zh683/thinkshift.git@v0.5.0" thinkshift demo release-notes --provider ollama --async
```

Or install into your Python project:

```bash
pip install "thinkshift @ git+https://github.com/zh683/thinkshift.git@v0.5.0"             # core runtime + CLI + MCP server + mock
pip install "thinkshift[gemini] @ git+https://github.com/zh683/thinkshift.git@v0.5.0"     # Google Gemini (google-genai)
pip install "thinkshift[openai] @ git+https://github.com/zh683/thinkshift.git@v0.5.0"     # OpenAI / DeepSeek / Ollama / OpenRouter
pip install "thinkshift[anthropic] @ git+https://github.com/zh683/thinkshift.git@v0.5.0"  # Anthropic Claude adaptive thinking + effort
```

</details>

<details>
<summary>Configure YAML pipelines, retries and progress callbacks</summary>

- Set `none | low | medium | high | max` per stage and pass `global_invariants` to drafting, review and repair. Isolated review requests omit author chat history.
- Use `await pipeline.arun(..., parallel_patches=True)` to run independent branches and patch rejected `item_field` entries in parallel. `escalate_to` defines higher tiers for retries and `context_window` provides neighboring items.
- Configure `RetryPolicy` for validation feedback, exponential backoff and async timeouts. Use `Pipeline(max_concurrency=...)` to limit concurrent calls.

Interactive `thinkshift demo` and `thinkshift run` commands show a live status
with the active wave, effort tier, and review/rework round. Redirected output
and `--json-out` runs omit the live indicator. Python callers can also pass
`on_event=callback` to `Pipeline.run` or `Pipeline.arun`. Each immutable
`PipelineEvent` contains stage IDs and effort tiers, wave and round numbers,
not task prompts or artifacts. The callback runs synchronously before the
corresponding provider calls, including downstream stages re-run after rework.
An exception raised by the callback aborts the run.

<a id="zero-python-standalone-yaml-thinkshift-run"></a>

## Standalone YAML (`thinkshift run`)

No Pydantic boilerplate needed — declare `global_invariants` and inline `output_schema` directly in YAML ([`examples/short_film_storyboard/standalone.yaml`](./examples/short_film_storyboard/standalone.yaml)):

```yaml
name: short-film-storyboard

global_invariants:
  - Setting stays strictly in a stormy blackout night harbor.
  - Protagonist Mina wears a drenched yellow raincoat and carries a dented brass lantern.

stages:
  - id: beat_sheet
    role: Story Architect
    effort: low
    mode: divergent            # preserves broad, non-cliché ideation
    prompt: "Break the premise into 4 tight dramatic beats."
    output_schema:
      title: str
      logline: str
      beats:
        type: list
        item: { beat_number: int, name: str, summary: str }

  - id: storyboard
    role: Cinematographer
    effort: medium
    depends_on: [beat_sheet]
    prompt: "Translate beats into a 6-shot shootable storyboard."
    item_field: shots          # enables surgical item-level rework
    escalate_to: [high, max]   # auto-upshift only rejected shots
    context_window: 1          # pass neighboring shots read-only
    output_schema:
      title: str
      shots:
        type: list
        item: { shot_number: int, framing: str, visual: str, wardrobe_props: str }

review:
  id: director_gate
  role: Lead Film Director
  target_stage: storyboard
  effort: high
  isolate_context: true
  max_reworks: 2
  min_score: 8.5
  checklist:
    - id: continuity
      description: "Props, wardrobe, lighting, and time-of-day stay consistent."
```

Run the built-in copy from anywhere (no clone required), your own YAML file, or from Python (`await pipeline.arun(...)` / `pipeline.run(...)`):

```bash
thinkshift run --example storyboard --task "Harbor blackout rescue" --async
thinkshift run path/to/your-pipeline.yaml --task "Harbor blackout rescue" --async
```

</details>

<details>
<summary>Integrate Codex CLI, Antigravity and the MCP server</summary>

## Native Agent Integrations (Codex CLI & Google Antigravity)

ThinkShift works **in both directions** with **OpenAI Codex CLI** and **Google Antigravity**:

### 1. Use Codex CLI or Antigravity Managed Agent as a ThinkShift Backend
```bash
# Orchestrate non-interactive `codex exec` stages (`--output-schema`, read-only review sandbox)
thinkshift demo release-notes --provider codex --async

# Orchestrate Google Antigravity Managed Agent (`antigravity-preview-09-2026` on v1beta)
GEMINI_API_KEY=... thinkshift demo release-notes --provider antigravity --async
```

### 2. Native skill and optional MCP server

The [portable skill](./.agents/skills/thinkshift/) and the [Antigravity plugin](./.agents/plugins/thinkshift/) use the current agent by default. Configure MCP separately for external models or YAML pipelines.

  ```bash
  thinkshift setup codex --install
  thinkshift setup antigravity --install --skill-only               # zero-key native subagent plugin (no API key)
  thinkshift setup antigravity --provider gemini --local --install  # full plugin + local MCP server
  thinkshift setup codex --provider openai                          # codex mcp add + ~/.codex/config.toml
  ```
- Full guides & drop-in config files: [`integrations/codex/`](./integrations/codex/) · [`integrations/antigravity/`](./integrations/antigravity/)

---

## MCP Review-Gate Server (Claude Code / Cursor / Codex / Antigravity)

ThinkShift ships with a stdio MCP server (`thinkshift mcp`) exposing three tools:
- `isolated_lead_review` — black-box lead-model review with no author chat history
- `run_yaml_pipeline` — execute a standalone YAML pipeline end-to-end from inline YAML text
- `list_effort_tiers` — inspect cross-provider effort mappings

The MCP server defaults to a real provider (`--provider gemini`). The `--provider mock` option is for local demos only and its verdicts are flagged `"mock": true` with a warning. `run_yaml_pipeline` accepts inline YAML only — local file paths are rejected unless the server operator sets `THINKSHIFT_MCP_YAML_ROOT` to an allowlist directory containing the pipeline file.

Add to your MCP config (e.g. Claude Code / Cursor):

```json
{
  "mcpServers": {
    "thinkshift": {
      "command": "uvx",
      "args": [
        "--from",
        "thinkshift[gemini] @ git+https://github.com/zh683/thinkshift.git@v0.5.0",
        "thinkshift",
        "mcp",
        "--provider",
        "gemini"
      ]
    }
  }
}
```

</details>

<details>
<summary>Compare provider settings and effort tiers</summary>

This table describes the Python runtime’s presets. Native subagents use the options offered by the current host and model.

## Cross-Provider Effort Mapping

| ThinkShift `Effort` | Gemini model (`thinking_level`) | Antigravity Agent (`agent_config.model`) | Codex CLI model (`model_reasoning_effort`) | OpenAI model (`reasoning_effort`) | Anthropic model (`thinking` / `output_config.effort`) | DeepSeek model (thinking / `reasoning_effort`) / Ollama |
| --- | --- | --- | --- | --- | --- | --- |
| `none` | `gemini-3.5-flash-lite` (`minimal`) | `gemini-3.5-flash-lite` | `gpt-6.1-terra` (`none`) | `gpt-6.1-terra` (`none`) | `claude-haiku-5-5` (`disabled` / `low`) | `deepseek-flash` (`disabled`) / `qwen3:8b` |
| `low` | `gemini-helium` (`low`) | `gemini-3.5-flash-lite` | `gpt-6.1-terra` (`low`) | `gpt-6.1-terra` (`low`) | `claude-haiku-5-5` (`adaptive` / `low`) | `deepseek-flash` (`low`) / `qwen3:8b` |
| `medium` | `gemini-helium` (`medium`) | `gemini-4-hydrogen` | `gpt-6.1-terra` (`medium`) | `gpt-6.1-terra` (`medium`) | `claude-sonnet-5-6` (`adaptive` / `medium`) | `deepseek-flash` (`high`) / `qwen3:8b` |
| `high` | `gemini-4-neon` (`high`) | `gemini-4-neon` | `gpt-6.2-sol` (`high`) | `gpt-6.2-sol` (`high`) | `claude-sonnet-5-6` (`adaptive` / `high`) | `deepseek-v4-pro` (`high`) / `deepseek-r1:14b` |
| `max` | `gemini-4-carbon` (`high`, capped) | `gemini-4-carbon` | `gpt-6.2-sol` (`xhigh`) | `gpt-6.2-sol` (`xhigh`) | `claude-opus-5-6` (`adaptive` / `max`) | `deepseek-v4-pro` (`max`) / `deepseek-r1:14b` |

Notes: `gemini-4-carbon` supports only `low`/`medium`/`high`, so MAX clamps `xhigh` to `high` instead of failing with HTTP 400 (levels are clamped per model, including user overrides). `gpt-6.2-sol` rejects `reasoning_effort=none`, so `none`/`low`/`medium` run on `gpt-6.1-terra`, which accepts `none` explicitly (omitting the parameter would default to `medium`). DeepSeek thinking mode has only `low`/`high`/`max`, so `medium` sends `high` on `deepseek-flash` and `high` escalates the model to `deepseek-v4-pro`.

All providers accept either a single model override (`--model ...`) or a per-effort routing map (`model_by_effort={...}`).

</details>

<details>
<summary>CLI reference and simulated benchmark</summary>

## CLI Reference & Sample Benchmark

```bash
thinkshift list                                                       # Show demos & cross-provider effort mappings
thinkshift list --json                                                # JSON demos and effort mappings
thinkshift install --list --json                                      # JSON host discovery (no installation)
thinkshift demo release-notes --async                                 # Show scripted review and edits
thinkshift run --example release-notes --task "..." --async           # Run the built-in YAML example (no clone needed)
thinkshift run pipeline.yaml --task "..." --async --html-out out.html # Run your own standalone YAML & export HTML report
thinkshift bench storyboard --md-out bench.md                         # Compare all-low vs all-high vs thinkshift
thinkshift mcp --provider gemini                                      # Start stdio MCP review-gate server
thinkshift setup codex                                                # Print copy-paste MCP + Skill setup snippets
```

### Sample Benchmark Output (`thinkshift bench storyboard`)

> ⚠️ **Simulated results for testing the benchmark harness.** The table below is generated by the built-in deterministic zero-key `MockProvider` purely to verify the harness and telemetry pipeline end to end. The scores, latencies, and costs (including the `-40%` figure) come from scripted mock behavior — they do **not** measure real model quality or real savings, and should not be quoted as benchmark results. Pass `--provider gemini|openai|anthropic|deepseek|ollama` to benchmark live models, or [propose a real-world benchmark workload](https://github.com/zh683/thinkshift/issues/new?template=benchmark_workload.yml). A published multi-model real-world benchmark pack is on the roadmap.

| Strategy | QA Gate | Score | Blockers | Reworks | Tokens (Thought) | Latency | Cost | vs All-High |
| --- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| all-low | FAIL | 5.0/10 | 3 | 0 | 5,760 (780) | 4.7s | $0.0038 | -98% |
| all-high | PASS | 9.0/10 | 0 | 0 | 27,540 (13,800) | 29.4s | $0.2095 | baseline |
| **thinkshift** | PASS | **9.4/10** | **0** | **1** | **27,053 (8,997)** | **24.2s** | **$0.1254** | **-40%** |

</details>

## Hall of Catches & Real Runs

Where did your agent silently slip up until a fresh reviewer caught it? Inspect our [recorded real runs & submission protocol](./benchmarks/real-runs/README.md), or [submit your own anonymized catch](https://github.com/zh683/thinkshift/issues/new?template=share_example.yml) (English or Chinese welcome).

## Development

Read the [contribution guide](./CONTRIBUTING.md) or [propose a benchmark task](https://github.com/zh683/thinkshift/issues/new?template=benchmark_workload.yml).

```bash
uv sync --extra dev
uv run ruff check src tests examples
uv run mypy src
uv run pytest
```

<details>
<summary>Roadmap and release history</summary>

## Roadmap

- [x] Async parallel DAG waves & concurrent surgical item patching (`v0.2.0`)
- [x] Global invariant anchors across stages, review, and local rework (`v0.2.0`)
- [x] Inline YAML schemas (`thinkshift run`) & local Ollama / DeepSeek presets (`v0.2.0`)
- [x] Stdio MCP server exposing isolated lead-reviewer gates (`v0.2.0`)
- [x] Native Codex CLI & Google Antigravity adapters + `thinkshift setup` (`v0.2.1`)
- [x] Stage cognitive modes (`divergent | balanced | convergent`), 9-paper research foundations & bilingual EN/ZH docs (`v0.2.2`)
- [x] Zero-Key Antigravity workspace plugin (`--skill-only` / `--local --install`), hardened MCP review-gate safety, `RetryPolicy` & concurrency resilience layer (`v0.2.2`)
- [x] Portable Agent Skill, release notes example and live pipeline progress (`v0.3.0`)
- [x] Native subagent effort routing, fresh review, scoped repairs and offline receipt validation (`v0.4.0`)
- [x] Opt-in automatic routing in Codex and per-model effort limits (`v0.5.0`)
- [x] Zero-arg `thinkshift install` across 12 coding agents, verb modes (`diverge`/`review`/`patch`/`auto`), side-by-side real-run comparison & unified Zeno sketchbook visuals (`v0.6.0`)
- [ ] Published multi-model real-world benchmark pack (Gemini / OpenAI / Anthropic / DeepSeek / Ollama)
- [ ] Trace replay & regression diffing across prompt/model revisions

</details>

## License

MIT — see [LICENSE](./LICENSE).

---

<p align="center"><sub>Crafted by <a href="https://github.com/zh683"><b>Zeno (@zh683)</b></a> · Ink-sketchbook edition · <a href="https://zh683.github.io/thinkshift/">zh683.github.io/thinkshift</a></sub></p>
