# Manuscript Skills

Skills that help scientists prepare manuscripts for publication, for
[Claude Code](https://claude.com/claude-code) and [Codex](https://github.com/openai/codex) (AI assistants
that work with the files on your computer). They review a draft, check its references and figures,
simulate the referees of a target journal, edit the prose, choose and prepare for a journal, and answer
the referees after a decision. They work with manuscripts written with or without AI assistance.

Start with `manuscript-improve`. One request runs the relevant checks and edits across the whole paper
and ends with a corrected version and a dashboard of what the run found. For a single task, use
[one of the twenty focused skills](#choose-the-task-you-need).

The aim is to help you publish sound research with less avoidable delay, expense and paperwork. You
decide which journal to pursue and how to handle uncertain or burdensome requirements. Made by
[DNA Seq](https://github.com/dna-seq) and released under the MIT licence.

## What a run gives you

![The Overview of a manuscript-improve dashboard: 114 confirmed problems, what to fix now, the journals to target, AI-policy red flags, the corrected version and the coverage of every skill](docs/images/dashboard-overview.png)

Every `manuscript-improve` run ends with `manuscript-dashboard.html`, one file that opens offline in a
browser. The dashboard above is from a run on draft v0.3 of a real software paper, Just-DNA-Lite. The
run found 114 confirmed problems, each counted once however many skills found it, and sorted them by
what to fix now. A co-author had reviewed the same draft separately; the run saw neither that review nor
any later version of the paper. Of the co-author's 125 points, the run found 79 (27 of them only in
part) and missed 46.

Its **To-do** tab lists what the run leaves for you: each decision only you can make, each applied edit that
asks you something, each proposal, and each open major problem nothing else answers. Mark each one **Approve**
or **Redundant**, with a reason if you like, and the list shrinks as you go. Your marks are kept in the browser
until you save them beside the paper as `paper.todo.json` (the tab says which folder), which the next run reads:
what you approved is done or kept, and what you marked redundant is not raised again. Nothing watches the file,
so once it is saved, ask Claude Code or Codex to improve the paper again, or only to take in your to-do marks.

The dashboard is self-contained, so you can send it to a colleague as it is. The same review also comes
as a Word document: the corrected version as tracked changes signed by each stage, with the problems,
the questions for you and the reason for each edit as margin comments. Google Docs opens it with the
changes as suggestions. If you and your co-authors already work in a Google Doc, ask for the review in that
Doc instead: with Claude's Google Docs connector every edit goes in as a suggestion you accept or reject there,
your questions and decisions as comments, and before the next run what you decided in the Doc comes back as
your to-do marks. No question for you is ever written into the paper's text, where it could be
submitted by mistake.

<table>
<tr>
<td width="50%"><img src="docs/images/dashboard-manuscript.png" alt="The manuscript with each problem highlighted by severity and the skills' comments in the margin"><br><b>The paper itself</b>, each problem highlighted where a skill quoted it, with what is wrong and what to do beside it.</td>
<td width="50%"><img src="docs/images/dashboard-revised.png" alt="The corrected version as track changes, with the list of applied and proposed edits"><br><b>The corrected version</b> as track changes: routine and evidence-backed fixes applied, the other changes proposed, all of it yours to accept in one step or one by one.</td>
</tr>
<tr>
<td width="50%"><img src="docs/images/dashboard-journals.png" alt="The three chosen journals with their AI policies as icons"><br><b>The journals</b> chosen by your priorities, each AI rule shown as an icon, and a red flag for rules that can cost you, such as a ban on AI drafting or an AI detector.</td>
<td width="50%"><img src="docs/images/dashboard-reviewers.png" alt="The simulated reviewers' concerns, each with its suggestion and the adjudication's verdict"><br><b>The simulated reviewers</b>: a recommendation per journal, and every concern with its suggestion, whether it held up when checked against the paper, and who can act on it.</td>
</tr>
</table>

## How well it catches what referees catch

We ran the checks and the simulated referees blind on eight published papers whose reviews or retraction
notices appeared after the model's training data ends, and scored each run against what the real referees
or the retraction notice said, misses included ([docs/paper/benchmark](docs/paper/benchmark/), one `score.md`
per paper). On four eLife reviewed preprints the runs raised 44 of the referees' 74 points in full, 16 in part,
and missed 14. On four retracted papers they raised every stated reason in full but one, caught in part. Our own
team chose the papers and scored the runs; a second, independent judge is still to come.

## How it differs from Claude Science and other academic-writing skills

[![Manuscript Skills 0.50.1 against Claude Science and the six most-starred academic-writing skill repos (humanizer, K-Dense skills, Academic Research Skills, ARIS, claude-scholar, Nature-Paper-Skills) on 25 capabilities, each named with what it means and judged included, partial, opt-in or not found, with a short note; checked 28 October 2026](docs/images/comparison.png)](docs/skill-landscape-2026-10.md#at-a-glance)

The main alternative is [Claude Science](https://claude.com/product/claude-science), Anthropic's research
workbench, where many researchers already write papers and grant applications. It is strongest before the
draft: it runs your analyses on your own computer, cluster or cloud GPUs, keeps the code and environment behind
every result, and searches funding opportunities. This plugin starts from the draft, wherever it was written,
and treats the manuscript itself as the object. Two of its parts sound like things Claude Science, or any
Claude, already has, and are not:

- **Referees of real journals, not a reviewer agent.** Claude Science's reviewer checks Claude's own claims
  against the analysis that ran. [manuscript-peer-review](skills/manuscript-peer-review/SKILL.md) simulates the
  referees of the journal you name, or of the three at the top of your journal ladder, each briefed from that
  journal's own reviewer form, guidelines for reviewers and desk rules; it gives a recommendation for each
  journal and has a defender test every concern against the paper.
- **Co-authors' comments inside the review, not a Drive connector.** Any Claude can open a Google Doc through
  its Drive connector. [manuscript-coauthors](skills/manuscript-coauthors/SKILL.md) turns every comment and
  suggested edit your co-authors leave on a round's Google Doc into an item of the review, says in the next
  round how each was answered, and releases the round back to your shared Drive folder. Reviewers who only use
  the Doc never need the plugin: one command (`rounds.py port`) takes their comments to the dashboard, they are
  recorded as people under the names the Doc shows (with aliases, matched to the paper's authors), a resolved
  thread or a taken suggestion counts as their sign-off, and the Doc can shade the passages no person has
  reviewed yet, or what changed since a revision. It reaches the Docs through rclone or the host's Google Drive
  connector; when it has neither, the run goes on and the progress pane says once how to connect one (Codex
  often has it on already; in Claude it is connected under Settings, Connectors, or allowed by an organization
  owner).

It also edits under a script that fails any edit that strengthens a claim or changes a number, ranks journals
by your priorities, and leaves you a dashboard, a Word review with tracked changes and a To-do list the next run
reads. Claude Science has none of these built in, and this plugin runs no analyses and does not write grants.
The two can be combined: Claude Science imports skills from a GitHub repository laid out like this one, though
that has not been tried.

Several popular skill collections also review, edit and reference-check papers. Compared with the six
most-starred of them on 28 October 2026 ([the comparison](docs/skill-landscape-2026-10.md#where-the-plugin-stands-against-claude-science-and-popular-skill-repos-2026-10-28),
which also lists what they and Claude Science do and this plugin does not), these parts have no counterpart
there:

- **A run you can watch and answer in Claude Code.** While a run works, a pane shows each phase and what it
  found, and a [Decisions pane](#watching-a-run-in-claude-code) asks you each decision: answer it with a
  button, or have it asked in a session of its own. Your answers go into the same file as the dashboard's
  To-do tab, and the next run reads it, so a point you dismissed is not raised again. The others report in
  the chat; one sends approval cards to a messenger.
- **Co-authors' Google Doc comments as part of the review.** [manuscript-coauthors](skills/manuscript-coauthors/SKILL.md)
  pulls the comments and suggested edits co-authors left on a round's Google Doc into the review, each with an id
  that stays across rounds, says how the next round answers each, and releases the round to your shared Drive
  folder. What you accept or edit in the Doc comes back into the next round's text, and a release refuses while
  it would undo such an edit. With Claude's Google Docs connector it reads the Doc directly, takes a resolved
  thread or an accepted suggestion as that co-author's sign-off, posts replies on request and can shade what no
  person has reviewed yet; a run without it says once what the connector would add.
- **Which rules apply to the study.** [manuscript-policy-fit](skills/manuscript-policy-fit/SKILL.md)
  works out which clinical, ethics and privacy requirements apply, including to authors' own public
  genomes and to papers referred between bioRxiv and medRxiv, and drafts the clarification.
- **Journals ordered by the authors' priorities, AI rules included.**
  [manuscript-journal-select](skills/manuscript-journal-select/SKILL.md) ranks preprint servers and
  journals by speed, reach, cost and how strict their AI policies are, with the deciding rule quoted and
  linked, and measures how much choosing each of the three recommended journals would change the manuscript:
  the words to cut, the abstract, the figures and tables, the structure, the validation still missing.
- **Readers as well as referees.** [manuscript-story](skills/manuscript-story/SKILL.md) has simulated
  readers say where they would stop reading, then repairs the text without dropping a caveat. A scientist from
  outside the field reads the Methods and Results, and every passage the run itself wrote, sentence by sentence,
  and lists each term used before its definition, each sentence it cannot parse and each number given without
  its reason, for the prose stage to fix. A run spells out every abbreviation at its first use before it hands the
  paper over, and reads a draft note above the Abstract as co-authors do.
  Results paragraphs that read as a table in words are listed, worst first, and split: each keeps its headline
  number, and its intervals and robustness variants move to the supplement or a figure behind a pointer, which
  the claim check accepts once the supplement holds them.
- **AI edits no person has reviewed.** For manuscripts that keep revision marks,
  [manuscript-revision-marks](skills/manuscript-revision-marks/SKILL.md) shows which passages an AI or
  agent rewrote that no co-author has checked since.
- **A run measured against a human review.** Given a co-author's review of the same draft,
  [the dashboard](skills/manuscript-dashboard/SKILL.md) shows which of its points the run caught and which
  it missed. Co-authors' Google Doc comments on a round a run produced get the same report, for each co-author: which
  the run had caught, missed or written itself, and which skill each miss points at.

Where other skills do the same job, these parts add a check:

- **Every edit is checked by a script**, sentence by sentence, for a stronger claim, a dropped qualifier
  or a changed number or citation, and no declaration (consent, competing interests, funding, who did
  what) is written or changed without the facts you gave. The title, Abstract and Conclusions are checked
  against the body, so the summary never claims more than the Results, and no edit moves a detail into the
  wrong section (a measured count or a benchmark setup into the Introduction, a result into Methods).
- **The corrected version is re-checked by a reader who did not write it:** a fresh agent, which took no
  part in the review or the edits, says for each problem whether the corrected version fixed it, in part or
  not at all, or made it worse, as academic-research-skills' re-review also does. Here the number,
  reference and section checks run again too, on the supplement as well as the main text, and an edit that
  made something worse is undone before the result is handed over.
- **Claims about the software are checked against its code**, each one on its own, with the file and line
  that bears it out or contradicts it.
- **The upload files are checked too:** hidden text and prompts aimed at AI reviewers, LaTeX
  comments, leaked keys and location data in figures.
- **Figures are judged as printed:** at the journal's column width, in greyscale and as colour-blind
  readers see them, against the caption, the text and the code that draws them.
- **Data and code availability is looked up:** each accession, archive DOI and package name must resolve.

## Quick start

1. **Install the plugin.** In Claude Code, run:

   ```bash
   claude plugin marketplace add dna-seq/dna-seq-claude-marketplace
   claude plugin install manuscript-skills@dna-seq
   ```

   In the Codex app, open **Plugins**, choose **Add → Add plugin marketplace**, paste
   `https://github.com/dna-seq/manuscript-skills` as the source, leave **Git ref** and **Sparse paths**
   empty and click **Add marketplace**. Then install **Manuscript Skills** from the new marketplace; it
   appears under **Installed**.

   ![The Codex Plugins page with the Add plugin marketplace dialog, numbered: 1 open Plugins, 2 Add and Add plugin marketplace, 3 paste the GitHub link, 4 click Add marketplace, 5 install Manuscript Skills, which then appears under Installed](docs/images/codex-add-marketplace.jpg)

   The checks also need [uv](https://docs.astral.sh/uv/), a small tool that runs the plugin's Python
   scripts.
2. **Share the manuscript, its supplements and its code.** Start the assistant in the manuscript's
   folder or give it the file paths. Markdown, plain text and LaTeX (with its bibliography files) are
   read directly; for Word or Google Docs, provide an export or use a document connection the assistant
   has. For papers kept in Google Docs, turn on Claude's **Google Docs** connector (in claude.ai,
   **+ → Connectors**; it is separate from Google Drive, and Claude Code picks it up in its next session; see
   [Anthropic's instructions](https://support.claude.com/en/articles/10166901-use-google-workspace-connectors)).
   It reads co-authors' comments and suggested edits, and can post replies when you ask. With the code repository, the paper's numbers and descriptions of its software are checked
   against the code, results and run logs.
3. **Ask in plain words**, for example:

   > Use manuscript-improve to improve this paper for submission. Show the before/after changes and
   > identify any decisions I need to make.

   By default a run applies routine fixes and the corrections the evidence settles (a wrong number, a
   citation, a claim reworded to what the results show), shows each one, and proposes the rest in a corrected
   version you can accept in one step. Say "fix everything" to apply the whole corrected version. Only
   choices that are yours alone (the paper's direction, which figures it has, new experiments, facts only
   you know) wait for you, all together at the end. Ask for proposals only if you want to approve each
   change yourself, or for a report only if the run must not touch the paper at all.

On first use the assistant asks, in one batch, only for what it cannot find (the manuscript files, any
code repository and where to save the runs) and how you want it to work: how much it may change by
itself, whether it may write into your manuscript file or must save each version as a new file, whether
full reports also appear in the chat, and whether to keep every intermediate file. Each
question comes with the recommended answer and the reason for it, so one "yes" accepts them all. The
answers are saved in `.manuscript-skills.yaml` beside your manuscript, and every skill reuses them.

## Choose the task you need

| Your task | Skill | What you get |
|---|---|---|
| Improve a manuscript from draft to submission | [manuscript-improve](skills/manuscript-improve/SKILL.md) | The skills below as one workflow, ending with the corrected paper (a separate file in the run folder, also shown as track changes), a dashboard, and the decisions left to you. |
| Improve the writing | [manuscript-prose-edit](skills/manuscript-prose-edit/SKILL.md) | Edits for clarity, grammar and your voice. Each sentence is checked: no claim grows stronger, no number, citation, scientific term, qualifier or null result changes, and no AI phrasing is added. Run on its own, it also lists the AI phrasing the draft already had and offers to remove it. |
| Remove AI phrasing ("deslop") | [manuscript-deslop](skills/manuscript-deslop/SKILL.md) | Stock LLM phrasing, boilerplate and empty rhetoric cut while the science and your voice stay, or only a list of the patterns. |
| Make the paper interesting to its readers | [manuscript-story](skills/manuscript-story/SKILL.md) | Simulated readers say where they would stop reading; edits then fix the opening, the result headlines and where caveats sit. The science and every caveat stay, and a change of direction is only ever offered as options. |
| Review the manuscript before submission | [manuscript-integrity-check](skills/manuscript-integrity-check/SKILL.md) | Unsupported claims, inconsistent numbers and statistics, reference problems, details in the wrong section (results in the Introduction or in Methods), unfinished content, files that would leak private notes or hidden text, and submission requirements, with suggested fixes. |
| Check the references | [manuscript-reference-check](skills/manuscript-reference-check/SKILL.md) | Each reference's identity, authors, journal, year, volume and pages, retractions, withdrawn preprints and preprints since published, and whether the sources support the claims that carry the paper, with the passage quoted. |
| Check reporting standards and availability | [manuscript-reporting-check](skills/manuscript-reporting-check/SKILL.md) | An item-by-item check against the reporting guidelines for your study design (CONSORT, STROBE, PRISMA, ARRIVE and others). It also checks that your data, code and software can be found, and how statistics are reported. |
| Review the figures and tables | [manuscript-figures](skills/manuscript-figures/SKILL.md) | Every figure seen as it will be printed (at the journal's column width, in greyscale and as colour-blind readers see it) and every table as it is set (width, units, precision, empty cells), in the paper and its supplement. Each is checked against its caption, the text, the order it is cited in and the code that draws it; main-text items get the full review, supplementary ones a lighter one. You get a verdict per item (keep, change, merge, or move to or from the supplement), how to make the figures more compact (empty space measured, a page-wide figure tried in one column, figures of the same runs merged as panels), and the figures worth adding, including results the text gives only as numbers; your files are never overwritten. |
| Anticipate referees' objections | [manuscript-peer-review](skills/manuscript-peer-review/SKILL.md) | Reports from three simulated referees at your target journal (an expert on the main method, a hard expert reader and a scientist working in the paper's own field, given a search of the recent literature), each quoting the paper, then what to fix first, including the work only you can do. No scores or acceptance odds. It can also draft your report when you are the referee. |
| See the paper's argument as a graph, and where its structure is weak | [manuscript-argument-map](skills/manuscript-argument-map/SKILL.md) | The claims of your title and Abstract, the findings that carry them and the evidence, citations and caveats under each, every one quoted from the paper and drawn as a graph on the dashboard's Argument map tab. A script reads the graph's structure and asks what a referee would: a headline claim with no evidence of your own beneath it, a causal claim resting on observation, a comparison that measured one side, a general claim from one system, one number given two values, a caveat you raise and never answer. A second reader, given the paper alone, keeps only the points it can quote a claim and what undermines it for; the rest stay on the graph. Optional with the simulated referees, where the coordinator weighs its points beside theirs and no referee sees them. |
| Clarify study scope or policy requirements | [manuscript-policy-fit](skills/manuscript-policy-fit/SKILL.md) | Which clinical, ethics or privacy requirements apply, with the policy quoted and linked, and drafts of scope clarifications or replies to policy questions. |
| Choose where to preprint and submit | [manuscript-journal-select](skills/manuscript-journal-select/SKILL.md) | Two ranked lists ("ladders"), of preprint servers and of journals, ordered by your priorities: speed, reach, AI-policy burden, cost. Each venue is first checked for scientific fit, the validation you can afford, fees, review times and AI policies, with the deciding rule quoted and linked. For the three recommended journals, how much choosing each would change the manuscript (light, moderate or major, with the words to cut and each change), shown in the dashboard's Journals tab. What the venues share: the sections every one needs in an order each accepts (counting a venue whose guidelines let the order change), and each length limit with what it counts. How fast each journal answers, in four separate measures: the editor's first decision as the journal publishes it (or "not published"), the first decision after peer review from the dated review records some journals publish (Life Science Alliance's Review Process Files, PLOS peer review histories, eLife), and submission to acceptance and to publication from PubMed histories. |
| Prepare for a chosen journal | [manuscript-journal-adapt](skills/manuscript-journal-adapt/SKILL.md) | Length, structure and required statements adapted to the journal and shown before and after, plus submission materials, an AI-use disclosure where needed, the cover letter and a presubmission inquiry to the editor. In a whole-workflow run the chosen journal's cover letter is drafted, shown on the dashboard's Journals tab, and each thing only you can give for it is on your to-do list. |
| Answer referees and check the revision | [manuscript-reviewer-response](skills/manuscript-reviewer-response/SKILL.md) | A revision plan in the referees' own numbering with the decisions you need to make, a point-by-point response letter, and a check that the revision answers each comment. |
| Show colleagues what the review caught | [manuscript-dashboard](skills/manuscript-dashboard/SKILL.md) | The offline dashboard every improvement run ends with. Given a co-author's review of the same version, it shows what the run caught and why it missed the rest; with co-authors' comments on the previous round, how this round answers each one. |
| Work in rounds with co-authors who comment on Google Docs | [manuscript-coauthors](skills/manuscript-coauthors/SKILL.md) | The shared Drive folder and how each release (`v0.5/`, `v0.6/`) goes there, remembered once for the project. The comments and suggested edits co-authors left on a round, pulled from the Google Doc into a ledger beside the round with stable ids; for each, how the next round answers it (addressed, partly, declined with the reason, or still open with what could be done), shown in the dashboard's "Co-authors' comments" tab, with whether the run that produced the round had caught each comment, missed it or written the passage itself. What the authors accepted or edited in the Docs after the release is carried back into the next round's text (the Docs are compared with the version that went out), and a release refuses while it would undo such an edit. Reviewers who only comment in the Doc need nothing else: one command takes their comments to the dashboard, each person counted once under every name the Doc shows, and a resolved thread or a taken suggestion counts as their sign-off. The round's changelog for co-authors who read only the previous round, its Why taken from the comments and each change marked if it came after the draft they saw. And the release itself: the next round's folder opened, its Docs built and uploaded to Drive, never over a Doc that has comments. |
| See who revised what, and which AI edits await review | [manuscript-revision-marks](skills/manuscript-revision-marks/SKILL.md) | For manuscripts with revision marks: notes in the Markdown or LaTeX source recording who rewrote each passage, when and why. The marks are checked and reported: which passages each review comment changed, in how many rounds and by whom, which AI edits no person has reviewed and which prose no round has read. You also get a heat map, a review PDF with those edits shaded, a PDF measured against a page limit, and the list a changelog between two rounds starts from: every passage that changed, with what it was and what it is now, for the co-authors. |
| List the people behind the revision marks | [manuscript-mark-people](skills/manuscript-mark-people/SKILL.md) | The people in the repository, from its history and author lists, kept apart from AI models and bots. You confirm the list, so an unlisted name never counts as a person's review. |
| Find the paper in your results, before any draft | [manuscript-write](skills/manuscript-write/SKILL.md) | Lists what your repository's results show, each number traced to its file, then two to four candidate stories they could tell, each with the analyses it still needs and its weakest link. You choose (or it chooses and says why); it then outlines the paper, draws its figures and has a fresh reviewer judge them as printed, redrawing until nothing major is left, and drafts it, every number traced to its file and each missing analysis marked as a gap, never filled. |
| Find where a run of the plugin struggled, and what to fix | [manuscript-retro](skills/manuscript-retro/SKILL.md) | Reads what a run left (and, if you give it, the session's transcript from Claude Code or the events of a Codex run): commands that failed or were refused, checks redone, scripts the agent had to write, false alarms. Each defect gets its evidence, the skill that owns it and the fix, ready as an issue you can send the maintainers. |
| Have more than one AI model read the paper | [manuscript-other-models](skills/manuscript-other-models/SKILL.md) | Only when you ask: the simulated referees and readers also read on another model, through the command-line agents you already use and pay for (from Claude Code on Codex, from Codex on Claude Code, or on Gemini, through its own command line or Antigravity's), using each one's own sign-in: provider API keys in your environment are not passed on. Each seat runs in a fresh session in its own copy of the paper: Claude Code cannot read outside it, Codex and Gemini can write only there and are told to read nothing else, and Antigravity is refused your project, your home folder and every other folder that was there when it started. Every report says which model wrote it. |

manuscript-improve runs the other skills as its stages, so you do not need to run them first. Each
skill also works on its own when you want only that service: a paragraph edit needs no full manuscript
review, and a full submission review includes the reference checks where relevant. Skills cover the whole paper by default;
you can ask for selected sections or one stage at a time instead.

## What leaves your computer

- Reference and availability checks look up public identifiers online: DOIs, PMIDs, accessions,
  package names and links in the text. A reference without a working identifier is searched in Crossref
  by its own text, and a resolved reference's record is read from Europe PMC as a second source. Nothing
  else from the manuscript is sent. A link in the text is opened at its own site; if your draft holds private
  links, ask for the check with `--no-links`, which looks up the reference list only.
- Journal requirements are read from the journals' own pages. To see where named colleagues publish, journal
  selection sends their names to OpenAlex, and only on request.
- AI-text detector checks run only when you ask. The default detector runs on your computer; a hosted
  one requires your agreement before the manuscript is sent to it.
- Simulated referees and readers run on a second AI model only when you ask for it by name or save it for
  the project. The reading copy of the paper then goes to that model's provider, under your own account
  with its command-line agent.
- Co-authors' rounds on Google Drive (manuscript-coauthors) go only to the shared Drive folder you set for
  the project, and only when you ask to release a round; the comments come back from your own Docs through
  rclone or your Drive connector and stay in the round's folder.
- Reports, the corrected version and the dashboard are saved in the manuscript project or the output
  folder you chose, with the evidence behind each finding. Unrelated downloads may still use temporary
  storage.

## What a run leaves in your folder

Each run gets its own folder, by default under `reviews/` in the manuscript's folder. It holds:

- the run index (`README.md`), which links everything below;
- each skill's report and, for an improvement run, the dashboard and the corrected version of the paper;
- the evidence behind each finding: every simulated referee's and reader's report, each check and its
  output, the commands that ran and the before and after of each edit.

The evidence is many files, often more than a hundred for one skill. It is kept because the work depends
on it: a resumed run and the dashboard read it instead of repeating the work, and you can trace any
finding to the check, referee or reader behind it. This is the recommended setting, `keep: everything`.
If you only want to see the outcome, choose `keep: results`: once a run is finished, everything except
the index, the reports, the dashboard and the corrected version is packed into one `evidence.zip` in the
same folder, and unpacked again if the run continues. Every file is kept in that archive: the loose copies are
removed only once it is verified. The assistant asks which you
prefer on first use; to change it later, say "keep only the results" or "keep everything".

What you open goes beside the manuscript as well, named after it:

- `paper.dashboard.html`, the dashboard of the latest run (each run folder keeps its own);
- `paper.review.docx`, the corrected version as a Word document with only what needs you: the proposals as
  tracked changes, and comments for your questions, your decisions and the open major problems. The fixes
  the run applied are already in its text. If you already have a different one, which you may have
  commented in, the new one is saved beside it with the date in its name (`paper.review.20261024.docx`),
  never over it;
- `paper.changes.xlsx`, every change the run applied (before, after, why, the problem it answers), what
  needs you, the open problems and the held proposals, one sheet each, to filter in Excel or Google Sheets;
  kept the same way;
- `paper.proposed.md` (or `.tex`, as your manuscript), the corrected version, kept the same way;
- `paper.todo.json`, your marks from the dashboard's To-do tab, which the next run reads. The tab writes it:
  Chrome and Edge save it here as you mark, once you have chosen the file; other browsers download it, and you
  move it here;
- from journal selection, the journal ladder, the venue requirements and the shared record.

With `versions: immutable` the dashboard is kept the same way, and the edits a run applies go into a new
version beside your file (`paper_v2.md`), never into `paper.md` itself.

```
paper/
├── paper.md                  your manuscript
├── paper.dashboard.html      the latest run's dashboard
├── paper.review.docx         what needs you, in Word: proposals, questions, decisions
├── paper.changes.xlsx        every applied change, to filter
├── paper.proposed.md         the corrected version (your manuscript's own format)
├── paper.todo.json           your To-do marks, read by the next run
└── reviews/
    └── 20261024T101500Z-3f2a91c0/   one folder per run: index, reports, evidence
```

## Watching a run in Claude Code

In Claude Code 2.1.299 or newer, the plugin shows where a run stands while it works: a status line, a
**Manuscript Skills · run: <paper>** pane with each phase's progress, counts, the referees' recommendations, how many
decisions are held for you, the run's settings and buttons that open its outputs, a **Manuscript Skills ·
decisions** pane (the Decisions pane below), a band
above the prompt when the run waits for your answer or decisions wait for you, and a short notice as each
stage finishes. The band's **Open decisions** opens the Decisions pane: every decision with its whole
summary, each a row you click to open it: where it is, why, what it suggests, and buttons to answer it.
**Ask me in a new session** has Claude start a Claude Code session of its own for that one decision, titled
with the paper's name, which asks you the question with its options and makes the change you choose (in the
desktop app; in a terminal, where no session can be started, Claude asks you in the session you are in).
Each option the decision names has a button of its own, its number, beside the option's whole words ("1  Keep
the paragraph with the bridge", "2  Cut it to one sentence ...", from the decision's `options` or read from "Choose:
a, b, or c", "Either a, or b" or "a; or, narrower, b"), and a lone suggestion has one **Do this** button beside
it. Under each option stand the text as it is now and the text as it would read, both whole, or the passage the option
leaves, or what a figure or a move would replace; under **Or:** come **Leave the text as it is**, and **Write my own answer**, which puts the decision in the prompt box for your own words. An answered decision's summary is struck through, and so are the options not taken.
**Send answers to
Claude** sends the chosen options and leaves in one message, as yours, naming each option word for word, to the
session the pane is in. Once the run has made its dashboard, the pane and the dashboard's To-do tab list the
same decisions and share one file, `STEM.todo.json` beside the manuscript: an option marks a decision approved
there, with its words in the mark's reason (`Chose: ...`), and **Leave the text as it is** marks it redundant,
at once (the stages list a decision's options in `findings.json`, and the To-do tab, the Word review and the
Google Doc comments number them the same way), keeping every other mark in the file, and a
decision you marked in the To-do tab counts as answered in the pane, with your mark and reason on its row. A
decision you answer in the chat (in your own words, or asked in a session of its own) is marked there by Claude once
the change is made (`todo.py mark`), so it leaves the pane and the tab too. The
next run reads the file either way. The band, the panes and the
status line name the manuscript by its own name: the short name before the colon in its title
("Just-DNA-Lite: a Local-First Platform ..." reads "Just-DNA-Lite"), else its file's name (or its project's
folder where the file is just `manuscript`), then the version folder, never by what kind of paper it is. The
panes show its whole title, so a session that watches another paper's run says which paper waits for you; the progress pane is titled with the paper too and gives, whole, the manuscript's file, its folder and the run folder, to open by hand. The progress pane opens by itself in the session that runs the workflow, also when the run folder's path has spaces (a OneDrive folder on Windows) and when the session runs commands through PowerShell;
anywhere else, `/manuscript-status` opens it for the newest run of the folder's project, `/manuscript-status
PATH` for a run or project folder, and `/manuscript-status forget` stops watching. It only reads the run
folder; the one file it writes is the marks file beside the manuscript. Older Claude Code releases load the skills as before, without the view. Codex has no equivalent, so
Codex users do not get the view: there the run's state stays in the chat and the run index.

## More details

<details>
<summary><b>Example requests</b></summary>

For a prose edit:

> Edit the Discussion for clarity and readability. Preserve the claims, numbers, citations and
> uncertainty, and keep our voice. Show me what changed.

For deslop:

> Deslop the Discussion. Cut boilerplate and repeated AI phrasing while keeping our claims,
> uncertainty, numbers and citations. Show the consequential changes.

Use `manuscript-deslop` for a focused pattern check or cleanup, and `manuscript-prose-edit` for broader
language editing; either can list the patterns without editing. A prose edit run on its own ends by offering
a deslop pass for the patterns the draft already had and the edit left in place. If another installed plugin also offers
a "humanizer", name `manuscript-deslop` to get this plugin's version, written for manuscripts.

The catalogue also holds the problems an experienced referee kept meeting in LLM-assisted submissions to ICLR and
AISTATS in 2026. The first is a result followed by a list of what it does not show: one paper did it 17 times in
its main text, and the check now counts it. The others are a paper that never says why its problem matters,
paragraphs that carry many ideas, and many ablations of one comparison while the simplest baseline is never run.
It adds the packed syntax that Clark, Martin and Mahowald (2026) found in frontier models' output, with stacked
nouns and objects that act. The story tests and the simulated referees check the same problems at the scale of
the whole paper.

For a round with co-authors who comment on Google Docs:

> Pull what the co-authors commented on v0.5 in the Google Doc, show how v0.6 answers each comment, update
> the changelog from v0.5 so they can see what changed since the draft they read, and push v0.6 to the
> shared Drive folder.

> Which of the co-authors' comments on v0.7 had the run that produced v0.7 already caught, and what did it miss?

> I accepted some suggestions in the v0.7 Google Doc; open v0.8 and carry them into it.

The first time, the assistant asks once how the rounds reach Drive (rclone into the shared folder, a folder
Drive for desktop syncs, or by hand) and saves it with the project. Each round's comments are kept beside
it (`v0.5/comments.yaml`) under ids that never change (`C12` for a comment, `S3` for a suggested edit), so a
revision mark or a changelog row can name the comment it answers. A round revised several times before the
next one opens keeps one changelog from its start, extended each time, with the changes made after the
co-authors last read it marked.

For the review dashboard (manuscript-improve builds it at the end of every run):

> Visualize what this manuscript-improve run caught and changed so I can show my colleagues. Use the
> saved evidence, separate problems from edits, and show what remains open and what was not checked.

> Compare this run on v0.3 with our co-author's comments on the same version: which did it catch, which
> did it miss, and why.

> Give me the corrected version as a Word document with the review as comments, so my co-authors can
> accept or reject each change.

> Put the review into our Google Doc as suggestions and comments, so the co-authors can decide each change
> there.

For the figures:

> Check our figures as they will look in Bioinformatics: can every label be read in print, do the
> numbers match the text, and which figures should go to the supplement? Our plotting code is in
> analysis/. Don't change the figure files.

For the story:

> Our paper got boring after two rounds of referee comments. Compare it with the first draft from a
> reader's point of view, then make it interesting again without dropping any caveat the referees made
> us add. Keep the privacy angle; if another angle would read better, give us options.

For references:

> Verify the references in this manuscript. Check whether the sources support the main claims in the
> Abstract and Discussion, and distinguish incorrect citations from sources you could not verify.

For journal selection:

> Suggest journals for this computational aging paper. We can reanalyse public datasets but have no
> wet-lab budget. Compare scientific fit, publication costs and review speed. We used AI to revise the
> text, so explain the relevant writing policies too.

Journal selection reads the venues first and orders both ladders by a default you can see (speed, then
reach, AI-policy burden and cost) until you state your own priorities; it asks them once, among the
decisions at the end (what matters most, an impact-factor floor, who pays the fee and up to what amount),
reorders on your answer and keeps it in the shared record. A venue whose fee you would pay stays "depends"
until a budget is known, and no venue is left out for its AI rules unless you say so. Before handing a
ladder over, it reads each journal's validation requirements and each preprint server's screening rules (what
the server declines, and the papers it sends to another server) that nobody has read yet; a ladder that still
shows "could not be checked" for an unread rule says it is not finished, and ranks that venue below every
venue whose rules were read. A condition the paper itself can settle (a comparison with existing methods, an
ethics statement) is checked against the manuscript and marked met, partly met or not met, with the passage
that shows it, so a venue whose condition the paper meets fits. The plugin ships these rules for the
common preprint servers, and the preprint ladder warns when two servers may pass a paper back and forth, as
bioRxiv and medRxiv can with a tool paper about personal genomes. You can ask for a
fuller interview instead: what AI did in each section, which AI-policy burdens you refuse, and where
named colleagues publish. Journal adaptation checks whether a target journal's AI policy has changed
since it was last read.

Every venue fact a run reads (a fee, a review time, an article type, a referee form, a figure rule, an AI
policy) is kept in the plugin's journal catalogue with the page and the date it was read, so a later run reads
a page again only for facts that have grown old: an AI policy after 60 days, an impact factor after the yearly
Journal Citation Reports release, anything else after a year. An installed plugin keeps what its runs read in
`~/.config/manuscript-skills/venues.yaml` on Linux, beside your settings, which plugin updates never replace.

For adaptation to a journal:

> Prepare this manuscript for initial submission to [journal]. Apply its abstract and length rules,
> check the required statements and draft the cover letter. Use free-format submission if it is allowed.

To ask an editor before submitting:

> Draft a presubmission inquiry to [journal] asking whether it would consider this paper as a regular
> research article rather than for its database issue.

Cover letters and presubmission inquiries say what the paper shows in two or three sentences taken from its
Abstract and Results, why it fits the journal in the journal's own words (quoted from its author guide, with the
page and the date it was read) and every declaration the journal asks for in the letter. Each claim is traced to
the manuscript sentences it rests on, in a file beside the letter, and checked so that it says no more than they
do; templated phrases such as "We are pleased to submit" are flagged. A related paper is named only once its
identity is verified, and reviewers, funders and competing interests come only from you or the manuscript: what
nobody supplied stays as a marked gap, `[TO FILL: ...]`. You send the letter.

For a submission review:

> Review this manuscript before submission to [journal]. Prioritise problems that could affect the
> scientific conclusions or prevent review. Separate required fixes from optional improvements.

For reporting standards and availability:

> Check this genetic-association paper against the reporting guidelines that apply to it, and check
> that every accession, repository and package in the availability statement can be found.

For a simulated referee review:

> Show me what three referees at [journal] would send back on this draft, then what we should fix
> first. Tell me which concerns I can fix in the text and which need new work.

Without a named journal, the referees review for the journal in your shared record, or for each of the
top three journals on your ladder.

For a response to referees:

> We received a major revision. Plan it from this decision letter, keep the referees' numbering and
> list the decisions we need to make. Later, draft the response letter and check it against the revised
> manuscript.

For revision marks, where the manuscript keeps them:

> Which passages has no one checked since the AI rewrote them? Give Anna a PDF with those passages
> highlighted, and list the paragraphs no review round has touched.

For a scope or ethics question:

> This paper evaluates an annotation tool using my own publicly released genome. Check which
> requirements apply and clarify the wording so it accurately describes the study and data.

The policy-fit skill also helps with preprint screening decisions, including papers referred between
bioRxiv and medRxiv, and drafts factual clarifications based on the notices you received.

</details>

<details>
<summary><b>The full workflow, step by step</b></summary>

A request that names every stage:

> Use manuscript-improve to improve this paper for submission. Review the claims and references, check
> applicable policies, recommend suitable journals, edit the prose and adapt the paper to the chosen
> journal. Use our existing context, show the before/after changes and identify any decisions I need
> to make.

The stages:

1. **Review the draft and references.** The integrity, reference and reporting checks find unsupported
   claims, citation problems, inconsistent numbers, reporting gaps and missing material. A panel of
   simulated referees reviews the draft too, by default for this full workflow. Every figure is looked
   at as it will be printed and checked against its caption, the text and its code.
2. **Resolve scope and choose a journal.** Where the study raises clinical, ethics or privacy questions,
   the policy-fit assessment says which rules apply. The preprint servers and journals that fit your
   research and publication budget are then ordered into two ladders by your priorities, and the
   sections every venue on them shares are adapted. An existing target is used if you have one.
3. **Revise the paper.** Supported problems are corrected and the prose improved, with the results and
   their qualifications preserved; substantive claim changes are kept apart from language edits. Then
   the formulaic AI phrasing the draft already has is removed (deslop), and the story is checked against
   the version you started from and repaired within the direction you chose.
4. **Prepare for the chosen journal.** Its length, structure and section requirements are applied, and
   the required statements and submission materials drafted.
5. **Check the changes and show them.** The corrected version is built with every applied edit and
   every proposal as track changes, with one choice per contested passage. The affected citations,
   claims and submission requirements are then verified in it, and the dashboard shows what the run
   found, changed and left open.
6. **Finish for submission.** Once the code, data and results are final: archive the code release with a
   DOI, complete the declarations, the AI-use statement and the cover letter, and check the files you
   will upload. These items wait until then and do not hold up work on a draft.

The skills work on the same manuscript and share findings across these stages. Some stages may already be
done or unnecessary for your study. Preparing a manuscript does not submit it to a journal. When a
decision arrives, `manuscript-reviewer-response` takes over: it plans the revision from the referees'
comments, drafts the response letter and checks it against the revised manuscript.

For work that spans several sessions, the assistant can keep a small
[shared record](skills/manuscript-integrity-check/references/manuscript-record.md) beside the manuscript:
the chosen journal or the ladders, your priorities, completed checks and open issues, so later steps
reuse earlier work. It is created when the work spans sessions, when journal selection records your
priorities and ladders, or when you ask for it.

</details>

<details>
<summary><b>Stopping to review: by section, by stage, or before edits</b></summary>

By default the assistant completes the whole-paper task from the context you gave and asks only for
missing information that changes the work. You can ask it to stop for review instead, with a single
skill or the full workflow:

- **By section:** "Edit the whole paper, section by section. Show before/after changes for each section
  and wait for my response before moving on." You can also name a single subsection to work on.
- **By stage:** "Use manuscript-improve one stage at a time. Cover the whole paper at each stage and
  let me review the findings or changes before continuing."
- **Before applying edits:** "Prepare proposed changes separately. Show me the original and proposed
  text, and wait for me to accept them before updating the manuscript."
- **No edits at all:** "Report only, do not edit the paper." The run reviews and reports; it writes no
  corrected version and changes no file. Save it for the project with `edits: none`.
- **With an interview:** "Interview me about the decisions we need to make." This can cover journal
  priorities, scientific wording, restructuring or how to handle review findings, or only one decision
  or stage.

Changes are shown as a diff, as tracked changes where available, or as the original and revised passage;
for a stage such as journal selection, you review the recommendations and tradeoffs. Accepted edits and
decisions carry into the next step, and you can ask to revisit them.

While it waits for your answers, the assistant finishes the checks and edits that do not depend on them.
If it can ask while it works, it does; otherwise it presents the remaining decisions together at the end.
Only the dependent work waits, and silence never counts as approval.

</details>

<details>
<summary><b>What to share and which context to add</b></summary>

The skills read Markdown, plain text and LaTeX directly; with LaTeX, include the bibliography files,
because the reference checks read them. For Word or Google Docs, use a document connection your
assistant has or provide an export. For Google Docs, Claude's Google Docs connector is the one to turn on;
[what each Google connector can do](skills/manuscript-coauthors/references/google-docs-connectors.md). For a passage edit, paste the passage.

Include the supplements and, when the paper describes software or analyses, its code repository. The
simulated referees and the reference check read the supplementary files, including their reference
lists. With the repository, a number that matches no table, a quoted version or a description of what
the software ships is checked against the project's own files (benchmark tables, run logs, release tags,
the code that writes the output) before it is reported, and the assistant asks you only what those files
leave open. The code is context for the review; the skills do not edit it.

Add the context that matters to your request, for example a target journal, article type, publication
budget or deadline. For journal selection, say which additional analyses or experiments are feasible.
If you have already received an editorial decision, include the relevant comments. The assistant uses
what you provide and asks about missing facts that would change its answer.

</details>

<details>
<summary><b>How to read the results, and their limits</b></summary>

Reports quote the passage each finding is about, name its section, and link anything you need to open
(a DOI, a database record, a journal's policy page). The work is grouped by when you can do it: first
the science and the evidence, then the writing, then what depends on the chosen journal, and last what
waits until the code, data and results are final, such as archive DOIs, declarations, the AI-use
statement and the cover letter. Those last items are not problems with a draft.

You decide how to handle a journal's policy. If something you ask for conflicts with a journal's rule,
for example a ban on drafting text with AI, the assistant still does it, names the conflict once with its
practical consequence and lists it with your other decisions.

Prose editing aims to preserve your scientific meaning, including uncertainty and limitations. The
checks can flag altered numbers, citations and terminology, and claims that became stronger or lost a
qualifier. They help catch mistakes; review the edited text before you use it. A request for "punchier"
wording improves the prose without raising the certainty of a claim.

The simulated referees show objections early, while you can still act on them. Each reviews for a real
journal whose pages were read for it, and writes the report a referee would send: a recommendation
(accept, minor revision, major revision or reject), a summary, strengths, and major and minor concerns.
Every concern quotes the passage it is about and is checked against the rest of the paper before it
reaches you, and a second part turns the reports into your list of what to fix, in the order above. The
panel has never been calibrated against real editorial decisions, so it gives no scores, acceptance odds
or predicted decision, and its recommendations are labelled as coming from simulated referees. Concerns
that need new analyses or data are listed for you to decide on; nothing is added to the paper on your
behalf. The story skill's simulated readers do not replace scientific referees either.

Reporting guidelines are checked when they fit your study design; a missing checklist item is a
requirement only when your target journal asks for that guideline. Data under controlled access, such
as dbGaP or EGA, is reported as restricted, which the availability check accepts as a legitimate route.

Reference checking keeps a source's identity apart from its support for a particular sentence: a DOI
that resolves to the right paper does not establish that the paper supports your claim. The assistant
reads the relevant source material and says what it could not verify; a failed lookup alone is not
evidence that a reference was invented. A Crossref match for a reference without a working identifier
stays a candidate for you to confirm.

Journal coverage is strongest in bioinformatics, genomics, genetics and aging research. The catalogue
also includes preprint servers and policy notes for machine-learning conferences. Entries have sources
and dates, but some are incomplete and policies change, so the assistant checks the current requirements
that affect its recommendations and reports material uncertainties. Review-time comparisons distinguish
initial editorial decisions from decisions after external peer review.

For ethics and privacy questions, the assessment depends on what the study actually did, the data used
and the chosen journal. Public reanalysis, an author's voluntary release of their own data and research
involving recruited participants can raise different requirements. Applicable exceptions are considered;
a missing declaration alone does not establish that an approval was required.

AI-use statements draw on your account of what the tools did and the journal's required fields and
exemptions. The run's edits are not counted for it unless you ask, for example for a journal with a strict AI
policy. Then the part covering that run is pre-filled from what its stages changed, marked as covering that
run only, and you are asked once about your own use outside it. Nothing is pieced together from older
versions or commit history. Detector scores measure style and are often wrong: they cannot show who wrote a passage,
and a low score guarantees nothing at submission.

</details>

<details>
<summary><b>Settings and saved runs</b></summary>

On first use with a manuscript project, the assistant saves your answers in `.manuscript-skills.yaml`
in that project, and every skill reuses them, so a later skill or revision does not restart the
questions. Only what you answered is saved: a setting you skipped uses its default, unsaved, until you
choose. It asks again only when you request it or something no longer matches, such as a missing
source or a destination it cannot reach. Related papers can be linked without sharing or overwriting
their separate choices.

Ask the assistant to change a setting for one request or for the project. What you say in the
conversation overrides the project's saved choices, and those override your global defaults in
`~/.config/manuscript-skills/settings.yaml` on Linux. A one-run override is not a lasting preference.

| Setting | Choices (default first) | What it changes |
|---|---|---|
| `edits` | `apply`, `conservative`, `propose`, `none` | How much a run changes by itself. `apply` makes every change that needs no decision of yours: routine corrections, the corrections the evidence for a confirmed problem settles (a number, a citation, a claim reworded to what the results show) and the improvements within your direction (restructuring, a new emphasis, additions, cuts of boilerplate). You check them in `paper.changes.xlsx`, and the Word review keeps only your questions, the remaining proposals and your decisions. `conservative` is more cautious: it applies the routine and evidence-backed corrections (for the story stage, also edits that keep the paper's direction) and proposes the rest, each a comment; `propose` applies nothing and lets you approve each change one by one, with every edit and problem in the Word review; `none` is report only: every request becomes a review, each problem comes with the kind of change that would fix it, and no file of yours changes. Under every setting the paper's direction, which figures it has, new experiments and facts only you know stay your decisions, asked once at the end. Every mode but `none` ends with the corrected version as a separate file, which you can accept in one step ("fix everything"), and exact consequential before/after text is shown promptly in the chat, even with file reports. |
| `versions` | `in-place`, `immutable` | Where the edits a run applies go. `in-place` writes them into your manuscript file; the version before them is your last git commit or, without git, a copy saved beside it (`paper.pre-edit.md`). `immutable` never changes a file once written, for those who keep each version as a file of its own: the edits go into a new version beside it (`paper_v2.docx` becomes `paper_v3.docx`, `paper.md` becomes `paper_v2.md`), which the next run starts from, and the dashboard, Word file and corrected version of each run go beside the earlier ones under dated names instead of replacing them. |
| `reports` | `file`, `chat`, `both` | `file` saves each report and gives the headline and urgent findings in the chat; `chat` and `both` show the whole report there. The run evidence is saved in every mode. |
| `keep` | `everything`, `results` | What stays in a run's folder once it ends. `everything` keeps every intermediate file, which later steps and the dashboard read and which let you trace each finding; `results` keeps the index, the reports, the dashboard and the corrected version, and packs the rest into `evidence.zip` (see [What a run leaves in your folder](#what-a-run-leaves-in-your-folder)). |
| `peer_review` | `auto`, `on-request`, `off` | Whether a whole-manuscript improvement includes the simulated referee panel: three referees plus a defender, who tests their concerns against the paper. Focused tasks never expand into peer review. |
| `readers` | a skimmer, a potential user and an informed outsider | Who reads the paper for `manuscript-story`. Each reads in its own order and says where it would close the paper, not just where attention dipped. Save your own audiences with `project.py configure ROOT --reader "clinician: ..." --reader ...`. |
| `other_models` | none | Other models the simulated referees, readers and critics also run on, through [manuscript-other-models](skills/manuscript-other-models/SKILL.md): `project.py configure ROOT --other-model codex/gpt-6.1-sol`; `--one-model` returns to the host model alone. Every seat on another model sends the reading copy to its provider. |
| `coauthors` | none | Where your co-authors comment and how each round reaches them, for [manuscript-coauthors](skills/manuscript-coauthors/SKILL.md): `project.py configure ROOT --drive rclone --drive-remote gdrive --drive-folder-id LINK --release-doc "paper.md=Paper (v{round})" --release-file "build/paper.pdf=Paper (v{round}).pdf" --release-file "figures/*=Figures/"` (or `--drive folder --drive-folder PATH` for the folder Drive for desktop syncs, or `--drive connector`), `--round-folder v{round}` and `--release-build` for your own .docx build; `--no-coauthors` forgets them. The skill keeps each round's base commit, release date, Doc links and the dates it went to the co-authors beside them. |

Every run has an index and one subfolder per applied skill. Reports, the simulated readers' and
referees' actual responses, checks, contradictions, blocked sources, failed attempts and before/after
passages stay there to inspect, and the assistant's reply links the index and reports. Failed commands
are kept after a successful retry, and stages that did not run or did not finish are labelled.
`runs.py validate RUN --final` checks the delivered files and panel coverage; it cannot establish
scientific correctness or verify that the conversation actually displayed an excerpt.
`project.py resolve SOURCE --json` shows the settings in force without changing them. The shared
[project and run contract](skills/manuscript-integrity-check/references/project-workflow.md) has setup,
command examples and the limits of these checks.

</details>

<details>
<summary><b>Other ways to install, and what else the checks need</b></summary>

To install in Claude Code directly from this repository instead of the DNA Seq marketplace:

```bash
claude plugin marketplace add dna-seq/manuscript-skills
claude plugin install manuscript-skills@manuscript-skills
```

In Codex, to add the whole **DNA Seq Genomics** catalog instead, paste
`https://github.com/dna-seq/dna-seq-claude-marketplace` as the marketplace source and install
**manuscript-skills** from it.

The plugin installs all twenty-one skills. The automated checks need [uv](https://docs.astral.sh/uv/) on
the computer running the assistant; their dependencies install on first use. Building a PDF from a
marked manuscript also needs the document tools [pandoc](https://pandoc.org/) and
[tectonic](https://tectonic-typesetting.github.io/), which uv does not install. Looking up references
and current journal policies requires internet access. Ask the assistant to check the setup if needed.

</details>

## Citing

If Manuscript Skills helped with a paper, please cite the version you used. GitHub's **Cite this repository**
button, on the right of the repository page, gives the reference in APA and BibTeX from
[CITATION.cff](CITATION.cff):

```bibtex
@software{kulaga_manuscript_skills,
  author  = {Kulaga, Anton and {DNA Seq}},
  title   = {Manuscript Skills},
  year    = {2027},
  version = {0.106.0},
  url     = {https://github.com/dna-seq/manuscript-skills},
  license = {MIT}
}
```

A DOI for each release, archived on Zenodo, will be added here once the archive is set up.

## Development

`uv run pytest` runs the offline tests of every script, and, where Claude Code 2.1.299 or newer is on PATH
(or named in `CLAUDE_BIN`), `claude plugin validate .` and `claude plugin test .` for the progress view in
`hooks/progress/`. Behavioural evaluations of the skills, with
seeded manuscripts and clean controls, are described in [evals/README.md](evals/README.md). The survey of
related projects behind the current design is in [docs/](docs/skill-landscape-2026-10.md).

## Licence

[MIT](LICENSE). Journal policies remain governed by the journals' own published guidance. Design ideas
borrowed from other projects are credited in [NOTICE](NOTICE).
