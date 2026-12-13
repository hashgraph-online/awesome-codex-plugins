# Standup: the year, for Wrapped and for a yearly review

`SKILL.md` sends you here. The posters and the review name projects, companies and kinds of work in words anyone would use. The engine counts; you name.

## 1. Name the work

Call `standup_year` (no tool: `python3 ${CLAUDE_SKILL_DIR}/standup_year.py`; same `--unit`, `--since`, `--until`). A long year takes minutes: while it says it is still reading, call it again. It returns the year as text, then what is missing: FOLDERS WITH NO NAME YET, PARTS TO NAME, MONTHS TO WRITE. None of them → go to 2.

Other Standup tools but no `standup_year`, and the sessions are not on your disk (Cowork)? Their app is still running the older Standup. Say so, ask them to quit and reopen it, then ask again, and stop there. Never piece a year together from `standup_report`: it has folder names, no companies, and only the cost of the sessions still on disk.

Save what is missing with `save` (no tool: `standup_year.py --save -`, JSON on stdin):

```json
{"projects": {"acme-shop-frontend": {"name": "Online shop", "company": "Acme", "initiative": "Checkout relaunch", "type": "Product"}},
 "topics": {"k8s": "servers", "harness": ""},
 "months": {"2026-03": [{"date": "2026-03-12", "project": "Online shop", "text": "New checkout, live in three countries"}]}}
```

- **name**: what they would call it to their manager, never the folder or repository name. Parts of one product (its frontend, its backend, a copy, a spike) share one name. Keep apart what they would list apart: the same job for two clients is two names.
- **company**: who it was for: the employer, a client, their own studio. Evidence: the git owner, the README, the work itself. Theirs alone → `Own projects`. Don't know → leave it out.
- **initiative**: the larger effort several projects belong to, when there is one.
- **type**: the kind of work. At most seven across the year, one or two words: Product, Website, Design, Research, Writing, Video, Course, Event, Internal tools.
- **topics**: plain words for a technical or private one; `""` drops a word that says nothing.
- **PARTS TO NAME** is there when one project fills whole months: the posters then show its parts, and each part is a name in `topics`. Give 6 to 12 parts a manager would recognise (`"auth": "Sign-in", "login": "Sign-in", "kyc": "Customer checks"`), several words to one part, and drop the rest with `""`. In `months`, each line of that project gets its `"part"`: `{"date": …, "project": "Online shop", "part": "Sign-in", "text": …}`.
- **months**: every month listed, three to eight lines each on different days, the things worth telling a manager. What now exists or changed, in plain words, at most 90 characters, on the day it happened. No commit wording, no file or code names. Saying one of the dated lines plainly is enough ("Menu added to the Acme shop"); it is no guess.

Do all of it in one go, without asking them first. Wrapped prints with whatever was saved, so never stop before it.

Everything they read comes from evidence in the text. Never guess a result, a number or a client. What conversations began with is evidence, never a quote. Folders of a day or less can stay unnamed. `(no folder)` is conversations outside any folder: name it after what they were about ("Teaching", "Client advice").

Tell them in one line what you grouped, and that a correction is enough to change it. A correction → `save` it. Names stay in `~/.claude/standup/projects.json`.

**"Redact Acme", "hide the client"** → `save` `{"hidden": {"Acme": true}}` (`null` shows it again), then Wrapped again. A black band covers the words everywhere on the posters, and the file does not hold them. It covers only those words: for a client, hide its projects' names too, and reword a month's line that gives it away ("Six views of the building"). Say what you hid.

## 2. Then

- **Wrapped, or what they worked on this year or in a year** → `standup_wrapped`, as `SKILL.md` says. It reuses what was read. Asked what they worked on, answer under the posters in two or three lines: the companies, the biggest project, the result that matters most.
- **Yearly or performance review** → write from the text, in their voice and language: the companies and the biggest project first, then the few results that matter, then the year month by month. Days worked on, not commits or prompts, unless they ask. Offer Wrapped in one line.
