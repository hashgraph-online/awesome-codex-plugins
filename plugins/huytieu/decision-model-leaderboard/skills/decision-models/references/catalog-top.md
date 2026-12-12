# Catalog: decision APIs and routers

Generated from `data/entries.json` (entries not marked Falsified). Full list: `npx decision-model-leaderboard list` or the MCP tool `search_catalog`.


## decision-api (83)

- **TypeSafe Jev (System One API)** (TypeSafe AI, proprietary; SDKs MIT): Low-latency gating and routing (AA 92 ms/task) and image box localization; AA Decision Index v2.1 66.2 https://docs.typesafe.ai/models
- **SubQ Snap 1.3** (Subquadratic, proprietary): Highest accuracy and consistency at decision-model speed (138 ms/task, Symmetry 92.2, When2Call 96.3%) https://docs.subq.ai/endpoints/decisions-api/
- **Gemini Decision 1 (Gemini Decisions API)** (Google, proprietary): Many questions per call (up to 1,000) and audio, video or PDF state; 150-250 ms up to 16k tokens (vendor); AA 66.0 https://ai.google.dev/gemini-api/docs/decisions-api
- **OpenAI Decisions API (gpt-6-luna)** (OpenAI, proprietary): Teams on OpenAI that need very long context (1.05M); AA 60.2 in Decisions mode vs 75.7 for Luna Max as a chat judge https://developers.openai.com/api/docs/guides/decisions
- **OpenRouter Decisions API** (OpenRouter, service): Comparing many decision models through one key and switching vendors without code changes https://openrouter.ai/docs/guides/features/decisions.md
- **Liquid AI d1 family (d1, d1.1, d1.2, d1.2-ultra, d1-ultra, d1.3-ultra)** (Liquid AI, proprietary): Near-top accuracy at a low price: d1.3-ultra 76.4 at 191 ms and $133 per 1M tasks; d1.2 budget option (68.7, 150 ms) https://openrouter.ai/liquid/d1.3-ultra
- **Base Labs decision models (Bison 1, Mammoth 1, Elephant 1, Joey 1, Groundhog 1)** (Baseten (Base Labs), proprietary hosted (built on open bases)): Bison 31B tool-call gating (When2Call 98.2%, AA 75.9); Mammoth 27B consistency (Symmetry 88.2, 106 ms); Elephant 9B speed (79 ms) https://openrouter.ai/baseten/bison-1
- **Nace.AI Drex (Drex Max, Drex Max Finance, Drex v2.0, Drex v1.5)** (Nace.AI, proprietary): Cost-efficient document decisions; Drex Max v1.1 72.6 at $103 per 1M tasks on the AA cost Pareto frontier https://openrouter.ai/nace-ai/drex-max
- **Perplexity Decider (v1.3, Flash v1.3, v1.2, Flash v1.2)** (Perplexity, proprietary (v1.2 weights Apache-2.0)): Lowest cost for decent accuracy: v1.3 70.4 at $68 per 1M tasks; Flash v1.3 64.1 at $34 https://openrouter.ai/perplexity/pplx-decider-v1.3:free
- **Fastino GLiDE v1.2** (Fastino Labs, Fastino Community License (open weights)): Strong accuracy (AA 72.5); costly when one call asks many questions; 40,000 tokens per question, 64K context https://huggingface.co/fastino/GLiDE-27B
- **Celeris-1.1 Decision** (Celeris, proprietary (weights status unverified)): Fastest and cheapest of all (61 ms/task, 131k context), but AA index only 62.0 https://artificialanalysis.ai/decision-models/celeris-1-1-decision
- **Microsoft-Decision-1 / 1.1** (Microsoft, proprietary): Azure-resident workloads that need data-zone control; AA 67.8 at 123 ms https://openrouter.ai/microsoft/microsoft-decision-1.1
- **Inception Mercury Decide** (Inception, proprietary): AA index 62.1 at 245 ms; currently unavailable https://openrouter.ai/inception/mercury-decide
- **Cloudflare Clef family (Clef, Clef-flash, Clef-Omni) and Clairic** (Cloudflare, Apache 2.0 weights (Clairic unconfirmed)): Self-hostable weights plus a hosted option and EU zero-retention; low AA scores (Clef 60.3, Omni 57.8) https://openrouter.ai/cloudflare/clef
- **HeyGen Decision 1 / 1 Turbo** (HeyGen, proprietary): Judging video and audio content (262,144 context) https://openrouter.ai/heygen/heygen-decision-1
- **Upstage Solar Decide / Solar Decide Flash** (Upstage, proprietary): Long text state (524,288 context, text only) https://openrouter.ai/upstage/solar-decide
- **Parallel Decisions Fast** (Parallel, proprietary): Decisions that need current facts from the web (32,000 context) https://openrouter.ai/parallel/decisions-fast
- **Morph Reflex** (Morph, proprietary): Many follow-up questions about one large state https://openrouter.ai/morph/reflex
- **Respan Span-01 / Span-02** (Respan, Span-02 open-weight): Behaviour scoring on agent and chat transcripts https://openrouter.ai/respan/span-02
- **ScaleDown Classify-1** (ScaleDown, proprietary): Very long documents (1,000,000 context; text, image, file) https://openrouter.ai/scaledown/classify-1
- **Together AI Tev1 4B Experimental** (Together AI, unknown): Small-model experiments (32,768 context) https://openrouter.ai/togethercomputer/tev1-4b-experimental
- **Ant Digital LingDT Decision Fast 1.0** (Ant Digital (Ant Group), unknown): Free trials on SE classification (32,768 context) https://openrouter.ai/antdigital/lingdt-decision-fast-1.0:free
- **Kev 4B** (Jared Palmer, Apache-2.0 (open-weight)): A reference small model for self-hosting (8,192 context) https://openrouter.ai/jaredpalmer/kev-4b
- **Telnyx Decision Models (decision-flash, decision-pro)** (Telnyx, proprietary): Telnyx voice and messaging stacks https://developers.telnyx.com/api-reference/decision-models/evaluate-decision-models-typesafe-compatible.md
- **Databricks AI Decide and System One serving (OpenJev, Jev 1.14)** (Databricks, service): Decisions inside a lakehouse with Unity Catalog governance https://docs.databricks.com/api/ai-functions/v1/ai-decide.md
- **Ollama Cloud /v1/systemone** (Ollama, service): Keeping one API across local and hosted runs https://docs.ollama.com/api/systemone.md
- **Eden AI Decisions (alpha)** (Eden AI, service): EU-resident, zero-retention decision calls https://www.edenai.co/docs/v3/llms/decisions.md
- **Portkey Decisions gateway** (Portkey, service): One client that works against both wire shapes https://portkey.ai/docs/product/ai-gateway/decisions-api.md
- **ngrok AI Gateway decisions** (ngrok, service): Teams already routing through ngrok https://ngrok.com/docs/ai-gateway/guides/decisions-and-system-one.md
- **Decision Models (decisionmodels.io; s1-fast, s1-vision, s1-pro, reax-1, s1-llm-auto-router)** (Decision Models (formerly System1 Models), models mostly Apache-2.0; mammoth-1 MIT): EU-resident typed decisions on open models at low cost (8,192 input tokens per question) https://decisionmodels.io
- **DeepInfra decision models (Clef, Clef-flash, Drex Max, Drex Max Finance)** (DeepInfra, per model): Third-party hosting of Clef and Drex with long context https://deepinfra.com/models/decision
- **REAX 1.4** (decisionmodels (Bittensor subnet 92), apache-2.0): Highest open Decision Index score (balanced_skill 74.78 vs hosted Jev 60.24) https://huggingface.co/decisionmodels/REAX-1.4
- **karpo-decision-31B** (MachinePulseAI, apache-2.0): Top single model on Decision Index 0.4.1 Full (73.86, 12 Nov 2026) https://huggingface.co/MachinePulseAI/karpo-decision-31B
- **duumvir-decider** (tardellirs, apache-2.0): Top-tier open decision accuracy (balanced_skill 74.31) https://huggingface.co/tardellirs/duumvir-decider
- **GLiDE (27B / 9B / 2B / 0.8B / 0.4B)** (Fastino, other (fastino-community)): Strong family across sizes: 27B 73.37, 9B 62.48, 2B 43.22, 0.8B 35.91, 0.4B 33.59 balanced_skill; 27B 112 ms median on DI 0.3.1 (RTX PRO 6000) https://huggingface.co/fastino/GLiDE-27B
- **pplx-decider v1.2 (27B) and flash v1.2 (4B)** (Perplexity, apache-2.0): Permissive big-lab option; 27B 67.98, flash 54.29 balanced_skill https://huggingface.co/perplexity-ai/pplx-decider-v1.2
- **Clef / Clef-Flash / Clef-Omni** (Cloudflare, apache-2.0): Multimodal decisions with video input; balanced_skill Clef 54.92, Flash 44.43, Omni 45.04 https://huggingface.co/Cloudflare/clef
- **d3-ultra (Decision 3.0)** (vLLM Semantic Router, apache-2.0): Router integration in vLLM Semantic Router; balanced_skill 70.18 https://huggingface.co/vllm-sr/d3-ultra
- **vela3.1-fast** (vLLM Semantic Router, apache-2.0): CPU or edge routing under 0.5B (balanced_skill 30.89) https://huggingface.co/vllm-sr/vela3.1-fast
- **Strands Decider v2 (31B, 26B-A4B, 12B, E4B, E2B)** (Strands Agents, apache-2.0): Size ladder under one permissive license: 31B 72.12, 26B-A4B 66.53, 12B 61.96, E4B 55.93, E2B 41.65 https://huggingface.co/StrandsAgents/strands-decider-12B-gemma4-v2-2611

