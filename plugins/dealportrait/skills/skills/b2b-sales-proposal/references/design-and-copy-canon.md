# Design & Executive Copy Canon

Use these standards whenever drafting or rendering a B2B sales proposal so the output looks like bespoke agency/managing-partner work rather than a generic AI slide template.

## 1. Visual Restraint (90 / 8 / 2 Palette Rule)

- **90% Quiet Neutral Canvas:** Pure white (`#FFFFFF`) or crisp light editorial surfaces (`#F8F9FB` / `#FAF9F6`). Use dark obsidian (`#0A0B0E`) **only** when the user explicitly requests dark mode; never flip to dark mode solely because the prospect's marketing site is dark.
- **8% Structural Ink & Hairlines:** Deep charcoal text (`#0F1012` / `#14171D`), cool slate secondary text (`#525866`), and `1px` structural borders (`#E5E7EB`).
- **2% Brand Accent:** Reserve the prospect's WCAG-safe accent color strictly for primary CTAs, chart highlights, and ordered step indicators.

## 2. Dual-Mode Choreography (Scroll + F5 Slides)

- Target **5 to 7 top-level sections**, each advancing **one clear thesis**.
- Keep every section compact enough (`<= 780px` desktop height) to present cleanly at 100% scale in fullscreen **F5** slide mode without clipping.
- Alternate section backgrounds deliberately (hero -> white -> subtle muted -> dark highlight -> white). Never stack two identical 3-card grids consecutively.
- Rotate de-boxed architectural primitives:
  - Provenance meta bar (clean factual context, no theatrical "classified dossier" cosplay)
  - 1px-ruled KPI stat strip
  - Asymmetric thesis + evidence editorial grid (`0.85fr / 1.35fr`)
  - Commercial ledger rows with subtle dividers
  - Interactive buying-committee role tabs (`Operations`, `Finance & ROI`, `IT & Security`)
  - Framed architecture / workflow diagrams (clean inline `<svg>` aligned to an 8px/10px grid using CSS theme variables, never clip-art)
- **Numbering restraint:** Reserve `01 / 02 / 03` numbering for **at most one true chronological rollout** per proposal. Never number unordered cards, tabs, or every section eyebrow. Omit eyebrows on 1-2 sections so strong headlines lead directly.

## 3. Executive Partner Copywriting Rules

- **Sentence-case headlines:** Write all `H1` and `H2` headings in natural sentence case, never Title Case.
- **Headline economy:** 6 to 10 words making one concrete operational or financial claim.
- **Short paragraphs:** Keep body paragraphs to 1-2 crisp lines. Replace abstract words (*synergy, transformation, journey, solution, optimize*) with physical units (*dispatch latency, onboarding days, missed callbacks, clinician hours, annual capacity recovered*).
- **Zero decorative emojis:** Never use emojis in headings, bullets, or callouts.
- **Zero em dashes:** Use periods, commas, colons, parentheses, or short hyphens (`-`).
- **Banned AI clichés (English):** *delve, rich tapestry, testament, "in today's fast-paced landscape", game-changer, seamless/seamlessly, unlock your potential, holistic ecosystem, cutting-edge, revolutionize, paradigm shift, supercharge, elevate, empower, "it's not just X, it's Y".*
- **Banned AI clichés (Czech):** *"v dnešní uspěchané době", "revoluční řešení", "komplexní ekosystém", "odemkněte potenciál", "bezproblémové řešení na míru", "klíčový pilíř", "posuňte své podnikání na další úroveň", "nejde jen o X, ale o Y".*

## 4. Markup Hygiene (When Rendering HTML / DealPortrait Lexicon)

- Never wrap interactive widgets (`<RoiCalculator />`, `<ScopeBuilder />`, `<AuditScorecard />`, `<BarChart />`, `<LineChart />`, `<DonutChart />`, `<FunnelChart />`, `<CodeBlock />`) inside raw HTML escape blocks.
- Always pass explicit `language` (`"en"`, `"cs"`, `"de"`, etc.), `theme` (`"light"` or `"dark"`), and `currency` (`"$"`, `"€"`, `"Kč"`) props to interactive components.
- Never use inline `onclick="..."`, CSS `<input type="radio">` tab hacks, `<br/>` spacing chains, or manual `"Powered by DealPortrait"` attribution footers (the player renders attribution automatically).
- Keep mobile readability clean: hero copy <= 2 sentences so the primary CTA fits above a `390x844` mobile fold.
