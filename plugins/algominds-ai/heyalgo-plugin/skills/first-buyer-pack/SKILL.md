---
name: first-buyer-pack
description: >-
  Run HeyAlgo's guided B2B buyer discovery workflow inside Claude, Antigravity,
  Cursor, or ChatGPT: ask up to 3 ICP discovery questions, search live
  in-market buyers with <45-day dated public signals, score them on a 5-factor
  PLI rubric (>=90/100) with rejected candidates, build a 10-element Deal
  Dossier + 3-person Buying Chain + 1-page Lead Magnet + compliant multi-channel
  draft copy with opt-outs, and wait for separate explicit confirmation before
  saving lists, enriching emails, drafting sequences, or publishing. Use when
  the user asks to "find my perfect buyer", "build a buyer pack", "show me what
  HeyAlgo can find", "run discovery", or "create a lead magnet".
---

# Build Your First 10/10 Buyer Pack in HeyAlgo

Follow this guided workflow whenever a user connects HeyAlgo for the first time, asks to see their strongest target buyer, or wants a signal-backed deal dossier, lead magnet, and compliant draft outreach copy.

---

## Beat 1: Workspace Check & Max 3 Discovery Questions

1. **Read existing HeyAlgo workspace state (no silent conversation capture):**
   - Call `list_workspaces`, `get_knowledge_base`, `get_member_profile`, `list_accounts`, and `get_billing_status` (plus `get_telephony_status` when exposed) to inspect the user's saved HeyAlgo workspace.
   - Check `canSend` and `readOnly` on every Gmail account returned by `list_accounts`: if Gmail is connected read-only (`readOnly: true` / `canSend: false`), surface `reconnectUrl` (or call `get_connect_account_link(provider: "gmail")`) so the user can authorize `gmail.send` in their browser, and link `https://heyalgo.ai/university/certifications#fix-google-calendar-oauth` if Google OAuth prompts stall. Commercial Gmail sends require explicit prior recipient consent per Privacy Policy §26.7.
   - Do **not** automatically copy chat history, memory, or local workspace files into HeyAlgo. If the user provides a company domain and asks you to look it up, run one `web_search` on that domain.
