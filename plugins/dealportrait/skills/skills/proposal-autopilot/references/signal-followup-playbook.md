# Signal-Driven Proposal & Follow-Up Playbook

Reference sheet for `proposal-autopilot`: exact CLI and MCP mappings, buyer-signal classification rules, anti-creepy follow-up templates, and read-only daily review routines.

---

## 1. CLI vs. MCP Command Map

Use whichever transport is available in the user's environment (always obtain explicit user consent before external write calls, even when `auto_publish` is `false`):

| Stage | DealPortrait CLI (`npm install -g dealportrait`) | DealPortrait MCP (`https://mcp.dealportrait.com/mcp`) | Write? |
| :--- | :--- | :--- | :---: |
| Verify auth & scopes | `dealportrait doctor --json` / `dealportrait whoami --json` | `get_session()` | No |
| Load Seller Playbook | `dealportrait playbook get [--offer <slug>] --json` | `get_seller_playbook(offer_id=...)` | No |
| Upload Offer Vault doc/image | `dealportrait documents upload --scope offer --offer <slug> --file ./proof.pdf --json` | `upload_document(scope="offer", offer_id=..., ...)` | Yes |
| List prospects | `dealportrait prospects list --json` | `list_prospects()` | No |
| Create + extract Brand Kit | `dealportrait prospects create --name "<Name>" --website "<URL>" --wait --json` | `upsert_prospect(auto_enrich=true, wait_for_completion=true)` | Yes |
| Override blocked Brand Kit | `dealportrait prospects update <cid> --logo-file ./logo.png --accent-hex "#5E6AD2" --json` | `upload_document(scope="company", ...)` + `upsert_prospect(company_id=..., logo_url=..., accent_hex=..., auto_enrich=false)` | Yes |
| List decks & Blueprints | `dealportrait decks list --json` / `dealportrait blueprints list --json` | `list_decks()` | No |
| Enable Blueprint mode | `dealportrait blueprints enable <id> --schema-file slots.json --json` | `edit_deck(action="metadata", is_blueprint=true, blueprint_schema={...})` | Yes |
| Starter JSON schema | `dealportrait decks create --example swiss_editorial_proposal` | `create_deck` schema | No |
| Create draft from template | `cat offer.json \| dealportrait decks create --file - --json` | `create_deck(..., auto_publish=false)` | Yes |
| 70/30 clone Master Offer | `dealportrait decks clone <id> --company-name "<Name>" --title "<Title>" --company-id <cid> --json` | `clone_deck(..., auto_publish=false)` | Yes |
| Batch ABM (1-25 rooms) | `dealportrait blueprints render <bp_id> --file batch.json --json` | `batch_render_blueprint(action="render", ...)` | Yes |
| Inspect / publish / export batch | `dealportrait batches get <bid> --json` / `batches publish <bid> --json` / `batches export <bid> --out out.csv` | `batch_render_blueprint(action="get"\|"publish", batch_id=...)` | Mixed |
| Lint copy, WCAG & leaks | `dealportrait decks lint <id> --json` | `lint_deck(project_id=<id>)` | No |
| Desktop & mobile QA | `dealportrait decks screenshot <id> --out ./captures --viewports desktop,mobile --json` | `preview_deck_screenshot(...)` | No |
| Publish (after approval) | `dealportrait decks publish <id> --json` | `publish_deck(project_id=<id>)` | Yes |
| Read buyer signals | `dealportrait decks signals <id> --json` | `get_deck_signals(project_id=<id>)` | No |

For full multi-account vertical cohort campaigns (Offer Playbook isolation, shortlist approval, blocked-site Brand Kit fallback, Master Blueprint sign-off, Contact Sheet batch QA, and sequencer CSV export), use the companion `abm-proposal-campaign` skill and return here once rooms are live.

---

## 2. Four Buyer-Signal Action Buckets

Never expose tracking telemetry in buyer copy. Use signals strictly to choose **timing** and **relevance**:

### Bucket A: Hot Internal Forward (`?u=` forward or multiple stakeholders)
- **Trigger:** Forward event detected, new stakeholder session, or sustained dwell on Finance / IT Security tabs.
- **Goal:** Equip your internal champion so they look prepared in front of their CFO, CTO, or Legal team.
- **Draft Pattern (3 sentences max):**
  > Hi [Name], putting together a quick 1-page summary of the payback assumptions and security perimeter in case it helps while you align with finance and IT. Happy to adjust the rollout scope or split Phase 1 into a 4-week pilot if that makes internal sign-off cleaner. Want me to send that over or walk through it for 10 minutes on [Day]?

### Bucket B: Pricing / ROI Deep Dive (High Dwell, No Reply Yet)
- **Trigger:** Repeated visits or extended dwell on `<RoiCalculator />`, pricing tiers, or `<ScopeBuilder />` without formal acceptance or reply within 24-48 hours.
- **Goal:** Lower perceived commitment risk without discounting prematurely.
- **Draft Pattern:**
  > Hi [Name], as you review the scope options for [Company], the fastest way most teams de-risk kickoff is starting with the fixed-scope [Phase 1 Pilot] before committing to the full rollout. If any of the ROI baseline inputs (team size, weekly hours, or ramp window) differ from your internal numbers, I can update the model directly in the room. Should we lock a 15-minute working session on [Day] to tune the scope together?

### Bucket C: Buyer Question / Comment Posted in Room
- **Trigger:** Unanswered comment or question in `comments` from `decks signals` / `get_deck_signals`.
- **Goal:** Answer concretely using verified seller truth (pricing, SLA, data residency, timeline). Never guess unverified legal or technical guarantees; flag gaps for the user before replying.

### Bucket D: Unopened After 4+ Business Days
- **Trigger:** `views == 0` after 4+ business days from send date.
- **Goal:** Earn attention with one new concrete operational insight rather than "just bumping this".
- **Draft Pattern:**
  > Hi [Name], noticed [concrete public operational observation, e.g., new role posted / product launch / clinic expansion] at [Company] this week. I left a short interactive rollout breakdown and conservative payback model at [Live URL] (press F5 if you want slide view). Worth a 5-minute async check, or should we revisit next quarter?

---

## 3. Safe Scheduled Read-Only Check Pattern (OpenClaw / Cron / `/schedule`)

When running a recurring morning pipeline check:
1. Run read-only commands only (`dealportrait decks list --status published --json`, then `dealportrait decks signals <id> --json` for active deals).
2. Compare against the previous snapshot (new views, new `?u=` forwards, new Q&A comments).
3. Produce a compact morning digest grouped by priority (`Hot Forward`, `Pricing Deep Dive`, `New Q&A`, `Quiet 4d+`) alongside draft follow-up emails for the user to review and send manually.
4. Never trigger `decks publish`, email sends, or external replies unattended from a cron job.