## router (11)

- **LLM Gateway decision models catalog** (LLM Gateway, custom/other (GitHub NOASSERTION)): Comparing decision model prices across providers in one place https://llmgateway.io/models/decisions
- **OpenRouter Auto Router / Jev Router** (OpenRouter, service): Hands-off model and effort selection per request https://openrouter.ai/docs/guides/routing/routers/auto-router
- **Not Diamond** (Not Diamond, proprietary): Per-prompt model selection for coding agents https://www.notdiamond.ai/
- **Martian** (Martian, proprietary): unknown (product status unclear as of 2026-12-10) https://withmartian.com/
- **Arch-Router-1.5B** (Katanemo Labs, Katanemo research license): Preference-aligned model routing without retraining https://huggingface.co/katanemo/Arch-Router-1.5B
- **JevRouter** (BillionsBobby, MIT): Agent capability routing (475 stars) https://github.com/BillionsBobby/JevRouter
- **RouteLLM** (LMSYS, Apache-2.0): Trained cost-quality routers (5,757 stars) https://github.com/lm-sys/RouteLLM
- **LLMRouter** (UIUC ULab, MIT): Router research (3,115 stars) https://github.com/ulab-uiuc/LLMRouter
- **semantic-router** (Aurelio Labs, MIT): Sub-millisecond intent routing (4,076 stars) https://github.com/aurelio-labs/semantic-router
- **LiteLLM** (BerriAI, NOASSERTION (MIT core plus enterprise dir)): Gateway routing and fallbacks (64,884 stars) https://github.com/BerriAI/litellm
- **Jev Router** (TypeSafe AI, proprietary): routing prompts to a model tier on OpenRouter https://openrouter.ai/typesafe/jev-router

