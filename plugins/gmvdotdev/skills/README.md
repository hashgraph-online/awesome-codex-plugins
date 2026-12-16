# GMV Open Agent Skills

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://github.com/gmvdotdev/skills/blob/main/LICENSE)
[![Active Skills](https://img.shields.io/badge/Active_Skills-44-10B981.svg)](https://gmv.dev/skills)
[![Offline $0 Skills](https://img.shields.io/badge/Offline_%240-27_Skills-635BFF.svg)](#skill-catalog-44-active-mit-skills)
[![GMV MCP](https://img.shields.io/badge/MCP-mcp.gmv.dev-111827.svg)](https://gmv.dev/mcp)

**44 production-tested, MIT-licensed ecommerce Agent Skills** built and maintained by **[gmv.dev](https://gmv.dev/skills)** — covering store analytics, paid media ROAS audits, Shopify Liquid UI, lifecycle email, catalog SEO & Shopping feeds, ops/compliance, static ad creatives, Amazon A+ modules, studio product photography, and vertical promo video reels.

Every skill is standalone, strictly read-only on live store data (zero mutation calls), and bundles a Node.js executable, de-identified sample assets, host setup docs, and an automated evaluation contract.

[Browse Visual Gallery on gmv.dev/skills](https://gmv.dev/skills) · [Connect Free Read-Only MCP (`mcp.gmv.dev`)](https://gmv.dev/mcp) · [Unified Data Schema](UNIFIED-SCHEMA.md) · [Validator](validate-skills.mjs)

---

## Quickstart

Install the full suite or pick a single skill with the [Skills CLI](https://skills.sh) (Node.js 20+):

```bash
# Install all active skills interactively
npx skills add gmvdotdev/skills

# Or install a single skill by slug
npx skills add gmvdotdev/skills --skill sales-profit-health-audit
```

**Compatible hosts:** Claude Code · Cursor · Codex CLI · Gemini CLI · OpenClaw · Shopify Sidekick *(Prompt Edition on 15 Store Ops skills — see [below](#shopify-sidekick-prompt-edition))*.

> **Looking to research ecommerce tools & pricing inside your assistant?** Pair these skills with the free, zero-auth **[GMV Directory MCP](https://gmv.dev/mcp)** (`https://mcp.gmv.dev`, Streamable HTTP, 5 read-only tools, TDQS Grade A on [Glama](https://glama.ai/mcp/connectors/dev.gmv.mcp/gmv-mcp)):
>
> ```bash
> claude mcp add --transport http --scope user gmv https://mcp.gmv.dev
> ```

---

## At a Glance

| Track | Category | Active Skills | Cost / Execution Mode |
| --- | --- | :---: | --- |
| **Store Ops** (`17`) | [Data & Analytics](#data--analytics-4) | 4 | Offline `$0` (Node.js) · 4 Sidekick Prompt Edition |
| | [Storefront UI](#storefront-ui-5) | 5 | Offline `$0` (Node.js) · 5 Sidekick Prompt Edition |
| | [Lifecycle Email](#lifecycle-email-2) | 2 | Offline `$0` (Node.js) · 2 Sidekick Prompt Edition |
| | [SEO & Catalog Feeds](#seo--catalog-feeds-4) | 4 | Offline `$0` (Node.js) · 3 Sidekick Prompt Edition |
| | [Ops & Compliance](#ops--compliance-2) | 2 | Offline `$0` (Node.js) · 1 Sidekick Prompt Edition |
| **Visual Skills Store** (`27`) | [Ad Creative](#ad-creative-7) | 7 | Offline `$0` local render (Playwright HTML → PNG/WebP) |
| | [Listing & Amazon A+](#listing--amazon-a-2) | 2 | Offline `$0` local render (Playwright HTML → PNG/WebP) |
| | [Product Studio Photography](#product-studio-photography-7) | 7 | 1 Offline `$0` + 6 BYOK Image API (`--dry-run` preview) |
| | [Promo Video Reels](#promo-video-reels-11) | 11 | 11 BYOK Video API (offline preview + `--clip` mode) |
| **Total Active** | **All 9 categories** | **44** | **27 Offline `$0` · 6 BYOK Image · 11 BYOK Video** |

*Platform shorthand used below: **All 5** = Shopify, Amazon, Etsy, TikTok Shop, WooCommerce.*

---

## Skill Catalog (44 Active MIT Skills)

### Store Ops (17 Skills)

Deterministic local Node.js runners for store audits, paid media ROAS analysis, Liquid storefront sections, lifecycle flows, catalog SEO, feeds, and support/dispute ops. All 17 run **100% offline with zero API calls (`$0`)** and preserve original inputs.

#### Data & Analytics (4)

| Skill | Slug / Install Command | Cost / Mode | Platforms | Key Outputs | Live Page |
| --- | --- | --- | --- | --- | --- |
| [Sales & Profit Health Audit](sales-profit-health-audit/SKILL.md) | `sales-profit-health-audit`<br>`npx skills add gmvdotdev/skills --skill sales-profit-health-audit` | Offline `$0` · Local Agent + Sidekick Prompt Edition | All 5 | Weekly net sales, refunds & gross margin dashboard (`dashboard.html`), SKU exceptions & structured `report.json` | [gmv.dev/tools/sales-profit-health-audit](https://gmv.dev/tools/sales-profit-health-audit) |
| [Inventory ABC & Reorder Planner](inventory-abc-reorder-planner/SKILL.md) | `inventory-abc-reorder-planner`<br>`npx skills add gmvdotdev/skills --skill inventory-abc-reorder-planner` | Offline `$0` · Local Agent + Sidekick Prompt Edition | All 5 | ABC classification dashboard (`dashboard.html`), stockout watchlist, `reorder-plan.csv`, `report.json` | [gmv.dev/tools/inventory-abc-reorder-planner](https://gmv.dev/tools/inventory-abc-reorder-planner) |
| [Meta, Google & TikTok Ads ROAS Audit](meta-google-ads-roas-audit/SKILL.md) | `meta-google-ads-roas-audit`<br>`npx skills add gmvdotdev/skills --skill meta-google-ads-roas-audit` | Offline `$0` · Local Agent + Sidekick Prompt Edition | All 5 | Cross-channel MER/ROAS & creative fatigue dashboard (`dashboard.html`), Pause/Refresh/Scale `budget-reallocation.csv`, `report.json` | [gmv.dev/tools/meta-google-ads-roas-audit](https://gmv.dev/tools/meta-google-ads-roas-audit) |
| [GA4 Purchase and UTM Audit](ecommerce-analytics-ga4-utm-audit/SKILL.md) | `ecommerce-analytics-ga4-utm-audit`<br>`npx skills add gmvdotdev/skills --skill ecommerce-analytics-ga4-utm-audit` | Offline `$0` · Local Agent + Sidekick Prompt Edition | GA4, Shopify | GA4 purchase reconciliation, UTM and consent checks (`analytics-audit.json`, `tracking-fix-backlog.csv`, `dashboard.html`) | [gmv.dev/tools/ecommerce-analytics-ga4-utm-audit](https://gmv.dev/tools/ecommerce-analytics-ga4-utm-audit) |

#### Storefront UI (5)

| Skill | Slug / Install Command | Cost / Mode | Platforms | Key Outputs | Live Page |
| --- | --- | --- | --- | --- | --- |
| [PDP Bundle & Cross-Sell Builder](pdp-bundle-cross-sell-builder/SKILL.md) | `pdp-bundle-cross-sell-builder`<br>`npx skills add gmvdotdev/skills --skill pdp-bundle-cross-sell-builder` | Offline `$0` · Local Agent + Sidekick Prompt Edition | Shopify, WooCommerce | Shopify OS 2.0 section (`bundle-cross-sell.liquid`), `bundle-pricing.json`, interactive `preview.html` | [gmv.dev/tools/pdp-bundle-cross-sell-builder](https://gmv.dev/tools/pdp-bundle-cross-sell-builder) |
| [Checkout Trust & Urgency Kit](checkout-trust-urgency-kit/SKILL.md) | `checkout-trust-urgency-kit`<br>`npx skills add gmvdotdev/skills --skill checkout-trust-urgency-kit` | Offline `$0` · Local Agent + Sidekick Prompt Edition | Shopify, WooCommerce | Liquid trust strip (`trust-urgency-strip.liquid`), free-shipping progress & dispatch clock (`shipping-policy.json`, `preview.html`) | [gmv.dev/tools/checkout-trust-urgency-kit](https://gmv.dev/tools/checkout-trust-urgency-kit) |
| [Shopify Storefront Motion Kit](shopify-storefront-motion-kit/SKILL.md) | `shopify-storefront-motion-kit`<br>`npx skills add gmvdotdev/skills --skill shopify-storefront-motion-kit` | Offline `$0` · Local Agent + Sidekick Prompt Edition | Shopify | Shipping progress, hover cards and reduced-motion checks (`gmv-storefront-motion.liquid`, `motion-audit.json`, `preview.html`) | [gmv.dev/tools/shopify-storefront-motion-kit](https://gmv.dev/tools/shopify-storefront-motion-kit) |
| [Shopify MCP Storefront Audit](shopify-mcp-storefront-audit/SKILL.md) | `shopify-mcp-storefront-audit`<br>`npx skills add gmvdotdev/skills --skill shopify-mcp-storefront-audit` | Offline `$0` · Local Agent + Sidekick Prompt Edition | Shopify | Product discovery and policy scorecard with ranked fixes (`mcp-readiness-report.json`, `agent-fix-backlog.csv`, `dashboard.html`) | [gmv.dev/tools/shopify-mcp-storefront-audit](https://gmv.dev/tools/shopify-mcp-storefront-audit) |
| [Product Page Conversion Teardown](pdp-cro-conversion-teardown/SKILL.md) | `pdp-cro-conversion-teardown`<br>`npx skills add gmvdotdev/skills --skill pdp-cro-conversion-teardown` | Offline `$0` · Local Agent + Sidekick Prompt Edition | Shopify, WooCommerce | Conversion scorecard and A/B test duration estimates (`cro-teardown.json`, `ab-test-roadmap.csv`, `dashboard.html`) | [gmv.dev/tools/pdp-cro-conversion-teardown](https://gmv.dev/tools/pdp-cro-conversion-teardown) |

#### Lifecycle Email (2)

| Skill | Slug / Install Command | Cost / Mode | Platforms | Key Outputs | Live Page |
| --- | --- | --- | --- | --- | --- |
| [Abandoned Cart Lifecycle Kit](abandoned-cart-lifecycle-kit/SKILL.md) | `abandoned-cart-lifecycle-kit`<br>`npx skills add gmvdotdev/skills --skill abandoned-cart-lifecycle-kit` | Offline `$0` · Local Agent + Sidekick Prompt Edition | All 5 | 3-touch `flow-blueprint.json`, 6 responsive Shopify Messaging & Klaviyo HTML email templates, `preview.html` | [gmv.dev/tools/abandoned-cart-lifecycle-kit](https://gmv.dev/tools/abandoned-cart-lifecycle-kit) |
| [VIP & Win-Back RFM Campaign](vip-winback-rfm-campaign/SKILL.md) | `vip-winback-rfm-campaign`<br>`npx skills add gmvdotdev/skills --skill vip-winback-rfm-campaign` | Offline `$0` · Local Agent + Sidekick Prompt Edition | All 5 | RFM scores (`rfm-segments.csv`, `report.json`), consent-filtered Klaviyo & Shopify audience CSVs, 4 HTML email templates, `preview.html` | [gmv.dev/tools/vip-winback-rfm-campaign](https://gmv.dev/tools/vip-winback-rfm-campaign) |

#### SEO & Catalog Feeds (4)

| Skill | Slug / Install Command | Cost / Mode | Platforms | Key Outputs | Live Page |
| --- | --- | --- | --- | --- | --- |
| [Catalog SEO & Rich Snippets Audit](catalog-seo-rich-snippets-audit/SKILL.md) | `catalog-seo-rich-snippets-audit`<br>`npx skills add gmvdotdev/skills --skill catalog-seo-rich-snippets-audit` | Offline `$0` · Local Agent + Sidekick Prompt Edition | All 5 | 8-check SEO audit (`report.html`, `report.json`), `seo-fixes.csv`, factual `product-schema.jsonld` | [gmv.dev/tools/catalog-seo-rich-snippets-audit](https://gmv.dev/tools/catalog-seo-rich-snippets-audit) |
| [Google & Meta Shopping Feed QA](google-meta-shopping-feed-qa/SKILL.md) | `google-meta-shopping-feed-qa`<br>`npx skills add gmvdotdev/skills --skill google-meta-shopping-feed-qa` | Offline `$0` · Local Agent only | All 5 | Rejection-risk report (`report.html`, `report.json`), normalized Google (`cleaned-feed.tsv`) & Meta (`cleaned-meta-feed.tsv`) review drafts | [gmv.dev/tools/google-meta-shopping-feed-qa](https://gmv.dev/tools/google-meta-shopping-feed-qa) |
| [Amazon Listing SEO and Compliance Kit](amazon-listing-seo-compliance-kit/SKILL.md) | `amazon-listing-seo-compliance-kit`<br>`npx skills add gmvdotdev/skills --skill amazon-listing-seo-compliance-kit` | Offline `$0` · Local Agent + Sidekick Prompt Edition | Amazon | Title, bullet and claim checks with byte-counted search terms (`listing-audit.json`, `backend-keywords-rewrite.csv`, `dashboard.html`) | [gmv.dev/tools/amazon-listing-seo-compliance-kit](https://gmv.dev/tools/amazon-listing-seo-compliance-kit) |
| [Ecommerce Schema and JSON-LD Audit](ecommerce-schema-jsonld-audit/SKILL.md) | `ecommerce-schema-jsonld-audit`<br>`npx skills add gmvdotdev/skills --skill ecommerce-schema-jsonld-audit` | Offline `$0` · Local Agent + Sidekick Prompt Edition | Shopify, saved product pages | Product and offer checks with draft JSON-LD patches (`schema-audit.json`, `schema-patches.json`, `schema-fix-backlog.csv`, `dashboard.html`) | [gmv.dev/tools/ecommerce-schema-jsonld-audit](https://gmv.dev/tools/ecommerce-schema-jsonld-audit) |

#### Ops & Compliance (2)

| Skill | Slug / Install Command | Cost / Mode | Platforms | Key Outputs | Live Page |
| --- | --- | --- | --- | --- | --- |
| [WISMO & Returns Support Playbook](wismo-returns-support-playbook/SKILL.md) | `wismo-returns-support-playbook`<br>`npx skills add gmvdotdev/skills --skill wismo-returns-support-playbook` | Offline `$0` · Local Agent + Sidekick Prompt Edition | All 5 | Ticket root-cause report (`report.html`, `report.json`) and reusable Gorgias/Zendesk `support-macros.json` | [gmv.dev/tools/wismo-returns-support-playbook](https://gmv.dev/tools/wismo-returns-support-playbook) |
| [Chargeback & Fraud Evidence Kit](chargeback-fraud-evidence-kit/SKILL.md) | `chargeback-fraud-evidence-kit`<br>`npx skills add gmvdotdev/skills --skill chargeback-fraud-evidence-kit` | Offline `$0` · Local Agent only | All 5 | Visa/Mastercard reason-code `evidence-checklist.json` and printable `dispute-dossier.html` for Stripe/Shopify Payments review | [gmv.dev/tools/chargeback-fraud-evidence-kit](https://gmv.dev/tools/chargeback-fraud-evidence-kit) |

---

### Visual Skills Store (27 Skills)

Creative automation built around **real product pixel preservation** (`label-fidelity`), automated `layout-guard` overflow/collision checks, and TikTok 9:16 safe-zone verification.

#### Ad Creative (7)

All 7 static ad creative skills run **100% locally with `$0` API fees**, outputting HTML templates plus layout-guard verified **2x retina PNG & WebP** across `1:1` (`1080×1080`), `4:5` (`1080×1350`), and `9:16` (`1080×1920`, TikTok/Reels safe zone).

| Skill | Slug / Install Command | Cost / Mode | Platforms | Key Outputs | Live Page |
| --- | --- | --- | --- | --- | --- |
| [Meta Us vs Them Ad Kit](meta-us-vs-them-ad-kit/SKILL.md) | `meta-us-vs-them-ad-kit`<br>`npx skills add gmvdotdev/skills --skill meta-us-vs-them-ad-kit` | Offline `$0` (local render) | All 5 | Side-by-side comparison ads in `1:1`, `4:5`, `9:16` (HTML + 2x PNG/WebP), contact shadows & OKLab theming | [gmv.dev/tools/meta-us-vs-them-ad-kit](https://gmv.dev/tools/meta-us-vs-them-ad-kit) |
| [Product Anatomy Callout Ad](product-anatomy-callout-ad/SKILL.md) | `product-anatomy-callout-ad`<br>`npx skills add gmvdotdev/skills --skill product-anatomy-callout-ad` | Offline `$0` (local render) | All 5 | 4-point SVG pointer callout & ingredient badge ads in `1:1`, `4:5`, `9:16` (HTML + 2x PNG/WebP) | [gmv.dev/tools/product-anatomy-callout-ad](https://gmv.dev/tools/product-anatomy-callout-ad) |
| [Notes App Native Hook Ad](notes-app-native-hook-ad/SKILL.md) | `notes-app-native-hook-ad`<br>`npx skills add gmvdotdev/skills --skill notes-app-native-hook-ad` | Offline `$0` (local render) | All 5 | iOS Notes–style native checklist ads with product cutout overlay in `1:1`, `4:5`, `9:16` (HTML + 2x PNG/WebP) | [gmv.dev/tools/notes-app-native-hook-ad](https://gmv.dev/tools/notes-app-native-hook-ad) |
| [Five-Star Social Proof Ad](five-star-social-proof-ad/SKILL.md) | `five-star-social-proof-ad`<br>`npx skills add gmvdotdev/skills --skill five-star-social-proof-ad` | Offline `$0` (local render) | All 5 | Dark obsidian 5-star review quote & offer capsule ads in `1:1`, `4:5`, `9:16` (HTML + 2x PNG/WebP) | [gmv.dev/tools/five-star-social-proof-ad](https://gmv.dev/tools/five-star-social-proof-ad) |
| [Unhinged Review Viral Ad](unhinged-review-viral-ad/SKILL.md) | `unhinged-review-viral-ad`<br>`npx skills add gmvdotdev/skills --skill unhinged-review-viral-ad` | Offline `$0` (local render) | All 5 | High-contrast Swiss editorial 1-star plot-twist review ads in `1:1`, `4:5`, `9:16` (HTML + 2x PNG/WebP) | [gmv.dev/tools/unhinged-review-viral-ad](https://gmv.dev/tools/unhinged-review-viral-ad) |
| [Clinical Ingredient & 3-Reasons-Why Ad](clinical-ingredient-carousel-ad/SKILL.md) | `clinical-ingredient-carousel-ad`<br>`npx skills add gmvdotdev/skills --skill clinical-ingredient-carousel-ad` | Offline `$0` (local render) | All 5 | Lab-grade 3 active-ingredient proof cards, concentration badge & dermatologist proof bar in `1:1`, `4:5`, `9:16` (HTML + 2x PNG/WebP) | [gmv.dev/tools/clinical-ingredient-carousel-ad](https://gmv.dev/tools/clinical-ingredient-carousel-ad) |
| [New Year 30-Day Routine Tracker Ad](new-year-routine-tracker-ad/SKILL.md) | `new-year-routine-tracker-ad`<br>`npx skills add gmvdotdev/skills --skill new-year-routine-tracker-ad` | Offline `$0` (local render) | All 5 | Day 1, 14 and 30 milestone cards in `1:1`, `4:5`, `9:16` plus a cover (HTML, PNG and WebP) | [gmv.dev/tools/new-year-routine-tracker-ad](https://gmv.dev/tools/new-year-routine-tracker-ad) |

#### Listing & Amazon A+ (2)

Pixel-exact marketplace modules rendered **100% locally (`$0`)** with automated `layout-guard` checks.

| Skill | Slug / Install Command | Cost / Mode | Platforms | Key Outputs | Live Page |
| --- | --- | --- | --- | --- | --- |
| [Amazon A+ Comparison Kit](amazon-aplus-comparison-kit/SKILL.md) | `amazon-aplus-comparison-kit`<br>`npx skills add gmvdotdev/skills --skill amazon-aplus-comparison-kit` | Offline `$0` (local render) | Amazon, Shopify, WooCommerce | Brand comparison matrix banners: Amazon A+ Standard (`970×600`) & Premium (`1464×600`) HTML + 2x PNG/WebP | [gmv.dev/tools/amazon-aplus-comparison-kit](https://gmv.dev/tools/amazon-aplus-comparison-kit) |
| [PDP Spec & Dimension Card](pdp-spec-dimension-card/SKILL.md) | `pdp-spec-dimension-card`<br>`npx skills add gmvdotdev/skills --skill pdp-spec-dimension-card` | Offline `$0` (local render) | Amazon, Shopify, WooCommerce, Etsy | SVG dimension diagrams, parameter grids & in-the-box checklists: PDP `1:1` (`1080×1080` 2x) & Amazon A+ (`970×600`) | [gmv.dev/tools/pdp-spec-dimension-card](https://gmv.dev/tools/pdp-spec-dimension-card) |

#### Product Studio Photography (7)

`clean-packshot-shadow-kit` runs **100% offline (`$0`)**. The other 6 studio staging skills use **BYOK Image APIs** (`GEMINI_API_KEY`, `OPENAI_API_KEY`, or `FAL_KEY`) with idempotent SHA-256 receipts (`byok-receipt.json`) and also support **`$0` offline deterministic preview / `--dry-run` `prompt-pack.json`** for use in chat assistants' native image tools.

| Skill | Slug / Install Command | Cost / Mode | Platforms | Key Outputs | Live Page |
| --- | --- | --- | --- | --- | --- |
| [Clean White-Background Product Photo](clean-packshot-shadow-kit/SKILL.md) | `clean-packshot-shadow-kit`<br>`npx skills add gmvdotdev/skills --skill clean-packshot-shadow-kit` | Offline `$0` (local render) | All 5 | Pure `#FFFFFF` packshots with 85% occupancy & contact shadows: Amazon Main `1:1` (`2000×2000`) & Shopify PDP `4:5` (`1080×1350`) | [gmv.dev/tools/clean-packshot-shadow-kit](https://gmv.dev/tools/clean-packshot-shadow-kit) |
| [Marble Sunlight Studio Shot](marble-sunlight-studio-shot/SKILL.md) | `marble-sunlight-studio-shot`<br>`npx skills add gmvdotdev/skills --skill marble-sunlight-studio-shot` | BYOK Image API (Gemini / OpenAI / FAL) + offline preview | All 5 | Roman travertine 3800K venetian-blind sunlight shots in `1:1` (`1080×1080`) & `4:5` (`1080×1350`) + `prompt-pack.json` | [gmv.dev/tools/marble-sunlight-studio-shot](https://gmv.dev/tools/marble-sunlight-studio-shot) |
| [Dark Obsidian Luxury Shot](dark-obsidian-luxury-shot/SKILL.md) | `dark-obsidian-luxury-shot`<br>`npx skills add gmvdotdev/skills --skill dark-obsidian-luxury-shot` | BYOK Image API (Gemini / OpenAI / FAL) + offline preview | All 5 | Black obsidian & volcanic basalt rim-lit luxury shots in `1:1` (`1080×1080`) & `4:5` (`1080×1350`) + `prompt-pack.json` | [gmv.dev/tools/dark-obsidian-luxury-shot](https://gmv.dev/tools/dark-obsidian-luxury-shot) |
| [Minimal Bathroom Skincare Shot](minimal-bathroom-skincare-shot/SKILL.md) | `minimal-bathroom-skincare-shot`<br>`npx skills add gmvdotdev/skills --skill minimal-bathroom-skincare-shot` | BYOK Image API (Gemini / OpenAI / FAL) + offline preview | All 5 | Nordic microcement vanity 5400K daylight shots in `1:1` (`1080×1080`) & `4:5` (`1080×1350`) + `prompt-pack.json` | [gmv.dev/tools/minimal-bathroom-skincare-shot](https://gmv.dev/tools/minimal-bathroom-skincare-shot) |
| [Water Ripple Fresh Shot](water-ripple-fresh-shot/SKILL.md) | `water-ripple-fresh-shot`<br>`npx skills add gmvdotdev/skills --skill water-ripple-fresh-shot` | BYOK Image API (Gemini / OpenAI / FAL) + offline preview | All 5 | Sunlit water-ripple caustics & condensation shots in `1:1` (`1080×1080`) & `4:5` (`1080×1350`) + `prompt-pack.json` | [gmv.dev/tools/water-ripple-fresh-shot](https://gmv.dev/tools/water-ripple-fresh-shot) |
| [Sensory Texture Studio Shot](sensory-texture-studio-shot/SKILL.md) | `sensory-texture-studio-shot`<br>`npx skills add gmvdotdev/skills --skill sensory-texture-studio-shot` | BYOK Image API (Gemini / OpenAI / FAL) + offline preview | All 5 | Sculpted cream smears on sunlit travertine in `1:1` (`1080×1080`) & `4:5` (`1080×1350`) + `prompt-pack.json` | [gmv.dev/tools/sensory-texture-studio-shot](https://gmv.dev/tools/sensory-texture-studio-shot) |
| [Brutalist Concrete Studio Shot](brutalist-concrete-studio-shot/SKILL.md) | `brutalist-concrete-studio-shot`<br>`npx skills add gmvdotdev/skills --skill brutalist-concrete-studio-shot` | BYOK Image API (Gemini / OpenAI / FAL) + offline preview | All 5 | Raw architectural concrete plinth with diagonal window shadows in `1:1` (`1080×1080`) & `4:5` (`1080×1350`) + `prompt-pack.json` | [gmv.dev/tools/brutalist-concrete-studio-shot](https://gmv.dev/tools/brutalist-concrete-studio-shot) |

#### Promo Video Reels (11)

Image-to-video skills using **BYOK Video APIs** (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `FAL_KEY`, `HEYGEN_API_KEY`, or an optional custom `openai-compatible` endpoint via `VIDEO_API_KEY` + `VIDEO_API_BASE_URL`) to turn a single product photo into a **10-second vertical `9:16` (`720×1280`, 24 fps) MP4** with stereo AAC audio, `16:10` `cover.webp`, `poster.webp`, `storyboard.json`, and `prompt-pack.json`. Also supports offline sample preview and packaging your own raw phone clip via `--clip`.

| Skill | Slug / Install Command | Cost / Mode | Platforms | Key Outputs | Live Page |
| --- | --- | --- | --- | --- | --- |
| [UGC Talking-Head Pitch Video](ugc-talking-head-pitch-video/SKILL.md) | `ugc-talking-head-pitch-video`<br>`npx skills add gmvdotdev/skills --skill ugc-talking-head-pitch-video` | BYOK Video API (offline preview + `--clip`) | All 5 | 10s `9:16` `720×1280` creator pitch MP4 (`master.mp4`, `hover.mp4`) with voice audio & captions, `cover.webp`, `poster.webp`, `storyboard.json` | [gmv.dev/tools/ugc-talking-head-pitch-video](https://gmv.dev/tools/ugc-talking-head-pitch-video) |
| [Emotional Gift Unboxing Video](emotional-gift-unboxing-video/SKILL.md) | `emotional-gift-unboxing-video`<br>`npx skills add gmvdotdev/skills --skill emotional-gift-unboxing-video` | BYOK Video API (offline preview + `--clip`) | All 5 | 10s `9:16` `720×1280` candlelight gift-unboxing story MP4 with stereo audio, `cover.webp`, `poster.webp`, `storyboard.json` | [gmv.dev/tools/emotional-gift-unboxing-video](https://gmv.dev/tools/emotional-gift-unboxing-video) |
| [Fake Podcast Hook Video](fake-podcast-hook-video/SKILL.md) | `fake-podcast-hook-video`<br>`npx skills add gmvdotdev/skills --skill fake-podcast-hook-video` | BYOK Video API (offline preview + `--clip`) | All 5 | 10s `9:16` `720×1280` two-host podcast banter clip MP4 with product reveal & audio, `cover.webp`, `poster.webp`, `storyboard.json` | [gmv.dev/tools/fake-podcast-hook-video](https://gmv.dev/tools/fake-podcast-hook-video) |
| [ASMR Sensory Unboxing Video](asmr-sensory-unboxing-video/SKILL.md) | `asmr-sensory-unboxing-video`<br>`npx skills add gmvdotdev/skills --skill asmr-sensory-unboxing-video` | BYOK Video API (offline preview + `--clip`) | All 5 | 10s `9:16` `720×1280` ASMR unboxing & macro texture MP4 with stereo foley audio, `cover.webp`, `poster.webp`, `storyboard.json` | [gmv.dev/tools/asmr-sensory-unboxing-video](https://gmv.dev/tools/asmr-sensory-unboxing-video) |
| [Before & After UGC Split Video](before-after-ugc-split-video/SKILL.md) | `before-after-ugc-split-video`<br>`npx skills add gmvdotdev/skills --skill before-after-ugc-split-video` | BYOK Video API (offline preview + `--clip`) | All 5 | 10s `9:16` `720×1280` before-to-after UGC transformation MP4 with stereo voice audio & captions, `cover.webp`, `poster.webp`, `storyboard.json` | [gmv.dev/tools/before-after-ugc-split-video](https://gmv.dev/tools/before-after-ugc-split-video) |
| [Founder Story Hook Video](founder-story-hook-video/SKILL.md) | `founder-story-hook-video`<br>`npx skills add gmvdotdev/skills --skill founder-story-hook-video` | BYOK Video API (offline preview + `--clip`) | All 5 | 10s `9:16` `720×1280` sunlit workshop founder origin-story MP4 with stereo voiceover & captions, `cover.webp`, `poster.webp`, `storyboard.json` | [gmv.dev/tools/founder-story-hook-video](https://gmv.dev/tools/founder-story-hook-video) |
| [AI Creator Reaction Hook Video](ai-creator-reaction-hook-video/SKILL.md) | `ai-creator-reaction-hook-video`<br>`npx skills add gmvdotdev/skills --skill ai-creator-reaction-hook-video` | BYOK Image + Video API (offline preview + `--clip` / `--sheet`) | All 5 | Reusable 6-panel `character-sheet.png`, 5s selfie reaction hook (`reaction-hook-5s.mp4`) & 10s stitched `9:16` `720×1280` DTC ad (`full-ad-10s.mp4`, `hover.mp4`) with stereo audio, captions & `cost-receipt.json` | [gmv.dev/tools/ai-creator-reaction-hook-video](https://gmv.dev/tools/ai-creator-reaction-hook-video) |
| [Kinetic Product Launch Motion Video](kinetic-product-launch-motion/SKILL.md) | `kinetic-product-launch-motion`<br>`npx skills add gmvdotdev/skills --skill kinetic-product-launch-motion` | BYOK Video API (offline preview + `--clip`) | All 5 | Four timed feature and launch price overlays in a 10s `9:16` MP4 with `captions.srt`, `cover.webp` and `storyboard.json` | [gmv.dev/tools/kinetic-product-launch-motion](https://gmv.dev/tools/kinetic-product-launch-motion) |
| [Flash-Sale and Price-Drop Motion Video](kinetic-price-drop-motion/SKILL.md) | `kinetic-price-drop-motion`<br>`npx skills add gmvdotdev/skills --skill kinetic-price-drop-motion` | BYOK Video API (offline preview + `--clip`) | All 5 | Sale price, shipping offer, deadline and promo code cards in a 10s `9:16` MP4 with `captions.srt`, `cover.webp` and `storyboard.json` | [gmv.dev/tools/kinetic-price-drop-motion](https://gmv.dev/tools/kinetic-price-drop-motion) |
| [First Impression Unboxing Video](unboxing-first-impression-video/SKILL.md) | `unboxing-first-impression-video`<br>`npx skills add gmvdotdev/skills --skill unboxing-first-impression-video` | BYOK Video API (offline preview + `--clip`) | All 5 | Parcel opening, first reaction and close-up product reveal in a 10s `9:16` MP4 with `captions.srt`, `cover.webp` and `storyboard.json` | [gmv.dev/tools/unboxing-first-impression-video](https://gmv.dev/tools/unboxing-first-impression-video) |
| [Problem, Agitate, Solve Video Ad](problem-agitate-solve-video/SKILL.md) | `problem-agitate-solve-video`<br>`npx skills add gmvdotdev/skills --skill problem-agitate-solve-video` | BYOK Video API (offline preview + `--clip`) | All 5 | Four scenes from shopper problem to product reveal and offer in a 10s `9:16` MP4 with `captions.srt`, `cover.webp` and `storyboard.json` | [gmv.dev/tools/problem-agitate-solve-video](https://gmv.dev/tools/problem-agitate-solve-video) |

---

## How to Run Skills

### 1. Store Ops Skills (`scripts/run.mjs`)

- **Path A · Connected plugin or MCP (read-only):** In Claude Code, Cursor, Codex CLI, or Gemini CLI, start from an already-authenticated read-only Shopify (or Stripe, Klaviyo, Gorgias, Zendesk) connector. Your agent maps live records to the [Unified E-Commerce Data Schema](UNIFIED-SCHEMA.md) (or the skill's `references/` input contract), writes a private temporary CSV/JSON locally, and runs `node scripts/run.mjs --input <temp-file> --out ./out`. Never hard-code API keys or passwords inside skill files.
- **Path B · Local CSV/JSON export or bundled sample:** For Amazon, Etsy, TikTok Shop, WooCommerce, or manual Shopify exports, run directly against a local export or the included de-identified sample:

  ```bash
  node scripts/run.mjs --input assets/sample-orders.csv --out ./sales-audit
  ```

### 2. Visual Skills (`scripts/create.mjs`)

- **Static Ads, Amazon A+ & Clean Packshot (`$0` local):** Pass your transparent product PNG via `--media product=/path/to/product.png` and render 2x retina PNG & WebP with Playwright + `layout-guard` verification. See each skill's `SKILL.md` for slot flags (`--set` / `--data`).
- **BYOK Product Studio Photography:** Set `GEMINI_API_KEY`, `OPENAI_API_KEY`, or `FAL_KEY` in your shell and pass `--provider gemini|openai|fal --reference /path/to/product.png`, or pass `--dry-run` for a `$0` offline studio preview and `prompt-pack.json`.
- **BYOK Promo Video Reels:** Set `GEMINI_API_KEY`, `OPENAI_API_KEY`, `FAL_KEY`, `HEYGEN_API_KEY` (or custom `VIDEO_API_KEY` + `VIDEO_API_BASE_URL`) in your shell and pass `--reference /path/to/product.png`, or package an existing phone clip via `--clip /path/to/raw.mp4` (FFmpeg required for video post-production).

### Shopify Sidekick Prompt Edition

**15 Store Ops skills** include a `references/sidekick-prompt.md` file for use inside Shopify Admin.

- `sales-profit-health-audit` · `inventory-abc-reorder-planner` · `meta-google-ads-roas-audit` · `pdp-bundle-cross-sell-builder` · `checkout-trust-urgency-kit` · `abandoned-cart-lifecycle-kit` · `vip-winback-rfm-campaign` · `catalog-seo-rich-snippets-audit` · `wismo-returns-support-playbook`
- `shopify-storefront-motion-kit` · `shopify-mcp-storefront-audit` · `amazon-listing-seo-compliance-kit` · `pdp-cro-conversion-teardown` · `ecommerce-schema-jsonld-audit` · `ecommerce-analytics-ga4-utm-audit`

Copy the prompt into Shopify Sidekick and replace the `{{placeholder}}` inputs for a read-only response in chat (no local scripts, calculated file export, or browser previews). `google-meta-shopping-feed-qa`, `chargeback-fraud-evidence-kit`, and all 27 Visual Skills require a local agent host.

---

## Security & Validation

Every directory is checked by [`validate-skills.mjs`](validate-skills.mjs) before publication:

- **Zero storefront or remote writes** — blocks Shopify/cart mutations, remote deploys, and HTTP mutation methods in Store Ops skills.
- **Zero destructive filesystem actions or symlinks** — scans all code and config files for unsafe shell/fs primitives.
- **No hardcoded secrets** — blocks tokens, private keys, and shell exfiltration patterns.
- **Strict BYOK allowlists** — Store Ops skills have zero network or `process.env` access; Visual BYOK skills may only call allowlisted tier-1 provider endpoints (`generativelanguage.googleapis.com`, `api.openai.com`, `fal.run`, `queue.fal.run`, `api.heygen.com`) or a user-supplied custom OpenAI-compatible base URL using explicitly allowlisted environment variables inside `scripts/lib/`.
- **Plain-English merchant copy** and `references/third-party-notices.md` license attestation on visual skills.

### Verify the Suite Locally (Monorepo)

```bash
# Security, frontmatter & schema validation
node skills/validate-skills.mjs

# Full deterministic offline evaluation + Chromium render
node scripts/run-skill-eval.mjs --all
node scripts/run-skill-eval.mjs --skill pdp-bundle-cross-sell-builder
```

Offline browser rendering uses Python 3 + `playwright` with Chromium (`python3 -m playwright install chromium`; override the interpreter via `PLAYWRIGHT_PYTHON`). After editing shared runtime helpers (`scripts/skill-runtime.mjs` or `scripts/skill-email.mjs`), run `node scripts/sync-skill-runtime.mjs` so each standalone skill retains its bundled copy.

---

## Deprecated Legacy Skills (4 Archived Directories)

The following **4 legacy V0.5 HTML/CSS motion reel directories** were retired (`status: "archived"` in GMV) and replaced by the original 7 image-to-video BYOK skills in [Promo Video Reels](#promo-video-reels-11). They remain retained locally for historical reference and are **excluded from active `gmvdotdev/skills` sync and the 44-skill count**:

- `product-3d-launch-reel` — Legacy HTML 3D spotlight launch reel *(replaced by V0.6 Promo Video Reels)*
- `ugc-review-wall-video` — Legacy HTML 3D review wall reel *(replaced by `ugc-talking-head-pitch-video`)*
- `flash-drop-countdown-reel` — Legacy HTML flash-sale countdown reel *(replaced by V0.6 Promo Video Reels)*
- `before-after-scan-reel` — Legacy HTML scanline before/after reel *(replaced by V0.6 Promo Video Reels)*

---

## Contributing

Contributions, bug reports, and new read-only ecommerce skills are welcome:

1. **Follow the contract:** Normalize Store Ops inputs against [`UNIFIED-SCHEMA.md`](UNIFIED-SCHEMA.md) and include `license: MIT` in `SKILL.md` YAML frontmatter.
2. **Use de-identified sample data:** Never commit real customer PII, order exports, or API keys.
3. **Keep runs deterministic and safe:** Every skill must pass `node skills/validate-skills.mjs` with zero security violations, include `references/hosts.md` (and `references/third-party-notices.md` for visual skills), and run cleanly against its bundled sample assets.
4. **Open an issue or PR** at [github.com/gmvdotdev/skills](https://github.com/gmvdotdev/skills) — or email `hello@gmv.dev`.

---

## License

All 44 active official skills in this repository are released under the **MIT License**. See each skill's `SKILL.md` frontmatter and `references/third-party-notices.md` (for visual skills) for per-package license notices.
