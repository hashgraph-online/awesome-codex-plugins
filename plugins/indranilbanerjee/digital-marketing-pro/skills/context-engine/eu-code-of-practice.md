# EU Code of Practice on AI-Generated Content — context for marketing teams

**Status as of 27 October 2026 (enforcement live since 2 August 2026):** the European AI Office published the **FINAL Code of Practice on Transparency of AI-Generated Content on 10 June 2026** — ahead of the **2 August 2026** applicability date for **AI Act Article 50 transparency obligations**. The Commission has confirmed the Code as an **"adequate voluntary tool"** for demonstrating Article 50 compliance, and has also adopted its **final Guidelines on Article 50**. The final Code is now the operative reference (superseding the 5 March 2026 second draft). The **initial-signatory window closed 22 July 2026**; late signing remains possible. **Two dates still matter:** generative AI systems placed on the market before 2 August 2026 must add the Article 50(2) machine-readable marking by **2 December 2026**, and AI-generated text on a matter of public interest that was generated before 2 August 2026 but is **published on or after** it must be labelled (output published earlier needs no retroactive label). Source: Commission guidelines C(2026) 5054 (20 July 2026), para 154; [AI Act Service Desk timeline](https://ai-act-service-desk.ec.europa.eu/en/ai-act/timeline/timeline-implementation-eu-ai-act). (Re-verify this status line at each release.)

Sources: [Code of Practice on Transparency of AI-Generated Content — official page](https://digital-strategy.ec.europa.eu/en/policies/code-practice-ai-generated-content) · [final Code PDF](https://ec.europa.eu/newsroom/dae/redirection/document/129555) (10 June 2026).

This document is the canonical reference for any DMP skill that produces, validates, or distributes AI-generated marketing content into EU markets.

### July 2026 verification notes (re-check before each release)

- **Final EU Code of Practice** — ✅ PUBLISHED 10 June 2026. Citations in this doc now point at the final text. The **initial-signatory window closed 22 July 2026** (late signing remains possible); one time-sensitive obligation remains: Article 50 obligations **apply from 2 August 2026**.
- **Standardized EU disclosure icons** — ✅ published: three icons (Basic / Fully AI-Generated / Partially AI-Modified), optional to use but labelling itself is mandatory; label visible at first exposure and when reshared or downloaded. Details and source below under "The official EU icons" (Commission page updated 13 Oct 2026).
- **FTC rules on endorsements and reviews**: the Endorsement Guides (16 CFR Part 255, revised 2023) and the Consumer Reviews and Testimonials Rule (16 CFR Part 465, in force 2024-10-21), which bans fake reviews and testimonials, AI-generated ones included; the FTC's Q&A says an AI avatar can still be a testimonial and can deceive ([FTC Q&A](https://www.ftc.gov/business-guidance/resources/consumer-reviews-testimonials-rule-questions-answers)). Specifics for creators are in `skills/influencer-creator/ftc-compliance.md`.
- **New York synthetic-performer disclosure law** (S.8420-A, signed 2025-12-11, in force 2026-06-09: an ad that uses an AI-generated synthetic performer must disclose it conspicuously; $1,000 for a first violation and $5,000 for each later one; applies to ads reaching New York audiences ([Governor's release](https://www.governor.ny.gov/news/governor-hochul-signs-legislation-protect-consumers-and-boost-ai-transparency-film-industry), 2025-12-11; the effective date and penalties as reported by law-firm summaries)).

## What Article 50 actually requires

Two distinct obligations:

1. **Providers** of generative AI systems (the model builders — OpenAI, Anthropic, Google, etc.) must ensure outputs are marked in a **machine-readable format** detectable as AI-generated. The mark must be implemented "in the design of the AI system" and be "effective, interoperable, robust and reliable as far as technically feasible."
2. **Deployers** (the marketing teams, agencies, and platforms using those systems to produce content) must **disclose** that the content is AI-generated when:
   - It is a **deep fake** (image, audio, or video that appreciably resembles real persons, objects, places, etc.) — disclosure is mandatory, with an exception for editorial/artistic expression where the disclosure must not hamper the work.
   - It is **AI-generated text published to inform the public on matters of public interest** — unless the content has undergone human editorial review with editorial responsibility for publication.

Penalty for non-compliance: up to **€15 million or 3% of total worldwide annual turnover**, whichever is higher.

## What Claude already marks, and what it does not (read 2026-12-01; review by 2027-03-01)

Clients ask whether text made with Claude is "already marked". Anthropic's support article [How Claude marks AI-generated content](https://support.claude.com/en/articles/16266773-how-claude-marks-ai-generated-content), its post [How Claude's text watermark works](https://www.anthropic.com/news/claude-text-watermark) (published 14 Aug 2026, updated 1 Sep 2026) and its [text watermark](https://platform.claude.com/docs/en/build-with-claude/text-watermark) docs page, all read 2026-12-01, say:

- **Text.** Output from the supported Claude models carries Anthropic's statistical text watermark on the Claude API, the Claude apps, Claude Code, Cowork and Claude Tag, and through AWS, Google Cloud and Microsoft Foundry. The list covers the current models and some older ones (Opus 4.6, Sonnet 4.6, Opus 4.5, Sonnet 4.5, Haiku 4.5, Opus 3). On those older models a request that sets `temperature`, `top_p` or `top_k` to a non-default value may not carry the mark. The article gives no start date per model.
- **It is invisible.** The mark adds no tokens or hidden characters and carries nothing about you or your organisation. It is not a C2PA manifest, and a reader cannot see it.
- **Detection is not public.** Text-watermark detection is in private preview, by request, for regulators, researchers, media, fact-checkers, educational and civil-society organisations and selected enterprises.
- **Files.** Supported files Claude itself generates (the post names PNG, JPEG and SVG) carry signed C2PA provenance in the Claude apps and on the Claude API, checkable with Anthropic's free [Claude Content Checker](https://claude.com/check-content). Images and video DMP makes through other vendors' APIs are not covered by this.
- **Anthropic is a signatory.** It signed the Article 50(2) Code of Practice in July 2026, and it tells deployers to assess what Article 50 requires of their own products and services.

**What this means for a brand.** Anthropic's mark is the provider's machine-readable mark. It does not do the deployer's part: the visible disclosure for deep fakes and for AI-generated text on matters of public interest (above) is still the brand's, and DMP's own C2PA `c2pa.ai-disclosure` manifest stays the mark for images and video it produces through other vendors. Do not set non-default sampling to avoid the text mark, and do not strip provenance data from a file. Answer the client honestly: "Claude's text carries Anthropic's watermark, but no public tool can check it, it is not a C2PA manifest, and it does not replace your own disclosure."

## What the final Code requires

The final Code (10 June 2026) carries forward the second draft's structure with the requirements now settled:

### Section 1 — Providers
The final Code consolidates provider obligations around **two-layered marking**:

| Layer | Required? | Mechanism |
|---|---|---|
| **Secured metadata** | Required | C2PA-style content credentials embedded in the file (PNG, JPEG, MP4, WAV, OGG, PDF, DOCX, EXIF on raw images, etc.) |
| **Watermarking** | Required | Robust signal embedded in pixels / audio samples / token distributions that survives compression, screenshotting, format conversion |
| Fingerprinting | Optional | Perceptual hash registered in a detection database; useful when the marked file is re-encoded or transformed |
| Logging | Optional | Provider-side log of generated content for downstream takedown / verification requests |

The final Code also requires **detection and verification protocols** so a deployer or platform can programmatically verify a mark is present.

The Code explicitly supports **open standards** to keep compliance costs low — **C2PA satisfies the secured-metadata layer**.

### Section 2 — Deployers
Carried over from the second draft into the final text: **the disclosure obligation no longer depends on an AI-generated vs AI-assisted distinction** (that distinction now lives only in which label you show — see the EU icons below). The approach focuses on:

| What | Disclosure requirement |
|---|---|
| **Deepfakes** (images/audio/video resembling real persons, objects, places) | Visible icon / label / disclaimer required. Design and placement specifications in the Code annex. **The standardized EU icons are published with the final Code — use them.** |
| **Text publications on matters of public interest** | Disclosure required UNLESS human editorial review with editorial responsibility was applied |
| **Artistic, creative, satirical, fictional, or editorially-controlled content** | Simplified / reduced requirements — disclosure must not hamper the work |

The Section 2 changes mean the **obligation** does not depend on how much AI was involved: every AI-touched asset that meets the deepfake or public-interest-text criteria must be disclosed. The **label you show**, however, does distinguish the extent — see the EU icons below.

Source: [final Code of Practice (EU Commission, 10 June 2026)](https://ec.europa.eu/newsroom/dae/redirection/document/129555).

### The official EU icons (Commission page, updated 13 Oct 2026)

| Icon | Use it when |
|---|---|
| **Basic** | AI was involved in creating deepfake content (image, audio, video) or published text, or when a custom text label or interactive second layer is implemented |
| **Fully AI-Generated** | The entire deepfake content or text is fully generated by AI, with no human-created elements and no human editorial control |
| **Partially AI-Modified** | Pre-existing, human-made content was partially modified with AI, turning it into a deepfake or into text on matters of public interest |

Three rules from the same page:

1. **The icons are optional; labelling is not.** "The use of these EU icons is optional, but the labelling requirements under Article 50 AI Act are not." A clear text label satisfies the obligation; the icon is the standardized way to do it.
2. **First exposure.** The label must be "clearly perceivable and distinguishable at the latest at the time of first exposure" — on the asset or in the first thing a person sees, never in a footer or a linked policy page.
3. **It must travel.** "The icon must be visible when content is reshared or downloaded" — so burn visible labels into image/video assets for social distribution rather than relying on a caption that platforms strip; C2PA metadata is the machine-readable layer, not a substitute for the visible one.

**Choosing the icon from DMP's own records:** when a content-engine run carries an `authorship.py` record, `may_claim_authored: true` with human source text maps to **Partially AI-Modified**; a run with no human source draft and no editorial review maps to **Fully AI-Generated**; when unsure, use **Basic** (the uncertain ⇒ disclose rule still applies — never skip the label because the icon choice is unclear).

Source: [EU icons for labelling AI-generated content](https://digital-strategy.ec.europa.eu/en/policies/eu-icons-labelling-ai-generated-content) (European Commission, last update 13 Oct 2026; using an icon does not by itself establish compliance). **Enforcement:** the Commission began enforcing Article 50 on 2 Aug 2026 ([announcement](https://digital-strategy.ec.europa.eu/en/news/commission-starts-enforcing-ai-act-rules-and-new-transparency-requirements-2-august), 31 Jul 2026).

## Voluntary status

The Code is a **voluntary compliance tool** — it does not replace Article 50, it just provides a presumption-of-conformity path for signatories. If you don't sign, you still need to comply with Article 50 via your own mechanism. Marketing teams running multi-brand portfolios should consider signing on behalf of each brand whose target market includes any EU jurisdiction.

## What this means for DMP-generated content

DMP is a **deployer**, not a provider — and the same logic applies to any other AI content tooling in your stack. Article 50 deployer obligations apply when:

- The brand's target market includes any EU jurisdiction (check `brand.profile.json → target_markets` for any of: AT, BE, BG, HR, CY, CZ, DK, EE, FI, FR, DE, GR, HU, IE, IT, LV, LT, LU, MT, NL, PL, PT, RO, SK, SI, ES, SE)
- AND the content is AI-generated (image, video, audio, or text-published-to-inform-public)
- AND the disclosure exception does not apply (no human editorial review with editorial responsibility, or the asset is a deep fake)

### Mandatory disclosure paths used by the plugin

1. **Machine-readable mark** — embed a C2PA manifest with the `c2pa.ai-disclosure` assertion (added in spec 2.4, April 2026; the current spec is 2.5, October 2026) via `/digital-marketing-pro:c2pa-metadata`. **This satisfies the Section 1 secured-metadata requirement automatically.** Note: the Code Section 1 also requires a watermarking layer — this is a *provider* obligation, but if you're stitching together outputs from multiple providers (e.g., AI-generated images composited in a separate design tool), verify the marks survive your post-processing pipeline.
2. **Visible deepfake disclosure** — for any AI-generated image/video/audio that resembles a real person, place, or object: visible icon/label/disclaimer on the asset OR in the adjacent caption / alt text / publication metadata. DMP's content pipeline auto-adds this when `c2pa_auto_sign: true` is on for the brand and the generator emitted `ai-claim: ai-generated-content`. **Anticipate the standardized EU icon** — the standardized EU disclosure icons shipped in the final Code annex (10 June 2026), DMP will adopt the standardized EU disclosure icon from the annex.
3. **Editorial-review proof for AI-generated text** — if you're publishing long-form AI-written articles to inform the public on matters of public interest, the editorial-review exception applies only if a human editor signed off with editorial responsibility. Your documented review records (the quality-assurance agent's logged evals, reviewer scorecards, sign-off notes) serve as evidence; **archive them for at least 3 years** (typical regulatory retention).

## The final Code is published — signatory decision and adoption

The final Code landed 10 June 2026. What that changes operationally:

- **Signatory decision is now live.** The Commission confirmed the Code as an adequate voluntary tool: signatories gain legal predictability across EU Member States, while non-signatories must demonstrate that their alternative measures meet the standard through individual market-surveillance assessment. The **initial-signatory window closed 22 July 2026** (late signing remains possible). Document the decision in `brand.profile.json → compliance.eu_code_of_practice_signatory: true|false`.
- **Cite the final Code URL** (done throughout this doc) and **use the standardized EU disclosure icons** from the final Code annex for visible labels.
- Adopt the final disclosure-language templates as the AI Office publishes annex updates, and fold vertical-specific samples into `industry-profiles.md` as they appear.

Under the final Code, the C2PA `c2pa.ai-disclosure` + IPTC digital-source-type pairing already shipped by DMP remains the canonical machine-readable mark for the Section 1 secured-metadata layer — C2PA is referenced as satisfying that layer.

## Operational checklist for marketing teams (Aug 2 readiness)

Run this checklist for any brand with EU target markets (Article 50 applies since 2 August 2026; systems on the market before then had until 2 December 2026 for the 50(2) marking, which now applies to all):

- [ ] `brand.profile.json → target_markets` reviewed; EU jurisdictions identified
- [ ] `c2pa_auto_sign: true` enabled for any brand with EU markets
- [ ] All AI image/video generation paths route through `/digital-marketing-pro:c2pa-metadata` (verify with `/digital-marketing-pro:check`)
- [ ] Visible deepfake disclosure language drafted in EU languages relevant to target markets (DE / FR / IT / ES / NL / PL at minimum for major-EU brands)
- [ ] Editorial-review logs archived for any AI-generated long-form content in `archives/` directory (3+ year retention)
- [ ] Marketing platforms (CMS, social schedulers, email tools) confirmed to preserve C2PA metadata on re-upload (some platforms strip it — verify with `/digital-marketing-pro:c2pa-metadata --verify-roundtrip`)
- [ ] Decide whether brand/parent will sign the Code as a signatory and document in `brand.profile.json` — **initial-signatory window closed 22 July 2026; late signing remains possible**
- [ ] Replace any placeholder AI-disclosure labels with the standardized EU icons from the final Code annex

## Related skills

- `skills/c2pa-metadata/SKILL.md` — embed C2PA manifest including 2.4 `c2pa.ai-disclosure` assertion
- `skills/check/SKILL.md` — pre-publish gate, includes EU-market compliance check
- `skills/context-engine/compliance-rules.md` — jurisdiction-specific compliance rules (16+ privacy laws, AI labelling rules, advertising standards)
- `skills/context-engine/industry-profiles.md` — industry-specific transparency expectations

## Primary references

- [FINAL Code of Practice on Transparency of AI-Generated Content (10 June 2026) — PDF](https://ec.europa.eu/newsroom/dae/redirection/document/129555)
- [EU Digital Strategy — Code of Practice for AI-generated content (official overview page + signatory form)](https://digital-strategy.ec.europa.eu/en/policies/code-practice-ai-generated-content)
- [EU AI Act Article 50 (Regulation (EU) 2024/1689)](https://artificialintelligenceact.eu/article/50/)
- [C2PA Specification 2.4 (April 2026)](https://spec.c2pa.org/specifications/specifications/2.4/specs/C2PA_Specification.html) — `c2pa.ai-disclosure` assertion definition
- Historical: [second draft (5 March 2026)](https://digital-strategy.ec.europa.eu/en/library/commission-publishes-second-draft-code-practice-marking-and-labelling-ai-generated-content) — superseded by the final Code