## judge-model (11)

- **Prometheus 2 (7B / 8x7B)** (prometheus-eval, apache-2.0): Custom-rubric grading baseline https://huggingface.co/prometheus-eval/prometheus-7b-v2.0
- **Atla Selene 1 Mini (8B) / Selene 1 (70B)** (Atla, apache-2.0 (Mini), llama3.3 (70B)): #1 8B generative model on RewardBench at release; beats GPT-4o on RewardBench, EvalBiasBench, AutoJ https://huggingface.co/AtlaAI/Selene-1-Mini-Llama-3.1-8B
- **Flow-Judge-v0.1** (Flow AI, apache-2.0): Cheap local rubric judge https://huggingface.co/flowaicom/Flow-Judge-v0.1
- **Glider** (Patronus AI, cc-by-nc-4.0): Explainable small judge https://huggingface.co/PatronusAI/glider
- **Patronus Lynx 70B** (Patronus AI, cc-by-nc-4.0): RAG faithfulness https://huggingface.co/PatronusAI/Llama-3-Patronus-Lynx-70B-Instruct
- **CompassJudger-2-32B-Instruct** (OpenCompass, apache-2.0): Permissive general-purpose judge https://huggingface.co/opencompass/CompassJudger-2-32B-Instruct
- **JudgeLM-33B** (BAAI, non-commercial): Historical baseline https://huggingface.co/BAAI/JudgeLM-33B-v1.0
- **RubricARROW-8B-Judge** (OpenRubrics, unknown): Rubric-conditioned judging https://huggingface.co/OpenRubrics/RubricARROW-8B-Judge
- **Aphelion-Judge-3.8B** (knss12 (community), mit): Edge, consumer GPU or CPU RAG checks via 4-bit GGUF (OOD F1 0.767) https://huggingface.co/knss12/Aphelion-Judge-3.8B
- **OpenEvals** (LangChain, MIT): Off-the-shelf judge prompts (1,268 stars) https://github.com/langchain-ai/openevals
- **Prometheus-Eval** (prometheus-eval, Apache-2.0): Running Prometheus judges (1,127 stars) https://github.com/prometheus-eval/prometheus-eval

