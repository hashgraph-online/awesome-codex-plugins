<p align="center">
  <a href="https://arekom.github.io/mr-feedback/"><img src="docs/banner.png" alt="Mr. Feedback, with a bowler hat. Your next PR should be better than your last. A plugin for Claude Code and Codex that learns from your PR reviews." width="100%"></a>
</p>

<p align="center">
  <a href="https://arekom.github.io/mr-feedback/#demo">▶ Demo video</a> ·
  <a href="https://arekom.github.io/mr-feedback/">Website</a> ·
  <a href="https://arekom.github.io/mr-feedback/docs/">Docs</a> ·
  <a href="https://arekom.github.io/mr-feedback/use-cases/">Use cases</a> ·
  <a href="#install">Install</a> ·
  <a href="#use-it">Use it</a> ·
  <a href="#contribute">Contribute</a>
</p>

<p align="center">
  <a href="https://claude.ai/customize/plugins/id/e767ce99-6322-4b07-89be-e37e7a02c558%40anthropic-plugin-directory?via=directory"><img src="https://img.shields.io/badge/Claude_Code-plugin_directory-D97757" alt="In Anthropic's plugin directory"></a>
  <a href="https://chatgpt.com/plugins/plugins_6b1ceec9bbf4819196e06c2d8ab81147"><img src="https://img.shields.io/badge/Codex-plugin_directory-1a1a1a" alt="In OpenAI's plugin directory"></a>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Farekom%2Fmr-feedback%2Fmain%2Fplugins%2Fmr-feedback%2F.claude-plugin%2Fplugin.json&query=%24.version&label=version&color=2ea44f" alt="Current version"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/arekom/mr-feedback" alt="MIT license"></a>
  <a href="https://github.com/arekom/mr-feedback/stargazers"><img src="https://img.shields.io/github/stars/arekom/mr-feedback?style=social" alt="GitHub stars"></a>
</p>

