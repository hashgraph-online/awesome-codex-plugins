# Recording an outcome and keeping its papers

The steps when something ends or moves: what to ask, what to write, what to keep.

## The outcome

| What happened | Status | Note |
| --- | --- | --- |
| Moved to another round | `interview`<!--local--> (locally the same)<!--/local-->, with the round | The round's name ("system design"), the date, with whom |
| An offer came | `offer` | The figures with their source, and the date to answer by |
| Hired: they accepted or signed | stays `offer` | "Accepted", the date, the start date |
| They turned the offer down | stays `offer`<!--local-->; locally `withdrawn`<!--/local--> | "Declined by candidate", and why if they say |
| Rejected | `rejected` | The stage, and the reason in the employer's words |
| No answer | stays where it was<!--local-->; locally `ghosted`<!--/local--> | "Silent since <date>, N follow-ups" |
| Interviews are over, no result yet | stays `interview` | "All rounds done <date>, waiting for the decision" |

An offer is not a hire: congratulate them, but the celebration and the wrap-up wait for the accepted one, since an offer can still fall through.

## Steps

1. **Which application?** Company and role. With several at that company, ask which.
2. **What, when, at which stage?** Take it from what they said and ask in one message only for what is missing. The date is the event's, not today's.
3. **Any feedback?** Ask once. Write it word for word, in quotation marks, with who said it. "No reason given" when there was none. Don't soften, interpret or add to it, in the note or in your answer.
4. **Show the change in one line and write it** (`track_application`<!--local-->, or `job-agent track set` and `job-agent track note` locally<!--/local-->). Told the same thing twice, write it once: check the last note first.
5. **Keep the papers**, below.
6. **What's next**, one line: prep for a next round, reading an offer (`job-offer`), or nothing after a rejection unless they want to talk.

The log only grows. A correction is a new line ("2026-12-03: correction, the call was on 2026-11-30"); an old one is never rewritten.

## The papers

What an application should still have when the posting is gone:

1. **The résumé as sent**: the file itself, not the current one.
2. **The letter as sent**, when there was one.
3. **The posting**: its full text with the link and the date saved, or a PDF of the page.
4. **The log**: a line for each event.

When they changed the résumé since and no copy was kept, say that the version sent is not on file. Never pass the current one off as the one sent.

<!--local-->
All four live in `output/<company>-<role>/`: the résumé and letter, `posting.md`, `outcome.md`. An entry in `outcome.md`:

```markdown
## 2026-12-01 · interview → rejected
- Stage: final round
- Feedback (recruiter, by email): "We went with someone with more payments experience."
- Note: Dana said to apply again in the spring.
```

- **The posting can't be read any more**: `posting.md` says so: the link, the date you tried and what the page answered. Don't rebuild it from memory or from the evaluation's summary; a full copy kept in the report may be copied, named as such.
- Two applications to the same title at one company get two folders (add the requisition number or the date).

**Tidying up, only when they ask, each time.** Drafts and extra copies of a finished application's résumé and letter can go:

1. List the exact files first. Only files inside `output/` for this application; never the sent copies, the posting, the log, or anything under `profile/`.
2. For a file whose only copy lies loose in `output/`, copy it into the application's folder and check that the two are identical, byte for byte (compare checksums; equal size proves nothing).
3. Delete the loose one only after that check and their yes. If the copy is missing or differs, leave the file and say so.
<!--/local-->
