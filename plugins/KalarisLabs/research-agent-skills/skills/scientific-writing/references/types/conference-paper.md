# Conference paper (pointer)

Conference papers in computing are judged by venue-specific norms, page or word limits,
checklists and anonymity rules that change every cycle. Route them:

| Venue family | Skill |
|---|---|
| ML/AI (NeurIPS, ICML, ICLR, ACL/ARR, AAAI, COLM), including ML position tracks | `ml-paper-writing` |
| Systems (OSDI, SOSP, NSDI, ASPLOS, EuroSys) | `systems-paper-writing` |
| HCI (CHI, CSCW, UIST) | `hci-paper-writing` |
| ACM proceedings formatting (any SIG) | `acm-sigconf` |
| Springer LNCS formatting | `springer-lncs` |
| Other venues | stay here: use `original-research-article.md` for structure and fetch the call |

Whatever the venue, keep this skill's evidence rules: claims bound to `E`/`N` IDs, no
invented citations, numbers from analysis outputs.

## Research before writing (any conference)

1. Fetch the current call for papers and author instructions for this year and this
   track. Record the URL and date. Copy into `limits.json`: length and unit (pages or
   words), what is excluded, anonymity rules, required checklists or statements, AI-use
   policy, supplementary material rules.
2. If the call for this year is not published yet, write
   `[UNVERIFIED: <year> call not published on <date>; last known <prior-year> rule]` and
   tell the user; never present last year's limit as this year's.
3. Then follow the venue skill.

## Checks

```bash
python3 scripts/section_budget.py paper.md --limits limits.json --exclude References --exclude-captions --json   # word-limited venues
```

Page-limited venues need the compiled PDF; use the venue skill's or `venue-templates`'s
format check.
