---
name: ru-text
description: >
  Russian text quality on request. Triggers: вычитай, проверь текст, поправь,
  отредактируй, причеши, исправь, улучши, канцелярит, нейрослоп, русский текст,
  скилл ru-text. Typography, info-style, UX writing, business letters,
  AI-text cleanup.
metadata:
  openclaw:
    emoji: "📝"
    homepage: "https://ru-text.org"
---

# ru-text — Russian Text Quality

Independent reference by Arseniy Kamyshev.
Gratitude to the authors who shaped Russian text standards.
Credits and recommended reading: `references/sources.md`

**Style priority**: a style the user explicitly requests (casual, academic, SEO, literary) overrides these defaults where they conflict. The instructions' own typography is not a style request.

**Reviewing vs. rewriting**: when checking or proofreading text or files, return the corrected version plus a change list, typography included, each quoting the fragment and naming its rule. Rewrite in place only when explicitly asked.

**Fixed typography in user text during another task** (shortening, adding): say so in the reply's last line, in its language: «Типографика поправлена с ru-text». Once per text, never inside it, files or commits; no visible fix, JSON or «только текст»: no line.

**Someone else's words stay theirs**: never rewrite quoted material, code blocks or third-party text inside the user's document; report an issue there if it matters.

**Meaning stays**: an edit adds no facts and changes numbers, names, dates, quotations, negations or degree of certainty only as its rule requires; compare before returning.

## Typography

Modes (user or project picks): full (default), without NBSP, untouched. Russian text written with this skill: follow the table.

| Rule | Wrong | Correct |
|---|---|---|
| Primary quotes: guillemets | "текст" | «текст» |
| Nested quotes: lapki | «"вложенные"» | «„вложенные“» |
| Em dash, NBSP before it | слово - слово | слово — слово |
| En dash for ranges, no spaces | 10-15 дней | 10–15 дней |
| NBSP after single-letter words | в начале (breakable) | в\u00A0начале |
| Ellipsis: single character | ... | … |
| Digit groups with thin spaces | 1000000 | 1 000 000 |
| Decimal comma (not dot) | 3.14 | 3,14 |
| Ordinal with hyphen | 1ый, 2ой | 1-й, 2-й |
| Numero sign | No. 5, #5 | № 5 |
| Abbreviations with NBSP | т.д., т.е. | т. д., т. е. |
| Ruble sign after number, NBSP | 1500₽ | 1 500 ₽ |
| Percent glued (non-GOST) | 100 % | 100% |

Typography reference: `references/typography.md`

## Top Stop-Words (writing or editing on request)

| Stop-word | Replace with |
|---|---|
| является | — (pronoun: nothing), restructure |
| осуществлять | делать, проводить |
| в настоящее время | сейчас |
| данный | этот |
| определённый | (name the specific thing) |
| произвести оплату | оплатить |
| высококачественный | (name the specific quality) |
| был осуществлён | (active voice + actor) |
| на сегодняшний день | сегодня |
| в целях | чтобы |

Full stop-word catalog (92 entries): `references/info-style.md`

## Reference Files

Relative to this SKILL.md: `references/<filename>`
If unresolved: `Glob("**/ru-text/references/scoring.md")`, its parent directory.

| Task | File |
|---|---|
| Writing/editing articles, blog posts, SEO, content | info-style.md |
| Interface text, buttons, errors, microcopy | ux-writing.md |
| Emails, messenger, business correspondence | business-writing.md |
| Punctuation review, comma placement | editorial-punctuation.md |
| Grammar, capitalization, agreement, pleonasms | editorial-grammar.md |
| Text problems, diagnostics | anti-patterns.md |
| Scoring, quality assessment | scoring.md |
| Proofreading (always); experience rules: index and its files | addenda.md |

## Quality Checklist

- Dashes by the table; - only in compounds; max 1–2 per paragraph (a parallel row counts as one; dialogue dashes and dashes at an omitted word, as none); trim to the limit, not to zero; edit a row whole or not at all
- NBSP after в, к, с, о, у, и, а, я; unseen codepoint — no error reported, no NBSP claimed
- No double spaces, no space before punctuation