## guard-classifier (20)

- **OpenAI Moderation (omni-moderation-latest)** (OpenAI, proprietary): A zero-cost safety pre-filter https://developers.openai.com/api/docs/guides/moderation
- **Azure AI Content Safety** (Microsoft, proprietary): Enterprise guardrails in Azure, including agent task-adherence checks https://learn.microsoft.com/en-us/azure/ai-services/content-safety/overview
- **Google Perspective API** (Google Jigsaw, proprietary): Do not adopt (sunsetting) https://perspectiveapi.com/
- **Llama Guard 4 12B (hosted via providers)** (Meta (hosted by DeepInfra via OpenRouter), Llama 4 community license): Open-weight safety classification with an option to self-host later https://openrouter.ai/meta-llama/llama-guard-4-12b
- **Shieldstral 1.0 3B** (Mistral AI, apache-2.0): Best small guard on its card: ToxicChat F1 84.1, HarmBench 99.4, above Llama Guard 4 and ShieldGemma https://huggingface.co/mistralai/Shieldstral-1.0-3B
- **gpt-oss-safeguard (20B / 120B)** (OpenAI, apache-2.0): Custom written policies; OpenAI Moderation set F1 84.0 (Shieldstral table) https://huggingface.co/openai/gpt-oss-safeguard-20b
- **Qwen3Guard (Gen 0.6B/4B/8B, Stream 8B)** (Qwen, apache-2.0): Multilingual (119 languages) and streaming moderation https://huggingface.co/Qwen/Qwen3Guard-Gen-8B
- **Llama Guard 4 12B** (Meta, other (Llama 4 license), gated): Widely deployed baseline (ToxicChat F1 51.0 on Shieldstral table); no Llama Guard 5 found https://huggingface.co/meta-llama/Llama-Guard-4-12B
- **Llama Prompt Guard 2 (86M / 22M)** (Meta, other (llama4), gated): Cheap injection filter https://huggingface.co/meta-llama/Llama-Prompt-Guard-2-86M
- **ShieldGemma (2B / 9B / 27B) and ShieldGemma 2 4B** (Google, gemma, gated): Probability output per policy; image safety (v2) https://huggingface.co/google/shieldgemma-2b
- **Granite Guardian 4.1 8B** (IBM, apache-2.0): Custom-criteria guard plus RAG groundedness (April 2026) https://huggingface.co/ibm-granite/granite-guardian-4.1-8b
- **WildGuard** (Ai2, apache-2.0): Refusal detection https://huggingface.co/allenai/wildguard
- **Llama-3.1-Nemotron-Safety-Guard-8B-v3** (NVIDIA, other (NVIDIA Open Model License + Llama 3.1 Community License)): NeMo Guardrails integration https://huggingface.co/nvidia/Llama-3.1-Nemotron-Safety-Guard-8B-v3
- **HaloGuard 2.0 0.8B** (astroware, apache-2.0): Edge prompt guard, 46 languages, 8k context (Nov 2026) https://huggingface.co/astroware/HaloGuard2-Gen-0.8B
- **GLiGuard 300M** (Fastino, apache-2.0): Up to 16x faster than autoregressive guards https://huggingface.co/fastino/gliguard-LLMGuardrails-300M
- **deberta-v3-base-prompt-injection-v2** (Protect AI, apache-2.0): CPU injection filter https://huggingface.co/protectai/deberta-v3-base-prompt-injection-v2
- **GA Guard Core (Guard, Guard Thinking, Lite)** (General Analysis, CC BY-NC 4.0 (commercial license separate)): Long-context and jailbreak moderation https://huggingface.co/GeneralAnalysis/GA_Guard_Core
- **LlamaFirewall** (Meta, MIT): Layered prompt-injection and goal-hijack defense for agents https://pypi.org/project/llamafirewall/
- **NeMo Guardrails** (NVIDIA, Apache-2.0): Guardrail orchestration (7,673 stars) https://github.com/NVIDIA-NeMo/Guardrails
- **PurpleLlama** (Meta, MIT for evals/tools; Llama Community License for Llama Guard and Prompt Guard models): Meta security tooling (4,512 stars) https://github.com/meta-llama/PurpleLlama