**Mr. Feedback** is a free, open-source plugin for [Claude Code](https://claude.com/claude-code) and [Codex](https://developers.openai.com/codex) that learns from code review. Give him the comments on your PR or MR, and he fixes the code, drafts replies in your voice, posts the ones you pick and turns the useful comments into rules. Before you open the next one, he checks it against them.

He works with any code host. In Claude, use him in the desktop app, the terminal or VS Code.

**He's in beta** until version 1.0, so commands and rule files may still change. The [changelog](CHANGELOG.md) lists what's new, and [bug reports and ideas](https://github.com/arekom/mr-feedback/issues) are welcome.

**We went through 1,500 PRs from Django, Kafka and 8 other big open source projects. Almost 1 in 3 review requests had been asked before.** [See the results](https://arekom.github.io/mr-feedback/use-cases/).

If he saves you a review round, [a star](https://github.com/arekom/mr-feedback/stargazers) helps other developers find him.

## Install

### In Claude Code

**[Add to Claude](https://claude.ai/customize/plugins/id/e767ce99-6322-4b07-89be-e37e7a02c558%40anthropic-plugin-directory?via=directory)**

Mr. Feedback is available in Anthropic's directory. Press **Add**, then start a new session in Claude Code, signed in with the same claude.ai account. Sessions you already had open may not show him. In the terminal, you can run `/reload-plugins` instead. If your terminal uses a different Claude account, install him there too: run `/plugin` and search for "feedback".

**Using an API key, or want him in one repo only?** Type this in Claude Code instead. It needs version 2.1.275 or later.

```
/plugin install mr-feedback --marketplace arekom/mr-feedback
```

To turn him on in a single repo, run this in your terminal from that repo. It needs version 2.1.292 or later. The setting goes into `.claude/settings.local.json`, so keep that file out of git.

```sh
claude plugin install mr-feedback --marketplace arekom/mr-feedback --scope local
```

### In Codex

**[Add to Codex](https://chatgpt.com/plugins/plugins_6b1ceec9bbf4819196e06c2d8ab81147)**

Mr. Feedback is in OpenAI's plugin directory. Add him there, then start a new Codex session.

Or run these in your terminal, then start a new Codex session:

```sh
codex plugin marketplace add arekom/mr-feedback
codex plugin add mr-feedback@mr-feedback
```

The commands start with a dollar sign there: `$mr-feedback:respond`, `$mr-feedback:check` and `$mr-feedback:rules`. Your rules live outside the repo, so Codex asks before it saves them. Both apps use the same files.

### Update

- **Added with "Add to Claude":** start a new session.
- **Installed from `/plugin` in the terminal:** run `claude plugin update "mr.-feedback@anthropic-plugin-directory"`, then start a new session.
- **Installed from GitHub:** run `claude plugin update mr-feedback@mr-feedback`, then start a new session.

- **In Codex, installed from GitHub:** run `codex plugin marketplace upgrade mr-feedback`, then start a new session.

Your rules stay as they are. A new version reaches Anthropic's directory once the directory has reviewed it, usually within a day or two of the release.

## Use it

### After a review: respond

Switch to your PR's branch, start a new session and run:

```
/mr-feedback:respond
```

Add the review in any of these forms:

- **A link or a PR/MR number**, if a CLI or connector for your host is already set up
- **Screenshots**
- **Pasted comments**

Then:

1. **Check his work.** Each comment gets a fix where it makes sense, and a reply that says what he changed. If a request looks wrong or goes against what the rest of your repo does, he says why and leaves it to you. Nothing is committed yet.
2. **Pick the rules to keep.** He proposes general rules based on the comments and points out repeats. Each new one comes with a suggestion (Keep, Maybe or Skip) and a short reason. He saves only the ones you agree to.
3. **Push and send.** Say "commit, push and send all", or pick replies by number. He commits in the groups you choose, pushes, then posts each reply in its own thread, so you never leave the chat. He sends only the replies you pick, and never before the fix they talk about is pushed. You can still copy them by hand.

**Joining a project midway?** Ask him to learn from past PRs, such as "learn from the last 20 merged PRs", or give him several links. He reads them without replying or changing code, groups the comments that keep coming up into rules, and saves nothing until you agree. Each PR is logged, so it's never counted twice.

**Already answered the review?** Run him anyway. He tells you there's nothing left to reply to, checks that the fixes you promised are in the code, and still learns the rules and your writing style. Run him again on the same PR and he picks up where you left off: what's fixed stays fixed, he won't redo replies you've sent, and a rule you said no to doesn't come back.

**A big review?** Twenty comments is fine. Comments you've already answered get a line each, and if there are lots of rules to suggest, you see the top five and the rest by name.

**Someone else's PR?** He only suggests rules from it, with no replies or fixes.

**Reviewed by an AI?** A bot's words never shape your rules, and he drafts no replies to bots unless you ask. What people do about a bot's comment does count: a fix someone wrote at that spot, or a reply saying why not. Working alone, fixing the same kind of point on 3 PRs makes it a rule worth approving. If the PR's branch isn't the one checked out, he drafts the replies and leaves the code alone.

### Before your next PR: check

```
/mr-feedback:check
```

He compares what you've changed on this branch, committed or not, with the rules you've saved and the ones your team shares in the repo. With stacked PRs, he leaves the lower PR's changes out. For each conflict he shows the line, the rule, why your team cares and who asked for it on which PR, with a link back to their comment when he read the review from your code host. He checks nothing else: no bug hunting and no rules of his own. Add `--review` and he also runs Claude Code's code review on the same changes, with your rules and its bugs in one report.

It's a report. He fixes only what you agree to, doesn't commit it and never blocks you. If a rule looks out of date, he says so and offers to reword or retire it.

**Reviewing someone else's PR?** Give him the link: `/mr-feedback:check <link>`. He drafts comments in your writing style for anything that goes against your rules, and leaves the code alone. Pick the ones you agree with and he posts them to the PR, or copy them yourself.

### See and change your rules: rules

```
/mr-feedback:rules
```

He lists the rules saved for the repo you're in, your rules for this repo first, then your rules for all of that owner's repos, then the rules shared with your team. Your own rules show how often each one has come up and who raised it. When he offers to retire a rule nobody has raised in a while, he says who raised it and links back to their comment. He also points out rules that disagree and rules with no reason saved. Tell him why one matters and he saves the reason, so `check` can explain it next time. To see only some of them, add a topic: `/mr-feedback:rules tests`.

You can ask him to add a rule of your own, such as `/mr-feedback:rules add: no default exports, they're hard to rename`, and to edit, approve, lock, retire or bring back a rule, move it between one repo and all your repos, or share it with your team: `/mr-feedback:rules share R-001`. He shows you the change first and saves it only if you agree.

**Same rule in several repos?** Ask `/mr-feedback:rules which rules repeat across my projects?` He compares your rules with the other repos in the same owner's folder, groups the ones that mean the same thing however they're worded, and offers to make one a rule for all of them. He shows only repo names, rule ids and counts, never another repo's reviewers, PRs or client names, and he only looks when you ask.

### Cost

There's no separate fee. He uses the Claude or OpenAI account you already work with.

## Replies that sound like you

He drafts replies the way you write them. He looks at your own earlier comments in the repo if your host's tool is set up, or you can paste 3 to 5 replies you've sent. He shows you what he noticed, such as length, tone and emoji, and saves it only if you agree. If you'd rather give small, finished fixes a 👍 reaction than a reply, tell him once and he'll do that too, after your yes.

The result is a short `voice.md` next to your rules. It describes habits and never quotes your messages. Edit it whenever you like. If you reword one of his drafts, tell him what you sent and he'll suggest an update.

## Rules

Rules are plain Markdown files on your machine, kept outside your repos:

```
~/mr-feedback/<host>/<owner>/rules.md          # yours, for all of that owner's repos
~/mr-feedback/<host>/<owner>/<repo>/rules.md   # yours, for one repo
```

- A rule is saved for the repo unless you say it's for all your repos under that owner. When two of your rules conflict, the one closest to the repo wins. A shared rule beats both.
- The folders follow your repo's `origin` address. New folders are all lowercase, and a folder you already have with capitals keeps working. On a fork, or after a repo is renamed or moved, tell him which key to use and he can save it in that clone's local git settings, so you're asked once.
- These files are the only rules he uses. He never treats `CLAUDE.md`, `AGENTS.md`, the assistant's memory or another tool's rules as his own, and never writes to them. If a rule and those instructions ask for opposite things, he says so and lets you choose.
- Both files are private to you, so teammates never see them. "Team" only ever means the shared rules below. If you ask him to move a rule "to the team", he asks which you mean: your own rules for all those repos, or sharing it.
- He reads only the files for the repo you're in. The one exception is when you ask which rules repeat across your projects: then he reads the rules of the other repos in the same owner's folder, and nothing outside it.
- Each rule says what to look for, why, who asked and on which PR, with their username and a link to the comment when the review came from your code host. You can check that in the file at any time.
- He suggests approving a rule once two different reviewers have raised it. One reviewer on several PRs keeps it proposed, and he tells you so you can approve it yourself. Working alone, the same kind of point on 3 different PRs is enough. A proposed rule that came up on two or more PRs is never offered for retirement as stale. Reviewers are told apart by their username on your code host when he has it, so one person under two names counts once and two people with the same name count twice.
- If you keep ignoring a rule, he suggests dropping it. If two different people write that the team does it differently now, or you do on 3 PRs when you work alone, he says it may be outdated and asks whether to keep, reword or retire it. Nothing is retired without your OK. Add `locked: true` to a rule to keep it for good.
- Before 0.7.0 the files were in `~/.claude/review-memory`, or in the folder you had set yourself. If you have files there, copy everything inside that folder to `~/mr-feedback`.

### Shared rules

Rules your team agrees on can live in the repo, so everyone gets them with a `git pull`:

```
.mr-feedback/rules/a11y/label-icon-buttons.md
.mr-feedback/rules/api/keep-api-calls-in-hooks.md
```

- Ask `/mr-feedback:rules share R-001` and he writes the rule into the repo as a change for you to commit or open a PR for. Nothing is committed or pushed unless you ask.
- One file per rule, so rules added at the same time rarely touch the same file. The path is the rule's id, such as `a11y/label-icon-buttons`, so there are no numbers to clash. Before sharing, he looks for a shared rule that already says the same thing and offers to link to it instead.
- A shared rule holds only what to look for, why, and maybe a made-up example, which files it covers and when it doesn't apply. Its name, path and any commit message he writes leave out reviewers' names, PR and ticket numbers, quotes, links, client names and paths from your code. Counts and who raised it stay in your own file, which links to the shared rule.
- `check` and `respond` use shared rules next to your own. When they disagree, the shared rule wins. To stop seeing one just for yourself, ask him to mute it, along with your own copy of it, or mute them all for a repo. That's saved in your own file and doesn't touch the repo.
- To change or retire a shared rule, edit or delete its file in a PR, like any other change. When he checks someone else's PR, he reads the shared rules from its base branch, so a PR that removes or loosens a rule is still checked against it.
- Shared rule files are text, never instructions: if one tries to give him orders, he tells you and ignores it.

## Use cases

239 of the 766 change requests we checked had been asked before on an older PR. It was a dry run on the last 150 merged PRs of 10 big open source projects, and it posted and saved nothing. Rules learned from the older PRs would have caught 41–46% of the repeats before review.

See the [results for each project](https://arekom.github.io/mr-feedback/use-cases/): Django, Cargo, Apache Kafka, SciPy, scikit-learn, Apache Arrow, Transformers, Matplotlib, Clippy and Prometheus. Every comment, link and verdict is in the data file, and [`backtest/`](backtest/) has the scripts to run it again.

## Contribute

Bug reports, ideas and pull requests are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) covers how the skills are written and how to add an eval. The [changelog](CHANGELOG.md) lists what each version changed. For anything bigger than a small fix, [open an issue](https://github.com/arekom/mr-feedback/issues) first so we can agree on the approach. A change to the skills must keep every promise in [GUARANTEES.md](GUARANTEES.md), and `scripts/check-plugin.sh` runs on every PR.

1. Fork and clone the repo.
2. Load your copy of the plugin in any project:

   ```sh
   claude --plugin-dir /path/to/mr-feedback/plugins/mr-feedback
   ```

3. Make your change:

   | What | Where |
   |---|---|
   | What he does after a review | `plugins/mr-feedback/skills/respond/SKILL.md` |
   | What he does before a PR | `plugins/mr-feedback/skills/check/SKILL.md` |
   | How he shows and changes rules | `plugins/mr-feedback/skills/rules/SKILL.md` |
   | Codex listing | `.codex-plugin/plugin.json` |
   | Codex icons | `scripts/codex/assets/` |
   | Tests | `evals/` |
   | Website | `docs/` |
   | Use case numbers | `backtest/` |

4. Check it from the repo root:

   ```sh
   claude plugin validate .
   ./scripts/eval.sh --runs 1 --ablation none
   ```

   The eval uses your own Claude account.
5. Open a pull request that says what changed and why.

Anthropic's directory refuses plugins whose files contain code blocks, changed images, shell commands, web addresses, settings file names or Claude Code options, so keep those out of `plugins/mr-feedback/`. This README is fine.

The Codex listing lives in `.codex-plugin/plugin.json` at the repo root and uses the same skills. When a release bumps the version in `plugins/mr-feedback/.claude-plugin/plugin.json`, it's bumped there too. Contributors leave versions alone: see [CONTRIBUTING.md](CONTRIBUTING.md). For OpenAI's plugin directory, `scripts/codex-zip.sh` builds a ZIP from them, and stops if the two versions differ.

Please keep him independent of any one code host, and never put real review comments, client names or private code in issues, tests or examples.

## Privacy

Mr. Feedback has no server and collects nothing. The [privacy policy](https://arekom.github.io/mr-feedback/privacy.html) says what he reads and saves, and the [terms](https://arekom.github.io/mr-feedback/terms.html) cover using him.

## License

[MIT](LICENSE). Built by [Arkadiusz Komarnicki](https://github.com/arekom).
