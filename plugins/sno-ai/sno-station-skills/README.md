# Sno Agent Skills for Claude Code, Codex, Antigravity, Grok Build, OpenCode and Hermes Agent

Sno Agent Skills give Claude Code, Codex, Antigravity, Grok Build, OpenCode and Hermes Agent instructions for reviewing code, simplifying changes and handing work to another agent.

**Read in other languages:** **English** · [中文](docs/readme/README.zh-CN.md) · [Deutsch](docs/readme/README.de.md) · [Español](docs/readme/README.es.md) · [Français](docs/readme/README.fr.md) · [Русский](docs/readme/README.ru.md) · [한국어](docs/readme/README.ko.md) · [日本語](docs/readme/README.ja.md) · [繁體中文](docs/readme/README.zh-TW.md)

Install all the skills without Sno Station. This asks no questions:

```bash
npx -y skills add sno-ai/agent-skills -y
```

To install just one, replace `<name>` with a skill name like `less-is-more`.

```bash
npx -y skills add sno-ai/agent-skills --skill <name> -y
```

To pick from a list instead, run this. It asks a few questions in your terminal:

```bash
npx skills add sno-ai/agent-skills
```

Run these in your project folder, or add `-g` to install for every project. The standalone plugin holds 13 skills that run without Sno Station ([which ones](#install-as-a-plugin)); most of the others call Sno Station programs.

For all skills and their programs, tell your agent `install sno.ai from GitHub: https://sno.ai/install/skills`.

- [`peer-review`](skills/J-peer-review-and-audit/peer-review/) — An AI from another vendor reviews your change in a fresh session. Reviewers take turns, and the ones whose findings turn out real get picked more often. Works on its own; with Sno Station it checks quota first.
- [`less-is-more`](skills/J-peer-review-and-audit/less-is-more/) — Keep the code that solves the problem and cut unnecessary complexity.
- [`rotate-agent`](skills/S-communication-and-handoff/rotate-agent/) / [`handoff`](skills/S-communication-and-handoff/handoff/) — Pass the task and the exact commit to another agent before a usage limit stops the work.
- [`think-deeper`](skills/T-delegation-and-work-orders/think-deeper/) — For questions outside your own field: it puts an expert's follow-up questions to its own answer first, then shows you a better question to approve.

## The skills

| Category | Skills |
|---|---|
| [Peer Review & Audit](#j--peer-review--audit) | `agentic-walkthrough`, `cross-vendor-security-audit`, `e2e-red-triage`, `first-principles-review`, `less-is-more`, `owner-intent-audit`, `peer-review`, `test-writer` |
| [Build & Rollout](#m--build--rollout) | `e2e-environment-preflight`, `codex-coder`, `medic`, `python-coder`, `rust-coder`, `shellscript-coder`, `sno-cli`, `ts-coder` |
| [Communication & Handoff](#s--communication--handoff) | `handoff`, `heartbeat`, `join-talk`, `reach`, `rotate-agent`, `subscription-quota-check`, `tag-team` |
| [Reporting & Visibility](#h--reporting--visibility) | `agentic-time-estimate`, `away-brief`, `catch-report` |
| [Delegation & Work Orders](#t--delegation--work-orders) | `charter`, `cos`, `cos-review`, `cos-watch`, `deliver`, `pl`, `pl-audit`, `pl-dispatch`, `pl-env`, `pl-watch`, `think-deeper` |
| [Retrospective & Improvement](#r--retrospective--improvement) | `rem-reflect`, `cos-evolve`, `pl-analyze` |

[The skills](#the-skills) · [Install](#install) · [Stories from our own machine](#i-went-to-bed-they-changed-shifts) · [What changes for you](#what-changes-for-you) · [The pain, and what fixes it](#the-pain-and-what-fixes-it) · [Built to be trusted](#built-to-be-trusted) · [For skill authors](#for-skill-authors) · [License](#license) · [These skills and Sno Station](#these-skills-and-sno-station)

[![GitHub stars](https://img.shields.io/github/stars/sno-ai/agent-skills?label=stars&color=eab308&labelColor=3b3b3b)](https://github.com/sno-ai/agent-skills/stargazers)
[![latest release](https://img.shields.io/github/v/release/sno-ai/agent-skills?label=release&color=2dd4bf&labelColor=3b3b3b)](https://github.com/sno-ai/agent-skills/releases/latest)
[![license Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-97ca00.svg?labelColor=3b3b3b)](LICENSE)
![self-tested before every release](https://img.shields.io/badge/every%20release-self--tested-3b82f6.svg?labelColor=3b3b3b)
![agents Claude Code, Codex, Antigravity, Grok, OpenCode, Hermes](https://img.shields.io/badge/agents-Claude%20Code%20%C2%B7%20Codex%20%C2%B7%20Antigravity%20%C2%B7%20Grok%20%C2%B7%20OpenCode%20%C2%B7%20Hermes-f0a04b.svg?labelColor=3b3b3b)

## What changes for you

You keep working exactly as before, in whichever agent you like. Then:

1. **You finish a change and want it checked.** Say "peer-review this". A reviewer from another
   vendor reads it cold, reports what would break in real use, and the author fixes the root
   cause, round after round, until the review comes back clean. If a reviewer is out of quota,
   the next one takes over by itself.
2. **You start a long run before bed.** Say "arm rotate-agent". If the working agent's quota
   drops to the threshold overnight, it hands the task to an available agent in routing-table order,
   with the brief verified before a single file is touched.
3. **You want it done at a set time.** Say the time: "check the build tomorrow at 9", or
   "write the report every morning at 7". An agent starts at that time and does it, with the
   conversation open or closed. `sno heartbeat --due` shows what is scheduled. This part of Sno
   Station is called Finish; the [guide](https://github.com/sno-ai/sno-station/blob/main/docs/finish.md)
   has the details.
4. **You come back.** Say "away brief". One page, at most 60 lines: what got done, what is
   stuck and why, what waits for your answer, and what it cost in quota.
5. **You have a job for someone else.** Say "write a charter". You get one file that says what
   to deliver, what is out of bounds, what you already decided, and how each success check will
   be proven. Any agent can then `deliver` it, and every check is proven by a recorded real run.
6. **Every night, the team looks back.** The nightly loop reads the day's sessions from all your
   agents, finds the mistakes that repeat, and proposes lessons and skill changes. In the
   morning you accept the ones you like with `sno rem-reflect accept <id>`. Nothing changes
   without that accept.

## The pain, and what fixes it

*Last updated 2026-10-23.* Every line in the left column is a real complaint from r/ClaudeCode, r/codex or r/ClaudeAI in the week of October 20, 2026. The right column is what runs on our own machines, free and open source, to make it stop.

| What people said this week | What fixes it | Where |
|---|---|---|
| “Ran out of my 5-hour limit within 30 minutes.” | Stop sending the biggest model to do everything. Opus plans and reviews; Codex writes the code, called as an agent from the same session. When one subscription runs dry, the other picks the task up from the same memory. | `codex-coder`, `sno reach call` |
| “Lost 10 hours of overnight work to ‘this model is at capacity’.” | At 2% of its quota the working agent writes a handover brief and wakes the selected agent, which continues from the exact commit. You were asleep. | `rotate-agent` |
| “1,100 files, 30,000 lines. I don't have the token budget to review their PRs.” | Whoever pushes, reviews first: the author runs a review by another vendor, in a fresh session that never saw the conversation, and fixes what comes back before anyone else looks. | `peer-review` |
| “A reviewer subagent checked every commit for two weeks. 86 runs, it stopped exactly one.” | A harness reviewing itself finds nothing real. The reviewer is always a different model in a different harness, with none of the author's chat. | `peer-review` |
| “Codex never finishes a review.” | Hard caps written into the skill: 3 rounds on code, 5 on a plan, 1 on tests, then it stops and waits for a person. A run that has written nothing for 15 minutes is killed as stalled. | `peer-review`, `codex-coder`, `heartbeat` |
| “Codex treats every byte like a criminal.” | Speculative safeguards, blockers and hashes are the first thing the review deletes. Nothing goes in without an observed failure asking for it. | `less-is-more` |
| “When Claude says it won't change something, is that reason stored anywhere Codex reads next time?” | Every finding is filed once. The agent that checked it marks it real or wrong, a wrong one with the evidence, and your ruling replaces the agent's. A finding raised again updates its row instead of coming back as new, and earlier rulings are handed to the next review. | `peer-review` findings ledger |
| “It said done. Nothing happened.” | A task carries a written list of success checks, each answered pass or fail by a real run. An agent saying “done” counts for nothing. | `pl` work orders |
| “Tomorrow it makes the same mistake it made today.” | Every night a separate model reads the day's sessions, turns your corrections into one-line lessons, and you approve what stays. The bottleneck is us. | Self Learning (`R` skills) |
| “Half my subagents were glorified one-liners with a fresh context window.” | Procedures live in skills, not subagents. Two agents remain, for plan and execution, and for review, because those two splits are the ones that pay. | the whole set |

Each skill in the right column is in this repository, free to copy into your own agents. The memory they share, the quota watch that fires the handover, and the nightly run that writes the lessons live in [Sno Station](https://github.com/sno-ai/sno-station); [install that](#all-skills-with-sno-station) and every skill here comes with it, so you get the whole experience at once.

## I went to bed. They changed shifts.

*From Sno Station's own repository, the night of 2026-09-18.*

![The quota watch reading down to the threshold every five minutes, and the handover firing at 2%](https://raw.githubusercontent.com/sno-ai/sno-station/main/docs/evidence/rotation-quota-watch-2026-09-18.png)

One of our agents was deep into a long build when its weekly quota ran almost out. It did not
stop and wait. It wrote a handover note: what was done, what was half-done, the exact commit to
continue from. Then it woke a different agent.

One thing went wrong, and it is the part worth reading. The new agent started editing before it
had confirmed the handover. The first agent caught it, paused it, rewrote the note and handed
over again, properly. A quarter of an hour later the second agent was working, and it picked up
from the first unfinished task, not from the beginning. We were asleep for all of it.

That night ran on four skills that ship here: `subscription-quota-check` read the quota
without spending it, `heartbeat` took a reading every five minutes, `rotate-agent` decided when
and to whom, and `handoff` moved the work. Every quota reading, both versions of the note and
the commits are published in
[Sno Station's evidence folder](https://github.com/sno-ai/sno-station/tree/main/docs/evidence/rotation-2026-09-18).

## Three AIs read the same file. One of them saw the bug.

We took a file with a bug we had already fixed, and gave the broken version to three reviewers.
Claude came back with five problems. Grok had six. Gemini had four, and one of the four was the bug.

So `peer-review` doesn't pick one reviewer and stay with it. Say "peer-review this" and:

- **The next round goes to fresh eyes.** A reviewer that has already read your change goes to the
  back of the line, and one that hasn't seen it comes first.
- **Whoever is right gets picked more.** Each finding is checked and marked real or wrong. The
  reviewers whose findings hold up go first more often. The others still get their turns, because
  next time it may be one of them.
- **Out of quota? The next one takes it.** Same if a reviewer is signed out, hangs, or answers
  without a verdict. One reviewer once replied with a single sentence saying it was about to start, and
  that was counted as a clean review. That is a failed review now.

It doesn't catch everything. We tried five of our own old bugs this way in December 2026, that one included. In two of
them somebody found what we had fixed. In the other three, nobody did.

The reviewer always works in a fresh session that never saw the conversation, and it is never from
the author's own vendor. An agent reviewing itself brings the same habits it wrote the code with.

One case we published: three passes by one agent missed a known high-severity bug or set it
aside, and one reread by an agent from another vendor sent it back. The record is under
[cross-vendor-security-audit](#cross-vendor-security-audit--a-security-audit-that-rereads-what-it-threw-away).

`catch-report` puts numbers on it: how many problems the second agent caught, next to how many
the agents caught in their own work, kept apart and never added together.

## You decide who checks whose work.

One file, `~/.config/sno/agent-harness-routing.toml`, decides for every agent whom it turns to for a review, a
pair partner, a second look or a takeover, and in what order. Six agents take part: Claude Code, Codex,
Antigravity (`agy`), Grok Build (`grok`), Hermes Agent and OpenCode.

```toml
[agents.claude-code]
model = ["claude-opus-5-5", "claude-sonnet-5-5"]         # the first is the default; the next takes over when it runs out
[agents.agy]
model = "gemini-4-neon-high"                          # Antigravity can also run Claude; tie the one you want
[agents.grok]
model = "grok-4.7"
[agents.opencode]
model = "openai/gpt-6.1-sol"

[routes]
default     = [ { codex = 1, claude-code = 1 }, { agy = 2, grok = 1 } ]
claude-code = [ { agy = 1 }, "default" ]               # Claude asks Antigravity first
codex       = [ { grok = 1 }, { claude-code = 1 }, "default" ]
```

- **Order, share and pins.** A row is tried group by group; inside a group, agents share the work by weight. A
  row that ends in `"default"` falls through to the default row; one that does not is a fixed pairing.
- **Reviewers take turns, and results decide.** Under the default row, a reviewer whose findings proved real is
  picked more often, and a second round goes to one that has not seen the work yet. Write a row for an agent and
  its reviews keep your order.
- **Quota first.** Every agent's quota is read before it gets work, per model where the vendor counts models
  separately. No quota, signed out, a timeout or an empty answer all mean the same thing: the next one takes it.
- **A different vendor, always.** A review, a second look or a pair partner is never from the author's own
  vendor, judged by the model that actually answered, not the agent's name. When none is left you get one
  refusal naming every agent and why, never a quiet same-vendor review. A takeover may stay on the same vendor,
  so quota running out never stops the work.
- **Models, not just agents.** Each agent is tied to the model you name. Antigravity and Hermes Agent can run several
  vendors' models, so they take part only once tied to one; OpenCode uses its own configured model if you name none. Give an agent a list of models and the first is its
  default; when that model's own quota runs out, the next one in the list is used. OpenCode's free models have a usage cap of their own; when one is reached, the next one takes over.
- **You never write it by hand.** `sno setup` writes a starter table from the agents you have installed and signed
  in to, and `sno update` adds new ones without touching your lines. Tell any agent in plain words how you want the
  work split; it changes the file and shows you at once who now comes first, who is skipped and why.

## I yelled at my agent last night. It took notes.

You correct an agent today. Tonight the `rem-reflect` skill reads the day's sessions, finds the
mistakes that keep repeating, and proposes changes to the agents' own skills. In the morning you
approve the ones you want with `sno rem-reflect accept <id>`. Nothing changes without that accept.

![Self Learning reporting what it learned and changed, 2026-09-18](https://raw.githubusercontent.com/sno-ai/sno-station/main/docs/evidence/rsi-self-repair-2026-09-18.png)

That is a real report from our own machine. Two things the owner had been frustrated about that evening
were rules in the live skills by the next morning, after the owner accepted them. Nobody typed
them in.

The next day it checked its own homework.

![The next morning: Self Learning measures whether yesterday's own changes helped, 2026-09-19](https://raw.githubusercontent.com/sno-ai/sno-station/main/docs/evidence/rsi-skill-impact-2026-09-19.png)

It looked at the three skills it had changed the day before. The two that had been used again
showed no failures, and the third had not been used yet.

## Install

### All skills with Sno Station

Copy this prompt into your agent's chat:

```text
Install sno.ai from GitHub: https://sno.ai/install/skills
```

This installs Sno Station and sets up every skill, plus the programs they call,
for the supported agents it finds on your machine.

Or paste this command into your terminal:

```bash
curl -fsSL https://sno.ai/install/skills | sh
```

**Already have Sno Station?** Run `sno setup` to install the skills into your agents.
Run it again if you add another agent later.

**On Windows?** Sno Station runs inside WSL2; paste the command there.

### Install one skill

Use the copy button on either prompt below, then paste it into your agent's chat.
Your agent finds and installs the skill; you do not need to download or copy files yourself.

**`peer-review`** checks code, plans and documents with a reviewer from another model vendor.
It works on its own on Linux: it needs `python3`, `jq` and one logged-in agent from another vendor.
Sno Station adds the rest.

| | The skill alone | With Sno Station |
|---|---|---|
| **Who can review** | Codex, Claude Code, Antigravity, Grok Build | Those four, plus OpenCode and Hermes Agent, in an order you can set |
| **Quota** | Not read; it finds out by trying | Read first; an agent with none left is skipped |
| **After the review** | You carry on yourself | Agents can hand the work over before a limit stops it, and run checks on a schedule |

We ran both on the same file on December 24, 2026, when our Codex had used up its weekly limit. The skill
alone called Codex anyway. With Sno Station, Codex was skipped and Antigravity did the review. Both
reviews caught the worst bug: a cleanup line that could delete from the root folder.

```text
Install the peer-review skill for this project with this command:
npx -y skills add sno-ai/agent-skills --skill peer-review -y
Then check that an agent from another vendor is installed and logged in, and tell me what is missing
before installing anything else.
```

**`less-is-more`** helps your agent write less code and remove unnecessary complexity.
It can run without Sno Station.

```text
Install the less-is-more skill for this project with this command:
npx -y skills add sno-ai/agent-skills --skill less-is-more -y
```

**`tag-team`** puts two agents on one task: one builds, the other reviews, and they settle the
findings between themselves. It needs Sno Station's Reach program. The prompt checks for it first.

```text
Install the tag-team skill for this project with this command:
npx -y skills add sno-ai/agent-skills --skill tag-team -y
Then check that `sno reach pair --help` works and tell me what is missing
before installing anything else.
```

Supported agents for Sno Station: Claude Code, Codex, Antigravity, Grok Build, OpenCode, Hermes Agent, Cursor and
OpenClaw; the first six take part in routing (who reviews and who takes over). Each skill declares
what it needs from the agent. Setup uses that declaration to install it fully, install it in a reduced
form, or skip it when the agent cannot run it.

Updates come by themselves: `sno` updates itself when it finds a newer release. The full
command list is in [Sno Station's command reference](https://github.com/sno-ai/sno-station/blob/main/docs/sno-commands.md).

### Install as a plugin

Claude Code:

```bash
claude plugin marketplace add sno-ai/agent-skills
claude plugin install sno-agent-skills@sno-ai
```

Codex:

```bash
codex plugin marketplace add sno-ai/agent-skills
codex plugin add sno-agent-skills@sno-ai
```

`sno-agent-skills` holds every skill; most of them call Sno Station programs, so install Sno Station too.
For just 13 skills that run without Sno Station, install `sno-agent-skills-standalone@sno-ai` instead. Those 13 are `peer-review`, `less-is-more`, `owner-intent-audit`, `agentic-walkthrough`, `first-principles-review`, `e2e-environment-preflight`, `e2e-red-triage`, `charter`, `shellscript-coder`, `ts-coder`, `python-coder`, `rust-coder` and `test-writer`.

## Skill guides

[skills/README.md](skills/README.md)

### J · Peer Review & Audit

*Colleagues review each other's work, and nothing counts as done until it passes audit.*

#### [peer-review](skills/J-peer-review-and-audit/peer-review/) — a reviewer from another vendor, and a fix loop until it is clean

- **Truly independent.** The review runs in a fresh session with none of the author's
  conversation, and only an answer from another model vendor counts. There is no same-vendor
  fallback.
- **Hunts what actually costs you.** It walks the ordinary path first, with the real inputs your
  system produces, before it spends a minute on exotic edge cases. Data loss, silent wrong
  results and broken main flows come first; style is not on the list.
- **Every finding has to earn its place.** Each one states how a real user reaches it, what
  breaks, and an honest attempt to refute it. Nothing the reviewer says is dropped or softened;
  a suspected false positive is labelled, not hidden.
- **Gets better at choosing.** It remembers whose findings were real over the last 90 days and sends
  more work to those reviewers. Ask your agent for the peer-review scores to see who caught what. If
  you wrote an order of your own in the routing table, it keeps yours.
- **Cuts before it adds.** It lists what the change added that nobody needed, first, and keeps
  "must fix now" apart from "also found", so a review never turns into a pile of new code.
- **Works on documents too.** Specs, plans and migration manifests get a structured report:
  what would make an implementer ship the wrong thing.

*Use it when:* you finished a change, a plan or a spec and want it checked before it lands.

#### [less-is-more](skills/J-peer-review-and-audit/less-is-more/) — the least code that works, and a knife for the rest

- **Climbs a ladder before writing a line:** is it needed at all, is it already in the
  repository, does the standard library do it, does the platform do it, does an installed
  dependency do it. Only then the minimum code that works.
- **Cuts what an agent over-built:** one-implementation interfaces, config knobs for values that
  never change, scaffolding "for later", checks and gates that block the real work.
- **Spends your test budget wisely:** the smallest test that proves the change, not a full suite
  run as reassurance.
- **Runs both ways by itself:** "write" or "fix" builds, "review" or "simplify" cuts, and after
  building it cuts its own diff before handing it over.

*Use it when:* any coding task, or when you say "too complex" or "what can we delete".

#### [owner-intent-audit](skills/J-peer-review-and-audit/owner-intent-audit/) — is this what you actually meant?

- **Checks meaning, not wording.** A plan can keep all your nouns and still describe a
  different product. This catches a condition that became unconditional, an example that
  became the whole boundary, a prohibition that quietly disappeared.
- **Finds the debts agents leave behind:** work nobody asked for, documents that no longer match
  reality, decisions nobody can reach, and "done" claims with no evidence behind them.
- **Plans and code alike:** requirement documents, designs, task lists, test plans, or a diff an
  agent wrote.

*Use it when:* before you approve a plan or merge an agent's work.

#### [agentic-walkthrough](skills/J-peer-review-and-audit/agentic-walkthrough/) — everything says "success", and you still are not sure

- **For the quiet failure no test catches:** a job that starts, finishes, writes a trace, passes
  its own checks, and touches nothing.
- **Takes the program's seat:** walks the path hop by hop, finding every switch, default and
  fallback that can turn the work into a silent no-op.
- **Makes each hop prove itself** with one narrow observation that only the real thing could
  produce: the stored row, the database file actually opened, the API call that actually left.

*Use it when:* a run reports success and you need proof it did the work.

#### [first-principles-review](skills/J-peer-review-and-audit/first-principles-review/) — challenge the idea before it becomes code

- **Researches first,** then re-derives what you actually need without borrowing the proposed
  solution.
- **Sorts every constraint** into hard limit, owner preference, or inherited habit, and tests
  every load-bearing assumption against evidence.
- **Ends with one clear verdict:** proceed, reframe, simplify, replace, split, test first, or
  stop, plus a recommended direction and the evidence that would overturn it.
- **Hands off cleanly:** a written report and a structured summary ready for whoever writes the
  requirements next.

*Use it when:* a design or product idea is about to harden into a plan. You start it by name.

#### [e2e](skills/J-peer-review-and-audit/e2e/) — end-to-end runs that fail for real reasons only

- **`e2e-environment-preflight`** checks the external services, hosts, browser sessions, model
  endpoints and agents before the first test runs, so a long suite never fails on a dead
  dependency.
- **`e2e-red-triage`** handles the rare failure the checks could not predict. It stops the
  guessing and splits the result into its two halves (accepted versus done, stopped versus
  crashed, empty versus unreadable), then decides: product bug, or a new environment check.

*Use it when:* you run end-to-end suites against real services.

#### [test-writer](skills/J-peer-review-and-audit/test-writer/) — tests that can actually go red

- **Real over mocked:** the real parser, filesystem, database or service whenever the repo can
  provide it; a mock never stands in for the thing being tested.
- **Every assertion can fail:** it checks returned content, saved state and real side effects,
  not call counts, and never loosens an assertion to make a test pass.
- **Runs what it wrote, nothing more:** the narrowest command for the changed test, not the
  whole suite, and the report says what ran and what it showed.

*Use it when:* you ask an agent to write or fix tests, fixtures or evals. It works on its own,
without Sno Station.

#### [cross-vendor-security-audit](skills/J-peer-review-and-audit/cross-vendor-security-audit/) — a security audit that rereads what it threw away

**Three Claude passes missed a published high-severity bug. One Codex pass over what Claude
threw away found it.** On this bug every extra Claude pass repeated Claude's own reason for
dropping it; the second vendor brought a different one.

We audited follow-redirects 1.16.1, which has a known bug
([GHSA-mrwp-f3q8-3g9p](https://github.com/advisories/GHSA-mrwp-f3q8-3g9p), high, fixed in 1.16.2):
a list of secret headers built in another JavaScript realm is treated as empty, so the caller's
API key follows a redirect to another host.

- Claude, first audit: never saw it.
- Claude, second audit: saw it, then filed it as "hardening, not a finding".
- A fresh Claude rereading everything set aside: agreed, "caller misuse".
- Codex, auditing alone: never saw it.
- **Codex rereading what Claude set aside: disagreed, traced it through the source, and sent it
  back for validation.**

That last step is what this skill adds to Cloudflare's security-audit skill (used under its MIT
license; same audit, evidence bar, validators and report). Before the report, a model from the
other vendor rereads every item the audit set aside, read-only, and must answer every one;
anything it brings back is validated again. If validation rejects it again, the report lists it
under "Reviewers disagree" with both reasons, and you decide.

Two projects, three known bugs: a story, not a rate. On the other project either vendor's
reviewer recovered the bug. When Claude's first audit never looked at the bug, the reread of
that audit did not find it either.

*Use it when:* you want a full security audit of a codebase. With Sno Station it picks the
other-vendor reviewer that still has quota; without it, it calls Codex from Claude Code or
Claude Code from Codex, and says so when only one vendor was available.

### M · Build & Rollout

*Get the team set up on any workstation with one step, build what the work needs, then roll it out to every machine.*

Setup itself is the `sno setup` command, not a skill. Two of these keep the machine healthy and
make the `sno` command easy for your agents to drive; the rest write the code: one hands it to
Codex, four write it in Shell, TypeScript, Python or Rust.

#### [medic](skills/M-build-and-rollout/medic/) — is my agent team healthy? One line per answer.

- **Checks everything a team needs** in about ten seconds: tools installed, skills installed,
  skill commands runnable, hooks configured, messaging live, both vendors' quota readable, temp
  space free.
- **Every problem comes with its fix:** `WARN` or `FAIL`, what is wrong, and the exact command
  that fixes it.
- **Reads, never touches.** It installs, repairs, starts and stops nothing. You decide what to
  fix.

*Use it when:* on a new machine, when agents stop reaching each other, or when a long run will
not start.

#### [sno-cli](skills/M-build-and-rollout/sno-cli/) — your agent drives `sno` correctly the first time

- **Never out of date:** the agent reads the exact commands and flags from the installed `sno`
  itself, not from memory.
- **A task map and recipes** for install, update, health checks, accounts, skills and the
  nightly loop.
- **Your choices stay yours:** it operates the tool, it does not decide your settings for you.

*Use it when:* you ask an agent to install, update, check or configure Sno.

#### [codex-coder](skills/M-build-and-rollout/codex-coder/) — Claude plans, Codex writes the code

- **One session, two vendors:** Claude Code keeps the plan and the conversation and starts a
  plain `codex exec` run for the coding, so the expensive model is not the one typing.
- **Picks the language for you:** Shell, TypeScript, Python or Rust, from the files the task
  touches; a language skill of yours is used when it is installed.
- **A stalled run is caught:** Claude Code is told about progress while the run works, and a
  run that has written nothing for 15 minutes is killed and started once more.

*Use it when:* your Claude quota runs out halfway through the coding, or you want Codex to
write what Claude planned. It runs without Sno Station too; the progress
reports while it works come from Sno Station's `heartbeat`.

#### [shellscript-coder](skills/M-build-and-rollout/shellscript-coder/), [ts-coder](skills/M-build-and-rollout/ts-coder/), [python-coder](skills/M-build-and-rollout/python-coder/), [rust-coder](skills/M-build-and-rollout/rust-coder/) — code that fits the repo it lands in

- **Reads before it writes:** the repo's own runtime, versions, helpers, callers and tests come
  first, so the new code looks like the code around it.
- **Small on purpose:** no compatibility shims, no options nobody asked for, no helper that
  already exists two files over.
- **Done means a command passed:** every claim in the report traces to a check it actually ran
  in your repo; it never reports done over a failing check.

*Use it when:* you want an agent to write or change production code in one of those four
languages. They work on their own, without Sno Station, and `codex-coder` picks the right one
for each task.

### S · Communication & Handoff

*People talk through a shared inbox, and when one is out the other takes over with full context.*

These skills run on Sno Reach, the messaging layer Sno Station installs: each agent gets an
address, sends stored messages to other agents' inboxes, and can wake another agent to read
them. No daemon, no server.

#### [handoff](skills/S-communication-and-handoff/handoff/) — hand a task over without losing a thing

- **Captures the whole state:** what is done, what is half-done, uncommitted changes, the
  decisions you already made, and what is out of bounds.
- **The receiver writes nothing until the release is verified,** so two agents never edit the
  same work at once.
- **The sender really leaves.** After release it stops; there is no second owner hovering.
- **Works even when the sender is already gone** (quota refused, crash, closed window): the
  `sno handoff-checkpoint` progress record lets a fresh agent continue from the first
  unfinished task.

*Use it when:* one agent must give its task to another.

#### [rotate-agent](skills/S-communication-and-handoff/rotate-agent/) — never lose a long run to a quota limit again

- **Acts while the sender is still alive.** It watches the remaining quota every few minutes and
  hands over at a threshold, not after the refusal, when it is too late to write a brief.
- **Routing:** Review and takeover use `${XDG_CONFIG_HOME:-~/.config}/sno/agent-harness-routing.toml` with `claude-code`, `codex`, `agy`, `grok`, `hermes`, `opencode`. Takeover may stay on the same vendor.
- **Bounded:** it fires once, and you can limit how long the watch runs.
- **A safety net for missed windows:** if the window was missed, `sno rotate-agent-resume`
  starts the replacement from the progress record on disk.

*Use it when:* a long run must finish even if one vendor's quota runs out. Needs both CLIs
logged in and tmux.

#### [subscription-quota-check](skills/S-communication-and-handoff/subscription-quota-check/) — how much quota is left, without spending any

- **Stops the worst habit:** finding out you are out of quota by making a real call and reading
  the error.
- **Reads every routed agent's quota:** Claude Code, Codex, Antigravity, Grok Build, Hermes Agent and
  OpenCode, and tells you when each one resets. Claude now answers in under a second.
- **Honest about stale numbers:** it checks whether the reading is current or last-known, and
  says which.
- **Never polls on its own,** so it never earns a rate limit of its own.

*Use it when:* you ask, or right after a vendor refused work.

#### [heartbeat](skills/S-communication-and-handoff/heartbeat/) — progress reports from long runs, delivered into the conversation

- **Two shapes:** report every N minutes (training, a long build, a generation queue), or watch
  until something finishes.
- **A task at a set time:** tell the agent a date or a clock time, once or repeating. It writes
  the task down, and an agent starts at that time even after the conversation is closed.
- **Ticks land where you are:** each reading arrives in the agent's conversation, not in a log
  nobody reads.
- **Hard to misuse:** intervals are in minutes, and a seconds-sized number is refused instead of
  silently waking your agent every few seconds.

*Use it when:* something long is running unattended and you want to hear from it, or a task
has to happen at a time you will not be there for.

#### [reach](skills/S-communication-and-handoff/reach/) — agents talk to each other

- **Start a Claude Code or Codex agent** with its own address and working folder.
- **Send work and read replies** through stored messages, or talk to a live agent right now.
- **Messages carry no extra authority:** a message never widens the task you gave.

*Use it when:* one agent needs to contact, start or wait on another.

#### [join-talk](skills/S-communication-and-handoff/join-talk/) — make any agent reachable in one command

- **One line out:** `joined <address>`. Tell other agents that address and they can reach this
  terminal.
- **Safe to repeat:** running it again from the same terminal changes nothing.
- **Clear refusals:** when it cannot work, it says exactly why.

*Use it when:* you opened an agent by hand and want others to reach it.

#### [tag-team](skills/S-communication-and-handoff/tag-team/) — two agents on one task, one builds and one reviews

- **One command:** `sno reach pair "the task"` starts both agents in the current folder, each
  in a tmux window you can open and watch.
- **Argued over before it reaches you.** The reviewer reads the result and the changed files
  and answers with concrete defects or an explicit no-defect result; the two keep exchanging
  fixes and reviews between themselves, and your agent asks the reviewer before calling it clean.
- **Always two vendors.** The routing table picks the builder and a reviewer from another vendor. When no
  other vendor is usable, the pair refuses before starting anyone and names each agent and why.
- **Does not call it clean too early.** A first review with findings is reported as open; no
  third reviewer, and no second pair because the first review had not arrived yet.

*Use it when:* a task is worth a second opinion and you do not want to carry it between agents.

### H · Reporting & Visibility

*Everyone can see what got done, who caught what, who covered for whom, what's in progress.*

#### [away-brief](skills/H-reporting-and-visibility/away-brief/) — one page when you come back

- **Four sections, at most 60 lines:** Done, Stuck, Needs you, Spend.
- **What waits for you is never pushed off the page** by a long list of finished work.
- **"Done" is only what is real:** in git, in a delivered work order, or in a finished progress
  record. Not what an agent said.
- **Shows what the night cost:** run `sno away-brief mark` before you leave, and the next page
  shows the quota spent since.

*Use it when:* after sleep, a meeting, or a long unattended run.

#### [catch-report](skills/H-reporting-and-visibility/catch-report/) — is the second agent worth it? Here are the numbers.

- **Two counts, side by side:** problems the other model caught in review, and moments when an
  agent caught its own mistake.
- **Never inflated:** the two are kept apart, never added together, and when a part could not be
  measured it says so instead of reporting zero.
- **Quotes the biggest catches** by title, from the review records already on your machine.

*Use it when:* you want the week's review results, or need to justify running two agents.

#### [agentic-time-estimate](skills/H-reporting-and-visibility/agentic-time-estimate/) — real estimates for agent work

- **Agent wall time, not human-developer time:** how long this will take an agent, and how much
  longer the running job needs, measured before guessed.
- **Clock times you can trust:** every time shown to you comes from `sno report-time`, in your
  own zone with UTC beside it.

*Use it when:* you ask "how long?" or "when will it be done?"

### T · Delegation & Work Orders

*A lead delegates work as work orders, and decides who takes each job.*

#### [charter](skills/T-delegation-and-work-orders/charter/) — one file that says what done means

- **Keeps your words.** It never invents a decision, a fact or a requirement, and asks one
  question at a time only when the answer would change the outcome.
- **Success checks you can run:** each one names what will be observed, where and how, and is
  answered pass or fail.
- **No ceremony:** nothing goes in unless someone can name the failure it catches.
- **Any kind of project:** software, documents, campaigns, research, operations.

*Use it when:* work needs a written brief before someone else does it.

#### [deliver](skills/T-delegation-and-work-orders/deliver/) — carry a charter to a proven result

- **The charter's checks are the definition of done,** and nothing else is.
- **Every check proven by a recorded real run,** tracked with `sno deliver-proof`.
- **A receipt you can read:** `sno deliver-proof receipt <charter>` lists every check as passed,
  failed, could not be tested or not checked. Run it yourself; it does not ask the agent.
- **One independent review,** then an honest close: what passed, what did not, and why.
- **Picks up where someone else stopped:** if an earlier agent left a progress record, it
  continues from the next unfinished step instead of starting over.

*Use it when:* a charter is released and someone has to do it.

#### [pl](skills/T-delegation-and-work-orders/pl/) — a Project Lead agent for one line of work

- **Runs up to four executor agents,** one charter each, serially or in parallel.
- **A family of five more skills:** `pl-dispatch` opens and schedules the work, `pl-watch`
  supervises agents in flight, `pl-audit` checks acceptance before anything closes, `pl-env`
  fixes the environment the work runs in, and `pl-analyze` writes the root-cause analysis when
  something goes wrong.

*Use it when:* one project needs several agents working under one lead. You start it by name.

#### [cos](skills/T-delegation-and-work-orders/cos/) — a Chief of Staff: the one agent you talk to

- **One conversation for you,** in your language. It coordinates one to three Project Leads in
  parallel and brings you only the hard decisions: money, direction, red lines.
- **A family of three more skills:** `cos-watch` keeps every Project Lead alive and on schedule,
  `cos-review` reviews the night's decisions in one pass when you come back, and `cos-evolve`
  turns management failures that repeat into enforced rules.

*Use it when:* you run several workstreams and want one point of contact. You start it by name.

#### [think-deeper](skills/T-delegation-and-work-orders/think-deeper/) — get the answer you would reach if you knew what to ask

- **Drafts the plain answer, then questions it.** What is this for, what happens the day after, who
  has to accept it, is it even required? It answers each one from something it opened, and marks
  what is only its own judgment.
- **Others read the draft.** The expert, the person who decides, the other side: each reads it fresh,
  on another vendor's model when you have one installed.
- **Shows what changed and a better question, then waits.** Strike lines or approve, and you get the
  answer that survived. If nothing changed, it just answers.
- **Tells you how far the answer gets you.** The final answer is questioned the same way, and says what
  it won't do for you and what would make it wrong.

*Use it when:* you ask about a field you don't know, or want a more rigorous answer. Name it, or ask
for a deeper version.

### R · Retrospective & Improvement

*The team looks back at its own work and turns lessons into rules and better practice.*

#### [rem-reflect](skills/R-recursive-self-improvement/rem-reflect/) — the nightly loop: your agents learn from their own sessions

- **Once a day,** it reads this machine's agent sessions (Claude Code, Codex, Cursor, Hermes Agent and OpenClaw), finds the failures and
  corrections that repeat, and turns them into lessons and proposed skill changes.
- **You approve everything:** `sno rem-reflect accept`, `reject` or `tbd` for each one. Nothing
  changes without your accept.
- **Lessons come back when they matter:** an accepted lesson is shown to the agent at the start
  of the next session, for this project or for all of them.
- **You choose what leaves the machine.** In `local-first` mode nothing is sent to Sno; a few of
  the night's sessions go only to your own Claude Code or Codex account to draft the lessons.
  In the other two modes, at their default sharing level, it uploads session text (common secrets redacted first, best effort)
  and your installed skills to Sno's cloud for stronger judgments. Turn uploading off at any
  time with `sno station consent off`. The skill lists exactly what it reads and sends.

The family skills `pl-analyze` (incident analysis for the Project Lead) and `cos-evolve`
(repeated failures into rules) also belong here; they ship with `pl` and `cos`.

*Use it when:* always on, once `sno setup` has armed the daily run.

## Built to be trusted

Every unit in a release passed the same checks before it was published:

1. the repository carries its `LICENSE` and `NOTICE`;
2. the unit is copied whole, with its family members and per-agent differences intact;
3. nothing personal survives: no home paths, owner names, internal hosts or hard-coded models,
   and no Chinese, Japanese or Korean characters;
4. every skill's header parses, and its declaration of what it needs from the agent is valid;
5. each skill's own self-tests pass on that clean copy, not on the author's machine;
6. a stamp, `PUBLISHED.json`, is written last with the self-test count and digests of the
   contract and the payload.

A skill that fails a check is not published. The stamp is written by the release build, never by
hand. All skill text is in English, and your agent follows it in whatever language you talk to
it in.

## For skill authors

### Layout

```
skills/
  README.md                     the category index
  <category>/<unit>/
    skill/                      one skill: SKILL.md, references/, scripts/
    skills/<member>/            or a family of skills that ship together
    overlay/claude|codex/       per-agent differences, when a skill needs them
    public-bin/                 one file per `sno <file name>` command the skill provides
    PUBLISHED.json              the stamp, written into the release archive by the build
registry.yaml                   unit -> category code (and tier)
scripts/
  requirements-contract.json    the contract every requires: block is checked against
LICENSE                         Apache-2.0
```

Category codes are fixed, in this order: J M S H T R. They appear in directory names and in
`registry.yaml`.

### Declaring what a skill needs

Every `SKILL.md` starts with a `requires:` block. `sno setup` reads it to decide, per agent,
whether to install the skill:

```yaml
requires:
  programs:
    - {name: reach, min_version: "2.0"}                          # Sno Station programs the skill calls
  harness:
    - {slot: 4.shell, need: required}        # what the agent itself must be able to do
```

- **programs** are Sno Station programs installed next to the skills and run as `sno <name>`:
  `reach`, `heartbeat`, `subscription-quota-check`, `report-time`.
- **min_version** is the minimum version of the named Sno Station program required by the skill.
- **slots** name an agent ability: `4.shell` (run shell commands), `4.file-read-write` (read and
  write files), `4.background-processes` (run a command in the background),
  `2.pre-turn-context-injection` (add text to the agent's context before each turn) and
  `3.reader-to-agent-delivery` (output of a background reader reaches the agent).
- **need** is `required` (an agent without the slot does not get the skill), `preferred` (the
  skill is installed and works in a reduced way) or `optional` (only a convenience).

## License

Apache-2.0. Open source, edge to edge. See [LICENSE](LICENSE).

## These skills and Sno Station

| You want | Go here |
|---|---|
| The whole workstation, and what runs on which agent today | [sno-ai/sno-station](https://github.com/sno-ai/sno-station#what-you-can-use-today-and-where-it-stops) |
| Agents that message each other, across windows and computers | [Sno Reach](https://github.com/sno-ai/sno-station/blob/main/apps/reach/README.md) |
| Work that starts at a time you name | [Finish](https://github.com/sno-ai/sno-station/blob/main/docs/finish.md) |
| Every `sno` command the skills call | [Command reference](https://github.com/sno-ai/sno-station/blob/main/docs/sno-commands.md) |
| The raw records behind the stories above | [Evidence folder](https://github.com/sno-ai/sno-station/tree/main/docs/evidence) |
| To ask something, or show what you built | [Discussions](https://github.com/sno-ai/agent-skills/discussions) |
| A small first change to make | [Good first issues](https://github.com/sno-ai/agent-skills/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) and [CONTRIBUTING.md](CONTRIBUTING.md) |

With [Sno Station](https://github.com/sno-ai/sno-station), agents from different vendors share memory, message each other and pick up each other’s work.
[Install it with every skill](#all-skills-with-sno-station).
