# Filling the form

How to read an application form in a browser, put the answers in so that they stick, and prove it before you move on. `references/ats-notes.md` has what is particular to each application system.

## 1. The browser

- The candidate's own browser is best: where they are signed in, you are too, so go ahead.
- One form at a time in one tab keeps clicks and page reads from getting mixed up.
- **No browser tool:** a screenshot of the form or the questions pasted as text do. Work through what you can see, then ask for the next part, until the whole form is covered.

## 2. Find the real form

1. Open the posting and press its own Apply. A link straight to the form can fail while the posting is open.
2. Read the address of the page **that shows the fields**. Big employers' career sites often hand off to another system. Go by that page for everything below, and give its address to `prepare_application` as `job_url`.
3. A glance at company and title shows that it is still the same posting (`references/preflight.md`, 3).
4. An "autofill from résumé" or profile import overwrites what is there, so use it first or leave it.

## 3. Read it before you fill it

- Go down the whole page, below the fold and inside frames. Note each field as `references/answering-fields.md` says: label, type, required, limit, options. Then read the later pages as you reach them.
- Required is marked in more than one way: the word, a star in the label, the control's own `required` or `aria-required`, the system's colour. Look for all of them.
- Working out the answers before you type the first one makes the filling quick.

## 4. Put each kind of field in

| Field | How | Check |
| --- | --- | --- |
| Text | Click in, select what is there, type it with real keystrokes. On script-heavy forms a value set in one go can look filled and count as empty | The value is still there after you leave the field |
| Long text | Type or paste; the count goes against the limit first | The end of the text is there: a box can cut it off without a word |
| List with a search box | Open it, type the option's first letters one at a time with a short pause (about a tenth of a second), wait for the list, pick by its text | The chosen option shows, not only what you typed |
| Plain dropdown | Pick by its visible words. With thousands of options (country, school, field of study) never read the whole list | The right option shows, not the placeholder |
| Yes / No | By the words, never by the place: the order changes from question to question | Read the question and the choice together |
| Radio, checkbox | Click it once | Its state is checked. A value of "on", or a value on every radio, says nothing |
| Date | In the field's own order; start and end are two groups with the same labels | Start and end did not swap; "present" is ticked where it should be |
| Phone | The country first, then the number without its code | The code isn't there twice |
| File | See 6 | See 6 |

**The page changes under you.** Many forms rebuild themselves after each entry. Find each field again right before you use it, and read the page again after every pick: a position or a reference from before the change points somewhere else. When an entry fails because the element is gone, find it again and repeat that one entry. When typing keeps failing, paste. When that fails too, finish the others and come back to it.

## 5. Repeated blocks: jobs, schools, languages

Every block repeats the same labels ("Job title", "Month", "Year"), so a search by label finds the wrong one easily.

1. **Count what is there**, prefilled and empty blocks alike, and match each with an entry you mean to send. Keep correct values. Use an empty block before adding one, and add only what is missing.
2. **Adding:** see whether the form allows a new empty block while another is unfinished. If so, add the missing ones first; if not, finish and check one before the next. Press the add button of the right section once, wait, and see that the block appeared. Not sure it did: count again before pressing again, or you make a double.
3. **Aim inside the block.** Take each field from its own block and its own start or end group, so that it can be only one control. The first match on the page is often the wrong block; the heading above it or the values beside it tell you which one you have.
4. **After anything is added, removed, moved or redrawn**, read the section again and match the blocks afresh, the add and remove buttons too.
5. **Fill two or three blocks at most, then read them all back** against the entries they belong to, also when only one is left. Move a misplaced value before you go on.
6. Each block has its own required fields. Some appear only once the block exists, such as a description for every job.

What the form parsed from the résumé is checked the same way: every employer, title, date and description.

## 6. Files

Before:

- It is the right document: the résumé for this role, never the letter in its place, never another role's version.
- It is on disk where the browser tool can read it, it opens, it isn't empty, and it has the name the employer should see: `First_Last_Resume.pdf`, nothing added.
- It is a type and a size this field takes. The limit is beside the field, when there is one.

Then:

- Upload into the form's own file input; a drop area usually has one behind it. Résumé and letter each go in their own field.
- Wait for the upload to finish. The page shows the file's name, or that it was accepted. A spinner, an error or an empty field means it is not attached.
- To change a file, remove the first one, then see that only the right one is listed.
- Then look at what the form filled in from it, before you type anything else. Parsers garble dates, split titles, merge employers and drop accents. An optional field the site filled by itself is cleared unless it is right: "Current company" often gets a past employer.
- **It won't take the file:** check the type, the size and the name, and try once more. Where the form offers a box for pasted text, that works too. Otherwise the candidate attaches it (kind `other`, "needs the résumé uploaded").

## 7. The sweep: before every Next, Save, Continue and Submit

A fresh read of the page shows what your memory of filling it doesn't:

1. Read the whole step from top to bottom.
2. List every required field. In repeated blocks each block counts: six jobs with a required description are six lines.
3. Read back what each one holds. Empty, only spaces, or a dropdown on its placeholder is empty. A required tick has to be checked, a radio group needs one choice, a dropdown a real option. Where "not ticked" is itself the honest answer to a question, it is the answer.
4. Fill what is missing, from the records and as `references/answering-fields.md` says. Read it back.
5. **Go round again until nothing new shows up.** An answer can bring up new required fields: a "Yes" opens its follow-up, a country brings a region.
6. Then press Next, Save or Continue.

A sweep finds everything at once; pressing Save to see which errors come back finds them one by one.

A button's words don't tell you what it does. "Next" may lead to a review, "Continue" may send: do the last check in `references/submit-gate.md` before one that could.

After Next, see that the page really changed and that what you left was saved. When you come back to a page, check it: "Save and continue" doesn't always keep everything.

## 8. When it goes wrong

| What you see | What to do |
| --- | --- |
| "Required" on a field that looks filled | The value never registered. Clear it, type it with keystrokes, leave the field, read it back |
| An error on the format | Give the same answer in the form asked for: date order, country code, `https://`, digits only. The answer itself doesn't change |
| Text cut off | Shorten it and count again |
| No fitting option in a list | The form's own "other", "N/A" or "prefer not to say"; else the closest honest one |
| The page won't load, or loads empty | Wait briefly, read it once more, look inside frames, reload. Still nothing: come back to it later |
| The session ended, or the page was reset | The sheet has every answer. Start that page again, and check the earlier pages |
| Two blocks for one job | Remove the extra one, then match the blocks again |
| The form moved to another site | See which system it is: its notes apply from here |
| A sign-in, a new account, a code or a QR scan | The candidate's part, then carry on (`sign_in` when nobody is there) |
| You were interrupted (a new session, a closed browser) | Look at the sheet and the tracker first, in case it already went in; otherwise start the page again from the sheet |
| The résumé link expired | `prepare_application` again gives a fresh one |
| The posting moved | Start again from the new link |
| The site kept a different résumé than the one sent | `references/logging.md` has what to check |
| Submit gave no clear answer | `references/submit-gate.md`, "Did it go in?" |

When the same step has failed twice, another way usually works better than a third try.
