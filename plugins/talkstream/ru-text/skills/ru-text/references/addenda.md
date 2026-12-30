# Addenda — rules added from usage experience

These rules were added later, from real editorial practice, and were not part of the
plugin's initial rule set. Like the rest of the plugin, they are independently formulated; the
18 sources in `sources.md` informed the work, but no rule is taken or copied from them. They are
supported by academic references. Kept separate for traceability: initial rule set vs. experiential
additions.

This file is the index. The rules themselves live in four files beside it, and a text rarely needs all four.

## Table of Contents

- [How to use the index](#how-to-use-the-index)
- [Neuroslop index](#neuroslop-index)
- [More forms of the same tells](#more-forms-of-the-same-tells)
- [Experience rules outside the index](#experience-rules-outside-the-index)
- [Two rules that govern all the others](#two-rules-that-govern-all-the-others)

## How to use the index

A full check (`ru-check`) reads all four files on every text, and the index does not excuse any of them.
What follows is for an edit on request.

Go through the text once against every row of the three tables below. A row with a candidate, a doubtful
one included, sends you to the file that holds its rule: open it and decide there. **The forms are
samples, not the full list:** a phrase that does the same thing is a candidate too. Leave a file closed
only when nothing in the text resembles any of its rules.

| Rules | File |
|---|---|
| AD-1, AD-2, AD-17, AD-18 | `addenda-marks.md` |
| AD-4, AD-5, AD-6, AD-11, AD-16 | `addenda-constructions.md` |
| AD-7, AD-8, AD-9, AD-10 | `addenda-voice.md` |
| AD-3, AD-12, AD-13, AD-14, AD-15 | `addenda-substance.md` |

**A row is never a finding by itself.** Every rule has carve-outs that decide as many cases as the
triggers do, and the full list of them is only in the rule's own file. A finding named after an AD rule whose file was
not opened is a guess. If a rule hands the fragment over to a rule in another file, open that file too.
If a file cannot be opened, say which one, and report nothing under its rules.

## Neuroslop index

A compact catalogue of the recurring tells of AI-generated Russian prose, each routed to the rule
that is its canonical home. These tells skew by training era and instruction-tuning style rather
than by any single vendor; a breakdown by specific model family is intentionally omitted as
unverifiable and fast-dating.

| Tell | Canonical home |
|---|---|
| Manufactured antithesis — «не X, а Y» / «не просто X, а Y» with no antecedent | AD-6 |
| Declared sincerity — «честный разбор», «давайте будем честны», «рассказываю как есть» | AD-10 |
| Mandatory tricolon — «инновационный, трансформирующий, прорывной» | AD-11 |
| Hollowed mechanism — «зависит от различных факторов», «свои особенности» | AD-12 |
| Phantom attribution — «исследования показывают», «эксперты отмечают» | AD-13 |
| Chat transcript as the artifact — «Я: … / Модель: …» as the document's skeleton | AD-14 |
| Search-engine addressee — the query phrase repeated where a pronoun would serve | AD-15 |
| Additive pseudo-pair — «не только X, но и Y» where Y adds nothing | AD-16 |
| Preemptive virtue qualifier — «без воды», «чётко, по делу», «коротко и ясно» | AD-7 |
| Assistant-register meta-commentary — «Отличный вопрос!», «Надеюсь, это помогло» | AD-8 |
| Hollow opener — «давайте разберёмся», «погрузимся», «важно понимать, что» | AD-9 |
| Excessive em dashes — staccato dash rhythm | AD-1 |
| Comma welded to a dash — «…, — …» inside one sentence | AD-17 |
| Throat-clearing stop-words — «стоит отметить, что», «нельзя не отметить» | `info-style.md` §B |
| Empty universal preamble — «в современном мире», «не секрет, что» | `info-style.md` §B |
| Unproven-claim adjectives — «качественный», «надёжный», «эффективный» | `info-style.md` §B |
| Generic conclusion — «таким образом, подводя итог» | `anti-patterns.md` |
| Artificial liveliness — exclamation stacks and emoji as a substitute for detail | `info-style.md` §F |

## More forms of the same tells

The index gives one or two forms of each tell. These are the others that most often stand in a text.

| Rule | Forms |
|---|---|
| AD-1 | more than two dashes in a paragraph · dashes in consecutive sentences · a dash where a colon, a semicolon or no mark fits — «Это — важно» · not a sign, the dash stays: «он — не повар, а официант» (the pair itself is AD-6's question), «ты — повар, я — официант», «Он — директор?!» (`editorial-punctuation.md` §A.2) |
| AD-6 | «X, а не Y» · «это не X. Это Y» · «не про X, а про Y» · «дело не в X, а в Y» · «не потому что X, а потому что Y» · «не там, где X, а там, где Y» |
| AD-7 | «честно говоря» · «скажу честно» · «прямо скажем» · «без лишних слов» · «простыми словами» · «на пальцах» · «без всякой магии» · «если честно» · «не буду врать» · «откровенно говоря» · «без обиняков» · «начистоту» · «разложу по полочкам» · «быстро, качественно, надёжно» about one's own work |
| AD-8 | «Вы абсолютно правы» · «Прекрасная идея» · «Готов помочь» · «Обращайтесь, если что» · «Сейчас всё объясню» · «Хороший вопрос» · «Если будут вопросы — спрашивайте» |
| AD-9 | «копнём глубже» · «разложим по полочкам» · «здесь важно понять» · «итак,» · «как известно,» · «нужно понимать» · «в этой статье мы расскажем» |
| AD-10 | «честно о…» · «вся правда о…» · «без прикрас» · «скажем прямо» · «пишу как думаю» |
| AD-11 | three adjectives with nothing to measure · a third member that rewords the first two · exactly three bullets under every heading |
| AD-12 | «ряд факторов» · «целый ряд причин» · «своя специфика» · «те или иные» · «всё индивидуально» · «играет важную роль» · «многие аспекты» · «имеет большое значение» · «зависит от ситуации» · «в той или иной степени» · «разный эффект» · «известные нюансы» |
| AD-13 | «согласно исследованиям» · «учёные доказали» · «специалисты рекомендуют» · «принято считать» · «как показывает практика» · «играет ключевую роль» · «аналитики прогнозируют» · «общеизвестно, что» · «статистика говорит» |
| AD-14 | speaker labels «Пользователь:» / «Ответ:», «Промпт:» / «Результат:» · headings that are the questions asked · no claim of the author's own |
| AD-15 | headings that are variants of one query («как выбрать X», «сколько стоит X») · a «выводы» section that restates the headings · not one number or criterion |
| AD-16 | «как X, так и Y» · «и X, и Y» with poles that mean the same |

## Experience rules outside the index

| Sign | Rule |
|---|---|
| A clause chopped into several fragments for effect — «Не шум и не артефакт. Воспроизводимый механизм.» | AD-2 |
| An explanation of what the context has already said — «то есть…», «другими словами», «проще говоря», a number retold in words | AD-3 |
| A rebuttal nobody asked for — «но на самом деле…», «однако на практике…», «однако в реальности…», «а это уже…», «но при этом нужно понимать, что…», «только вот…» | AD-4 |
| A thing given a will — «программа не хочет сохранять файл», «модель осознала ошибку» | AD-5 |
| Three or more uppercase words in a row | AD-18 |

## Two rules that govern all the others

**Density raises severity; it never replaces the findings.** Several rules here treat a
cluster as their main signal — AD-1, AD-2, AD-6, AD-9, AD-11, AD-16. Once a rule has
decided that it fires, report every instance, individually, with its own quoted fragment,
and let the count govern how far the score moves. One line saying «два и более на текст» in
place of the four fragments is a loss of coverage wearing the clothes of a summary: the
person fixing the text is left without the list of lines to fix.

This says nothing about **whether** a rule fires. Two of the six — AD-11 and AD-16 — put
density into the flag condition itself, so an isolated triple or an isolated pair is not a
finding at all; that is their own text and it stands. The rule here governs what happens
after a rule has decided to fire, never before.

Nor is the score card a limit on what the check reports: `scoring.md` asks for three issues per dimension at most in the scored output; that is the size of a table cell, not the
size of the check. `/ru-text:ru-check` lists what it found; `/ru-text:ru-score` quotes the
most telling of them per dimension. Neither number licenses dropping a finding.

**A document-level charge adds; it never replaces.** AD-14 and AD-15 are charged to the
piece as a whole. Each absorbs only its own evidence — the repetitions that demonstrate it
— and absorbs nothing else. Every ordinary finding in that text stands: stop-words,
unproven claims, passive voice, punctuation, typography. Both statements exist because a
measured run did the opposite: it replaced ten ordinary findings with three document-level
ones, and the text came out looking better for it.