## reward-model (22)

- **NVIDIA Llama-3.1-Nemotron-70B-Reward (NIM)** (NVIDIA, Llama 3.1 Community License): Response-quality scoring for best-of-n or RLHF (an older generation) https://build.nvidia.com/nvidia/llama-3_1-nemotron-70b-reward
- **Skywork-Reward-V2-Llama-3.1-8B (and -40M)** (Skywork, llama3.1): Best open scalar RM on its card: RewardBench v2 84.1 (40M variant 86.5), JudgeBench 80.0 https://huggingface.co/Skywork/Skywork-Reward-V2-Llama-3.1-8B
- **Skywork-Reward-V2-Qwen3 (0.6B / 1.7B / 4B / 8B)** (Skywork, apache-2.0): Permissive small RM; 8B avg 79.3, 0.6B avg 70.9 across 7 benchmarks https://huggingface.co/Skywork/Skywork-Reward-V2-Qwen3-8B
- **ArmoRM-Llama3-8B-v0.1** (RLHFlow, llama3): Interpretable multi-attribute reward (RewardBench v2 66.5) https://huggingface.co/RLHFlow/ArmoRM-Llama3-8B-v0.1
- **InternLM2 reward (20B / 7B / 1.8B)** (InternLM, other (free commercial use via application form)): Chinese and English RLHF baseline (RewardBench v2 56.3 for 20B) https://huggingface.co/internlm/internlm2-20b-reward
- **POLAR-7B / POLAR-1.8B** (InternLM, apache-2.0): Reference-based RL fine-tuning https://huggingface.co/internlm/POLAR-7B
- **Llama-3.3-Nemotron-70B-Reward (+Multilingual, -Principle)** (NVIDIA, other (NVIDIA Open Model License)): JudgeBench 73.7%, RM-Bench 79.9% (May 2025) https://huggingface.co/nvidia/Llama-3.3-Nemotron-70B-Reward
- **Qwen3-Nemotron-235B-A22B-GenRM-2603** (NVIDIA, apache-2.0): Pairwise judging; used in Nemotron 3 Super RLHF (released 2026-03-11); no published benchmark https://huggingface.co/nvidia/Qwen3-Nemotron-235B-A22B-GenRM-2603
- **NVIDIA-Nemotron-3-Ultra-550B-A55B-GenRM** (NVIDIA, other (openmdw-1.1)): Nemotron 3 Ultra GenRM, released 2026-06-04 https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-GenRM
- **Flora-Rewarder** (NVIDIA, apache-2.0): Robot RL reward (released 2026-10-15) https://huggingface.co/nvidia/Flora-Rewarder
- **QRM (Gemma-2-27B / Llama3.1-8B-v2)** (nicolinho, llama3 (HF tag)): Uncertainty-aware reward https://huggingface.co/nicolinho/QRM-Gemma-2-27B
- **INF-ORM-Llama3.1-70B** (INF (infly), custom INF-ORM license (commercial use permitted; Llama 3.1 base)): Former RewardBench v1 leader (95.1); RewardBench v2 76.5 https://huggingface.co/infly/INF-ORM-Llama3.1-70B
- **URM-LLaMa-3.1-8B** (LxzGordon, none declared (Llama 3.1 and Skywork terms likely apply)): Reward with uncertainty estimate https://huggingface.co/LxzGordon/URM-LLaMa-3.1-8B
- **GRM-Llama3.2-3B-rewardmodel-ft** (Ray2333, apache-2.0): Small permissive RM (3.2B) https://huggingface.co/Ray2333/GRM-Llama3.2-3B-rewardmodel-ft
- **WorldPM-72B** (Qwen, apache-2.0): Base for fine-tuning preference models https://huggingface.co/Qwen/WorldPM-72B
- **Llama-3.1-8B-Instruct-RM-RB2** (Ai2, llama3.1): Reproducing RewardBench 2 recipes https://huggingface.co/allenai/Llama-3.1-8B-Instruct-RM-RB2
- **RM-R1-DeepSeek-Distilled-Qwen-14B** (gaotang (RM-R1), mit): Explainable preference; slower than scalar RMs https://huggingface.co/gaotang/RM-R1-DeepSeek-Distilled-Qwen-14B
- **Qwen2.5-Math-PRM-7B / 72B** (Qwen, other (Qwen)): Most-used PRM (~704k downloads on 2026-12-10); Math-500 best-of-256 89.0 on Qwen2.5-Math-7B-Instruct generations (IBM table) https://huggingface.co/Qwen/Qwen2.5-Math-PRM-7B
- **Granite-3.3-8B-Math-PRM-v2** (IBM, apache-2.0): Permissive PRM; Math-500 best-of-256 89.6, top-2 ProcessBench/PRMBench at size (Jan 2026) https://huggingface.co/ibm-granite/granite-3.3-8b-math-prm-v2
- **Skywork-o1-Open-PRM-Qwen-2.5 (7B / 1.5B)** (Skywork, other): Math and code PRM https://huggingface.co/Skywork/Skywork-o1-Open-PRM-Qwen-2.5-7B
- **TRL** (Hugging Face, Apache-2.0): Reward model and RLHF training (19,947 stars) https://github.com/huggingface/trl
- **OpenRLHF** (OpenRLHF, Apache-2.0): Large-scale RLHF (10,214 stars) https://github.com/OpenRLHF/OpenRLHF

