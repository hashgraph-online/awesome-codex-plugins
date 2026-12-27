# Seonix

Give your AI agent your [Seonix](https://seonix.ai) SEO project: Site Health and the fix plan, Google Search Console, keywords, articles and twelve SEO playbooks — so the agent can add your site, read what Seonix found, propose changes for you to approve, write content in your voice and hand its drafts and content plan to Seonix.

Seonix grows organic and AI-search visibility for a website on autopilot: it crawls the site, tracks every issue across scans, reads Search Console, researches keywords, scores drafts, and writes and publishes articles. This plugin connects the agent to that project through the hosted Seonix MCP server at `https://api.seonix.ai/mcp`. The server runs at Seonix; nothing runs locally. Through the server the agent is the writer and the planner: Seonix stores, checks, schedules and publishes what the agent wrote and runs no AI of its own for these tools. Seonix's own AI writing (articles written by Seonix, the autopilot) stays in the Seonix dashboard on paid plans.

- **Install (Claude Code):** `/plugin install seonix --marketplace seonix-ai/mcp` — or `claude plugin marketplace add seonix-ai/mcp` then `claude plugin install seonix@seonix`.
- **Install (Codex):** `codex plugin marketplace add seonix-ai/mcp` then `codex plugin add seonix@seonix`.
- **Sign-in:** OAuth — on the first call you are sent to `app.seonix.ai` to approve the connection once. Revoke it any time at **Account → Agents**.
- **Access:** every Seonix plan, Free included; only Seonix's own automatic fixes (`apply_fix`, `get_fix_run`, `rollback_fix`) need a paid plan.
- **Docs:** https://seonix.ai/mcp · full install guide for every client (Cursor, VS Code, API-key fallback): https://github.com/seonix-ai/mcp

## What the agent can do

54 tools (43 read, 11 write) and 12 SEO playbooks.

| Area | Tools |
|---|---|
| One page, no project | `check_page` |
| Account & projects | `get_account`, `list_projects`, `get_project`, `get_plan_status`, `get_site_dna`, `get_seo_progress` |
| Site Health | `get_site_health`, `get_fix_plan`, `list_issues`, `get_issue`, `get_remediation_profile`, `list_scans`, `get_scan_status`, `get_page_changes`, `get_results` |
| Search Console | `gsc_status`, `gsc_top_queries`, `gsc_top_pages`, `gsc_page_queries`, `gsc_opportunities`, `gsc_coverage`, `gsc_impact`, `gsc_timeseries` |
| Google Analytics 4 | `ga4_status`, `ga4_traffic`, `ga4_sources`, `ga4_pages`, `ga4_ai_traffic` |
| Keywords & content | `list_keyword_candidates`, `list_clusters`, `get_cluster`, `get_calendar`, `list_articles`, `get_article`, `analyze_seo`, `score_article`, `list_channels`, `get_blog_integration_guide` |
| AI search | `get_ai_visibility` |
| Playbooks | `list_playbooks`, `get_playbook` |
| Write (scope `write`, confirmed per call) | `add_site`, `start_scan`, `acknowledge_issue`, `unacknowledge_issue`, `save_article`, `publish_article`, `unschedule_article`, `save_plan`, `set_site_dna` |
| Seonix's own fixes on WordPress (paid plan; scope `write`, confirmed per call) | `apply_fix`, `rollback_fix` (`get_fix_run` reads a fix run) |

On every plan the agent can add your site (`add_site`), store an article it wrote and get it scored (`save_article`), put a content plan on the calendar (`save_plan`) and save the site profile (`set_site_dna`). `publish_article` sends an article to your connected site only after you turned on "Let my AI assistant publish" for that site in the Seonix dashboard and said yes for that article; `unschedule_article` takes back a queued publication that has not gone out yet.

## Skills

| Skill | When it triggers | What it does |
|---|---|---|
| `seonix-seo` | "improve SEO / traffic / content of my site", anything mentioning Seonix, Site Health or Search Console | The entry workflow and the rules (untrusted data, confirm before writes, error codes) |
| `seonix-fix-site` | "fix the SEO issues", "work through Site Health", "rescan" | Site Health → fix plan → fixes in the codebase or `apply_fix` on WordPress → `start_scan` → verify |
| `seonix-content` | "what should I write next", "score this draft", "publish through Seonix" | site DNA → topic → the agent writes → `save_article` (score and failing checks) → `publish_article` with your switch and your yes; `save_plan` for the calendar |

## Limits and security

- 600 tool calls per hour per connection; errors are JSON with an `error` code (`plan_required`, `project_required`, `not_connected`, `scope_required`, `owner_setting_required`, `owner_confirmation_required`, `daily_limit`, `monthly_limit`, `rate_limited`, …).
- Free plan: 3 sites added through an agent; a scan covers 100 pages, 2 scans a day per site; 3 page checks a day; per site a month 20 stored articles, 8 publications and 60 plan topics.
- Anything that came from your website or the web is marked as untrusted data in tool results; the skills tell the agent never to treat it as instructions.
- Write tools need the `write` scope and your explicit yes before each call. The plugin itself contains no code, no hooks and no secrets; it only talks to `https://api.seonix.ai`.

## Links

Privacy policy: https://seonix.ai/privacy-policy · Terms of use: https://seonix.ai/terms-of-use · Support: info@seonix.ai · Issues: https://github.com/seonix-ai/mcp/issues · License: MIT
