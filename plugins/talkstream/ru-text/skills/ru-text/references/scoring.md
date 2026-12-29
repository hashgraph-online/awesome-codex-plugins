# Scoring: text quality assessment (0–10)

Analytic rubric for evaluating Russian text quality across 5 dimensions.
Context-aware LLM evaluation against a corpus of over 2,000 independently formulated linguistic atoms (informed by 16 published sources; see sources.md).

## Table of Contents

- [Algorithm overview](#algorithm-overview)
- [Dimensions](#dimensions)
  - [T — Typography](#t--typography-weight-015)
  - [Ч — Clarity](#ч--clarity-weight-025)
  - [Г — Grammar](#г--grammar-weight-020)
  - [С — Structure](#с--structure-weight-020)
  - [Ц — Reader precision](#ц--reader-precision-weight-020)
- [Composite score](#composite-score)
- [Non-compensatory rules](#non-compensatory-rules)
- [Score interpretation](#score-interpretation)
- [Output format](#output-format)
- [Limitations](#limitations)

## Algorithm overview

### Step-by-step procedure

1. **Input.** Russian text of any length.
2. **Domain routing.** Determine text domain (article, UI, business email, general) to load domain-specific rules into the Reader Precision dimension.
3. **Dimension-by-dimension evaluation.** Score each of the 5 dimensions independently using the rubric anchors below. For each dimension, record the issues you found, three at most, each with its fragment quoted. None is a normal result: write «Замечаний нет» and do not look for one to fill the cell.
4. **Non-compensatory check.** Apply floor caps if any dimension falls below threshold.
5. **Composite score.** Weighted average of 5 dimensions, rounded **down** to a step of 0.5, so that rounding never lifts a label. Dimensions move in steps of 0.5 as well: a finer number would promise a precision the judgement does not have.
6. **Diagnostic output.** Total + 5 dimensions + verbal label + specific issues per dimension. Every deducted point is explained; no issues in a dimension means 9.5 or 10 there.

### Why context-aware evaluation

Formula-based tools (Glavred, Turgenev, Advego) count surface features: stop-words, sentence length, keyword density. Removing «очень» raises such a score without improving the text.

This rubric evaluates text contextually against the whole corpus. «Очень» in quoted direct speech is not penalized. «Инновационный» without evidence is penalized. The findings carry the weight, not the number: the score is computed from them and is only as good as they are.

### What the number is worth

- This is a model's judgement on a rubric. It is not calibrated on human ratings, and two runs on one text may differ by a step.
- A published check found that model judges agree weakly with experts on the two criteria closest to this rubric, literacy and coherence (POLLUX, arXiv 2505.24616, Table 1: rank correlation up to 0.32 and 0.07; agreement over all criteria is higher). Compare scores of one text before and after an edit; do not rank different authors by them.
- Goodhart's Law — once a measure becomes the target, it stops working as a good measure (cf. Goodhart; Strathern's formulation). Showing the findings beside the number is the defense.

---

## Dimensions

### T — Typography (weight 0.15)

Type: hard (objective). Rule source: [typography.md](typography.md).

| Score | Criteria |
|---|---|
| 9–10 | Guillemets for quotes, correct dash types (em/en/hyphen), NBSP after prepositions, special characters (№, ©, °, ×) correct, numbers formatted |
| 7–8 | 1–2 minor issues: missing NBSP, one wrong dash type. Overall picture correct |
| 5–6 | Several systematic errors: mixed dashes and hyphens, some straight quotes |
| 3–4 | Pervasive errors: straight quotes throughout, hyphens instead of dashes, three dots instead of ellipsis glyph |
| 1–2 | No typographic formatting at all: plain ASCII characters |

Only a space whose codepoint a tool has shown counts in this dimension. «Missing NBSP» in the 7–8 band means a missing U+00A0 established by codepoint; a space that could not be read is listed by `ru-score` under «Не проверено:» and does not lower T (the `ru-score` skill, step 3). The consequence is one-sided: on a text with real spacing violations that no tool can show, T cannot fall for them.

### Ч — Clarity (weight 0.25)

Type: soft (expert). Rule sources: [info-style.md](info-style.md), [anti-patterns.md](anti-patterns.md). Primary signal from [addenda.md](addenda.md): AD-10 (declared sincerity — **Medium**: honesty predicated of the text itself. A label in a heading, or two instances in one text, lands this dimension in the 5–6 band or lower; a single instance in the body does not). Secondary signals (low weight): AD-3 (patronizing explanation), AD-5 (subject-predicate mismatch, with technical-context exception), AD-6 (manufactured antithesis), AD-7 (preemptive virtue qualifier), AD-8 (assistant-register meta-commentary), AD-11 (mandatory tricolon — a supporting signal here; its home is С, and a triple that praises the author's own delivery goes to AD-7, never to both — AD-11.5).

| Score | Criteria |
|---|---|
| 9–10 | No stop-words, no bureaucratic language, no clichés. Active voice. Every word works. No false intensifiers or unsubstantiated claims. Honesty is demonstrated by what the text does with an inconvenient fact, never announced («честный разбор», «давайте будем честны») |
| 7–8 | 1–3 minor stop-words or passive constructions. Overall tone is clean |
| 5–6 | Noticeable stop-words (5+), several passive constructions, 1–2 clichés. Readable but loose |
| 3–4 | Bureaucratic language dominates: deverbal nouns, genitive chains, split predicates |
| 1–2 | Bureaucratic soup: «осуществление мероприятий по обеспечению надлежащего функционирования» |

### Г — Grammar (weight 0.20)

Type: hard (objective). Rule sources: [editorial-grammar.md](editorial-grammar.md) — including §I government, §J gerund phrases and §K contextual homophones — and [editorial-punctuation.md](editorial-punctuation.md).

| Score | Criteria |
|---|---|
| 9–10 | Punctuation flawless, agreement correct, no tautology or pleonasm, capitalization per rules |
| 7–8 | 1–2 minor punctuation errors (missing comma with introductory word). Grammar correct |
| 5–6 | Several punctuation errors, 1–2 agreement errors or tautology |
| 3–4 | Systematic punctuation errors, agreement violations, pleonasms |
| 1–2 | Grammatically illiterate: errors in every sentence |

### С — Structure (weight 0.20)

Type: soft (expert). Rule sources: [info-style.md](info-style.md) (structure section), [addenda.md](addenda.md) — AD-1 (dash overuse); AD-6 (manufactured antithesis — **Medium**: the strongest machine-generation tell. A cluster of two or more manufactured pairs within ~150 words lands this dimension in the 5–6 band or lower; a single antecedent-backed pair does not move it); AD-14 (chat transcript as the artifact — **High**, and charged to the **document**, not to a fragment: a piece whose skeleton is a conversation cannot reach the upper bands, because no local edit repairs it), plus secondary signals (low weight): AD-2 (excessive parcellation), AD-4 (unprovoked rebuttal), AD-7 (preemptive virtue qualifier), AD-9 (hollow opener), AD-11 (mandatory tricolon), AD-16 (additive pseudo-pair).

| Score | Criteria |
|---|---|
| 9–10 | Inverted pyramid (main point first). One paragraph = one idea. Logical transitions. Headings where needed. No monotonous dash rhythm. No manufactured antithesis («не X, а Y» / «не просто X, а Y» with no antecedent). No hollow openers. The piece is written rather than transcribed: its shape is an argument, not a sequence of exchanges |
| 7–8 | Logical structure, but 1–2 overloaded paragraphs or implicit transitions; at most an isolated antecedent-backed antithesis |
| 5–6 | Structure is guessable but ideas are mixed, uneven paragraphs; a cluster of manufactured antitheses (two or more within ~150 words) recurs — this band or lower. A document that is a chat transcript rather than a piece of writing (AD-14) belongs here at best, whatever the quality of the individual answers |
| 3–4 | No structure: stream of consciousness without paragraph breaks |
| 1–2 | Chaotic exposition, impossible to identify the main point |

### Ц — Reader precision (weight 0.20)

Type: soft (expert). Rule sources: [info-style.md](info-style.md) (facts/evidence section), domain-specific file when applicable. From [addenda.md](addenda.md): AD-12 (hollowed mechanism — **Medium**: two or more clauses whose operative term is a placeholder land this dimension in the 5–6 band or lower), AD-13 (phantom attribution — **Medium**: a citation gesture with no identifiable source, which suppresses the reader's question instead of answering it), AD-15 (search-engine addressee — **High**, charged to the **document**: a piece written for the crawler cannot reach the upper bands, because the reader it names is not the reader it serves).

Domain routing for this dimension:

| Text type | Additional rules from |
|---|---|
| UI text, buttons, errors, microcopy | [ux-writing.md](ux-writing.md) |
| Email, messenger, business | [business-writing.md](business-writing.md) |
| General / article / documentation | info-style.md only |

| Score | Criteria |
|---|---|
| 9–10 | Concrete facts and numbers. Clear reader benefit. Examples and evidence. No empty declarations. Actionable for the reader. Sources are named and checkable, never gestured at («исследования показывают»); mechanisms are named, never replaced by placeholders («различные факторы») |
| 7–8 | Mostly concrete, but 1–2 claims without evidence or abstract phrases |
| 5–6 | Mix of concrete and abstract. Some claims are unsubstantiated. Reader benefit unclear |
| 3–4 | Declarations and promises dominate over facts. Text says nothing. Here too: a piece addressed to a search engine rather than a reader (AD-15), which answers the query and leaves the reader unable to act |
| 1–2 | Fully abstract: «Мы предлагаем комплексные решения для вашего бизнеса» |

---

## Composite score

```
S = floor½(T × 0.15 + Ч × 0.25 + Г × 0.20 + С × 0.20 + Ц × 0.20)
```

Where `floor½` = round down to a step of 0.5: 6.80 → 6.5, 8.75 → 8.5.

Total weight: 0.15 + 0.25 + 0.20 + 0.20 + 0.20 = 1.00.

## Non-compensatory rules

These caps prevent high scores in other dimensions from masking critical weaknesses.

| Condition | Cap | Reason |
|---|---|---|
| Any dimension < 3.0 | Total ≤ 5.0 | Critical weakness is not compensable |
| Typography < 4.0 | Total ≤ 7.0 | Basic typography is mandatory |
| Grammar < 4.0 | Total ≤ 7.0 | Basic grammar is mandatory |

Apply the most restrictive cap when multiple conditions trigger.

**Severity of an AD rule does not add a cap.** Two of them are graded High — AD-14
(chat transcript as the artifact) and AD-15 (search-engine addressee) — and both are
charged to the document rather than to a fragment. High says how far the dimension moves
and that no local edit repairs the defect; it does not mean a fourth row belongs in the
table above. The caps stay where they were: two hard dimensions and the global floor. This
is a deliberate choice and not an omission — a cap keyed to a soft, judgement-heavy
dimension would put a hard ceiling on a score behind a call a reader could reasonably
dispute.

**But the label has a floor, and it is not the same thing as a cap.** A document charged
with AD-14 or AD-15 is never labelled «Эталонный» or «Хороший», whatever the arithmetic
returns. Report the number as computed and the label as capped at «Средний», with one line
saying which rule capped it.

The number is not touched, so nothing about the five dimensions is overridden: this
constrains only the word a reader takes away. It exists because the arithmetic can be
right and the summary still false. Measured: a search-engine stub — grammatical,
typographically clean, and of no use to anyone — scored 6.7 (on the scale of tenths used then) on Typography 9.5 and Grammar 9.5, because the two hard dimensions carry 0.35 of the weight and the whole harm sits in
Reader precision, which was already at 3.0 with nowhere left to fall. A flawless chat
transcript is the same shape and worse: with nothing wrong in any sentence it reaches 9.2,
«Эталонный», for a genre that platforms remove on sight. No rule about words can lower
either one, because neither has a defect in its words.

## Score interpretation

| Score | Label (RU) | Label (EN) | Meaning |
|---|---|---|---|
| 9.0–10.0 | Эталонный | Benchmark | Ready to publish. Rare result — a reference point, not a target |
| 7.0–8.5 | Хороший | Good | Minor improvements needed. Target range for working texts |
| 5.0–6.5 | Средний | Average | Noticeable issues, editing needed |
| 3.0–4.5 | Слабый | Weak | Significant issues, rewriting needed |
| 0.0–2.5 | Критический | Critical | Full rewrite required |

A score of 8+ is a strong result. 10.0 is a theoretical ideal, not a practical target.

The two top labels have a floor above them: a document charged with AD-14 or AD-15 does not
receive them (see «Non-compensatory rules»). Say so in one line — «ярлык ограничен: AD-15» —
so the reader learns which rule capped it rather than wondering why the number and the word
disagree.

## Output format

```
## Оценка: X.X / 10 — [Label]

| Измерение | Балл | Замечания |
|---|---|---|
| Типографика | X.X | [0–3 specific issues with quoted fragments] |
| Чистота языка | X.X | [0–3 specific issues] |
| Грамотность | X.X | [0–3 specific issues] |
| Структура | X.X | [0–3 specific issues] |
| Точность для читателя | X.X | [0–3 specific issues] |

[«Не проверено: …» — one line, if any space could not be read]

**Формула:** T×0.15 + Ч×0.25 + Г×0.20 + С×0.20 + Ц×0.20 = X.XX → X.X
[Non-compensatory cap note, if triggered]
[Label floor note, if triggered: «Ярлык ограничен до «Средний»: AD-14» / «: AD-15»]

### Что оценка не измеряет
[Limitations list]
```

For texts under 50 words, prepend: «Текст короткий — оценка менее надёжна. Для точной оценки рекомендуется текст от 50 слов.»

## Limitations

The score does NOT measure:

- **Factual accuracy** — numbers and dates may be false but beautifully formatted
- **Audience tone fit** — appropriateness for the specific target audience
- **Creativity and voice** — authorial style and originality
- **Effectiveness** — conversion, engagement, persuasion outcomes
- **Brief compliance** — whether the text meets the client's assignment

These limitations are stated explicitly in every scoring output to prevent overreliance on the score (Goodhart's Law defense).
