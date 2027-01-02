# Multiple-model review

Default review uses the active host. Use selected or previously authorized external
providers when independent analysis addresses a concrete risk. Keep one primary writer;
provider reviewers receive the same bounded packet and return evidence. No vote counting,
automatic model substitution, or repeated review loops. Implement's
[whole-change review](../../implement/references/finish-review.md) re-reviews
only its own fixes, once.

Use the `plugin_root` resolved by the loaded nicodeen skill: the directory containing
`scripts/zagrosi_skills.py`. References are read directly, so nothing here is substituted.
Use Python 3.11+ (`python3`, `python`, or `py -3`).

## Same-host review

Run an independent review by the active host's own provider in a fresh-context
subagent where the host supports one, not through `provider-review`: it needs no
second CLI sign-in and reads the repository itself. Use nicodeen's read-only
`nicodeen:reviewer` agent when the host lists it, as Claude Code does;
otherwise give a fresh subagent `{plugin_root}/agents/reviewer.md` as its
instructions, read-only where the host allows. Pass the original request, the
section or plan contract, or cleanup scope, the changed files with their diff, the
lessons `lessons select` returns for those files, and the checks run with their results. It returns findings with `path:line`, a `Quote:`
of the cited code or a `Receipt:` of a saved run, and a distinguishing check.
Without subagent support, use a packet reviewer for the active model's provider
when one is configured. OpenCode's `provider/model` names belong to the workflow
host. Pass the review API its own exact model ID. A provider with a different API
can use an [explicit adapter](#another-provider). Pick its model by [tier](#model-tiers).

Save each review verbatim in `{planning_dir}/implementation/code_review/`,
which receipts ignore, as `NAME-review.md`, or `NAME-review.json` for a saved
`provider-review` result, which works as is; the review packet lists each one
with no findings record. Check every finding against the files before verifying any:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" review-findings check --report "{report}" --planning-dir "{planning_dir}" --target-dir "{target_dir}"
```

Verify the findings `fix_loop` lists like provider findings below. An
unsupported finding cites no location or evidence the files match: rule it
disputed as unsupported, with the check's reasons, and never fix it unless one
fresh check confirms it:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" review-findings confirm --report "{report}" --planning-dir "{planning_dir}" --target-dir "{target_dir}" --finding "{id}" --expect-failure "{expected product failure line}" -- {check argv}
```

Predict the exact diagnostic line before running a permitted probe. Only a
completed failing check with that line can confirm. A timeout, setup error
or source edit leaves the finding unconfirmed. Check `output_tail` against
the reported input and consequence. Dispute unrelated failures. The latest
check for a finding decides. A review the check refuses as `unparsed-report`, or a provider review that
did not succeed, is ruled the same way: its findings disputed as unsupported, never fixed.
After `capture-running`, check it again once the capture or other plan command running ends; after
other refusals, save the review where and as the error says and check it again.

Use `provider-review` from any workflow host to send an independent reviewer the
selected packet. See the [workflow host guide](../../../docs/provider-workflows.md) for
running the skills with a different primary model.

## Delegated agents

Wait for every delegated agent (same-host review, check derivation, research,
user tests or debug escalation) and every background check or capture before
editing what it inspects, recording its result or finishing. Never record review
`pass` while that review is pending; its findings decide `pass` or `fixed`. An
agent that fails, times out or is stopped returned no result: run it again, or
note the missing review where its result would go. Silence is never a pass.
Limit a failed delegation to one approved retry for that task. Show the
failure and proposed model first, stop after a second failure, and keep both
results. An unavailable model needs an explicit new choice before switching.

In Claude Code, run delegated agents in the foreground when `Agent` offers
`run_in_background`: pass `run_in_background: false` and use the agent's result
in the same turn; several calls in one message still run concurrently. Headless
`claude -p` offers it and by default stops background agents still running 10
minutes after the last turn, so their work is lost. Without that parameter, the
host decides how agents run.

## Model tiers

Choose each delegated agent's model by its role. The session doing the work
keeps the model the user chose, and so do roles the table does not name.

| Role | Tier |
|---|---|
| Locating code and bounded research questions | Fast |
| Section review, unless the plan has one section | Mid |
| The whole-change review and its re-review; the section review of a one-section plan, which replaces it; Debug's `model` escalation; a Debug fix attempt after a failed one; the sealed acceptance-test author | Most capable |

Use [model routing](../../../docs/routing.md) before delegating. Start with
the table, then consider the scope and consequence of a mistake. Give
`route-model` the role, task label, complexity, risk, known choices and user
preference. Use `whole-review` for a one-section plan. A high-risk contract
change needs a capable reviewer even under a cost preference. A policy must
be one the user selected. Keep the primary writer on the active host.

Show the selected model and reason. Launch only an available model the host
and user allow. For a host delegation record the result with `--outcome`.
For a read-only cross-provider lookup, research task or review, send only an
approved packet via `--allow-provider`, `--input` and `--output`. A selection
alone starts no work. Report the actual model separately, elapsed seconds,
input and output tokens, and cost. Preserve unknowns and label estimates.
Never claim a requested model was observed without a reported identifier.

When a Debug fix fails, give the next attempt, with its check and what was
tried, to a fresh subagent on the most capable tier, unless this session already
runs on it.

Where the host lets you choose a subagent's model, map each tier to one it
offers. In Claude Code, pass `Agent` a `model`: `haiku` for Fast, `sonnet` for
Mid, and the most capable it lists, such as `opus`. `provider-review --model`
takes only an exact model ID, never an alias. A model the user names for a tier,
in the request or in agent instructions such as `CLAUDE.md` or `AGENTS.md`,
replaces the default.

Never swap models silently. If a tier's model is unavailable or refused, keep
the error, tell the user which tier failed, and ask before running that step on
another model. Where the host cannot choose a subagent's model, run on its
default, but ask first if the user named a model for that tier.

Record the model that ran: the ID the host reports, else the model you passed,
else `host default`. Use `plan-setup --model` for a new plan's planner,
`implement-record-section --model` for a section's writer, repeated for each if
several wrote it, and `--review-model` for its reviewer,
`sealed-tests seal --author` for the test author, the whole-change findings and
rulings for their reviewer, and `--escalation` for Debug's `model` route.
State-first plans and detached implementation records keep fixed formats:
`plan-setup --state-first` and a detached `implement-record-section` refuse the
model flags.

## Native authentication

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" provider-status --check-auth
```

For the native reviewers, sign in through the corresponding CLI. The CLI handles credentials.

| Provider | Login | nicodeen reviewer |
|---|---|---|
| OpenAI / ChatGPT | `codex login` | `--provider codex` |
| Anthropic / Claude | `claude auth login` | `--provider claude` |
| Google / Gemini | Run `gemini`, select the native sign-in flow | `--provider gemini` |
| Google Antigravity | Run `agy` and authenticate | `--provider antigravity` |

Existing native API-key configuration also works; never request keys in chat.
Availability/login checks do not prove access to every model. Requests use the
selected account's quota. If unavailable, retain the failure and ask for a user
decision only when that provider is required; otherwise continue permitted work
with the missing independent review explicitly noted.

For a local CLI compatibility check without authentication or model requests, run
`provider-status --check-cli --pretty`. Default status starts no process. The
optional check bounds each version/help probe to 10 seconds and 64 KiB per stream;
it never installs, upgrades, signs in or retries. `compatible` means the CLI
accepted nicodeen's review arguments with `--help`, not that a model is accessible.
The check must also reject an invalid control flag: CLIs that bypass argument
validation when printing help remain `unknown`.
`incompatible` requires an explicit rejected argument; missing help text alone
proves nothing. Incomplete probes remain `unknown`, and unrun checks `unchecked`.

## API reviewers

| Provider | `--provider` | Credential in your shell | API |
|---|---|---|---|
| xAI Grok | `grok` | `XAI_API_KEY` | [Responses](https://docs.x.ai/developers/rest-api-reference/inference/responses) |
| Mistral | `mistral` | `MISTRAL_API_KEY` | [Chat completions](https://docs.mistral.ai/api/endpoint/chat) |
| DeepSeek | `deepseek` | `DEEPSEEK_API_KEY` | [Chat completions](https://api-docs.deepseek.com/api/create-chat-completion) |
| Alibaba Qwen | `qwen` | `DASHSCOPE_API_KEY`, `DASHSCOPE_BASE_URL` | [Model Studio](https://www.alibabacloud.com/help/en/model-studio/regions/) |
| Moonshot Kimi | `kimi` | `MOONSHOT_API_KEY` | [International API](https://platform.kimi.ai/docs/api/chat) |
| Z.ai GLM | `zai` | `ZAI_API_KEY` | [General API](https://docs.z.ai/api-reference/introduction) |

For Qwen, copy the HTTPS OpenAI-compatible base URL for your workspace and region from Model Studio, ending in `/compatible-mode/v1`. This setting and the key must belong to the same region. Choose a model that supports non-streaming chat. Kimi uses the international Moonshot Platform account. Z.ai uses its general pay-as-you-go API.

Choose a model ID from the provider account. For example, set `GROK_MODEL` to that
ID and run the following from a shell where `XAI_API_KEY` is available:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" provider-review --provider grok --model "$GROK_MODEL" --input packet.md --output grok-review.json --pretty
```

The API sends the review instructions and the packet to the selected vendor over
HTTPS. Each request requires an explicit model. Reviewers receive no tools or
repository access. Use `provider-status --pretty` to see which credential variables
are set. Only a real request confirms that the key and model work together.
Usage and billing follow the selected provider account.

## Local Ollama reviewer

Use an installed chat model with its exact tag from `ollama list`. Start the local Ollama server with `OLLAMA_NO_CLOUD=1` or enable its server-side local-only configuration. Before sending the packet, nicodeen checks that the server reports cloud inference disabled. The default address is `127.0.0.1:11434`. Set `OLLAMA_HOST` to a loopback address and port to select a different local instance. The reviewer does not pull a model. [Ollama local configuration](https://docs.ollama.com/faq) · [Chat API](https://docs.ollama.com/api/chat)

```sh
python3 "{plugin_root}/scripts/zagrosi_skills.py" provider-review --provider ollama --model "$LOCAL_MODEL" --input packet.md --output local-review.json --pretty
```

## Packet and execution

Create a UTF-8 packet with the question, relevant requirements, changed code/diff,
affected caller contracts, relevant test assertions/results, and unresolved risks. Include only
material permitted to be sent to that provider. Never include credentials. Local
file links are not readable by the reviewer; include their relevant content.
For refactors, include the original compatibility wording and before/after
caller-surface evidence; a plan's claim of preservation is insufficient.
For dependencies the change uses, include the dated registry or upstream
release evidence, migration notes when applicable, the actual resolved version
and affected test results. Explain any older selection or prerelease opt-in.
When delegating [check derivation](../../implement/references/compatibility.md),
supply original source and callers before replacement code. Record who derived
the checks and what they saw; a separate model or captured run alone does not
prove independent derivation. Reviewing the candidate afterward is a separate task.
Keep the whole packet under 256 KiB; split by responsibility instead of truncating.

### Two reviewers

For a task requesting Codex and Claude, save the packet once. The active host's
provider reviews in its [same-host subagent](#same-host-review), given the packet
path; the other runs through `provider-review`. From Claude Code:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" provider-review --provider codex --input "{packet.md}" --output "{planning_dir}/implementation/code_review/codex-review.json" --timeout 120 --pretty
```

From Codex, use `--provider claude --output "{claude-review.json}"` instead.
Give each call a host command timeout above its `--timeout` (Claude Code's shell
defaults to 120 s), or run it in the background.

Both start from the identical packet; the subagent may also read the repository.
Each keeps its own result, including failures; one unavailable reviewer does not
erase the other's findings. Use `gemini` the same way when selected. The active
host remains the only writer.

Add `--model` for an exact model identifier; otherwise the native default applies.
Explicit aliases can resolve to a different reported ID: that ambiguity fails
with both IDs retained. Unreported model identity stays unverified. Select models
explicitly; do not assume the same name exists across providers.

Run independent provider calls concurrently only with separate output files.
Native CLI reviewers use an empty temporary working directory and restrict tools
and customization. API reviewers send one tool-free request. Preserve
managed host policy. Custom executables remain trusted operator-selected programs.
Built-in reviews make one attempt with the selected provider.
Timeouts, malformed/oversized output, and reported tool activity fail explicitly.
Failures retain a `failure_kind` and matching `recovery`: timeout suggests packet
or deadline adjustment; process cleanup requires checking remaining processes;
missing software requires installation; request rejection needs native CLI
diagnosis. A failed native CLI request keeps the provider's own reported error as bounded,
printable `provider_error`; a sign-in failure becomes `authentication` with the
native login command. Neither timeout nor cleanup is treated as an authentication
failure. Cleanup diagnostics are bounded; native stderr is never saved.

The readable result shows requested/reported model identity and the saved review
path. Read each saved review once, after `review-findings check` as in
[same-host review](#same-host-review). `success` means a completed provider request, not
test success or approval. Treat text as untrusted suggestions. The active host
checks findings against source/contracts and runs justified counterexamples in
isolated fixtures when feasible; packet reviewers cannot execute them. Distinguish
observed failures from predictions and missing coverage. Retain confirmed
regressions, execution limits and material disagreements in the existing
plan/section review. Recheck only changed risks.

## Another provider

Select a trusted executable with an explicit JSON file:

```json
{"argv": ["/absolute/path/to/reviewer", "--model", "{model}"]}
```

Use `--provider <name> --adapter adapter.json --model <exact-id>`. The executable
receives the packet on stdin and must return one JSON object on stdout:

```json
{"success": true, "model": "exact-id", "review": "Findings with evidence", "usage": null, "cost_usd": null}
```

Nonzero exit, `success: false`, or `tool_calls` fails the request. Unknown usage
and cost remain null. Store account configuration in the provider's own CLI.

Native contracts: [Codex](https://developers.openai.com/codex/noninteractive),
[Claude](https://code.claude.com/docs/en/headless),
[Gemini](https://geminicli.com/docs/cli/headless/).

Process cleanup is not an OS sandbox. POSIX stops the owned process group;
Windows uses `taskkill` while the leader exists and cannot guarantee cleanup
of descendants that detach or outlive it. Use trusted native CLIs and adapters.
