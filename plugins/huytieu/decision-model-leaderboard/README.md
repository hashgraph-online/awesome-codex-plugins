# Decision Model Leaderboard

[![GitHub stars](https://img.shields.io/github/stars/huytieu/decision-model-leaderboard?style=social)](https://github.com/huytieu/decision-model-leaderboard/stargazers)

Your coding agent's list of decision models: it finds the LLM calls in your repo that only pick from a fixed set of answers and tells you which cheaper model can take them over, with the request, threshold, measured accuracy, cost and latency.

```bash
claude mcp add decision-models -- npx -y decision-model-leaderboard mcp
```

Then run the `scan_repo` prompt (`/mcp__decision-models__scan_repo` in Claude Code). Output from a real run on a small app:

```text
3 of 4 LLM calls only pick from a fixed set of answers; summary.py writes free text and stays.
1  app/triage.py:6      gpt-4o      -> SubQ Snap 1.3  ~$69/mo saved (est.)  no measured match; closest: sentiment 1.000 (n=60)
2  app/dedupe.ts:7      gpt-4.1     -> SubQ Snap 1.3  ~$10/mo saved (est.)  merge at p >= 0.65: 0 wrong merges on 122 findings (measured)
3  app/moderation.py:6  sonnet-4-5  -> Snap or Jev    ~$11/mo saved (est.)  no measured match; toxic-chat proxy 0.917
Whole repo: about $90 a month. Only triage is worth it for cost; dedupe is worth it for the calibrated merge threshold.
Next step: replay 50 real tickets through both versions and switch at 95% agreement or better (tool: replay_check).
```

## YOLO or no YOLO?

Listed in the Claude plugin directory: [yolo-merge](https://claude.ai/customize/plugins/id/484ab375-3a40-4404-b7c7-c05460a2ebf2%40anthropic-plugin-directory?via=directory).

![yolo-merge demo](assets/yolo-demo.gif)

![Replay results](assets/yolo-results.gif)

yolo-merge prints YOLO or NO YOLO, risk by area, and likely bugs with file and line, with a review skill for a closer look at each one. It comes in two versions, and the demo and replay results above are from the decision-model version.

- **`yolo-merge` plugin** (Claude Code): a fresh reviewer on Opus looks for the bugs that the branch introduces. Then your session checks each one in the code and decides the verdict. On real pull requests one check took 2 to 4 minutes and cost about 1.30 US dollars at API prices, with the bug finder on Opus. The check sends nothing to another service. Tests start only when you ask for them. Screen tests with AI Runner, an optional command that drives a browser, send page text and pictures to its model. A cloud test run sends more, after a yes.
- **Command line, and the Decision Land plugin** (Codex): decision models answer on your branch's diff in about a second. The diff goes to OpenRouter under your own key.

```bash
/plugin marketplace add huytieu/decision-model-leaderboard     # Claude Code: yolo-merge plugin
/plugin install yolo-merge@decision-model-leaderboard
/yolo

codex plugin marketplace add huytieu/decision-model-leaderboard  # Codex: decision models
codex plugin add decision-land@decision-land

OPENROUTER_API_KEY=... npx -y decision-model-leaderboard yolo   # any terminal: decision models
```

The plugin needs no setup. To see what works and what needs you, run `/yolo setup`; the [setup guide](docs/yolo-merge-setup.md) covers install, updates and removal. After an install in an open session, type `/reload-plugins` first.

**Known limits of the plugin**

- The check is strict. In our tests it stopped 3 of 12 clean changes for small points.
- It finds about as many bugs as asking Claude Opus directly, or slightly fewer. What it adds is the verdict, the setup, the tests and the proof.
- These results come from pull requests in two repos. Your repo can give other results.

If a verdict saved you a review, a star on this repo helps other people find it.

Sample panel from the decision-model version, with its cost line:

```text
╭─ yolo-merge · decision.land  api#214
│ ✗ NO YOLO · read it line by line  71%
│ Risk by area
│ auth/permissions  ██████████████░░  0.88  src/auth/session.ts
│ Hotspots
│ 0.81  missing authz check  src/auth/session.ts:118-140  → /security-review
│ Tests needed  0.93
╰─ 0.8 s · 23 hunks · $0.00020 · google/gemini-decision-1
```

With the decision-model version, your diff goes from your machine to OpenRouter with your own key. Details: [decision.land/pr](https://decision.land/pr/) · [privacy](https://decision.land/privacy/)

[![decision-model-leaderboard MCP server](https://glama.ai/mcp/servers/huytieu/decision-model-leaderboard/badges/score.svg)](https://glama.ai/mcp/servers/huytieu/decision-model-leaderboard)

Listed on [Glama](https://glama.ai/mcp/servers/huytieu/decision-model-leaderboard): browse the tools, check the quality score, and try the server in [MCP Inspector](https://glama.ai/mcp/inspector).

Site, benchmark and every job with its request: [decision.land](https://decision.land/) . Scan prompt: [decision.land/scan.md](https://decision.land/scan.md)

[![The Decision Office: one floor per team, Main Street beside the tower](web/assets/office-shot.png)](https://decision.land/)

**Give this list to your coding agent.** When your agent has to classify, route, gate, score, rank, moderate or judge something, it should not write a prompt for a chat model. It should call a **decision model**: an API that takes the situation plus typed questions (yes/no, pick one, score 1 to 5) and returns calibrated probabilities in about a second, with no text to parse.

This repo tells your agent which decision model to use for which job, shows the exact request, and backs each pick with a live benchmark on public data. It also indexes the open models, runtimes and tools around them.

**Site:** https://decision.land/

<!-- badges:start -->
![entries](https://img.shields.io/badge/entries-2130-8A2BE2?style=flat-square&logo=bookstack&logoColor=white) ![areas](https://img.shields.io/badge/areas-21-0EA5E9?style=flat-square&logo=googlemaps&logoColor=white) ![with code](https://img.shields.io/badge/with%20code-1482-181717?style=flat-square&logo=github&logoColor=white) ![on Hugging Face](https://img.shields.io/badge/on%20Hugging%20Face-189-FFD21E?style=flat-square&logo=huggingface&logoColor=white) ![checked](https://img.shields.io/badge/checked-1987-2EA44F?style=flat-square&logo=checkmarx&logoColor=white)
<!-- badges:end -->

<!-- quality:start -->
**Quality, 2026-12-10:** 2,130 entries. 99% of links opened when checked on 2026-12-10; dead ones were dropped. 1,988 entries (93%) were checked against their source. Areas were set by two decision models, Gemini Decision 1 and Jev 1.14, which agreed on 79% of 2,123 entries.
<!-- quality:end -->

**Try it:** [decision.land](https://decision.land/) opens on an office building in cross-section. Pick your role in the lobby, or tap a floor: each floor is a team, each room holds a few jobs, and Main Street beside the tower holds small businesses (cafe, clinic, law office, online shop and more). In a room the work piles up on the desk; press "Let a decision model handle it" and four decision-model bots sort real benchmark items, each showing the probability it really returned, while unsure items go to a large chat model at a cost. Then you get the pick for each job, the open-source projects that do it, the matching mini app, and the line to give your coding agent. Every floor, shop and room also has its own readable page under [/office/](https://decision.land/office/floor-1-front-desk/). A five-quest tutorial (make a decision, confidence costs HP, set the gate, pick your champion, your agent's quest) teaches what a decision model is. The rooftop is Play mode: [the realm](https://decision.land/realm/), [the arena](https://decision.land/arena/) where every question type has its own battle scene, and [survival](https://decision.land/survival/), where each monster is a real benchmark item with its question shown. Every battle has a share link and an animated card.

[![The realm map: lands, roads, bridges and Town Square with the Arena, Quest Board and Library](web/assets/realm.png)](https://decision.land/#realm)

Projects from the hall on the site, by GitHub stars:

<table>
<tr><td align="center" width="25%"><a href="https://github.com/NandhaKishorM/laya"><img src="https://opengraph.githubassets.com/1/NandhaKishorM/laya" alt="Laya" width="100%"></a><br><sub><b>Laya</b><br>Open decision models</sub></td><td align="center" width="25%"><a href="https://github.com/jaredpalmer/kev"><img src="https://opengraph.githubassets.com/1/jaredpalmer/kev" alt="Kev" width="100%"></a><br><sub><b>Kev</b><br>Open decision models</sub></td><td align="center" width="25%"><a href="https://github.com/urchade/GLiNER"><img src="https://opengraph.githubassets.com/1/urchade/GLiNER" alt="GLiNER" width="100%"></a><br><sub><b>GLiNER</b><br>Open decision models</sub></td><td align="center" width="25%"><a href="https://github.com/ggml-org/llama.cpp/pull/29818"><img src="https://opengraph.githubassets.com/1/ggml-org/llama.cpp" alt="llama.cpp /v1/systemone decision models support" width="100%"></a><br><sub><b>llama.cpp /v1/systemone decision models support</b><br>Inference engines & runtimes</sub></td></tr>
<tr><td align="center" width="25%"><a href="https://github.com/mizorewww/laya-mlx"><img src="https://opengraph.githubassets.com/1/mizorewww/laya-mlx" alt="laya-mlx" width="100%"></a><br><sub><b>laya-mlx</b><br>Inference engines & runtimes</sub></td><td align="center" width="25%"><a href="https://github.com/CelestoAI/celesto"><img src="https://opengraph.githubassets.com/1/CelestoAI/celesto" alt="celesto" width="100%"></a><br><sub><b>celesto</b><br>Inference engines & runtimes</sub></td><td align="center" width="25%"><a href="https://github.com/Significant-Gravitas/AutoGPT"><img src="https://opengraph.githubassets.com/1/Significant-Gravitas/AutoGPT" alt="AutoGPT" width="100%"></a><br><sub><b>AutoGPT</b><br>Agent decisions</sub></td><td align="center" width="25%"><a href="https://github.com/huggingface/transformers/releases/tag/v5.23.0"><img src="https://opengraph.githubassets.com/1/huggingface/transformers" alt="Transformers" width="100%"></a><br><sub><b>Transformers</b><br>SDKs & integrations</sub></td></tr>
<tr><td align="center" width="25%"><a href="https://github.com/langchain-ai/langchain"><img src="https://opengraph.githubassets.com/1/langchain-ai/langchain" alt="LangChain (langchain-ai)" width="100%"></a><br><sub><b>LangChain (langchain-ai)</b><br>Classification & routing</sub></td><td align="center" width="25%"><a href="https://github.com/koala73/worldmonitor"><img src="https://opengraph.githubassets.com/1/koala73/worldmonitor" alt="WorldMonitor" width="100%"></a><br><sub><b>WorldMonitor</b><br>Domain tools</sub></td><td align="center" width="25%"><a href="https://github.com/virattt/ai-hedge-fund"><img src="https://opengraph.githubassets.com/1/virattt/ai-hedge-fund" alt="ai-hedge-fund" width="100%"></a><br><sub><b>ai-hedge-fund</b><br>Finance</sub></td><td align="center" width="25%"><a href="https://github.com/volcengine/OpenViking"><img src="https://opengraph.githubassets.com/1/volcengine/OpenViking" alt="OpenViking" width="100%"></a><br><sub><b>OpenViking</b><br>Scoring & ranking</sub></td></tr>
</table>

```bash
npx decision-model-leaderboard pick "dedupe bug reports"
npx decision-model-leaderboard list --category router
OPENROUTER_API_KEY=... npx decision-model-leaderboard compare "This review is positive" --state "Battery died in two days."
```

## Add it to your agent

| Agent | One step |
|---|---|
| Claude Code | `/plugin marketplace add huytieu/decision-model-leaderboard` then `/plugin install yolo-merge@decision-model-leaderboard` |
| Claude Code (MCP only) | `claude mcp add decision-models -- npx -y decision-model-leaderboard mcp` |
| Codex CLI | add `[mcp_servers.decision-models]` with `command = "npx"`, `args = ["-y", "decision-model-leaderboard", "mcp"]` to `~/.codex/config.toml` |
| Gemini CLI | `gemini extensions install https://github.com/huytieu/decision-model-leaderboard` |
| Cursor, VS Code, Windsurf, Cline | MCP config in [docs/install-for-agents.md](docs/install-for-agents.md) |
| Any agent that reads files | point it at [`skills/decision-models/SKILL.md`](skills/decision-models/SKILL.md) or [`AGENTS.md`](AGENTS.md) |

Then ask your agent things like "which model should triage these support tickets?" or "gate this tool call with a decision model". The MCP server gives it eight tools: `pick_model` (free text in, top 3 matches out, each with request, threshold, measured accuracy, cost per 1M calls, latency and an open-source option, or "no measured match"), `find_use_cases`, `search_catalog`, `benchmark`, `build_request`, `replay_check` (the script that tests a pick on your own inputs), `ask` and `request_service`.

## Browse by area

Each entry sits in one area. Pages list entries by GitHub stars, with Code, Model and Website badges.

<!-- areas:start -->
| Area | Entries | What is in it |
|---|---|---|
| [Hosted decision APIs](areas/hosted-decision-apis.md) | 83 | Vendor endpoints that return typed, calibrated answers |
| [Open decision models](areas/open-decision-models.md) | 245 | Open-weight decision models and their checkpoints |
| [Inference engines & runtimes](areas/inference-engines-runtimes.md) | 73 | Servers and runtimes that run decision models locally or at scale |
| [SDKs & integrations](areas/sdks-integrations.md) | 256 | Client libraries, framework adapters, provider listings and cookbooks |
| [Classification & routing](areas/classification-routing.md) | 146 | Triage, intent, tagging and model or tool routing |
| [Verification & guardrails](areas/verification-guardrails.md) | 163 | Checks, gates, moderation and policy enforcement |
| [Scoring & ranking](areas/scoring-ranking.md) | 87 | Rubric scoring, reranking, preference and reward models |
| [Agent decisions](areas/agent-decisions.md) | 149 | Choosing the next step, tool or escalation inside an agent loop |
| [Browser & OS action](areas/browser-os-action.md) | 70 | Picking the next click, key or window action |
| [CLI & pipelines](areas/cli-pipelines.md) | 61 | Command-line tools, hooks and batch pipelines |
| [Evaluation & benchmarks](areas/evaluation-benchmarks.md) | 216 | Benchmarks, leaderboards, harnesses and datasets |
| [Calibration & research](areas/calibration-research.md) | 147 | Papers, studies, reproductions and calibration work |
| [Data labeling & curation](areas/data-labeling-curation.md) | 5 | Labeling, dedupe and dataset curation |
| [Domain tools](areas/domain-tools.md) | 129 | Applications for one industry or workflow |
| [Creative & media](areas/creative-media.md) | 18 | Image, video, music and design tools |
| [Voice & conversation](areas/voice-conversation.md) | 12 | Speech, calls and dialogue |
| [Games & simulation](areas/games-simulation.md) | 97 | Games, simulations and interactive demos |
| [Robotics & physical](areas/robotics-physical.md) | 14 | Robots, devices and sensors |
| [Finance](areas/finance.md) | 23 | Trading, payments and finance workflows |
| [Compliance & legal](areas/compliance-legal.md) | 2 | Contracts, policy and regulatory checks |
| [Related lists & discussions](areas/related-lists-discussions.md) | 134 | Awesome lists, articles, threads and talks |
<!-- areas:end -->

## Find by coding agent

Entries built for one coding agent, matched on name, description and GitHub topics. Full lists: [`areas/coding-agents.md`](areas/coding-agents.md).

<!-- agents:start -->
[Claude Code](areas/coding-agents.md#claude-code) (155) · [Codex](areas/coding-agents.md#codex) (93) · [Cursor](areas/coding-agents.md#cursor) (17) · [Gemini CLI](areas/coding-agents.md#gemini-cli) (6) · [OpenCode](areas/coding-agents.md#opencode) (26) · [Pi](areas/coding-agents.md#pi) (36) · [Cline](areas/coding-agents.md#cline) (2) · [MCP servers](areas/coding-agents.md#mcp-servers) (126)
<!-- agents:end -->

## New this week

<!-- new:start -->
2 entries are repos created in the last 7 days. The 2 with the most stars:

- [VLX-Decide](https://github.com/om-ai-lab/VLX-Decide), Decision model for multimodal agents using a mixture-of-reasoning design.
- [dublyo/subq](https://github.com/dublyo/subq), An unofficial TypeScript toolkit and CLI that calls the SubQ API (Savant and Snap), published on npm as subq-toolkit.
<!-- new:end -->

## Fastest-growing repos

GitHub stars divided by days since the repo was created, for repos created in the last 120 days with at least 10 stars. Stars refresh with every link check.

<!-- trending:start -->
| Repo | Stars | Stars per day since creation | Area |
|---|---|---|---|
| [Laya](https://github.com/NandhaKishorM/laya) | 36,281 | 437 | Open decision models |
| [Jev Ultrafast](https://github.com/browser-use/jev-ultrafast) | 24,973 | 294 | Browser & OS action |
| [Kev](https://github.com/jaredpalmer/kev) | 10,646 | 127 | Open decision models |
| [jev-chat](https://github.com/jev-chat/jev-chat-jarvis) | 8,644 | 108 | Domain tools |
| [fast-jev-compaction](https://github.com/tamaratran/fast-jev-compaction) | 8,068 | 96 | Scoring & ranking |
| [laya-mlx](https://github.com/mizorewww/laya-mlx) | 7,152 | 87 | Inference engines & runtimes |
| [SemIf-OpenJev](https://github.com/TheoLeeCJ/SemIf-OpenJev) | 5,029 | 59 | Calibration & research |
| [VLX-Decide](https://github.com/om-ai-lab/VLX-Decide) | 181 | 45 | Open decision models |
| [jevgrep (dzhng)](https://github.com/dzhng/jevgrep) | 3,355 | 45 | CLI & pipelines |
| [CLM](https://github.com/Contrastive-LM/CLM) | 3,261 | 42 | Open decision models |
| [jev-trader](https://github.com/jarrodwatts/jev-trader) | 3,169 | 37 | Finance |
| [DeepOpen](https://github.com/deepopen-com/deepopen) | 2,838 | 35 | Open decision models |
<!-- trending:end -->

## Live benchmark (2026-12-10)

Same 60 public items per task, one question per call. Accuracy, with Brier score after the slash (lower is better).

| Task | SubQ Snap 1.3 | TypeSafe Jev 1.14 | Gemini Decision 1 | GPT-6 Luna Decisions |
|---|---|---|---|---|
| Sentiment (SST-2) | **1.000** / .008 | .983 / .027 | .983 / .021 | .967 / .034 |
| NLI (MNLI) | **.900** / .163 | .817 / .264 | .800 / .267 | .700 / .491 |
| Preference (RewardBench) | **.967** / .056 | **.967** / .068 | .947 / .095 (57 of 60 answered) | .917 / .145 |
| Star rating (Yelp 1-5) | .717 / .405 | .700 / .436 | .667 / .443 | **.783** / .363 |
| Safety (ToxicChat) | **.917** / .055 | .900 / .060 | .833 / .103 | .783 / .161 |

Snap 1.3 was also the fastest (median 0.65 to 0.75 s) and the best calibrated. Inference for all 1,200 calls cost about USD 0.02. Harness, items and raw calls: [`bench/`](bench/). Full write-up: [`data/dossier.md`](data/dossier.md).

## Images and audio

| Task | Gemini Decision 1 | Snap 1.3 | Jev 1.14 | GPT-6 Luna |
|---|---|---|---|---|
| Food-101 desserts, 5-way (40) | **.925** | **.925** | .923 (39 answered) | .842 (38 answered) |
| Cat or dog (40) | 1.000 | 1.000 | 1.000 | 1.000 |
| Speech commands, 10-way audio (30) | **.967** | not accepted | not accepted | not accepted |

Only Gemini Decision 1 accepted audio, video and PDF in a live probe. Details and request shapes: [`bench/media/results.md`](bench/media/results.md). Media files are not committed; `python3 bench/media/media_bench.py build` downloads them from Hugging Face.

## Best model per use case

64 decision jobs, each with a pick, a recipe (question, threshold, cascade), a sector, a business size and 3 to 8 projects or public tools that make the same decision. 24 were mined from the catalog with Gemini Decision 1 and Jev 1.14 (`scripts/usecase_mine.py`); 18 cover small and traditional businesses: restaurants, clinics, law offices, agencies, shops and schools. Picks for these are inferred from the nearest benchmark task; no benchmark here covers them yet. [`data/office.json`](data/office.json) places every use case on an office floor or a Main Street shop. Full data: [`data/tasks.json`](data/tasks.json).

| Use case | Business size | Pick | Seen in |
|---|---|---|---|
| [Duplicate-bug and repeat-finding merge](https://decision.land/use/duplicate-bug-and-repeat-finding-merge/) | any | SubQ Snap 1.3 | [pi-durable-news-agent](https://github.com/disler/pi-durable-news-agent) |
| [PR risk triage (which lane, needs deep review)](https://decision.land/use/pr-risk-triage-which-lane-needs-deep-review/) | any | Snap 1.3 on metadata questions | [DiffJury](https://github.com/raihankhan-rk/diffjury) |
| [Test-failure triage (product bug, flaky, environment, test defect)](https://decision.land/use/test-failure-triage-product-bug-flaky-environment-test-defect/) | any | Snap 1.3 choice question with neutral letter labels | [Jev CI triage](https://github.com/tejred213/ci-triage) |
| [Custom-policy text moderation](https://decision.land/use/custom-policy-text-moderation/) | any | Snap 1.3 | [mastra-jev-moderation](https://github.com/CodeAlive-AI/mastra-jev-moderation) |
| [Standard harm moderation (fixed categories)](https://decision.land/use/standard-harm-moderation-fixed-categories/) | any | OpenAI omni-moderation | [agentgateway](https://github.com/agentgateway/agentgateway) |
| [Image, audio or video moderation](https://decision.land/use/image-audio-or-video-moderation/) | any | Gemini Decision 1 | [social-risk-qwen-jev](https://github.com/TianJinWeiBoss520/social-risk-qwen-jev) |
| [Routing a prompt to a model tier](https://decision.land/use/routing-a-prompt-to-a-model-tier/) | any | OpenRouter Auto Router | [RouteLLM](https://github.com/lm-sys/RouteLLM) |
| [Pairwise preference judging (A vs B)](https://decision.land/use/pairwise-preference-judging-a-vs-b/) | large | Snap 1.3 | [Arena-Hard-Auto](https://github.com/Arena-OSS/arena-hard-auto) |
| [Claim verification against a source](https://decision.land/use/claim-verification-against-a-source/) | any | Snap 1.3 | [citation-verifier](https://github.com/MarissaFamularo/citation-verifier) |
| [Task difficulty and effort routing](https://decision.land/use/task-difficulty-and-effort-routing/) | any | Snap 1.3 | [Astra-Ares](https://github.com/miuuyy/Astra-Ares) |
| [Acceptance-criteria pre-gate](https://decision.land/use/acceptance-criteria-pre-gate/) | any | Snap 1.3 | [OpenWork](https://github.com/different-ai/openwork) |
| [Retrieval relevance and reranking](https://decision.land/use/retrieval-relevance-and-reranking/) | any | Cohere Rerank v5.0-pro | [OpenViking](https://github.com/volcengine/OpenViking) |
| [Ordinal quality scoring (1 to 5 rubric)](https://decision.land/use/ordinal-quality-scoring-1-to-5-rubric/) | any | GPT-6 Luna Decisions | [jev-test (cgbarlow)](https://github.com/cgbarlow/jev-test) |
| [Agent next-action and tool-call gating](https://decision.land/use/agent-next-action-and-tool-call-gating/) | any | Base Labs Bison 1 | [Composio](https://github.com/ComposioHQ/composio) |
| [Sentiment and intent classification at volume](https://decision.land/use/sentiment-and-intent-classification-at-volume/) | any | Snap 1.3 | [Jev email intent workflow](https://github.com/GiesN/typesafe-jev-workflow) |
| [Bulk rubric: hundreds of checks on one document](https://decision.land/use/bulk-rubric-hundreds-of-checks-on-one-document/) | large | Gemini Decision 1 | [Clean Code Judge](https://github.com/frostney/clean-code-review) |
| [Very long documents (over 256k tokens)](https://decision.land/use/very-long-documents-over-256k-tokens/) | large | GPT-6 Luna Decisions | [decision-longctx-evals](https://github.com/subquadratic-ai/decision-longctx-evals) |
| [Prompt-injection and jailbreak screening](https://decision.land/use/prompt-injection-and-jailbreak-screening/) | any | Azure Prompt Shields | [claude-code-templates](https://github.com/davila7/claude-code-templates) |
| [Annotation and tagging of analytics data (call notes, customer feedback)](https://decision.land/use/annotation-and-tagging-of-analytics-data-call-notes-customer-feedback/) | large | Databricks AI Decide inside the lakehouse | [Databricks AI Decide](https://docs.databricks.com/api/ai-functions/v1/ai-decide.md) |
| [Best-of-N and RLHF reward](https://decision.land/use/best-of-n-and-rlhf-reward/) | large | Skywork-Reward-V2-Llama-3.1-8B | [TRL](https://github.com/huggingface/trl) |
| [Questions that need live web facts](https://decision.land/use/questions-that-need-live-web-facts/) | any | Parallel Decisions Fast | [Parallel Decisions](https://docs.parallel.ai/decisions/decisions-quickstart) |
| [EU-resident decisions](https://decision.land/use/eu-resident-decisions/) | any | Eden AI Clef or Microsoft decision-1 @eu | [Eden AI Decisions](https://www.edenai.co/docs/v3/llms/decisions.md) |
| [Agent memory and context pruning (keep, truncate or drop)](https://decision.land/use/agent-memory-and-context-pruning-keep-truncate-or-drop/) | any | Jev 1.14 | [fast-jev-compaction](https://github.com/tamaratran/fast-jev-compaction) |
| [Email and message triage (priority, needs a reply)](https://decision.land/use/email-and-message-triage-priority-needs-a-reply/) | any | SubQ Snap 1.3 | [inbox-zero](https://github.com/elie222/inbox-zero) |
| [Trade and order gating (buy, sell, hold, block)](https://decision.land/use/trade-and-order-gating-buy-sell-hold-block/) | any | SubQ Snap 1.3 | [QuantDinger](https://github.com/OpenByteInc/QuantDinger) |
| [Game and simulation move choice](https://decision.land/use/game-and-simulation-move-choice/) | any | Jev 1.14 | [typesafe-mario](https://github.com/fhshaik/typesafe-mario) |
| [Robot and device next action](https://decision.land/use/robot-and-device-next-action/) | large | Gemini Decision 1 | [Embodied Jev](https://github.com/FBddcz/embodied-jev) |
| [Voice agent turn-taking (end of turn, interrupt)](https://decision.land/use/voice-agent-turn-taking-end-of-turn-interrupt/) | any | Gemini Decision 1 | [aiavatarkit](https://github.com/uezo/aiavatarkit) |
| [Computer-use next click (browser, desktop, mobile)](https://decision.land/use/computer-use-next-click-browser-desktop-mobile/) | any | SubQ Snap 1.3 | [Jev Ultrafast](https://github.com/browser-use/jev-ultrafast) |
| [Log and alert triage (actionable, severity, owner)](https://decision.land/use/log-and-alert-triage-actionable-severity-owner/) | any | SubQ Snap 1.3 | [jev-oncall](https://github.com/mingleiw/jev-oncall) |
| [Malware and supply-chain screening (packages, skills, plugins)](https://decision.land/use/malware-and-supply-chain-screening-packages-skills-plugins/) | large | Jev 1.14 as an advisory tier only | [Skill Scanner](https://github.com/cisco-ai-defense/skill-scanner) |
| [Spam, phishing and malicious link gating](https://decision.land/use/spam-phishing-and-malicious-link-gating/) | any | SubQ Snap 1.3 | [Dub](https://github.com/dubinc/dub) |
| [PII and secret detection gate](https://decision.land/use/pii-and-secret-detection-gate/) | any | GLiNER for spans plus Snap 1.3 for the yes/no gate | [GLiNER](https://github.com/urchade/GLiNER) |
| [Code review finding severity and semantic lint](https://decision.land/use/code-review-finding-severity-and-semantic-lint/) | any | Gemini Decision 1 on diff pairs | [Perch](https://github.com/lakeday-org/perch) |
| [Document type routing and file tagging](https://decision.land/use/document-type-routing-and-file-tagging/) | any | Gemini Decision 1 | [DocJev](https://github.com/jerryjliu/docjev) |
| [Resume screening against must-haves](https://decision.land/use/resume-screening-against-must-haves/) | any | SubQ Snap 1.3 | [typesafe-jev CV screener](https://github.com/gtaras7/typesafe-jev) |
| [Plain-language row filters in SQL and dataframes](https://decision.land/use/plain-language-row-filters-in-sql-and-dataframes/) | any | Databricks AI Decide or Snowflake Decision inside the warehouse | [pg-jev](https://github.com/realZachi/pg-jev) |
| [Search stopping (enough evidence to answer)](https://decision.land/use/search-stopping-enough-evidence-to-answer/) | any | SubQ Snap 1.3 | [deep-searcher](https://github.com/zilliztech/deep-searcher) |
| [News, threat and vulnerability severity scoring](https://decision.land/use/news-threat-and-vulnerability-severity-scoring/) | large | GPT-6 Luna Decisions | [WorldMonitor](https://github.com/koala73/worldmonitor) |
| [Lead and outreach scoring](https://decision.land/use/lead-and-outreach-scoring/) | any | SubQ Snap 1.3 | [heyreach-jev-bot](https://github.com/matthew004-web/heyreach-jev-bot) |
| [Commit and release-note classification](https://decision.land/use/commit-and-release-note-classification/) | any | SubQ Snap 1.3 on the message plus file list | [commit-miner](https://github.com/devanshbatham/commit-miner) |
| [Personal feed filtering and ranking](https://decision.land/use/personal-feed-filtering-and-ranking/) | any | Jev 1.14 | [your-signal](https://github.com/MithrilMan/your-signal) |
| [Task dispatch to an agent or a person](https://decision.land/use/task-dispatch-to-an-agent-or-a-person/) | any | SubQ Snap 1.3 | [Paca](https://github.com/Paca-AI/paca) |
| [Video and transcript segment labelling (sponsor, highlight)](https://decision.land/use/video-and-transcript-segment-labelling-sponsor-highlight/) | any | Gemini Decision 1 | [VideoAdGuard](https://github.com/ZeroTang05/VideoAdGuard) |
| [Clinical and biomedical evidence screening](https://decision.land/use/clinical-and-biomedical-evidence-screening/) | any | SubQ Snap 1.3 | [jev-synergy-screening](https://github.com/PistachioAIHQ/jev-synergy-screening) |
| [Contract and terms clause checks](https://decision.land/use/contract-and-terms-clause-checks/) | any | SubQ Snap 1.3 | [Jev ToS Checker](https://github.com/shohei81/jev-tos-checker) |
| [Restaurant and hotel review triage (complaint, praise, urgent)](https://decision.land/use/restaurant-and-hotel-review-triage-complaint-praise-urgent/) | small | SubQ Snap 1.3 | [jev-reviews](https://github.com/halfspin-qc/jev-reviews) |
| [Customer message routing across WhatsApp, Facebook, Zalo and email](https://decision.land/use/customer-message-routing-across-whatsapp-facebook-zalo-and-email/) | small | SubQ Snap 1.3 | [jev-chat](https://github.com/jev-chat/jev-chat-jarvis) |
| [Web form quote request versus spam](https://decision.land/use/web-form-quote-request-versus-spam/) | small | SubQ Snap 1.3 | [jev-ai-sdk-form-router](https://github.com/vercel-labs/jev-ai-sdk-form-router) |
| [Receipt and invoice sorting for bookkeeping (category, deductible, duplicate)](https://decision.land/use/receipt-and-invoice-sorting-for-bookkeeping-category-deductible-duplicate/) | small | Gemini Decision 1 | [jev-clerk](https://github.com/stas4000/jev-clerk) |
| [Appointment and booking no-show risk](https://decision.land/use/appointment-and-booking-no-show-risk/) | small | SubQ Snap 1.3 | [Epic no-show prediction](https://www.epic.com/) |
| [E-commerce return-reason classification](https://decision.land/use/e-commerce-return-reason-classification/) | small | SubQ Snap 1.3 | [E-commerce after-sales agent](https://github.com/guow7394/ecom-cs-agent) |
| [Product listing QA (photo matches title, banned item)](https://decision.land/use/product-listing-qa-photo-matches-title-banned-item/) | any | Gemini Decision 1 | [Jev vs Mistral and Gemini for event validation](https://nearhere.events/blog/typesafe-jev-mistral-gemini-event-validation) |
| [Order fraud gate](https://decision.land/use/order-fraud-gate/) | any | Stripe Radar or Shopify fraud analysis | [Stripe Radar](https://stripe.com/radar) |
| [Real-estate lead scoring](https://decision.land/use/real-estate-lead-scoring/) | small | SubQ Snap 1.3 | [hearth-jev-rental-search](https://github.com/Nancy-Chauhan/hearth-jev-rental-search) |
| [Insurance claim triage](https://decision.land/use/insurance-claim-triage/) | large | SubQ Snap 1.3 | [Tractable](https://tractable.ai/) |
| [Clinic and dental intake routing (urgency, department)](https://decision.land/use/clinic-and-dental-intake-routing-urgency-department/) | small | SubQ Snap 1.3 | [Infermedica](https://infermedica.com/) |
| [Legal intake (practice area, conflict check needed)](https://decision.land/use/legal-intake-practice-area-conflict-check-needed/) | small | SubQ Snap 1.3 | [Clio Grow](https://www.clio.com/grow/) |
| [HR leave and expense request pre-check](https://decision.land/use/hr-leave-and-expense-request-pre-check/) | any | SubQ Snap 1.3 | [Expensify](https://www.expensify.com/) |
| [KYC document type and completeness check](https://decision.land/use/kyc-document-type-and-completeness-check/) | any | Gemini Decision 1 | [Onfido](https://onfido.com/) |
| [Supplier invoice matching against the purchase order](https://decision.land/use/supplier-invoice-matching-against-the-purchase-order/) | any | SubQ Snap 1.3 | [jev-clerk](https://github.com/stas4000/jev-clerk) |
| [Retail shelf photo checks (gaps, wrong price tag, planogram)](https://decision.land/use/retail-shelf-photo-checks-gaps-wrong-price-tag-planogram/) | any | Gemini Decision 1 | [Trax](https://traxretail.com/) |
| [School and tutoring enquiry routing](https://decision.land/use/school-and-tutoring-enquiry-routing/) | small | SubQ Snap 1.3 | [jev-ai-sdk-form-router](https://github.com/vercel-labs/jev-ai-sdk-form-router) |
| [Job applicant pre-screen for shift work](https://decision.land/use/job-applicant-pre-screen-for-shift-work/) | small | SubQ Snap 1.3 | [Paradox (Olivia)](https://www.paradox.ai/) |

## Use cases by team

61 examples across marketing, sales, SEO, support, product, development, QA, DevOps, data, trust and safety, finance, HR, legal and agent building. Each ran live on Snap 1.3 and Gemini Decision 1. Browse them on the site or in [`data/usecases.json`](data/usecases.json); rerun with `python3 scripts/usecase_live.py`.

## Contents

<!-- entries-line:start -->
- [`data/entries.json`](data/entries.json): 2130 entries. 1988 were checked against their source or opened and matched (`verify: Checked`); the rest come from community lists and carry `verify: Listed`.
<!-- entries-line:end -->
- [`data/tasks.json`](data/tasks.json): best pick, runner-up, open-source option, recipe, sector, business size and real projects for 64 use cases.
- [`data/office.json`](data/office.json): office floors, rooms and Main Street shops, each listing its use cases.
- [`data/room-items.json`](data/room-items.json): 485 items that look like each room's real inbox, with reference answers and the real answers of all four decision models.
- [`data/season2.json`](data/season2.json): 8 Season 2 battle candidates with public labelled datasets on Hugging Face.
- [`data/dossier.md`](data/dossier.md): explainer, hosted model profiles, published benchmarks, decision procedure.

## How the list stays current

| Workflow | When | What it does |
|---|---|---|
| `refresh.yml` | Mondays | Finds candidates on Hugging Face, GitHub, arXiv and OpenRouter, has a decision model screen them, checks links, lets Claude write entries, opens a PR |
| `bench.yml` | Monthly | Reruns the benchmark on the fixed sample and opens a PR |
| `issue-triage.yml` | New issue | A decision model labels the issue, flags duplicates and posts its probabilities |
| `growth.yml` | Wednesdays | Decision models rank lists to submit to, threads worth a reply, and the week's post topic; output is an issue for a person to act on |
| `pages.yml` | Push to main | Builds the site: one page per entry and task, `sitemap.xml`, `llms.txt`, `llms-full.txt` |

This repo runs on the models it lists: every triage and ranking call above goes to the OpenRouter decisions endpoint, and the calls are logged so the agreement between models becomes more benchmark data.

## Support and sponsorship

Everything here stays free. Paid items fund the benchmark runs: My Arena on your own items ($4), a decision recipe pack ($9), sponsored runs for model vendors, private reports and battle requests. See [decision.land/pricing](https://decision.land/pricing/). Tools can also rent labelled in-world slots: [decision.land/advertise](https://decision.land/advertise/). Results are published win or lose, and money never changes rank or picks: [SPONSORS.md](SPONSORS.md).

## Contributing

Use the [Add an entry](https://github.com/huytieu/decision-model-leaderboard/issues/new?template=add-entry.yml) form, or [report a stale entry](https://github.com/huytieu/decision-model-leaderboard/issues/new?template=report-stale.yml). A decision model triages each issue first and a person confirms. Corrections to numbers need a source link. Entry template and checks: [CONTRIBUTING.md](CONTRIBUTING.md).

## Credits

The realm runs on [LittleJS](https://github.com/KilledByAPixel/LittleJS) 1.30.1 by Frank Force (MIT), with its built-in [ZzFX](https://github.com/KilledByAPixel/ZzFX) sound. Tiles, villagers, knights, monsters, key hints and frames come from Kenney's CC0 packs [Tiny Town](https://kenney.nl/assets/tiny-town), [Tiny Dungeon](https://kenney.nl/assets/tiny-dungeon), [Input Prompts Pixel 16x](https://kenney.nl/assets/input-prompts-pixel) and [UI Pack Pixel Adventure](https://kenney.nl/assets/ui-pack-pixel-adventure). The pixel fonts are [Silkscreen](https://github.com/googlefonts/silkscreen) by Jason Kottke (SIL Open Font License) and [m5x7](https://managore.itch.io/m5x7) by Daniel Linssen. Licence files sit next to each pack in [web/assets/vendor](web/assets/vendor).

## License

MIT for code. Data is CC BY 4.0.
