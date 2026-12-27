<div align="center">

<img src="assets/icon.svg" alt="Switchr logo" width="88">

# tailor-resume

**Tailored to the job. True to you.**

Your AI agent tailors your resume to a job posting, asks about the work you left out,<br>
and checks every line against what you really did.

**Tried and tested with over 1,700 Claude sessions.**

[![License: MIT](https://img.shields.io/badge/license-MIT-1b3fa0)](LICENSE) [![Security: A on Skills Directory](https://www.skillsdirectory.com/api/skills/tryswitchr-tailor-resume/badge)](https://www.skillsdirectory.com/skills/tryswitchr-tailor-resume)

<img src="assets/how-it-works.gif" alt="An old resume lies on a blue copier, with the skill's questions and the person's answers in the tray. The lid closes, a light scans it, and a new page comes out with her answers in yellow: 900 requests a second, 180 to 45 ms, purchases up 6.4%, 3 problems caught." width="840">

</div>

```bash
npx skills add tryswitchr/tailor-resume
```

Works in Claude Code and Codex, where we tested it. Other agents that read `SKILL.md`, such as Gemini CLI, Cursor and GitHub Copilot, should work the same way. It needs Python 3 and Chrome, Edge, Brave or Chromium to make the PDF. [Other ways to install](#install)

## Try it

Put your notes or your current resume in a folder, open your agent there, and say:

```text
Tailor my resume to this job and tell me what I'm missing: <paste the job description>
```

These work too: "Make my resume one page", "Do I fit this job?", "Review my CV" and "Will an ATS be able to read this?"

Starting from nothing? Write a page of plain notes about your work and ask for a resume from them.

## See it work

The people are made up. The words are from real runs, shortened.

### An engineer who left out her best numbers

> Tailor my resume to this job and tell me what I'm missing.

![A finished one-page resume beside its report. The verdict is a strong match, worth applying. Three gaps are listed with their size, the largest being that the job is remote in Europe and she is in Istanbul. Below is the next question to answer.](assets/page-and-report.png)

The first report said "a stretch for the Senior title". She answered five questions, and it became "a strong match". [Read the whole run](examples)

### Someone with only rough notes

> Make me a one-page resume from notes.md.

![Rough notes beside the finished one-page resume. The notes say payouts used to fail a lot and support tickets went from about 40 a week to under 10; the resume says so in one clean line. The notes say the CTO decided on RabbitMQ, and the resume says he helped choose it.](assets/from-notes.png)

His notes say the CTO chose RabbitMQ, so the page says he *helped* choose it.

### Someone who only wants to know if they fit

> Do I fit this job?

![A verdict, "It's a stretch as things stand", above a table of gaps. The job needs a commute to Toronto three days a week and she is in Montreal, which could rule her out. Accessibility and automated UI testing are big gaps. Years of Android experience are likely no gap.](assets/do-i-fit.png)

A straight answer, with the thing that could rule her out first, and no resume she didn't ask for.

## Why it works

**It checks every line against your own words.** AI rarely invents a job. It upgrades a word. Your notes say "responsible for backups", a draft says "own backups", and every later copy inherits it until an interviewer asks. This skill rechecks the whole page, including lines nobody touched that day, and shows you each one it changed.

![A resume page with two corrections. "Own backups of the main PostgreSQL database" becomes "Responsible for backups", because the notes say "responsible for backups". "Saved an estimated ₹3 lakh a year" is crossed out, because the notes say "maybe 3 lakh, that's a guess".](assets/every-line-checked.png)

<sub>Lines from a real run. The person is made up.</sub>

**It asks for what you left out.** Most people leave out half of what they've done, because it feels ordinary to them. The skill writes the page first, then asks five questions, best first. They're about your work, not about keywords:

> "What did the cloud bill go from and to after you moved the jobs, and how much did traffic grow meanwhile?"
>
> "Who designed the test framework the three of you use, and how many teams depend on it?"

**It answers the posting, item by item.** Each thing the employer asks for that you truly have gets a visible place, in their words, with your number beside it.

## What you get

- **A one-page PDF and its editable source.** Your original stays as it was. The text and spacing are set to the largest size that fits.
- **Lines to check.** What the page says, what you said, and what it did about the difference.
- **A straight answer on fit.** Strong match, worth applying, or a stretch, and why.
- **Every gap, sized.** What the posting asks for, what you show, and how big the gap is.
- **Five questions.** Answer them and it reworks the page.

## Does it help?

We tested it with Claude models playing the recruiters and the applicants, so read these figures as a lab test, not as hiring results. We ran it against Claude with no skill, the best-known resume skill ([ResumeSkills](https://github.com/Paramchoudhary/ResumeSkills)), the most-starred single one we found ([resume-tailoring-skill](https://github.com/varunr89/resume-tailoring-skill)), and the closest to ours in purpose ([tailored-resume](https://github.com/emrekgn/tailored-resume-skill)). Two made-up people that no tool had seen applied for two jobs each. Every tool tailored the same resume, the person answered its first five questions, and the tool finished the page. Then a recruiter saw the posting and the unlabelled pages, in shuffled order, three times per job.

| | Ranked first | Average rank | Lines that overstate |
|---|---|---|---|
| **tailor-resume** | **12 of 12** | **1.0** | **0** |
| tailored-resume | 0 | 2.6 | 0 |
| resume-tailoring-skill | 0 | 2.8 | 2 |
| No skill | 0 | 4.2 | 3 |
| ResumeSkills | 0 | 4.4 | 2 |
| Ours, before any questions were answered | 0 | 6.0 | |

The recruiter would call the person every time, whichever tool finished the page, and never from the page made before the questions. The recruiter here was Claude Fable. With Claude Opus, ours came first in 8 of 8. You can check all of it: [every page, answer and reading](comparison).

**A second test, against two more tools.** We then ran two new made-up people, two jobs each, against [Reactive Resume's own skill](https://github.com/reactive-resume/skills) and [AI Job Search](https://github.com/ai-job-search-dev/ai-job-search), with the same rules.

| | Ranked first | Average rank | Lines that overstate |
|---|---|---|---|
| **tailor-resume** | **17 of 20** | **1.2** | **0** |
| AI Job Search | 2 | 2.7 | 0 |
| Reactive Resume's skill | 1 | 3.0 | 0 |
| No skill | 0 | 3.2 | 0 |

All three we lost were for the same job. Both of those tools do far more than tailor a resume, which this doesn't measure. [Every page and reading](comparison/second-test) is here too.

**A third test, after we fixed what lost us that job.** Version 1.1.0 against the version before it and Reactive Resume's skill, on three more people with two jobs each.

| | Ranked first | Average rank | Lines that overstate |
|---|---|---|---|
| **tailor-resume 1.1.0** | **19 of 30** | **1.4** | **0** |
| Reactive Resume's skill | 11 | 2.0 | 0 |
| tailor-resume 1.0.2 | 0 | 2.6 | 0 |

Reactive Resume's skill came first on two of the six jobs, and beat our older version here. [What changed, and every page](comparison/third-test).

**Read this with care.** These are small tests, and results move with the people and the jobs. Earlier versions lost this same kind of test. After the first one, we changed how the skill handles headlines, headings, private details and progress messages. The later tests used the changed version. The biggest gain came from answering the questions, whichever tool asked them, so if you take one thing from this page, answer them.

**Can software read it?** Four PDF readers (pypdf, pdfminer, pdfplumber and MuPDF) each recovered the name, contact details, employers and dates from every page the skill made here. To see what software reads from the resume you have now, try Switchr's free [ATS checker](https://tryswitchr.com/ats-checker?from=github), which doesn't upload it.

The skill ships with [five test cases](skills/tailor-resume/evals) you can run yourself.

## How it works

1. **Gathers facts** from your notes, older resumes and what you say, and keeps what you confirm in `resume-facts.md` for next time.
2. **Reads the posting**, looking first for anything that would rule you out.
3. **Writes a copy** that answers the posting. Skills you have under another name get the posting's word for them.
4. **Checks every line** against your words for involvement, size and certainty.
5. **Fits the page** and reads the text back from the PDF, as hiring software would, if you have `pdftotext`.
6. **Reports and asks** five questions, then reworks the page with your answers.

All its instructions are in [SKILL.md](skills/tailor-resume/SKILL.md), about ten minutes to read.

## Install

**Claude Code**, as a plugin:

```bash
claude plugin marketplace add tryswitchr/tailor-resume
claude plugin install tailor-resume@tailor-resume
```

**Codex**, as a plugin:

```bash
codex plugin marketplace add tryswitchr/tailor-resume
codex plugin add tailor-resume@tailor-resume
```

**Any agent, for every project:**

```bash
npx skills add tryswitchr/tailor-resume -g
```

**Claude on the web and desktop:** download this repository, zip the `skills/tailor-resume` folder, and upload it where you manage your skills in Claude's settings. We haven't tested this one, and it may not be able to make the PDF there.

**By hand:** copy `skills/tailor-resume` into your agent's skills folder, such as `~/.claude/skills/`.

**What it needs:** Python 3.8 or later, which your Mac may already have, and Chrome, Chromium, Edge or Brave. Installing [poppler](https://poppler.freedesktop.org) (`brew install poppler` or `apt install poppler-utils`) lets it read the finished PDF back. We tested it on a Mac. It should run on Windows and Linux, and we'd like to hear if it doesn't.

If you keep your resume in Word or LaTeX, it's told to edit a copy of that with whatever your agent has for those files. We've tested the built-in template and HTML resumes most.

## Privacy and safety

- There is one script, [render.py](skills/tailor-resume/scripts/render.py). It uses only Python's standard library, and blocks network requests while it prints your resume.
- It writes the PDF you name and, when fitting, one setting in the HTML file, using a temporary copy that it deletes.
- Your agent reads your resume to do the work, so its text goes to the company that runs your agent.
- If you paste internal messages to explain your work, it's told to keep budgets, customer names, incidents and other private details off the page, and to tell you what it left out. Read the page yourself before you send it.
- It never applies to a job or sends anything for you.

## Questions

**Will it get me past the ATS?** It uses the posting's own words where they're true of you, and gives a single-column PDF whose text reads in the right order. Nobody can promise more than that.

**What if I ask it to exaggerate?** It tells you what would make the claim true and offers the strongest wording that already is. If you confirm something from your own knowledge, it uses it.

**Is it only for engineers?** It was made with software engineers in mind, and tried on analysts, managers and a product manager too. Nothing in it is limited to them.

**Can it do cover letters?** No. It does one thing.

## Who makes it

[Aashish Gupta](https://www.aashishgupta.tech), who is building [Switchr](https://tryswitchr.com/?from=github), the resume builder your AI agent can use. This skill is free and works without Switchr. If your resume already lives there, it can edit it there.

Found a line it should have caught? [Open an issue](https://github.com/tryswitchr/tailor-resume/issues) with the notes and the line, using made-up details.

## License

MIT. The template uses [IBM Plex Sans](https://github.com/IBM/plex), under the [SIL Open Font License](skills/tailor-resume/assets/fonts/OFL.txt).