## reranker (7)

- **Cohere Rerank v5 (as a judge)** (Cohere, proprietary): Ranking candidates by relevance https://docs.cohere.com/reference/rerank
- **Qwen3-Reranker (0.6B / 4B / 8B) and Qwen3-VL-Reranker** (Qwen, apache-2.0): Relevance judging; 8B tops BTZSC zero-shot classification (macro-F1 0.72) https://huggingface.co/Qwen/Qwen3-Reranker-4B
- **bge-reranker-v2-m3 / v2-gemma** (BAAI, apache-2.0): Most-downloaded reranker (13.3M) https://huggingface.co/BAAI/bge-reranker-v2-m3
- **mxbai-rerank-large-v2 / base-v2** (Mixedbread, apache-2.0): Permissive high-quality reranking https://huggingface.co/mixedbread-ai/mxbai-rerank-large-v2
- **jina-reranker-v3 / m0** (Jina AI, cc-by-nc-4.0): Listwise reranking, visual documents https://huggingface.co/jinaai/jina-reranker-v3
- **zerank-1** (ZeroEntropy, apache-2.0 (HF tag)): Reranking https://huggingface.co/zeroentropy/zerank-1
- **ms-marco-MiniLM-L6-v2** (sentence-transformers (cross-encoder), apache-2.0): CPU baseline (50M downloads) https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2
