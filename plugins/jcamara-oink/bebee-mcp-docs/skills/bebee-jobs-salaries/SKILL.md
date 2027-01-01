---
name: bebee-jobs-salaries
description: Query public read-only salary benchmarks, city purchasing power, skill salary premiums, take-home pay models, job search links, and local service pros across 99 countries via the beBee Jobs & Salaries remote MCP server.
---

# beBee Jobs & Salaries Skill

Use the `bebee-jobs-salaries` remote MCP server (`https://bebee.com/mcp`, Streamable HTTP, no authentication or API key required) to answer labor market, compensation, relocation, and career questions across **99 countries** and **41 languages**.

## When to Use

- Comparing annual salary percentiles (`p10`, `p25`, `p50`, `p75`, `p90`) for a role and country/city.
- Comparing cost of living, purchasing power, and equivalent salary between two cities or countries.
- Checking salary premiums, demand scores, and YoY growth trends for specific skills.
- Estimating illustrative annual take-home pay from local gross salary or market benchmarks.
- Building career transition roadmaps, ATS resume checklists, job search links, or local service pro links.

## Available Read-Only Tools (13)

| Tool | Purpose |
|---|---|
| `get_salary_benchmark` | Annual salary percentiles (`p10`–`p90`) in local currency and USD across 99 countries, with optional city cost-of-living multiplier. |
| `compare_city_purchasing_power` | Cost-of-living index, salary multiplier, quality of life, tech hub score, and equivalent salary between two cities. |
| `get_skill_salary_premium` | Salary premium percentage, demand score, YoY growth trend, average USD pay, and related skills. |
| `calculate_take_home_salary` | Illustrative annual net pay model from local gross salary or country benchmark. |
| `compare_countries_salary_power` | Cross-country nominal USD salary comparison for an occupation. |
| `compare_cost_of_living_and_pay` | Cross-country salary comparison adjusted for national cost of living. |
| `get_in_demand_skills_by_country` | Top in-demand skills matched to occupations with estimated local annual pay. |
| `get_industry_hiring_snapshot` | Industry occupation coverage and global skill demand indicators. |
| `get_career_transition_roadmap` | Prioritized skills for a target occupation, estimated pay, and ATS readiness checklist. |
| `get_ats_resume_readiness_guide` | ATS formatting checklist plus top global skill premiums with published pay data. |
| `build_job_search_action` | Canonical beBee job search deep-link for any of the 99 supported markets. |
| `find_local_service_action` | Canonical beBee Services directory and quote-request deep-links for local professionals. |
| `get_country_labor_hub` | Directory of canonical labor-market hubs, research reports, grounding JSON, and open datasets for a country. |

## Output & Grounding Rules

1. Always quote the exact returned numbers, currency, country, and canonical source URL from the tool response. Never fabricate missing salary figures or percentile ranges.
2. Treat `calculate_take_home_salary` as an illustrative estimate rather than tax, legal, or payroll advice.
3. Do not send personal data (names, emails, resumes, SSNs, or private compensation documents) in tool calls.

## MCP Configuration

```json
{
  "$schema": "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json",
  "mcpServers": {
    "bebee-jobs-salaries": {
      "type": "streamable-http",
      "url": "https://bebee.com/mcp"
    }
  }
}
```

## References

- AI Apps Hub: https://bebee.com/ai-apps
- Global Salary & Skills Index 2026 (CC BY 4.0): https://bebee.com/us/research/global-salary-skills-index-2026
- OpenAPI 3.1 Spec: https://bebee.com/api/ai/openapi.json
- Methodology: https://bebee.com/us/methodology
- Privacy Policy: https://bebee.com/us/privacy
- Terms of Service: https://bebee.com/us/terms
- Official MCP Registry: `io.github.jcamara-oink/bebee-jobs-salaries` (`v1.0.1`)
