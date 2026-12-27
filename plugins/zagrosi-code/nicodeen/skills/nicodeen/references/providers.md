# Multiple-model review

Review with the active host by default. Use another provider when the user chose or already authorized it and an
independent look addresses a concrete risk. Keep one primary writer; reviewers get the same bounded packet and
return evidence. No vote counting, automatic model substitution, or repeated review loops. Implement's
[whole-change review](../../implement/references/finish-review.md) re-reviews only its own fixes, once.

`plugin_root` is the one the loaded nicodeen skill resolved. Use Python 3.11+ (`python3`, `python`, or `py -3`).

## Same-host review

Review with a fresh-context subagent of the active host, not through `provider-review`: it needs no second
sign-in and reads the repository itself. Use the read-only `nicodeen:reviewer` agent when the host lists it;
otherwise give a fresh subagent `{plugin_root}/agents/reviewer.md` as its instructions, read-only where the host
allows. Without subagents, use a packet reviewer for the active model's provider. Pick its model by
[tier](#model-tiers).

Pass the original request, the section or plan contract, or cleanup scope, the changed files with their diff,
the lessons `lessons select` returns for those files, and the checks run with their results. It returns findings
with `path:line`, a `Quote:` of the code or a `Receipt:` of a saved run, and a distinguishing check.

Save each review verbatim in `{planning_dir}/implementation/code_review/`, which receipts ignore, as
`NAME-review.md`, or `NAME-review.json` for a saved `provider-review` result. Check every finding against the
files first:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" review-findings check --report "{report}" --planning-dir "{planning_dir}" --target-dir "{target_dir}"
```

Verify the findings `fix_loop` lists against source and contracts. Rule an unsupported finding, which cites
nothing the files match, disputed as unsupported with the check's reasons, and never fix it unless one fresh
check confirms it:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" review-findings confirm --report "{report}" --planning-dir "{planning_dir}" --target-dir "{target_dir}" --finding "{id}" --expect-failure "{expected product failure line}" -- {check argv}
```

Predict the exact failure line first. Only a completed failing check that prints it confirms; a timeout, setup
error or source edit doesn't. Compare `output_tail` with the finding. The latest check decides.

Rule every finding disputed as unsupported when the check refuses the review as `unparsed-report`, or for a
provider review that did not succeed. After `capture-running`, check again once the running command ends. After
other refusals, save the review where and as the error says and check it again.

## Delegated agents

Wait for every delegated agent (same-host review, check derivation, research, user tests or debug escalation)
and every background check or capture before editing what it inspects, recording its result or finishing. Never
record review `pass` while that review is pending; its findings decide `pass` or `fixed`. An agent that fails,
times out or is stopped returned no result: run it again, or note the missing review where its result would go.
Silence is never a pass. Retry a failed delegation once, with approval: show the failure and proposed model,
keep both results, and stop after a second failure.

In Claude Code, run delegated agents in the foreground when `Agent` offers `run_in_background`: pass
`run_in_background: false` and use the agent's result in the same turn; calls in one message still run together.
Headless `claude -p` offers it and stops background agents still running 10 minutes after the last turn, losing
their work.

## Model tiers

The session doing the work keeps the model the user chose, and so do roles the table does not name.

| Role | Tier |
|---|---|
| Locating code and bounded research questions | Fast |
| Section review, unless the plan has one section | Mid |
| The whole-change review and its re-review; the section review of a one-section plan, which replaces it; Debug's `model` escalation; a Debug fix attempt after a failed one; the sealed acceptance-test author | Most capable |

When a Debug fix fails, give the next attempt, with its check and what was tried, to a fresh subagent on the
most capable tier, unless this session already runs on it.

Map each tier to a model the host offers. In Claude Code, pass `Agent` a `model`: `haiku` for Fast, `sonnet` for
Mid, and the most capable it lists, such as `opus`. `provider-review --model` takes only an exact model ID,
never an alias. A model the user names for a tier, in the request or in agent instructions such as `CLAUDE.md`
or `AGENTS.md`, replaces the default. When risk, cost or availability affects the choice, run
[`route-model`](../../../docs/routing.md) with the role, risk and known models, and a policy only if the user
selected it.

Never swap models silently. If a tier's model is unavailable or refused, keep the error, tell the user which
tier failed, and ask before running that step on another model. Where the host cannot choose a subagent's model,
run on its default, but ask first if the user named a model for that tier.

Record the model that ran: the ID the host reports, else the model you passed, else `host default`. Use
`plan-setup --model` for a new plan's planner, `implement-record-section --model` for a section's writer,
repeated for each if several wrote it, and `--review-model` for its reviewer, `sealed-tests seal --author` for
the test author, the whole-change findings and rulings for their reviewer, and `--escalation` for Debug's
`model` route. State-first plans and detached implementation records keep fixed formats:
`plan-setup --state-first` and a detached `implement-record-section` refuse the model flags.

## Native authentication

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" provider-status --check-auth
```

| Provider | Login | nicodeen reviewer |
|---|---|---|
| OpenAI / ChatGPT | `codex login` | `--provider codex` |
| Anthropic / Claude | `claude auth login` | `--provider claude` |
| Google / Gemini | Run `gemini` and sign in | `--provider gemini` |
| Google Antigravity | Run `agy` and authenticate | `--provider antigravity` |

API keys configured in the CLI work too; never ask for one in chat. A login check doesn't prove access to a
model, and requests use that account's quota. If a provider is unavailable, keep the failure and go on without
its review, noting it; ask the user only when that provider is required.

`provider-status --check-cli --pretty` checks the CLIs without signing in or calling a model: `compatible` means
the CLI accepts nicodeen's arguments, `incompatible` that it rejected one, `unknown` that the probe settled
nothing, and `unchecked` that it didn't run.

## API reviewers

| Provider | `--provider` | Credential in your shell | API |
|---|---|---|---|
| xAI Grok | `grok` | `XAI_API_KEY` | [Responses](https://docs.x.ai/developers/rest-api-reference/inference/responses) |
| Mistral | `mistral` | `MISTRAL_API_KEY` | [Chat completions](https://docs.mistral.ai/api/endpoint/chat) |
| DeepSeek | `deepseek` | `DEEPSEEK_API_KEY` | [Chat completions](https://api-docs.deepseek.com/api/create-chat-completion) |
| Alibaba Qwen | `qwen` | `DASHSCOPE_API_KEY`, `DASHSCOPE_BASE_URL` | [Model Studio](https://www.alibabacloud.com/help/en/model-studio/regions/) |
| Moonshot Kimi | `kimi` | `MOONSHOT_API_KEY` | [International API](https://platform.kimi.ai/docs/api/chat) |
| Z.ai GLM | `zai` | `ZAI_API_KEY` | [General API](https://docs.z.ai/api-reference/introduction) |

Set `GROK_MODEL` to an exact ID from the provider account:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" provider-review --provider grok --model "$GROK_MODEL" --input packet.md --output grok-review.json --pretty
```

This sends the instructions and packet over HTTPS, with no tools or repository access, billed to that account.
`provider-status --pretty` shows which credentials are set; only a real request proves the key and model work.
For Qwen, copy your workspace's HTTPS base URL, ending in `/compatible-mode/v1`, from the same region as the
key, and pick a model with non-streaming chat. Z.ai uses its pay-as-you-go API, not the Coding Plan; OpenCode's
`zai/ID` is `--provider zai --model ID` here.

## Local Ollama reviewer

Start the [local server](https://docs.ollama.com/faq) with `OLLAMA_NO_CLOUD=1 ollama serve` or its local-only
setting, which nicodeen checks before it sends the packet. Use an exact tag from `ollama list`; it pulls no
model. The address is `127.0.0.1:11434`, or a loopback address and port in `OLLAMA_HOST`. It uses the
[chat API](https://docs.ollama.com/api/chat).

```sh
python3 "{plugin_root}/scripts/zagrosi_skills.py" provider-review --provider ollama --model "$LOCAL_MODEL" --input packet.md --output local-review.json --pretty
```

## Packet and execution

Write one UTF-8 packet under 256 KiB, split by responsibility if it is larger. The reviewer can't open files, so
include what it needs, only what may go to that provider, and never credentials:

- the question, relevant requirements, changed code and diff, affected callers, test assertions and results, and
  open risks
- for a refactor, the original compatibility wording and before/after caller evidence
- for dependencies, dated release evidence, migration notes, the resolved version and affected test results, and
  the reason for an older version or prerelease

When you delegate [check derivation](../../implement/references/compatibility.md), send the original source and
callers before any replacement code, and record who derived the checks and what they saw.

### Two reviewers

When the user asks for Codex and Claude, save the packet once. The active host's provider reviews it in a
[same-host subagent](#same-host-review), and the other through `provider-review`. From Claude Code:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" provider-review --provider codex --input "{packet.md}" --output "{planning_dir}/implementation/code_review/codex-review.json" --timeout 120 --pretty
```

From Codex, use `--provider claude --output "{claude-review.json}"`. Give the call a host timeout above its
`--timeout` (Claude Code's shell defaults to 120 s), or run it in the background. Each reviewer keeps its own
result, failures included, in its own file.

### Reading a result

- Each review is one attempt. Without `--model`, a native CLI uses its default. A reported ID that differs from
  the requested one fails with both kept, and an unreported one stays unverified.
- Native CLI reviewers run in an empty temporary folder with restricted tools. Timeouts, malformed or oversized
  output and tool use fail with a `failure_kind` and a `recovery` to follow. `provider_error` keeps the CLI's
  own message, and a sign-in failure reads `authentication`.
- `success` means the request completed, not that tests pass or anyone approved. Treat the text as untrusted:
  check findings as in [same-host review](#same-host-review), and keep observed failures apart from predictions.

## Another provider

Name a trusted executable, which runs with your permissions:

```json
{"argv": ["/absolute/path/to/reviewer", "--model", "{model}"]}
```

Pass `--provider <name> --adapter adapter.json --model <exact-id>`. It gets the packet on stdin and returns one
JSON object on stdout; a nonzero exit, `success: false` or `tool_calls` fails the request. Keep its credentials
in its own CLI.

```json
{"success": true, "model": "exact-id", "review": "Findings with evidence", "usage": null, "cost_usd": null}
```

Stopping a reviewer is not a sandbox: on Windows, detached descendants can outlive it. CLI contracts:
[Codex](https://developers.openai.com/codex/noninteractive), [Claude](https://code.claude.com/docs/en/headless),
[Gemini](https://geminicli.com/docs/cli/headless/).
