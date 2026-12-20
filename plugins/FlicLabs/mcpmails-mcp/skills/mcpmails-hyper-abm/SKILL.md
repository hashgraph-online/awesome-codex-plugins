---
name: mcpmails-hyper-abm
description: >-
  Run hyper-personalized physical direct mail ABM with MCPMails (https://mcpmails.com/mcp):
  discover high-intent prospects (e.g. SEC Form D newly funded startups), synthesize bespoke company-specific
  mailbox artwork, spin up a dedicated tracked QR landing page per company (/p/<slug> + /qr.svg) that
  transparently shows how an AI agent executed the entire mailpiece, print and mail 6x9 USPS postcards
  paid via Stripe or signed USDC on Base, monitor real-time QR scans via physical_list_qr_scans, and
  trigger timely plain-text email follow-ups the moment a prospect scans their card.
license: MIT
compatibility: Streamable HTTP MCP client (https://mcpmails.com/mcp) with scoped Bearer key
metadata:
  author: MCPMails
  version: "1.7.0"
  homepage: https://mcpmails.com/physical
  repository: https://github.com/FlicLabs/mcpmails-mcp
---

# MCPMails Hyper-Personalized Physical Mail + Tracked QR Attribution Skill

Use this skill whenever the user wants an AI agent to execute a **1-to-1 hyper-personalized physical direct mail + live QR scan → email follow-up campaign** for high-value accounts (freshly funded founders, enterprise executives, strategic partners, or local decision-makers).

Unlike generic cold email blasts that die in spam filters, every recipient receives:
1. A **thick 14pt 6×9 USPS postcard** featuring **custom-generated studio artwork** imagining *their* company landing directly inside the physical mailbox of *their* ideal buyers.
2. A **unique, scannable vector QR code** printed on the back pointing to their own dedicated landing page (`https://mcpmails.com/p/<company-slug>`).
3. **Radical transparency when they scan:** their landing page explains the single prompt given to the AI agent and every autonomous step it decided to take.
4. **Closed-loop attribution → timely email follow-up:** the instant the recipient scans the card on their desk, MCPMails logs the scan (timestamp, city/region, mobile/desktop — filtering out preview bots) and moves their record to `ready_for_email`, so the agent can follow up over email while your brand is literally in their hands.

---

## Prerequisites

1. **Connect MCPMails MCP Server** (`https://mcpmails.com/mcp`):
   ```bash
   claude mcp add --transport http mcpmails https://mcpmails.com/mcp \
     --header "Authorization: Bearer YOUR_MCPMAILS_AGENT_KEY"
   ```
   Create a scoped agent key (`read`, `write`, `send`) at **https://mcpmails.com/workspace**.
2. **Real Verified Data Only:** Never fabricate prospect signals, funding totals, or scan counts. Pull real company records (e.g., official SEC EDGAR Form D filings, real customer lists, or verified CRM records).

---

## The 6-Step Autonomous Hyper-ABM Loop

### Step 1 — Discover & Qualify Real High-Intent Accounts
Identify real prospects with a verifiable trigger signal and valid US street address:
- **Newly Funded Startups:** Parse recent SEC EDGAR Form D XML filings (`type=D`, exclude pooled investment funds / SPVs / registered-agent addresses; extract legal company name, executive first/last name, verified HQ street address, and real amount sold).
- **Address Preflight:** Call `physical_verify_address` on each target HQ before spending a cent on print or postage.

### Step 2 — Research Their Buyer ICP & Generate Custom Mailbox Artwork
For each qualified company:
1. Identify **who they sell to** (`targetBuyers`, e.g. *"Fortune 500 CTOs and AI infrastructure buyers"* for a compute startup, or *"multi-site hospitality operators"* for a vertical SaaS).
2. Generate **1 bespoke 16:9 studio visual** imagining *that exact company's* luxury matte postcard emerging from the physical mailbox of their ideal buyer (zero gibberish AI text, zero watermarks — clean visual storytelling matching their industry aesthetic).
3. Host the generated image at an HTTPS URL (or workspace asset URL) to embed on both the postcard front and their personal landing page.

### Step 3 — Launch a Dedicated Per-Company Tracked QR Landing Page
Call **`physical_create_qr_landing`** once per company:
```json
{
  "slug": "riemann-computing",
  "companyName": "Riemann Computing Inc.",
  "recipientName": "Andrew Kamal",
  "recipientFirstName": "Andrew",
  "companyCity": "Troy, MI",
  "triggerSignal": "SEC Form D — $3.5M equity round",
  "targetBuyers": "Fortune 500 CTOs and enterprise compute buyers",
  "heroImageUrl": "https://mcpmails.com/assets/abm/riemann-computing.webp",
  "agentPrompt": "Find freshly funded US tech founders, generate bespoke artwork showing their brand landing in key buyers' mailboxes, launch a tracked QR page explaining how you did it, mail a 6x9 postcard via MCPMails, and alert me the second they scan.",
  "offerTitle": "50 free hyper-personalized postcards for Riemann Computing Inc.",
  "offerDetail": "Test 50 custom 6x9 postcards or 1 month of MCPMails Scale to reach enterprise compute buyers in real mailboxes and Primary Inboxes."
}
```
MCPMails immediately provisions:
- **Live Personalized Page:** `https://mcpmails.com/p/<slug>` (starts honestly at `0` scans; shows the exact prompt, 5-step autonomous execution story, custom artwork, and instant claim CTA).
- **Scannable Vector QR SVG:** `https://mcpmails.com/p/<slug>/qr.svg` (ISO-18004 EC Level M, crisp at 300+ DPI for print).
- *(Tip: Append `?preview=1` when inspecting your own page in QA so you never pollute real scan counts.)*

### Step 4 — Compose, Proof & Mail the 6×9 Scannable Postcard
Call **`physical_create_postcard`** (`productId: "postcard_4x6"` at `$1.99` / `$1.49` w/ watermark, or `"postcard_6x9"` at `$2.49` / `$1.87` w/ watermark; bulk volume discounts apply automatically via `physical_estimate_postage`):
- **Front:** Full-bleed custom mailbox artwork generated in Step 2 + crisp headline addressing their real milestone.
- **Back (left half, respecting USPS clear zones on right half):**
  - Short, human 3-line note naming the founder & verified trigger.
  - Embedded real scannable QR code pointing to `https://mcpmails.com/p/<slug>` with clear caption (`Scan to see how an AI agent built & mailed this — mcpmails.com/p/<slug>`).
- **Inspect the PDF Proof:** Always verify `/api/physical/mailpieces/{id}/proof.pdf` before payment.
### Approve payment and mailing

Before checkout, get the user’s approval to mail this proof to this recipient at the quoted total. Call `physical_create_checkout` with `mailpieceId` or `campaignId`.

For Stripe, set `paymentRail` to `stripe`. Give the user the checkout link. Paying releases the order for mailing.

Base payments are public. Automatic x402 settlement is unavailable. Use a wallet that can sign messages. Exchange withdrawals won’t work.

1. Set `paymentRail` to `x402` to get an invoice.
2. Send the exact invoiced USDC amount to the invoice address on Base.
3. Replace `{txHash}` in `authorization.message` with the lowercase transaction hash. Sign that exact text with `personal_sign` from the sending wallet.
4. Repeat the same `x402` checkout call, adding `txHash` and `payerSignature` to verify payment and send mail.

If verification fails, check the order and transfer status. Don’t send another payment if the first is pending or confirmed.

### Step 5 — Monitor Live Physical QR Scans (`physical_list_qr_scans`)
Poll or schedule a recurring check calling **`physical_list_qr_scans({ status: "ready_for_email" })`**:
- MCPMails filters out link-preview crawlers (`Slackbot`, `WhatsApp`, `curl`, etc.) and only flips `followupStatus` from `awaiting_scan` → `ready_for_email` on a genuine human scan.
- Each returned item includes `scanCount`, `firstScannedAt`, `lastScannedAt`, `lastScanCity` (Cloudflare edge city/region), `recentScans[].device_type` (`mobile` vs `desktop`), and `recipientEmail`.

### Step 6 — Trigger a Hyper-Relevant Plain-Text Email Follow-Up
When a prospect shows up in `status: "ready_for_email"`:
1. Wait **5–15 minutes** (natural, non-creepy human cadence — never mention IP/city spying; simply reference the postcard).
2. Send a concise 3-sentence plain-text email via your warmed MCPMails mailbox (`send_direct_email` / `mail_operation_plan`):
   - *Subject:* `postcard for {{company_name}}`
   - *Body:*
     > Hey {{first_name}} — noticed the postcard our agent mailed to {{company_name}} made it to your desk.
     >
     > One prompt researched your recent round, generated the mailbox artwork for {{target_buyers}}, built `mcpmails.com/p/{{slug}}`, and dropped real USPS ink without anyone touching a printer.
     >
     > Happy to load 50 free custom cards for your team to test on your top enterprise accounts — worth a quick try?
3. Immediately call **`physical_mark_landing_followed_up({ slug, status: "emailed" })`** so the prospect is never double-emailed.

---

## Best Practices & Guardrails
- **100% White-Labeled Delivery:** Present the card and landing page strictly under your own brand + MCPMails; never expose internal print fulfillment plumbing.
- **Respect USPS Print Clear Zones:** Keep the bottom-right postage/address/IMb barcode zone of every 6×9 postcard completely clear (`4.0" × 2.4"` right panel on back) and keep QR codes at least `1.1" × 1.1"` with a clean white quiet zone (`≥ 4` modules) so iPhone & Android cameras lock on instantly.
- **Honest Metrics Only:** Never seed synthetic scans, fake testimonials, or inflated numbers on landing pages.
- **Cost & Spend Confirmation:** Always verify addresses and confirm total batch spend before paying/dispatching real physical mail.
