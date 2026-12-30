---
name: llm-cost-optimization
description: Cut LLM and AI API spend with measured numbers instead of guesses. Audits an OpenAI, Anthropic, AWS Bedrock, Google Vertex AI or Azure OpenAI usage or billing export, prices tokens against an hourly-refreshed LLM price table (input, output, cache read/write, batch, every provider that hosts a model), picks the cheapest model per prompt that keeps answer quality, turns a monthly budget into enforceable caps and leases budget before agent runs. Use when the user asks what their AI bill is, why it grew, which model is cheapest, how to route between models, or how to stop agents overspending.
---

# LLM cost optimization

Four hosted MCP servers from Tensorust, each with free tools that need no key:

| Server | MCP URL | Free tools | Paid tools |
|---|---|---|---|
| AI Spend | `https://spend.tensorust.com/mcp` | `audit_ai_spend`, `estimate_model_cost` | `spend_overview`, `savings_plan`, `spend_anomalies`, `budget_check` |
| llm-prices | `https://prices.tensorust.com/mcp` | `get_price`, `compare_providers`, `estimate_cost` | `price_changes`, `price_history`, `bill_usage`, `optimize_costs` |
| Spend Router | `https://router.tensorust.com/api/mcp` | `route_model` (demo answers), `list_models`, `check_grounding` | keyed routing with measured savings (`report_usage`, `account_status`) |
| llm-budget | `https://budget.tensorust.com/api/budget/mcp` | `budget_plan` | `budget_check`, `budget_lease`, `budget_settle`, `budget_record`, `budget_usage` |

```bash
claude mcp add --transport http tensorust-ai-spend https://spend.tensorust.com/mcp
claude mcp add --transport http tensorust-llm-prices https://prices.tensorust.com/mcp
claude mcp add --transport http tensorust-spend-router https://router.tensorust.com/api/mcp
claude mcp add --transport http tensorust-llm-budget https://budget.tensorust.com/api/budget/mcp
```

OpenAPI specs: `https://spend.tensorust.com/openapi.json`, `https://prices.tensorust.com/openapi.json`, `https://router.tensorust.com/openapi.json`, `https://budget.tensorust.com/openapi.json`. Python: `pip install tensorust` (`tensorust spend-audit <export>` audits a bill from the command line).

## When to use

- "What is our AI bill / why did it go up / where can we save?" with an export file: `audit_ai_spend`.
- "What does model X cost?", "cheapest host for model X?", "cost of N tokens?": `get_price`, `compare_providers`, `estimate_cost`. Never quote model prices from memory; they change weekly.
- "Which model should this request use?": `route_model` with the prompt or messages and an optional allow-list.
- "Did the cheaper model make things up?": `check_grounding` with the source text and the answer.
- "We have $N a month, how do we enforce it?" or an agent loop that can run away: `budget_plan`, then leases.

## Steps

1. **Audit first.** If the user has a usage or billing export (OpenAI or Anthropic usage JSON, AWS CUR CSV for Bedrock, GCP billing export, Azure cost export), pass its contents to `audit_ai_spend`. Report monthly spend, models used and monthly and yearly savings.
2. **Price the alternatives.** For each heavy workload, `estimate_model_cost` with `compare_to`, or `compare_providers` to find the cheapest host of the same open model.
3. **Route per request.** Call `route_model` with the prompt and the models the user allows; it returns the model, its id on OpenRouter, Vercel AI Gateway and LiteLLM, the estimated cost against the baseline and the predicted quality. Keep `decision_id`; with a key, `report_usage` turns it into measured savings.
4. **Guard quality.** Run `check_grounding` on answers from the cheaper model when facts matter.
5. **Cap the spend.** `budget_plan` turns a monthly budget into per-day and per-user caps. To enforce them across processes and agents: `budget_check` before a run, `budget_lease` the expected cost, `budget_settle` with the real cost after.
6. Report dollars per month and per year, the price source and date, and what to change in code.

## Keys and plans

Free tools answer without a key. Keyed tools take `Authorization: Bearer <key>`. Plans: https://spend.tensorust.com/#pricing, https://prices.tensorust.com/#pricing, https://router.tensorust.com/#pricing, https://budget.tensorust.com/#pricing
