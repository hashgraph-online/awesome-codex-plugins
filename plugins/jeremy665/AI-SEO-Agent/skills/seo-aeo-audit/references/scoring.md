# Scoring AI Answers and Diagnosing Losses

Raw string matching overcounts visibility. Follow this method after running `score_aeo_answers.py`.

## Three separate numbers

1. **Mentioned (`mentions`)**: The answer names the brand at all (automatically detected by `score_aeo_answers.py`, excluding sentences matching `not_confused_with`).
2. **Own site cited (`own_site_cited`)**: The answer attaches a clickable link or domain citation resolving to the brand's own domain.
3. **Recommended (`recommended`)**: The answer genuinely presents the brand as a good choice for the buyer's question, listed in presentation order.

Do NOT count a brand as `recommended` when:
- It only appears in a "not a fit for this use case" caveat.
- The answer only says "if you are migrating away from Brand X" without recommending Brand X.
- It is listed purely as a historical example or definition.

When filling `recommended` in `seo-audit/results.json`, use exact brand keys matching `brand.json` (plus any newly discovered competitor names), ordered from first recommended to last. Use `[]` when the answer gives generic advice without recommending any vendor.

## Why you lost each prompt (5 root-cause labels)

Assign exactly one primary label to every discovery prompt where the brand was not recommended (store in `loss_reason` inside `results.json` or summarize in `report.md`):

1. **`blocked_or_unreadable`**: Technical SEO or crawler issue from `site-check.json` prevents engines from reading key pages (blocked AI crawler in `robots.txt` or CDN 403, JS-only shell, `noindex`, missing pricing text, broken canonical).
2. **`missing_buyer_page`**: The brand has no dedicated page answering that exact comparison, alternatives, pricing, or buyer-problem question, while cited competitors do.
3. **`missing_offsite_proof`**: AI engines heavily cited third-party best-of lists, Reddit threads, YouTube reviews, or software directories that named competitors and omitted the brand.
4. **`wrong_or_stale_facts`**: The AI engine had outdated pricing, wrong positioning, or confused the brand with another company (often sourced from an old directory or competitor comparison page).
5. **`weak_positioning_fit`**: The brand has a page, and crawlers can read it, but its copy is vague, buried under fluff, or lacks clear persona, pricing, and use-case qualifiers compared to cited alternatives.

## Multi-sample variance rule

AI answers are stochastic. A single run showing 4 vs 5 mentions between two brands is noise.
- For high-intent prompts (`alternatives`, `vs`, `price`, top `best`), collect 3 samples in separate fresh chats (`answers/`, `answers-s2/`, `answers-s3/`).
- Run:
  ```bash
  python3 scripts/score_aeo_answers.py seo-audit --answers seo-audit/answers-s2
  python3 scripts/score_aeo_answers.py seo-audit --answers seo-audit/answers-s3
  ```
- Report consistency (e.g., "recommended in 3/3 samples" vs "1/3 samples, unstable") instead of treating a single lucky hit as owned visibility.
