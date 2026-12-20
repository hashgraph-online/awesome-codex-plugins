---
name: mcpmails-bespoke-negotiator
description: Scope, price, source, negotiate, and fulfill custom CNC/NFC keychains, executive company merch boxes, custom packaged goods (beverages, coffee, snacks), and bulk guerrilla marketing activations via the MCPMails Bespoke Atelier & Negotiation Agent (https://mcpmails.com/bespoke).
license: MIT
compatibility: Streamable HTTP MCP client (https://mcpmails.com/mcp) or HTTPS REST access
metadata:
  author: MCPMails
  version: "1.7.0"
  homepage: https://mcpmails.com/bespoke
  repository: https://github.com/FlicLabs/mcpmails-mcp
---

# MCPMails Bespoke Atelier & Autonomous Negotiation Agent

Use this skill whenever a user wants to go **beyond flat physical paper mail** into high-impact, premier physical artifacts and bulk guerrilla marketing drops:

- **Hardware & Keychains:** Custom CNC anodized aluminum / brass / titanium NFC keychains (`bespoke_nfc_keychain`), die-struck hard-enamel pins & medallions (`bespoke_enamel_medallion`)
- **Custom Packaged Goods (CPG):** Custom shrink-sleeved aluminum craft beverages / cold brew / sparkling water (`bespoke_custom_beverage`), custom matte foil specialty coffee bags, chocolate bars, hot sauce, or snack pouches (`bespoke_custom_cpg_pouch`)
- **Premier Executive Merch & Swag Kits:** Rigid magnetic founder boxes with EVA foam inserts (`bespoke_executive_kit`), heavyweight 450gsm hoodies & embroidered apparel drops (`bespoke_heavyweight_apparel`)
- **Bulk Guerrilla Marketing:** Local cafe cup-sleeve partnerships, die-cut QR door hangers (`bespoke_guerrilla_blitz`), and permitted city wild-posting & street-team activations (`bespoke_wild_posting`)

---

## Core Principle: Radical Factory Realism + Relentless Negotiation

Premier physical manufacturing and guerrilla logistics are expensive and unforgiving — **never fabricate lowball prices or fake timelines**. Instead:

1. **Know exactly what it takes upfront** (CNC fixtures, anti-metal NFC ferrite layers, bright-stock beverage co-packer rules, FDA nutrition panels, municipal wild-posting permits, multi-vendor 3PL kitting sync, and rush air freight).
2. **Drive real cost down through blind multi-vendor RFQs** (solicit 3–5 competing vetted suppliers, push tooling waivers above volume breaks, lock golden pre-production sample sign-off before balance release).
3. **Close the attribution loop** by encoding every keychain, can, coffee pouch, swag card, or poster with a tracked `https://mcpmails.com/p/<slug>` QR/NFC link so every tap or scan triggers real-time email follow-ups.

---

## Step-by-Step Negotiation Agent Workflow

### Step 1: Run Realistic Engineering Feasibility (`physical_quote_bespoke`)
Always start by calling `physical_quote_bespoke` (or `POST https://mcpmails.com/api/physical/bespoke/quote`) with:
- `artifactId` (one of the 8 archetypes above)
- `quantity`
- `craftTier`: `studio` | `premier` | `ultra_luxury`
- `deliveryMode`: `bulk_hq` | `kitted_individual` | `guerrilla_drop`
- `includeQrNfc`: `true` (recommended for live attribution)
- `rush`: `true` if deadline requires expedited overtime & air freight

Present the honest breakdown clearly:
- **Landed total range** + **per-unit landed cost**
- **MOQ reality check** & any `realityWarnings`
- **Hard operational/compliance gates** (`requirements`)
- **Negotiation levers** (`negotiationLevers`) & **5-phase timeline**

### Step 2: Create a Persisted Negotiation Dossier (`physical_create_bespoke_project`)
Once the user confirms scope, call `physical_create_bespoke_project` with `brandName`, `contactEmail`, `quantity`, `craftTier`, `deliveryMode`, `targetCities`, `targetDeadline`, `qrLandingSlug`, and detailed `specNotes` (and optionally `createRetainerCheckout: true`).

This persists a `bsp_...` project in MCPMails and generates:
- A factory-ready **Tech Pack** (`techPack.specSummary` + `complianceAndEngineeringGates`)
- A ready-to-send **Blind Multi-Vendor RFQ Email Draft** (`techPack.rfqEmailDraft`)
- A Stripe checkout link for the optional sourcing retainer. Confirm the amount and obtain approval before payment.

### Step 3: Run Blind Multi-Vendor RFQ Outreach via MCPMails Email
Using MCPMails' warmed custom-domain mailboxes (`send_direct_email` / `draft_reply`), dispatch the blind RFQ to 3–5 vetted manufacturers, co-packers, or local guerrilla operators. Never disclose one supplier's identity to another.

### Step 4: Log Every Real Vendor Bid & Execute BAFO Counter-Offers (`physical_log_bespoke_quote`)
As suppliers reply with genuine numbers, call `physical_log_bespoke_quote` for each quote (`vendorName`, `roundNumber`, `unitPriceCents`, `toolingCents`, `packagingCents`, `freightCents`, `moq`, `sampleDays`, `productionDays`, `terms`).

MCPMails automatically computes `negotiationAnalysis`:
- Ranks all received bids by true landed cost
- Computes exact multi-bid spread (`spreadCents`) and delta vs engineering benchmark
- Generates a tailored **Best-and-Final-Offer (`counterOfferScript`)** pushing for unit sharpening, 50%–100% tooling reduction/waiver, and 30/70 golden-sample-gated terms

### Step 5: Golden Sample Gate, Tracking & Live QR/NFC Attribution
- Never release full production balance without photo/video or physical golden sample approval (and live NFC/QR tap test!).
- Check each recipient address with `physical_verify_address`. Free checks cover U.S. address format only. Signed-in physical mail subscribers get 25 deliverability checks per calendar month, then format checks only.
- Pair every drop with `physical_create_qr_landing` (`/p/<slug>`) and poll `physical_list_qr_scans` (`status="ready_for_email"`) so every VIP tap or street scan fires an immediate plain-text follow-up.
