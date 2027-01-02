# Cohort ABM Proposal Campaign & Blueprint Playbook

Reference sheet for `abm-proposal-campaign`: exact DealPortrait CLI v1.1.0 + MCP v1.5.2 command mappings, Offer Playbook payload patterns, `{{slot_name}}` schema guidelines, the 5-tier blocked-site Brand Kit fallback, Contact Sheet QA checklist, and sequencer CSV export format.

---

## 1. CLI v1.1.0 vs. MCP v1.5.2 Command Matrix

Always confirm explicit user consent before invoking any **Write** operation (note that `auto_publish: false` disables public buyer links, not transfer and storage in the connected workspace):

| Stage | DealPortrait CLI (`dealportrait` v1.1.0+) | DealPortrait MCP (`https://mcp.dealportrait.com/mcp`) | Write? |
| :--- | :--- | :--- | :---: |
| Verify session & scopes | `dealportrait doctor --json` | `get_session()` | No |
| Read Offer Playbook | `dealportrait playbook get --offer <slug> --json` | `get_seller_playbook(offer_id="<slug>")` | No |
| Save Offer Playbook | `dealportrait playbook set --offer <slug> --offer-name "<Name>" --icp "<ICP>" --file offer.json --json` | `save_seller_playbook(offer_id=..., offer_name=..., target_icp=..., ...)` | Yes |
| Upload Offer Vault doc/image | `dealportrait documents upload --scope offer --offer <slug> --file ./proof.pdf --json` | `upload_document(scope="offer", offer_id=..., ...)` | Yes |
| List Offer Vault docs | `dealportrait documents list --scope offer --offer <slug> --json` | `get_documents(scope="offer", offer_id=...)` | No |
| Create prospect + Brand Kit | `dealportrait prospects create --name "<Name>" --website "<URL>" --wait --json` | `upsert_prospect(name=..., website=..., auto_enrich=true, wait_for_completion=true)` | Yes |
| Inspect prospect Brand Kit | `dealportrait prospects get <company_id> --json` | `get_prospect(company_id=...)` | No |
| Override blocked Brand Kit | `dealportrait prospects update <company_id> --logo-file ./logo.png --accent-hex "#5E6AD2" --json` | `upload_document(scope="company", ...)` + `upsert_prospect(company_id=..., logo_url=..., accent_hex=..., auto_enrich=false)` | Yes |
| Save note / stakeholders | `dealportrait prospects note <cid> --text "..."` / `prospects add-stakeholders <cid> --file contacts.json` | `add_prospect_note(...)` / `add_stakeholders(...)` | Yes |
| Create Master Blueprint draft | `dealportrait decks create --file blueprint.json --json` + `dealportrait blueprints enable <id> --schema-file slots.json --json` | `create_deck(..., offer_id=..., is_blueprint=true, blueprint_schema={...}, auto_publish=false)` | Yes |
| Inspect Blueprint slot schema | `dealportrait blueprints schema <bp_id> --json` | `get_deck(project_id=<bp_id>, include_blueprint_schema=true)` | No |
| Lint + visual screenshot QA | `dealportrait decks lint <id> --json` + `dealportrait decks screenshot <id> --out ./captures --viewports desktop,mobile --json` | `lint_deck(project_id=<id>)` + `preview_deck_screenshot(project_id=<id>, viewports=["desktop","mobile"], slides=[1,2])` | No |
| Batch-render 1-25 drafts | `dealportrait blueprints render <bp_id> --file batch.json --batch-name "<Name>" --json` | `batch_render_blueprint(action="render", blueprint_id=..., auto_publish=false, items=[...])` | Yes |
| Inspect Contact Sheet batch | `dealportrait batches get <batch_id> --json` / `dealportrait batches open <batch_id>` | `batch_render_blueprint(action="get", batch_id=...)` | No |
| Publish approved batch | `dealportrait batches publish <batch_id> [--ids 101,102] --json` | `batch_render_blueprint(action="publish", batch_id=..., project_ids=[...])` | Yes |
| Export sequencer CSV | `dealportrait batches export <batch_id> --out ./prospects/cohort-rooms.csv` | Build CSV from `batch_render_blueprint(action="get", batch_id=...)` | No |

---

## 2. Multi-Offer Playbook JSON Example (`offer.json`)

Use one Offer Playbook per target vertical so multiple cohorts coexist cleanly inside one DealPortrait workspace without overwriting each other:

```json
{
  "offer_id": "gtm-agencies",
  "offer_name": "GTM & RevOps Agency Partner Offer",
  "target_icp": "3 to 30 person B2B GTM engineering and RevOps agencies using Clay, HubSpot, and outbound sequencers",
  "offer_summary": "Interactive co-branded proposal rooms built directly by your agent via CLI, MCP, or Batch Blueprints, with ?u= forward alerts and click-to-accept scope.",
  "pricing_summary": "Free tier (2 live rooms) -> Pro ($39/mo) -> Studio ($99/mo with multi-domain white-label and unlimited rooms).",
  "case_studies": "Add only verified, factual client proof or leave empty to use Tier 3/4 proof mechanics.",
  "booking_url": "https://cal.com/your-team/15min",
  "default_currency": "$",
  "default_language": "en"
}
```

---

## 3. Designing Clean `{{slot_name}}` Blueprints

### Built-In Fields (Auto-Hydrated When `company_id` Is Passed)
- `company_id`: Automatically hydrates the prospect's stored `logo_url` / `logo_dark_url` (theme-aware), WCAG-checked `accent_hex`, `heading_font`, `body_font`, and `website`.
- `company_name`, `prospect_name`, `prospect_title`, `prospect_email`, `website`.