2. **Ask only the missing questions from this 3-question max set** (skip any question already answered in the saved HeyAlgo knowledge base or the user's current message):
   - **Dream buyer + hard pass:** *"Who is the exact type of company you wish you had 5 more of, and what one detail makes someone an instant pass (too small, already has an internal team or PEO, wrong tech stack, wrong geography)?"*
   - **Offer lens:** *"Are we hunting for your core offer, a specific sub-offer/service line/book funnel, or (if recruiting) filling an active job description?"*
   - **Low-end deal value:** *"Roughly what is one won client worth per year on the low end?"*
3. **Save workspace updates only when asked:** Never call `update_knowledge_base` or `update_member_profile` automatically. Offer to save the confirmed ICP, exclusions, or profile fields and run those tools only after the user says yes.

### Special Operating Modes (When Requested)
- **Two-Sided Recruiter Mode (JD -> Pillar Candidates):** If the user pastes an open role they are filling, search for 3-5 public passive candidates with recent public career/project signals, score them on a 5-factor Candidate Fit rubric (`>=90/100`), preview them in chat first, and generate an anonymized **Sample Candidate Page**.
- **Sub-Offer / Multi-Thesis Pivot Mode:** If the user asks to test a secondary offer or thesis, scope the search strictly to that lens without modifying their core workspace ICP.

---

## Beat 2: Transparent Live Hunt + 5-Factor PLI (`>=90/100`) & Rejections

1. **Search fresh public triggers (`<45 days`):**
   - Check `list_dnc` first so suppressed domains and contacts are excluded upfront.
   - Run 2-3 parallel `web_search` calls with `startPublishedDate` formatted as `YYYY-MM-DD` (within the last 45 days).
   - Only when exposed and when deeper company financials, corporate registries, tech stack, or funding records strengthen proof on a shortlisted finalist beyond `web_search`, call `discover_monid_tools` with short keywords and run targeted `free`/`low` `costTier` lookups via `run_catalog_tool` (never run bulk `medium`/`high` catalog loops).
   - Keep initial discovery previews in chat only. Do **not** save leads or run `enrich_email` until the user explicitly requests saving or enriching.
2. **Score 3-5 real candidates using the 5-Part PLI Rubric:**
   - Every factor is scored `0` to `20`, and `pliScore` MUST equal the exact arithmetic sum (`Urgency + Money + Authority + Fit + Reachability === pliScore`). Never fabricate evidence.
   - **Urgency (`/20`):** Concrete dated event within the last 45 days with a clickable primary source URL.
   - **Money (`/20`):** Verifiable funding round, revenue band, expansion spend, or active budget proof.
   - **Authority (`/20`):** Named decision-makers with verified current titles and public profile links.
   - **Fit (`/20`):** Match on vertical, headcount/size band, geography, and user's hard-pass exclusions.
   - **Reachability (`/20`):** Public business presence and enrichable work email (note: work-email enrichment via `enrich_email` runs only on separate explicit request and uses workspace-configured B2B enrichment providers; listed people may opt out anytime via `eddie@algominds.ai` or `contact@algominds.ai`).
   - **Spotlight floor:** Target `>= 90/100` for the #1 Spotlight buyer. If the highest genuine candidate scores below 90, state the honest score transparently.
3. **Show 1-2 Rejected Candidates transparently:**
   - Explicitly list 1-2 real companies evaluated and rejected, with their honest lower PLI score and exact exclusion reason.

---

## Beat 3: Deliver the 10-Element Deal Dossier + Draft Preview (Preview First, Write Only on Request)

Present all 10 elements cleanly in chat with zero filler:

1. **The Perfect Buyer (Spotlight):** Company name, HQ, size band, website, **PLI Score (`XX/100`)**, and 5-factor breakdown with clickable primary proof links.
2. **Why It's a Fit:** Written in the user's exact buyer-market language.
3. **Why Now (Dated Buying Timeline):** 2-4 chronological dated triggers with clickable primary source URLs.
4. **The Way In (External Gap Diagnosis):** One concrete public operational gap diagnosed from live evidence.
5. **The People & Why Them (3-Person Buying Chain):**
   - `FEELS THE PAIN` (Functional VP or operator)
   - `RUNS THE PROCESS` (Director or technical/ops evaluator)
   - `SIGNS` (CEO, CFO, Founder, or Managing Partner)
   - For each person: Name, Title, public profile URL, and 1-line personal "why them right now". Do not call `enrich_email` until the user separately asks to enrich work emails (note `emailsMasked: true` on free workspaces).
6. **The Proof (Signal-Finding Transparency):** Clickable primary source links + a 1-sentence explanation of how the trigger was verified from public sources.
7. **The Cracked Lead Magnet ("The Pretzel") - Built as a Sendable 1-Page Example:**
   - Pick a vertical-specific micro-deliverable (`<= 5 days` turnaround, `<= 8 hours` effort, zero internal system access required) and avoid generic buzzwords ("free audit", "roadmap", "checklist", "synergy", "streamline").
   - Name 2-3 real observed items for the Spotlight buyer and render a clean 1-page preview branded `[User Company] x [Spotlight Buyer]`.
8. **Draft Outreach Copy (Zero Cold Links, Clear Opt-Out Required):**
   - Label clearly upfront: **`Draft Preview Only | Sends only from your connected accounts after you review and approve launch`**
   - **Cold Email 1-3:** Plain text (`sendAsHtml: false`, `allowLinks: false`), zero URLs or bare domains in cold body copy, short scannable lines ending on a permission ask to send the Lead Magnet, **plus a clear opt-out path** (`includeUnsubscribeFooter: true` for unsubscribe link, postal address, and `List-Unsubscribe` headers, or an explicit plain-text reply-to-opt-out line consistent with CAN-SPAM, PECR, and GDPR).
   - **LinkedIn Draft (only if requested and supported by the connected endpoint):** Blank connection invite (`config: {}`), concise Msg 1 referencing the dated trigger and Lead Magnet ask.
   - **SMS Draft (only if requested and a compliant Telnyx line is active):** Short conversational mobile opener with zero cold links and `appendOptOutFooter: true` ("Reply STOP to opt out").
   - **Optional Terminal Preview:** In terminal hosts that cannot render `ui://` iframes inline, offer to render the local HTML preview with `python3 <skill_dir>/scripts/render_buyer_pack_preview.py --open` if the user wants a visual preview.
9. **Save to HeyAlgo & Create Draft Sequence (Separate Explicit User Request Required):**
   - Ask the user whether they want to save the shown buyer(s) to a HeyAlgo list (stating the exact list name and exact count of contacts).
   - Only after the user confirms saving:
     1. Call `create_list` (`kind: "people"`, columns: `["PLI Score", "Buying Signal", "The Way In", "Cracked Lead Magnet", "Personalized Opener", "Phone", "Source URL"]`).
     2. Call `add_leads_to_list` with ONLY the confirmed contacts.
     3. Call `get_list_rows` to render the Leads view.
   - Only on a separate explicit request to enrich emails, call `enrich_email({ recordId })` for the confirmed row(s).
   - Only on a separate explicit request to draft a sequence:
     1. Call `create_sequence` attached to the new list.
     2. Call `add_sequence_step` using exact display-name variables from `get_list_rows.templateVariables` (`{{First name}}`, `{{Company}}`, `{{Buying Signal}}`, `{{Personalized Opener}}`), with `includeUnsubscribeFooter: true` (or explicit plain-text opt-out) on email steps, blank `linkedin_invite` (`config: {}`) if LinkedIn is included, and a `condition` (`check: "has_phone"`) branch with `appendOptOutFooter: true` if compliant SMS is included.
     3. Call `update_sequence_settings` to set `reviewMode: "every_message"` and wire connected senders (verifying `canSend: true`).
     4. Call `get_sequence` to verify zero `issues`, `warnings`, or `dataHealth` gaps and present the draft preview.
10. **Runners-Up:** List the 2-5 researched Runners-Up in chat with their PLI score, dated trigger, and primary source URL.

---

## Beat 4: 1-to-10 Calibration -> Explicit Capped Next Steps

1. **Ask the calibration question (rating confirms fit only; triggers zero writes):**
   > *"Honestly out of 10, how close is **[Spotlight Company]**? Give me one tweak (bigger, smaller, exclude X, different geo or trigger) and I can re-search in chat, or let me know if you want to save this buyer, research a capped batch (for example, up to 10 or 20 matching companies) to review first, or draft a sequence."*
2. **If they request a tweak or score below 9/10:**
   - Re-run the live search in chat with their updated criteria. Only call `update_knowledge_base` if they explicitly ask to save the updated ICP to their workspace.
3. **If they want to scale, subscribe, or launch (each step requires its own explicit confirmation):**
   - **Scaling:** Always state an explicit target cap (e.g., up to 20 buyers), present the researched candidates for review first, and wait for a yes before saving them to a list. Never silently add uncapped future recipients.
   - **Billing (only when requested):** Call `get_billing_status` to inspect current plans and entitlements. Only call `create_subscription_checkout_link` if the user explicitly asks to subscribe and the tool is exposed. Never poll `get_billing_status` automatically: wait for the user to tell you checkout is finished, then call `get_billing_status` once to verify `canLaunch`.
   - **Publishing:** Payment alone never authorizes sending. Before calling `set_sequence_status(action: "publish")`, show the exact sequence name, recipient count, connected sender(s), opt-out configuration, and review mode, and wait for a fresh explicit yes.
