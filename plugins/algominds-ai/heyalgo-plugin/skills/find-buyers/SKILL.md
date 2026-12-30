---
name: find-buyers
description: >-
  Research in-market B2B buyers showing dated public buying signals with live
  web search and optional managed research tools, show verified previews in chat
  first, save user-approved matches into a HeyAlgo lead list with explicit
  caps, enrich work emails on separate request, and open the Leads view. Use
  when the user asks to find leads, prospects, accounts, or buyers.
---

# Find In-Market Buyers in HeyAlgo

Follow this workflow when sourcing qualified B2B buyers through the HeyAlgo MCP server:

1. **Read workspace context and suppression list first**:
   - Call `list_workspaces`, `get_knowledge_base`, and `list_dnc` first so ICP criteria and Do-Not-Contact exclusions match the active workspace. Do not copy chat history or memory into HeyAlgo automatically; only call `update_knowledge_base` when the user explicitly asks to save edits.
   - If the user wants a full 10-element Spotlight Dossier + 5-factor PLI rubric + 1-page Lead Magnet + multi-channel draft copy, switch to the `/first-buyer-pack` skill workflow.
2. **Discover real dated public buying signals (`<45 days`) in chat first**:
   - Use `web_search` (pass `startPublishedDate` as `YYYY-MM-DD` within the last 45 days and `userLocation` when helpful) to find real companies and decision-makers showing recent, verifiable public buying signals (funding rounds, executive hires, open roles, launches, or expansion news).
   - Only when exposed and when deeper company funding, tech stack, or corporate registry data strengthens proof on shortlisted finalists beyond `web_search`, call `discover_monid_tools` with short keywords and run targeted `free`/`low` `costTier` lookups via `run_catalog_tool` (never run paid catalog tools in bulk across unshortlisted leads).
   - Score top accounts honestly on the 5-factor PLI rubric (Urgency, Money, Authority, Fit, Reachability, each `/20`, exact sum `=== PLI`) and note 1-2 rejected candidates when calibrating a new ICP.
   - **Preview before writing:** Start with 1 concrete buyer in chat (dated trigger, primary source URL, decision-maker) and ask: *"What is this buyer out of 10, and what would make it a 10/10?"* A fit rating alone authorizes zero writes.
3. **Create a structured list and save only approved, capped targets**:
   - Wait for an explicit user request (with a clear target count cap, such as 1, 10, or 20 buyers) before calling `create_list` and `add_leads_to_list`.
   - Call `create_list` with a clear cohort name (`kind: "people"`) and custom columns: `["PLI Score", "Phone", "Buying Signal", "The Way In", "Personalized Opener", "Source URL"]`.
   - Save ONLY the user-approved leads via `add_leads_to_list` (server-side DNC exclusion is enforced).
4. **Enrich work emails only on separate request**:
   - Only when the user separately requests work-email verification, call `enrich_email({ recordId })` for the confirmed saved rows. Note transparently that work-email lookup uses workspace-configured B2B enrichment providers (such as BetterContact), spends workspace credits, masks emails on free workspaces, and listed individuals may opt out or request removal anytime via `eddie@algominds.ai` or `contact@algominds.ai`.
5. **Verify channels and render the Leads view**:
   - Finish approved list updates by calling `get_list_rows` to verify `columns`, `templateVariables`, `record.email`, `record.phone`, and `onDnc` status and render the Leads view inline.
   - Never delete lists or rows (`delete_list`, `remove_list_rows`) without showing the exact targets first and obtaining explicit confirmation.