### Recommended Custom Slots (4 to 7 Max, Tight Character Budgets)
Keep custom slots tightly scoped so every rendered card, table, and F5 slide fits cleanly without vertical overflow:

| Slot Key | Recommended `max_chars` | Placement | Writing Rule |
| :--- | :---: | :--- | :--- |
| `hero_hook` | 75 | Hero `<h1>` | Sentence case, 6-10 words, one concrete operational claim |
| `verified_stack` | 90 | Meta bar / diagnosis | Exact public tools verified on their site (e.g. `Clay, HubSpot, Smartlead`) |
| `workflow_gap` | 160 | Diagnosis thesis | Concrete operational friction observed on their public pages |
| `audit_finding_1` | 140 | `<AuditScorecard />` | Evidence-backed finding (quotes inside JSON widget props are safely escaped) |
| `case_study_bridge` | 160 | Proof / transition | Verbatim public client or mechanism bridge from their site |
| `pilot_outcome` | 120 | Phase 1 CTA band | Measurable 14-day pilot milestone |

### Safe Brand Header Binding
Never hardcode `<img src="{{logo_url}}" />` in raw markup (an empty `logo_url` produces a broken image icon). DealPortrait's template renderer wraps the prospect brand container with `data-blueprint-role="prospect-brand"`. During batch rendering:
- Valid `https://` or `data:image/` URL -> swaps in `<img class="deck-logo-img" ... />`.
- Missing/empty logo -> swaps in a clean typographic `<strong>Company Name</strong>` wordmark.

---

## 4. Five-Tier Blocked-Site Brand Kit Fallback (Zero Scraping Bypass)

Some agency, security, or enterprise websites return HTTP 403, Cloudflare challenges, or JS-only walls to automated scrapers. Never attempt to bypass WAFs, CAPTCHAs, or logins. Follow this deterministic ladder:

1. **Tier 1 (Standard Auto-Enrich):** `prospects create --website <url> --wait` or `upsert_prospect(auto_enrich=true, wait_for_completion=true)`.
2. **Tier 2 (Public Metadata Override):** If the user or public page inspection already surfaced a clean public SVG/PNG logo URL and brand hex, patch without re-scraping:
   `dealportrait prospects update <company_id> --logo-url "https://..." --accent-hex "#5E6AD2"`
3. **Tier 3 (Local Logo File Upload):** Prompt the user for any missing logos (for example `./logos/agency-name.png`), then bind in one step:
   `dealportrait prospects update <company_id> --logo-file ./logos/agency-name.png --accent-hex "#5E6AD2"`
   (Under the hood this uploads to `/v1/documents` with `scope: "company"` and binds the returned `public_embed_url` with `auto_enrich: false`.)
4. **Tier 4 (Editorial Typographic Wordmark):** Leave `logo_url` empty and supply only a verified `accent_hex` (or default neutral ink). The Blueprint engine renders a crisp typographic wordmark automatically.
5. **Tier 5 (Visual Studio Touch-Up):** Flag the account in the Gate #3 Contact Sheet table with its Studio Editor link (`https://app.dealportrait.com/editor/<project_id>`) so the user can swap any asset visually before publishing.

---

## 5. Batch Render Payload Example (`batch-payload.json`)

```json
{
  "batch_name": "GTM & RevOps Agencies - Wave 1",
  "auto_publish": false,
  "items": [
    {
      "company_id": "comp_101",
      "company_name": "Northstar GTM",
      "prospect_name": "Alex Rivera",
      "prospect_title": "Managing Partner",
      "slots": {
        "hero_hook": "Turn every Clay-booked meeting into a live closing room",
        "verified_stack": "Clay, HubSpot, Smartlead, Claude Code",
        "workflow_gap": "Outbound enrichment and sequencing are automated, while post-call retainer scoping still ships as static slide decks.",
        "audit_finding_1": "Public retainer tiers require custom scoping calls with zero buyer-side ROI modeling.",
        "case_study_bridge": "Built on your published Series B outbound sprint delivery model.",
        "pilot_outcome": "Launch 12 co-branded prospect rooms from one approved Blueprint in under 15 minutes."
      }
    }
  ]
}
```

---

## 6. Contact Sheet QA Checklist (Human Gate #3)

Before running `batches publish` / `batch_render_blueprint(action="publish")`, verify:
- [ ] Zero `unresolved_slot` warnings (no literal `{{...}}` left anywhere).
- [ ] Zero `slot_overflow` warnings causing awkward card wraps or overflowing F5 slides.
- [ ] Every room in the Contact Sheet (`https://app.dealportrait.com/decks/batches/<batch_id>`) has either a crisp logo (right polarity on light/dark header) or a clean typographic wordmark.
- [ ] Accent colors pass WCAG AA contrast (`4.5:1`) on text and buttons.
- [ ] Zero source-prospect or wrong-company name leaks across accounts.
- [ ] User has explicitly approved publishing all rooms or a named subset (`--ids`).

---

## 7. Sequencer CSV Handoff (`batches export`)

`dealportrait batches export <batch_id> --out ./prospects/<cohort>-rooms.csv` produces an RFC-4180 CSV with columns:
`project_id,company_name,status,tracked_url,public_url,preview_url,warnings`

- Map `tracked_url` (contains `?u=` attribution token) as the primary link variable in Clay, Smartlead, Instantly, or HeyReach so DealPortrait can detect internal forwards to other stakeholders at the same company.
- Hand off live post-send tracking to `proposal-autopilot` (`dealportrait decks signals <project_id> --json`).
