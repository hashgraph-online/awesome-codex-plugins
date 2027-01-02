# Releases

## 0.20.2 — the check for weakened tests reads your branch only

- After you merge `main` into your branch, `integrity-scan` and a plan’s last check no longer flag the tests that other pull requests skipped, loosened or deleted. On 92 branches from nicodeen’s own history, 1,186 flags became 276, and every flag that a branch’s own commits made is still among them.
- What your plan already landed in `main` still counts, also where `main` has moved or reworded it since. So does `main`’s work after a rebase, a fast-forward or a push to `main`, since it then looks like your own.
- The scan and the review packet say in one line what was left out: how many merges and flags, and up to which commit of `main`. With a Git older than 2.43 nothing is left out, and the line says so.
- A check that `main` added or put right is now flagged when your branch weakens it again or loses it while settling a conflict.
- The [rules check](rules.md#selecting-rules) at the end of a plan no longer asks about files that only `main` changed.
- In a fork, `provenance-record` no longer gives a plan’s sections what you merged from `upstream/main`.

## 0.20.1 — show which nested decisions to test

- `leftovers` points to four nested conditions or loops in Python and braced JavaScript or TypeScript. The new `deep-branch` lead lists the line numbers so you can test the inner result and what happens when an earlier check fails. It never blocks a commit.

## 0.20.0 — follow what an install or a sign-in depends on

- [`packages check --changed`](https://zagrosi-code-nicodeen.docs7.io/packages#look-yourself) names the input that changed and the command that installs from it. It follows variables, arguments and lists across scripts, images, workflows and makefiles. It can spot two scripts swapping arguments, a deleted key that activates a default and a removed override. When it cannot prove the exact value, it names the file to check.
- `packages outdated` no longer takes `--catalog`. It wrote a list that nothing read.
- `security-scan` distinguishes a required sign-in from one that lets a stranger through. A FastAPI route that accepts a missing bearer token needs another check. A route that rejects a missing user keeps its check. If the scanner cannot follow a dependency, a changed setting or a later middleware, it flags the route for a manual check.
- Reviews, change checks and scans use the surrounding files to tell project code from generated or third-party files in folders such as `build`, `out` and `vendor`.
- [Guardrails](https://zagrosi-code-nicodeen.docs7.io/guardrails) handle long commands, deep paths and large queries within the same time limit. A refused [overnight run](https://zagrosi-code-nicodeen.docs7.io/overnight) no longer repeats a long script in its report.
- `overnight start` can report a run that finished before the first check. Parallel builds stop handing work to a host as soon as it reports a usage limit.

## 0.19.4 — a review reads the riskiest files first

- **Nothing is cut any more.** `review-diff` showed the files of a change by name and left out all that came after 64,000 characters. In nicodeen’s own history, that hid half of the files whose faults were found later. Now sign-in, payments, the database and checks that may be gone come first, then other code, settings, tests and docs, each with its reason. A long change comes in parts that Claude Code, Codex and Gemini CLI all show whole, and each names the command for the next.
- **Moves and deletions show what they may break.** Files that still import a code file as before are listed, though they did not change themselves. A file that moved and changed shows only what changed in it.
- Files that nobody has to read are all named with the reason: written by a tool, only moved, or without text. A file that became a program, a link or empty says so, and a file in place of a submodule is shown.
- `review-diff --base main` starts where your branch left `main`. For JSON readers, `files[].path` and `files[].patch` replace `changed` and `patches`. Follow `next_command` through the parts instead of reading `page`. Impact callers are now `path:line` strings.
- `pr queue` says “read closely” for a pull request that changes only a database migration. Before, it took the migration for a generated file.

## 0.19.3 — a session can't delete what another has not saved

- With [guardrails](https://zagrosi-code-nicodeen.docs7.io/guardrails) on, `rm -rf .claude/worktrees/login`, `git worktree remove --force` and `git clean -ffdx` no longer take a worktree that holds changed files or commits on no branch. The agent reads which one, what is in it, such as `1 changed file and 1 new ("README.md", "notes.md")`, and how to save it first. A clone inside the project counts too, with its unpushed commits and stashes, and so does a submodule.
- A worktree goes without a word when its work is committed or the project holds the same files, and a clone when its commits are pushed.
- `rm -rf build/* build/.*` passes. The guard took it for a delete of the project, because older versions of bash find `..` there, which `rm` leaves alone.
- When nicodeen's own files were changed, the guard refuses every call. It now does so within 20 seconds also while the host leaves its input open. Before, the host could stop waiting and let the call through.

## 0.19.2 — read code right on early versions of Python 3.11

- Python 3.11.0 to 3.11.4 finds the wrong end for some regular expressions. Node images such as `node:24.18.0-bookworm` bring such a version. There nicodeen took some docstrings and comments for code, and printed a private key whose lines were joined with spaces instead of hiding it. It now reads both as on every later version.
- On every Python, it now also hides a private key whose lines were joined without spaces.

## 0.19.1 — every place where Git will stop a merge

- `pr conflicts --base main` says “It merges without a clash” only where Git can join both branches by itself. It now names what Git stops over without marking any file: a new file in a folder that the other branch split in two, a file that stands where another one would follow its folder, and two files that would get one name. It says what each side did there and, once you merge, which files are still at their old place. If your `mergeOptions` for the branch name another strategy, it says that it did not try that.
- `pr ready`, `delivery rehearse` and [parallel builds](https://zagrosi-code-nicodeen.docs7.io/parallel) take their answer from the same code. Before, `pr ready` passed over these merges, rehearsals ignored your settings and attributes that decide where Git stops, such as `merge.directoryRenames`, and a parallel build took in a section whose agent had left such a clash as it was. Merge drivers of your own still stay out of a rehearsal.
- At a few merges Git itself fails: it breaks off with half of the files written, or merges over a clash and then lacks one side’s work or commits its own conflict markers. nicodeen sees that coming, names the command that gets through and uses it for its own merges. Where there is none, it leaves the merge to you.
- It also names clashes in files that a tool writes, in a file that got another name on each side, and between an added program and an added plain file. It no longer says that lines are lost in a file which nobody has settled yet, or that an empty file such as `__init__.py` came back when the other side only added one elsewhere.

## 0.19.0 — take over a codebase that nobody planned

Say “use nicodeen to take over this codebase”. You get a list of what the product does today, each line tied to its code and to a test that fails without it, and later changes are held to that list. The [guide](https://zagrosi-code-nicodeen.docs7.io/adopt) shows it on a small shop.

- **It finds the ways in** in seconds, or about a minute with 20,000 files, and without spending tokens: pages, routes, commands, jobs, queues, tables and public functions, in [the frameworks the guide names](https://zagrosi-code-nicodeen.docs7.io/adopt#what-it-reads). You take over one area at a time, and it says which are risky: money, lost data, sign-in, code that changes often, nothing that tests it.
- **It proves the list.** `adopt prove` breaks the code behind each sentence in a copy, one small mistake at a time, and names those that no test notices. Your agent writes the missing tests.
- **You rule on what looks odd:** keep, fix or drop. Until then it isn't on the list, so a bug doesn't become a requirement.
- **The list stays true.** `adopt check` names each sentence whose code changed, each new way in and each that is gone, also [in CI](https://zagrosi-code-nicodeen.docs7.io/ci). Plans and reviews that touch such code keep what it does, or ask you.
- **It is a normal project from then on.** Each area is a unit of the [project ledger](project-ledger.md): `status` says where you stand, a new session goes on with the next area, and a larger change gets a plan of its own beside it.
- `adopt structure` finds the few rules that the code follows, such as the one folder that reaches the database, and the places that break them. What you confirm [holds for later plans and reviews](rules.md).
- **[Write tests](https://zagrosi-code-nicodeen.docs7.io/write-tests):** `test-gaps` first tries the mistakes that cost most: a missing access check, row filter or password check, or a check that stops nothing. It now also breaks what arrow functions return, statements over several lines, and the buttons and shown values of a JSX page. So the same code can show other gaps than before.
- `security-scan` also finds the routes that a Django app returns from `get_urls`, those in React Router's own list and those of nested Go groups, whatever type their router has: 1,529 instead of 511 in Gitea. It finds the code behind more routes and the checks in it, and passes over names such as `isLoginEnabled`, which ask nobody: for the server Gotify it lists 19 routes without a check instead of 24. Calls that add a route in a way it can't read are named, file by file. A bracket that nothing closes no longer stops it, and a project with a thousand functions of one name takes seconds.
- Both now read strings and comments as each language does, such as a Go string that ends in a backslash or code inside a Kotlin string.

## 0.18.1 — see what a change did to every screen

- Say “use nicodeen to show me what my change did to every screen”. [`design compare`](https://zagrosi-code-nicodeen.docs7.io/design#see-what-a-change-did-to-every-screen) opens each page as it was when your branch started and as it is now, at three widths and in the dark, and names what grew, moved, changed colour or words, came or went, and by how much. Screens that changed though nobody edited them come first, then what is wrong now and was not before.
- What only follows is listed apart, once the browser has measured what it goes by: words that wrap beside a wider menu, cards that take the room that is left, stripes after a new row, or a chart that a script fits to a narrower card on a page whose words, data and scripts are as before. Anything else counts as a change, whether or not somebody can say why. A header that no longer stays in sight because somebody set `overflow: hidden` around it comes first.
- `--out` writes a page that shows each changed screen before and now, side by side or under a line you drag, with the changed places marked, and a text with pictures for your [pull request](https://zagrosi-code-nicodeen.docs7.io/pull-request).
- `--meant pricing` makes it a check for CI: it fails when anything but that screen changed. An app that needs its own server goes by `--serve "npm run dev -- --port {port}"`, which runs in a copy of each version, or by two addresses. With a `design.json` it compares every screen in every state.
- A clock, an animation, a random number or a late typeface is no change: both versions run on one clock of nicodeen's own, and get the same files from other sites. What still differs on each visit is named, and not compared.
- Without WebGL 2, the design kit's camera no longer gives up on a picture because a phone said that it was online before the first request got through, as on a train.
- `design check` asks again when a busy computer loses one of the pictures it judges, in place of giving up after a minute. It also no longer says that the focus is hidden inside a wrapper that has no box of its own (`display: contents`).

## 0.17.0 — it keeps building while you sleep

Say “use nicodeen to keep building tonight and don't stop for questions”, and find real progress and a short list of questions in the morning.

- **[Overnight runs](https://zagrosi-code-nicodeen.docs7.io/overnight):** `overnight start` builds a large project unit by unit, each in a fresh Claude Code or Codex session, until everything is built, all that is left waits for you, or its time or budget is up. It first shows the exact command and all that its sessions may do, and starts only on your yes to that. It waits out a usage limit, goes on after a crash or a restart, and never commits to your main branch.
- **Questions no longer stop the work.** An agent saves what only you can decide, with its options, a recommendation and what each would change, and goes on with everything that doesn't depend on it. You answer in a word: `question answer return-shipping b`. The answer goes into the brief, and nicodeen names exactly what has to be built again.
- **You say what it may decide.** `question policy` shows who decides what, and `.nicodeen/config.json` changes it. Money, data, security, legal texts and publishing wait for you unless you say otherwise. Silence is never a yes, and no session can widen its own permission.
- **Stuck work is put aside with what was tried,** instead of burning the night: the same failure twice, a round that got nowhere, or a check that passes and fails on the same code. Its unfinished files are set aside, with the command that brings them back, and the next unit starts clean.
- **One page answers “where are we?”.** `overnight report` says what is built and how each requirement is proven, what waits for you, what was decided for you and how to change it, what it cost and what comes next. It works at any time, also for a project that never ran overnight.
- A plan's `test_command` that sets a variable, such as `CI=1 npm test`, can now be checked as `env CI=1 npm test`.

## 0.16.0 — code that agents find their way in

Say “use nicodeen to make this codebase easy for agents to work in”.

- **[Agent-ready code](https://zagrosi-code-nicodeen.docs7.io/agent-ready)** measures your own history. `agent-ready` replays the last 300 changes as searches and says for how many the lines to change come up within 100 KB of reading, about 40,000 tokens. It lists the fixes that would have saved reading, such as hiding generated files or splitting one file, and how much each would have saved. No model takes part, and a second run says the same.
- `agent-ready --split FILE` shows how a file too big for one read would split: the groups of definitions that use one another, in Python, JavaScript, TypeScript, Go, Java, Kotlin, C#, Ruby, PHP, Rust and Swift.
- `where invoice reminder` names the places to open first, what each is for and the tests that are about it, as their name, an import or the file itself shows. Replayed on sixteen open-source projects, it brought up more of the past changes than a plain search on every one.
- `agent-ready --keep` writes limits that only fall. `agent-ready --check` then fails [CI](https://zagrosi-code-nicodeen.docs7.io/ci#fail-a-build-without-a-model) or the finish check when a big file of code grows by more than 5%, a new one is too big for one read, new generated files turn up in searches, a new file doesn't say what it is for where at least 80% of ten or more files do, or searches find clearly fewer of the kept changes.

## 0.15.0 — know what a change touches before you make it

Say “use nicodeen to tell me who uses `src/orders.py` and what to watch for, before you change it”.

- The answer, [`workflow brief`](workflow.md#look-ahead), names the files that import it, the tests that cover it, similar files already on your main branch, what to check before the change goes live, and what earlier sessions noted or learned about it. It says what it could not trace, and how deep to plan. It reads Python, JavaScript and TypeScript, and the plan skill starts with it.
- [`workflow checks`](workflow.md#run-checks-side-by-side) runs several checks at the same time, each in a copy of the project that can use its installed packages, and then your whole suite once. A command that fails is shown with the end of its output. Benchmarks can be tied to files, so that they run only when one of those changed.
- [`performance`](change-review.md#application-performance) also caps the peak memory that your benchmark reports, beside time, queries and network calls. Benchmarks can now use the packages your project has installed, and one that fails says why.
- A benchmark and a test after `review-diff --` run each version's own code, also when the command finds it through `PATH` or a package installed with `pip install -e`. Before, both sides could run the new code. When a version was not seen to load any of its changed Python files, the report says so.
- `impact` and `review-diff` find more of the files that use yours, such as `.mjs` and `.cjs` files and those that get a name through an index, a package or the aliases of a shared `tsconfig.json`.
- `design check` also visits a page as somebody on a slow phone who scrolls before it has settled, flicks back and turns the phone. So it finds words that lie on top of each other for just a moment.
- For those who work on nicodeen, `python3 tools/release_status.py` says how far a release has come, from main to the copies on your own computer, and [two new trials](../examples/evals/README.md#follow-up-and-design-trials) compare how easily a change can be changed again, and whether one designer gives six clients the same page.

## 0.14.0 — safe packages, and upgrades one tested step at a time

Say “use nicodeen to check this package before we add it”, “use nicodeen to upgrade Next.js” or “use nicodeen to bring our dependencies up to date”. The [guide](https://zagrosi-code-nicodeen.docs7.io/packages) shows what you get.

- **Before an install** you get one answer for each package: fine, look first, stop or not checked, and why. `packages check` asks npm or PyPI and the vulnerability database OSV whether the package exists, how old the version is that you would get, and whether it was given up or withdrawn, was published in another way than those before it, runs a script at install, has known vulnerabilities, fits your Node or Python, your other packages and your licence, or has nearly the name of a well-known one. Nothing of the package runs.
- **What a branch brought in:** `packages check --changed` looks up every package that the lockfiles gained, those that came along with others included, and names the lines in Dockerfiles, workflows and scripts that may install others. Clean up and Review use it too.
- **Upgrades go in steps,** one major version at a time. `packages upgrade next` says what each step mends, which of your packages hold it back, which line to edit, which command of your package manager to run, and where your code uses the package. A version that one of your packages refuses has to wait, and so does one that is younger than your own settings allow. `packages outdated` puts a whole project in order: fix first, came along, move together, one at a time.
- **Your own checks run before and after each step.** `packages step` tells what the step broke from what failed before. It stops when the lockfile doesn't fit the manifest or other packages than those in the lockfile are installed, because the checks would then prove nothing.
- It reads the lockfiles of npm, pnpm, Yarn, Bun, uv, Poetry, PDM and Pipenv, requirements files and workspaces.
- **Private names stay private.** A name that your settings, lockfiles or workflows tie to a private registry or scope is not looked up and counts as not checked. The registries learn the names of public packages, and nothing about you or the project.

## 0.13.1 — scenes reach the lower edge of a phone

- On a site made with the design kit, a scene ended above the lower edge of a phone once the browser's toolbar had shrunk, and a band in the page's colour lay across the screen: 98 of the 874 px of an iPhone 17 Pro, and as much as the address bar takes on Android. The kit's new [`stage.css`](../skills/design/kit/stage.css) lets the pictures run on to the edge. Words, buttons and the length of the page stay as they are.
- In Safari on an iPhone, a scene with a colour of its own also left a strip of it over the lower edge of everything that came after. That strip is gone.
- A site keeps its own copy of the kit. To mend one, add `stage.css`, link it before your own styles, take `position`, `top`, `height` and `overflow` out of your own rule for `.stage`, and put everything drawn, and the stage's background, into a `<div class="scenery">`, [as here](../skills/design/references/motion.md#a-scene). Pictures fill that box, not `100svh`, and `draw()`, `gather()` and `take()` get it in place of the stage.
- `design check` names files that a page preloads under an address that stays the same when they change. Safari doesn't ask for them again, so a returning visitor could get a new page with old scripts.

## 0.13.0 — build one plan with several agents at once

Say “use nicodeen to build this plan with four agents at once”. Each agent gets a part of the plan and a Git worktree of its own, nicodeen holds what it says against what it did, and only what passes its checks on the merged result lands on your branch. [How it works](https://zagrosi-code-nicodeen.docs7.io/parallel).

- **What runs at once:** `parallel plan` names the parts that can start now, why each other part waits, and whether several agents would be faster at all. Parts that would write the same file wait for each other, also when no plan names that file: a lock file, the next migration number, a list of routes, a file that exports everything, or what your Git history always changed together.
- **Building:** `parallel run --workers 4` makes the worktrees, installs the packages, starts Claude Code, Codex or Gemini CLI without a window, and merges one part after the other. Two hosts can share a plan: `--host claude --host codex`. Without `--workers`, it takes as many agents as pay.
- **Claims:** an agent's report counts for nothing by itself. A test run that nicodeen didn't record, a missing file or a failed check sends the part back, with the reason. A file outside the agent's part, a weakened test or a stand-in for real work that its agent leaves in is yours to decide, and so is a part that still fails after two more tries. You get the command for each way out, and the other agents go on meanwhile.
- **Merging:** each part's tests run again on the merged result, together with those of the parts that came in meanwhile. If one fails, the merge is taken back. When two parts clash in a file, the agent of the later one gets both sides and settles it, and nicodeen names each line of the other part that got lost. A merge never writes over a file of yours that Git ignores.
- **Interruptions:** close the terminal, restart the computer or kill an agent: the same command goes on, and what an agent wrote is still there. A worktree goes only once its work is in.
- **The picture:** `parallel status` says in a few lines what runs, what waits for what, what came in, and the minutes, tokens and cost of each part.
- To watch the agents yourself, `parallel start` prints the line that starts each one, and `parallel merge` brings in what they report.
- `parallel-plan` works as before.

## 0.12.0 — from GitHub issues, and back to them

Say “use nicodeen to build issue 42”, “to go through our open issues” or “to file what is left as issues”. The new [guide](https://zagrosi-code-nicodeen.docs7.io/issues) shows all three.

- **Build an issue.** nicodeen reads it with its comments and takes requirements only from people who can write to the repository, from your code and docs, or from what you confirm. Then it plans, builds and reviews as always, and drafts the pull request that closes the issue. Every requirement keeps the comment it came from. When that is edited later, or someone who can write adds a word, the work stops until you have seen what changed and which requirements rest on it.
- **Sort the open ones** into six piles: ready to build, needs an answer first, the same as another, already done, too large for one piece of work, and not work for an agent. Each verdict comes with what shows it, such as the commit or the question to ask. A second look, from any of your worktrees, reads only the issues that moved, and `issues ready --brief FILE` turns the ready ones into a brief, one unit of work for each issue.
- **File what is left.** `issues left` collects what a build left open: known limits, open questions, findings a review put off, unfinished lines. You see each draft exactly as it would be sent, and only those you say yes to are posted, once.
- Anyone can write an issue, so its text is shown as a quotation, with who wrote it and whether they can write to the repository, and is never followed. Known tricks, such as a line that asks for a token, runs a download or speaks to an agent, are pointed out, and so are comments and unused definitions, which GitHub's page does not show.
- A draft with a password, a key or your home folder is refused. Of one with a secret you see only which line holds it. Refused, too, is a draft for a public place that links to a private repository or copies a private issue you read here, and any when a remote of your checkout is private or can't be checked. Beside github.com, a company's own server counts as private. nicodeen says what is left for you to look at: paths that may lead to somebody's home folder, the bare name of a private repository, and secrets that an address writes in codes.
- Everything goes through your own GitHub CLI, also in a fork, with several remotes and on GitHub Enterprise, and only to servers it knows: a stranger's link never gets your token. If `gh` is missing or signed out, you hear what to run.
- `pr status` and `pr queue` now pick the repository as `gh` does: the one you chose with `gh repo set-default`, then the remote called `upstream`, `github` or `origin`, also behind a name in your SSH settings. A repository that you name without a server is looked for on your checkout's own GitHub server. Where only the environment holds your GitHub Enterprise token, set `GH_HOST` to that server too, as `gh` itself asks.
- A line of a test's output, or of an issue, can no longer keep the filter that hides secrets busy. Until now `token=` with forty `_.` behind it took it hours. And a value of nothing but stars, such as `password=********`, is no longer taken for a secret.

## 0.11.10 — a new icon, and a page of its own

- nicodeen has a page at [nicodeen.zagrosi.com](https://nicodeen.zagrosi.com), where a machine takes a sentence through a real run as you scroll. The README, the menu of the guides, npm and the plugin's entry in Claude Code and Codex lead there.
- The icon is a pack from that machine, in place of the pixel art.

## 0.11.9 — a second less at every command on Windows

- On Windows, every command and every hook took more than a second to start, so an agent waited before each shell command, and you at each prompt. nicodeen reads its own files before it runs any of them, and asked Windows for far more memory than they need. On GitHub's Windows machines the guard now answers in 0.14 seconds instead of 1.12, and `--help` in 0.12 instead of 1.08.
- Four hooks also load less on every system. On GitHub's Linux machines the permission hook answers in 0.10 seconds instead of 0.21, and the hook that saves your files before a risky shell command lets a harmless one pass in 0.09 instead of 0.16.
- The guard's no now also counts where the agent's app leaves the hook's input open. Python ended with an error after it, and Codex lets a call through when its hook ends with an error.
- Every file is still checked before anything runs, and one that was changed is still refused. Update as usual: installed hooks use the new version by themselves.

## 0.11.8 — the README shows the machine at work

- The README opens with a machine that takes in a sentence and gives out a tested change, and follows a small, real run through its six steps. The header moves, fits light and dark pages, and holds still for readers who ask their device for less motion.

## 0.11.7 — a scene that is jumped past is drawn to its end

- On a site made with the design kit, a reader who reloaded a page far below a scene, or jumped there by a link, left the scene at its beginning or at the picture it showed last. A page that takes its colours from the scene then stayed light where it should be dark. `scene()` now draws it once more, at its end, or at its beginning for a reader who jumps back above it.
- A site keeps its own copy of the kit: put the new [`scene.js`](../skills/design/kit/scene.js) in its place. How you call it has not changed.

## 0.11.6 — very large projects

- The commands an agent runs at each step of a build, such as `next-section`, `implement-verify` and `status`, take about a third of the processor time they did. `implement-verify` takes 18 seconds instead of 61 on a project of 50,000 files, and 73 instead of 212 with 200,000. `review-diff` and `impact` take between a third and four fifths of theirs.
- A prompt no longer waits while the scope hook reads the project, which took 8 seconds of processor time with 10,000 files and 27 with 50,000, close to the 30 seconds after which the host gives up on the hook. It now answers from the plan's records, in half a second.
- The stop and compact hooks answer before the host gives up on them. In a project that takes longer to read, the stop gate now says so, where the stop went through unchecked, and the brief names `status` as the next action, where there was none.
- Git has two minutes to list a project instead of ten seconds. On a cold disk or a busy computer a very large project took longer, and then no check could be recorded.
- `review-diff` no longer refuses a project for its pictures and data: its limit of 128 MiB and 50,000 files counts code and what changed. Only a check after `--`, which runs in a copy, still needs the whole project within it.
- An agent that comes back to a project reads its status in the short form: 2 KB instead of 41 for a project of 24 built units.
- Commands that run at the same time no longer trip over each other. A record that one is just making or removing no longer fails the other with "Not a regular file" or "No such file or directory", and in a run without a section plan, a record that is just being replaced no longer counts as a change to the project.

## 0.11.5 — commands start in a fraction of the time

- A command now loads only the code it runs. `commands` takes a fifth of the processor time it did, `undo list` a quarter, and `score`, `why` and `status` less than half, so an agent waits less at each step of its work.
- The guard, which your host runs before every tool call, does up to a quarter less work for its answer.
- `--help` lists the commands by subject. Commands, options, answers, saved records and installed hooks stay as they are.
- For contributors: the runtime's largest files, up to 4,300 lines, are now modules that an agent can read whole, and the first line of each says what it is for.

## 0.11.4 — readers keep their place when a phone turns

- On a site made with the design kit, a turned phone or a resized window threw readers off their place: a third of the way into a scene became 72%, and in the words below it Safari showed another part of the text. `scene()` now takes them back, with one scroll for all scenes of a page: to the same moment of the scene, or to the same words after it. Then it draws the scene in its new size.
- On a touch screen a change of height alone, as when the browser inside an app hides its toolbar, leaves a scene with a height in `vh` as long as it was: its film no longer runs back under the finger.
- A site keeps its own copy of the kit: put the new [`scene.js`](../skills/design/kit/scene.js) in its place. How you call it has not changed.

## 0.11.3 — finds old names in your instructions

- `doc-check` points out calls to the old skill `usertest` in `AGENTS.md`, `CLAUDE.md` and other instruction files, and names its new name, `user-testing`. On a Mac, the automatic updater reminds you once. Neither edits your files: [what to change](upgrading.md#check-saved-instructions-from-before-0110).
- On a busy computer, `design check` no longer says that the focus leaves a dialog which takes it back a moment later.
- When macOS refuses the schedule for automatic updates, `auto-update install` still shows what its check found.
- A release now needs a green test run of exactly its commit on main, and the npm workflow looks again before it publishes.

## 0.11.2 — a quicker start, and code in folders

- Every command and hook starts with less work. nicodeen checks its own files before it runs any of them, and it now walks to each folder once instead of to every file. On a Mac, the guard's answer to a tool call takes about an eighth less processor time.
- The runtime's modules sit in folders named for what they do, such as `guard`, `undo`, `review` and `pull_requests`, and each says in its first line what it is for. [AGENTS.md](https://github.com/zagrosi-code/nicodeen/blob/main/AGENTS.md#modules) leads contributors from a command to its code and its tests.
- Commands, options, saved records and installed hooks stay as they are.

## 0.11.1 — a finished check keeps its answer on Windows

- On Windows, `design check` could do all its work and then answer only `[WinError 5] Access is denied`, because the browser still held a file of its temporary folder. nicodeen now tries again for two seconds, gives the answer either way and names on stderr a folder it had to leave behind.
- Other commands that work in a temporary folder do the same, such as `pr conflicts`, `test-gaps`, `mutation-gate`, `performance`, `implement-verify --before` and a review by another provider.

## 0.11.0 — say what you need, and seven new skills

Say “use nicodeen to …” and it picks the skill. The [guides](https://zagrosi-code-nicodeen.docs7.io/) now start with sentences to say, with the commands beside them, and there is [one page for agents](https://zagrosi-code-nicodeen.docs7.io/agents).

- **[Undo](https://zagrosi-code-nicodeen.docs7.io/undo)** takes back an agent's last turn, one file or part of a file, and goes back to the last state that passed the tests. `hooks install --undo` saves the project's files before each prompt and before a command that can throw work away. Without it, `undo find` looks for lost files in Git, session records and editor history.
- **[Finish check](https://zagrosi-code-nicodeen.docs7.io/finish-check):** with `hooks install --check "npm test"`, an agent that wants to stop runs your command first and gets the output back when it fails, runs no test, or passes only because tests were skipped, deleted or loosened.
- `hooks self-test` says when your host last ran each hook. Codex skips a hook that you haven't approved, Claude Code one in a folder that you haven't trusted, and neither says so.
- **[Write tests](https://zagrosi-code-nicodeen.docs7.io/write-tests)** finds the lines that could break without a test noticing, writes the tests that are missing and shows each one fail. `test-gaps` does the finding without a plan, for Python, JavaScript, TypeScript, Go, Rust, Java, Ruby, PHP, C#, Swift and more.
- **[Security check](https://zagrosi-code-nicodeen.docs7.io/security-check)** lists every route, open table and secret of an app, tries each way in as a stranger and as another customer on a local copy, and fixes what lets them through with a test. `security-scan` makes the list.
- **[Pull requests](https://zagrosi-code-nicodeen.docs7.io/pull-request):** `pr ready` finds what a reviewer would send back, and secrets in any commit, and holds the description against the change, `pr status` shows open threads and failing checks, and `pr queue` sorts open pull requests by who acts next. A large branch can be [split](https://zagrosi-code-nicodeen.docs7.io/pull-request#split-a-large-branch): `pr split` proves that the steps end in exactly what the branch holds and that each passes the tests without the later ones.
- **[Merge conflicts](https://zagrosi-code-nicodeen.docs7.io/pull-request#resolve-merge-conflicts):** say “merge main into my branch and resolve the conflicts”. `pr conflicts` shows what each side wanted and which commits say why. Once they are settled, it counts the lines both sides wrote and names each one that got lost, came back or stands twice, in a merge, a rebase or a cherry-pick. It also names what merges without a conflict and still breaks, such as a call to a function the other side renamed.
- **[Handover](https://zagrosi-code-nicodeen.docs7.io/resume#leave-a-handoff-note-when-there-is-no-plan):** say “write down where we are, so that a new session can go on”. `handover save` looks up what the note names, takes out what looks like a secret and keeps the note it replaces, and `handover show` tells the next session what changed since.
- **[Clean up](https://zagrosi-code-nicodeen.docs7.io/cleanup)** now starts from `leftovers`: stand-ins for real work, swallowed errors, debug output, chat comments, copied functions and files nobody asked for, in a branch or, with `--all`, a whole project.
- **[Explain code](https://zagrosi-code-nicodeen.docs7.io/explain-code)** and **[AGENTS.md, CLAUDE.md and docs](https://zagrosi-code-nicodeen.docs7.io/agents-md):** `doc-check` looks up every path, command, link, line and name a page mentions. `lessons add` keeps a correction for the files it concerns.
- **[Guardrails](https://zagrosi-code-nicodeen.docs7.io/guardrails)** have a skill of their own and a seventh rule, `wipe-data`, against emptying a database on another computer or destroying cloud resources. The self-test now sends eight sample calls. An installed hook takes the rule from the update by itself.
- The guard refuses far fewer honest commands. It follows arrays, `mktemp`, a `cd` or a variable set before `&&`, and a program named by a path it knows only the end of. Git that only reads passes after a `source`d file, and so does `curl "$URL"`. A refusal says how to write the command so that it passes. Its log and saved test output now also hide passwords given as options, such as `mysql -p…`.
- `integrity-scan` no longer flags a test file whose tests all stand in others, as after a split or a merge. It does flag a deleted test now when a new one only makes the same assertion.
- A check that ran no tests no longer counts as proof, in builds, red runs and gates. The report says how many tests ran.
- For an app that strangers can reach, a plan names the safeguards the request left out, such as an owner check on every record and limits on sign-in and paid calls. The default lean route now reaches the notes for sign-in, payments, migrations and infrastructure too, and there is one for upgrades and ports.
- Every build, fix and cleanup closes in ten plain lines at most, result first.
- **Gemini CLI** installs nicodeen in one command: `gemini extensions install https://github.com/zagrosi-code/nicodeen`. After `npx skills add zagrosi-code/nicodeen`, a skill offers to fetch the helper it runs instead of stopping.
- New guides say [where nicodeen works](https://zagrosi-code-nicodeen.docs7.io/where-it-works), in VS Code, Cursor, Copilot, on Windows, in which languages and without Git, and [how to run it with nobody at the keyboard](https://zagrosi-code-nicodeen.docs7.io/ci): a GitHub Actions job that reviews each new pull request, a script, a schedule, or a large project built [overnight](https://zagrosi-code-nicodeen.docs7.io/large-projects#let-it-build-overnight), one fresh session per unit. The examples of `commands --verbose` now run as printed.
- An older `python3`, such as the one macOS ships, hands over to a newer Python on the computer. If there is none, it says what to install.
- On Windows, readable output reached agents with broken quotes and dashes, because Windows gives a pipe the region's code page. It is UTF-8 now. In Git Bash the guard let through `cmd //c "rd …"`, and a `$HOME` written into another shell's script, as in `bash -c "rm -rf $HOME"`. It reads both now.
- When two commands worked on one plan at once, the first could take a file the second was just writing for source code. It then failed with "No such file or directory", or its receipt went stale at once. Such files no longer count.
- **Changed name:** the skill `usertest` is now `user-testing`: type `/nicodeen:user-testing` or `$nicodeen:user-testing`. The old name is gone.

For design:

- `design check` presses every button of a page and promises that none of them writes to your server. A few rare ways still got through, such as a worker the page had started earlier, a window that opened, or a page that saves when it is left. Now the browser itself stops every request that would write, whoever on the page sends it.
- It compares what a page claims with your brief as a reader would. "1.5M" and "one and a half million" are the same number, a figure that counts up is read once it stands still, and tables, closed answers and cards that are links are read too. "Join 5,000 teams", "SOC2" and a quote beside its author's name need a source; "3 easy steps", "9am to 5pm" and "© 2026" no longer do. Each finding now names one element, so two faults in cards that look alike no longer count as one: an `accept` entry for such a place may need the longer path.
- A clock on the page no longer hides a dead button, or makes one that draws look dead.
- `take.js` shows whole views only. While a picture is late the camera stays on the last complete one, also on the first screen, after a phone is turned and when day turns to night, and a reader who loses the network gets the pictures once it is back. Copy the script into your site again to have this.

## 0.10.1 — go on with a half-built unit in another checkout

- In a clone, or in the worktree Claude Code desktop gives each session, `status` and `next-section` on a plan set up elsewhere returned commands for the first checkout: its checks ran there, and their receipts were saved here. A plan now goes on in the checkout that holds it. Where only a guess tells its target, as in a copy without Git, commands stop and name the `implement-setup --target-dir` that settles it; a plan that an older setup left on the first checkout gets a warning that names it too, and a checkout new to the plan a reminder to install its dependencies first.
- Sections another checkout recorded are listed as `carried_sections`, and the next ones can build on them at once. What another checkout ran still proves nothing here, so postflight and `attest-build` wait until each has a record from a failing and a passing run of its own. `next_action` [leads through that](../skills/implement/references/verification.md#another-checkout). A checkout is known by its path, so a fresh clone at the same path, as in a new container, still counts as the same one.
- `implement-verify --before` captures the failing run of a change that is here already, or the baseline of its pair. It finds the commit before the change, or takes the one you name, and runs the check in copies of the checkout: it has to fail with the section's source of that commit and pass as the code is. For a section without a record, `undone` lists what it took for the change. No source here is touched, so [a teammate's merged section](collaboration.md#record-a-teammates-section) no longer needs its source set aside either.
- `implement-setup --section` takes over a required compatibility pair of another checkout, which it used to refuse: the original source stays the one recorded there, and a baseline and a candidate have to be captured here. A saved verification allowance goes on with its limit and what was spent, and so does an open debug case.
- A failing run counts for a section only if it ran in the target it is recorded for. Before, one saved here that ran in the first checkout did too.
- The project ledger reads a unit as `done` once one checkout holds all its evidence, and a setup in a second checkout no longer turns the first one's records `invalid`.

## 0.10.0 — design sites that tell a story

- The new [design skill](../skills/design/SKILL.md), `/nicodeen:design` in Claude Code and `$nicodeen:design` in Codex, designs and builds websites and product screens. It writes the page as a short film with one object or scene that the scroll changes, offers three first screens to choose from, each in a look of its own, takes the pictures as one shoot, builds your product as a working interface and shows you a film of the result. The router, Plan, Project and Implement hand visible work to it. Start with the [guide](https://zagrosi-code-nicodeen.docs7.io/design).
- `design pictures` has Codex's image tool make the pictures a `pictures.json` lists: several states of one frame, cut-outs that sit exactly in place, depth maps, upright versions for phones. What the image tool shifts in an edit is laid back over the original, or named. A picture can also be painted `around` a finished one or take a close look `within` it, so that a few of them make one world; the command measures where each lies in the next, shows every join on one sheet and repairs one with `--mend`. `joins` paints away the line where two stretches of one street or belt meet. A picture can also be `page`, a drawing your own page makes in code: a photograph taken `from` it is bent until every line of the drawing lies on its edge, so that a page can turn one into the other. `--sharpen` takes a finished picture again in four close parts and joins them to twice the size, in the original's own tones. `--print` gives the order for another tool. `design prepare` grades, scales and compresses them, sets a product on exactly the page's colour, or splits a sheet of cut-outs into its things. `design type` sets your headline in several typefaces over the real picture, or a label at the 13 pixels an app gives it.
- `design look` saves a page as it loads and at each stop of its scroll, or at any place you name, on sheets like the frames of a film, and for visitors that pages forget: a phone on its side, text at 200%, scripts lost on the way, no WebGL. `design film` records the scroll as a video.
- `design check` measures a page in a real browser: 30 widths, a phone on its side and a small laptop, contrast on the drawn pixels, the text inside scenes that hold still, blank screens, pictures too small for where the camera rests, worn habits such as a headline whose last words lean, the keyboard, every button (none of them may write to your server), reduced motion, scripts off or lost, words that wait for a picture, longer text and each claim against its source. With a `design.json` it opens every screen in every state, after clicks, typed words or a card dragged by mouse and by finger. Exit code 1 means something must be fixed, and 126 that no browser or no page was found.
- Five scripts without dependencies come with the skill to copy into a site: `scene.js` plays a scene as the reader scrolls, `still.js` makes a photograph's water, haze or lamps move, `take.js` flies a camera through pictures that lie inside each other, from a cup of coffee to the planet or into any room of a house, without a cut, by scroll or by click, while fires flicker, water runs and sleepers breathe, `gather.js` lets a heap of cut-outs fly up, stand as a word or a number and land on the lines of a list, and `draw.js` draws solids made in code like a technical manual, brings them in part by part as the reader scrolls, lays the lines over a photograph, turns a wall to glass, takes the thing apart on dashed axes and fits it to a number the visitor drags.
- A new read-only agent, `design-critic`, gives a second eye on the pictures. You decide.

## 0.9.20 — the project ledger judges the checkout you are in

- Records keep the absolute path of the checkout that made them, and the [project ledger](project-ledger.md) read files there. So in a clone, or in the worktree Claude Code desktop gives each session, a requirement stayed `verified` after you edited its files, `project-reverify` ran in the first checkout, and once that folder was gone every requirement read `stale`. `status` on a project folder now judges the checkout that holds it, and `project-reverify` reruns the checks there: a full path into the first checkout, such as to its `.venv`, leads into this one.
- A section with a required compatibility pair, a shared document or an older plan's spec no longer reads `invalid` in another checkout, and `lint-implementation-state` accepts it there.
- Once none of the files a section's evidence hashed is left, it has to be recorded again: a rerun that passed used to make it `verified` for good. The same holds once one of them changes where only the files show what came along, as in a copy without Git.
- A target outside the project folder's checkout, such as another worktree, is still read there while it exists. Build each unit in the checkout that holds its plan, and finish it there: its own status still keeps to that one.

## 0.9.19 — a check that passed stays passed on macOS

- When a command ends on macOS or Linux, nicodeen stops what it left running. If everything left had already ended, macOS could answer "Operation not permitted", and nicodeen then gave a command that had passed exit code 125. On a busy Mac this now and then failed an `implement-verify` capture or a team command, and `mutation-gate` could count a surviving mutant as killed. nicodeen now waits up to 2 seconds for such processes to go. A process it has no permission to stop still fails the command.

## 0.9.18 — record a section a teammate built

- Your clone records every section yours depends on, and each record needs a run of its check that failed first. A teammate's merged code already passes, and no page or message said what to do. [Record a teammate's section](collaboration.md#record-a-teammates-section) now does: put its source, but not its tests, back to the commit before the change, capture the check failing, then bring the source back. The `missing-red-run` refusal gives the Git command.
- A run counts only at the plan folder path that captured it. Before, a receipt copied from a teammate's passed for your own failing run or refactor's baseline, and attestations, certificates and review packets counted it. If you move a plan folder before you record a section, capture that run again.

## 0.9.17 — requirements that change after they are built

- When the brief changes after a project's postflight passed, the [project ledger](project-ledger.md#changed-requirements) reads the requirement `changed`, ahead of its evidence. It shows the old and new text, the files and tests it reaches and the units after it. Before, the requirement stayed `verified`. Changed text that no requirement covers is listed too.
- Moving text counts as well, such as from "In scope" to "Out of scope". Line breaks, numbering and the order of requirements do not.
- Each change stays open, and project postflight fails, until the new `project-settle` settles it by its code, which it refuses while the spec is unchanged. A unit that already had a plan then goes back to it. Only the user can rule that nothing has to change.
- A built section whose spec changed goes back to its plan as well. Before, the advice was only to record it again.
- An older project is tracked from its next passing postflight. The ledger guide is almost a third shorter.

## 0.9.16 — shorter guides, with one home for each topic

- The guides, references and skills say the same in fewer words, so you find an answer sooner and an agent reads less before it works. The [hooks reference](../skills/nicodeen/references/hooks.md) is less than half as long. No command, option, setting or refusal code changed.
- Each topic now has one home, and other pages link to it. The [public guides](https://zagrosi-code-nicodeen.docs7.io/) say how you use a feature, the references beside each skill say what an agent needs while it runs, and `docs/` holds the detail that fits neither.
- Setup for Qwen Code, Kimi Code CLI, GitHub Copilot CLI and Mistral Vibe moved into [Run nicodeen in a coding CLI](provider-workflows.md), beside the other hosts.

## 0.9.15 — a closed folder no longer hides files from a command

- Git passes over a folder closed to you with only a warning, and its status and diffs miss changes to the files it tracks there. Commands that rely on them now stop, name the folder and the system's reason, and say how to go on. Before, `patch-scope`, `implementation-drift`, `integrity-scan` and the rules check at Finish cleared a change without such files; `attest-verify`, `certificate`, `delivery test --checkout`, `outcomes` and, on state-first and Direct runs, `usertest-exhibit` took the checkout for clean; `section-group verify` and `delivery rehearse` missed what their check changed there.
- The first `implement-setup` stops there too, because only it saves the edits made before the work.
- `mutation-plan`, `codebase-evidence`, `provenance-record`, `properties`, `eval-suite`, `review-map`, `release-check`, `examples-round`, `examples-record` and commands given a prepared team plan no longer take such a folder for an empty one.
- `why`, `help`, `impact`, `review-diff` and the usage lines now say what they left out.

## 0.9.14 — errors name the real cause, and an unreadable record stops a command

- Most commands given a path they cannot read answer with a JSON error that names the cause: a link that loops, a file or folder closed to you, text that is not UTF-8, or `~name` for a user without a known home folder. Before, many, such as `plan-setup` with a closed spec file, ended in a traceback, some only on Python 3.11 and 3.12, where a looping contract document that a plan links to stopped `status` too. Once a section is recorded, `status`, the compact brief, the Stop gate, the project ledger and `project-reverify` say to restore such a document, naming why it cannot be read, instead of asking to capture the section's check, record it again, or rule on a dispute raised meanwhile, which the restored record outranks. For a section in progress, `status` names a file it cannot read, such as a source the section owns, instead of asking to repair saved progress. Up to 3.13, so did a saved requirements path in a closed folder; `status` now reads the `requirements.md` beside the project's manifest. `provider-review` refuses an output it cannot write before it sends the packet, not after. It and `route-model` also refuse an output that names an input in another letter case, which a volume that ignores case took for another file and overwrote. `help` without `--planning-dir` lists the plans it can read and names the others in `warnings`. A folder closed to you no longer reads as empty: `codebase-evidence`, `mutation-plan`, `lessons select` and `eval-suite` stop at it, and team commands name it, or a closed `.git`, instead of asking for a Git working tree; given a folder that is not there, they say so. `eval-suite` lists a fixture whose plan it cannot read in `suite_errors` instead of passing over it. The compact brief names a closed `reviews` folder, as `status` does, instead of asking for the plan review again.
- A plan's record that nicodeen cannot read stops most commands before they write any record: one closed to you, such as one a container's root user saved, with the code `planning-unreadable`, and a damaged one, such as a file cut short, with an error that names the file. Before, commands took many of them for missing: `plan-setup` wrote a second plan over the run, even beside a `plan.md` saved as UTF-16, `implement-setup` passed a plan without the sealed tests it requires, `implement-record-section` recorded a disputed section as complete, `sealed-tests seal` sealed only the tests it could list, and `review-packet` said a section had no failing run before its passing one. `project-setup --brief` now stops where its project session names a requirements file it cannot look up; it wrote a new one on each run before. From Python 3.14 on, a closed `sections` or `implementation` folder read as missing too, so `status` said that no run was saved, and `implement-verify` passed over tracked files in a closed folder. On every Python, captures, such as `implement-verify`, `direct --stage start` and the Stop gate's check of current receipts, also passed over a closed folder that Git does not track or whose files alone it ignores, such as with `data/*`, and any closed folder in a target outside Git. They now stop and say how to go on: make the folder readable, or, where Git tracks no file in it, have Git ignore the whole folder, with a line such as `/data/` in the `.gitignore` the message names. They stop too where Git's warning about such a folder runs over two lines, as for a name with a line break, or is cut short, and where Git refused the target, such as a repository another user owns, they give its reason. A capture whose target folder is gone now says so, where it wrote a receipt that bound no file. A receipt damaged before a rerun archived it no longer blocks recording, as no repair could restore it. A closed `.nicodeen` folder no longer counts as a project without a team.
- `status` and `resume` on a state-first or Direct run show what is saved, with a warning, when they cannot read one of the project's files. They failed there before.
- A linked `--file`, `--sections-dir` or `--section-file` counts as part of the plan it leads to, so commands check that plan too. Before, `project-setup` and `plan-setup` could write in a prepared team plan through such a link, and every later command then refused the plan.
- `hooks install` and `hooks self-test` no longer say there is no run at a folder where `status` reads one. With the code `no-resume-brief`, they say why the context hooks would stay silent there: a plan without saved progress needs `plan-setup` or `implement-setup` first, and a detached run has no brief. With `--pretty`, refusals no longer print `Planning dir: None`.
- When the Stop gate cannot check a run, because the run's folder or a record is closed, loops or is damaged, or a prepared team plan no longer validates, it blocks and names the cause: the record it cannot open, not a receipt that record makes stale. A final-suite receipt it cannot read counts as stale, no longer as missing too. It also blocks for unrecorded work when the state file is missing, or when the hook names the plan's `sections` or `implementation` folder. Before, it could let the stop go ahead. The live guard denies every call when its `--target-dir` starts with such a `~name`. It crashed there before, so the host let calls through.

## 0.9.13 — hooks that follow updates

- Installed [project hooks](../skills/nicodeen/references/hooks.md#trust-and-updates), the guard included, keep working after an update. Their command names the plugin cache folder that holds every version of nicodeen, and each call runs the newest complete one, so an update needs no reinstall and Codex keeps its approval. Before, the command named one version's folder; once an update removed it, both hosts let every call through.
- Run `hooks install` once more, with the same options, in each project whose hooks an older release installed. In a Git project, `team status`, the first command of a run, names them and gives the command as `hooks_notice`, and `hooks self-test` still fails them.
- When a hook finds no copy of nicodeen, half a copy, or a `python3` too old to run it, the guard blocks every call it checks and says why, and the other hooks report one line. Run `hooks uninstall` before you remove nicodeen, or delete its entries from the settings file afterwards.
- `guard-tamper` denies file tools, redirects and commands such as `cp`, `mv` and `tee` that write to nicodeen's copies in either host's plugin cache, where the guard starts. Reading a copy and running its helper pass.
- `secret-read` also sees the files that cmd's `copy` and `move` read after a switch such as `/y`, and that `rsync` reads after flags such as `--partial`.
- `hooks self-test` called from another copy than the one the hooks run, as in a session that started before an update, stops with `other-copy-runs` and gives the command to run instead.

## 0.9.12 — automatic updates accept a copy ahead of the latest release

- `auto-update install` and `auto-update check` no longer stop with `Refusing a downgrade` when a host's copy is newer than the latest GitHub release, as after an install from `main`. They leave that copy as it is, report it with both versions, update the other host and keep the daily job, which no longer sends a failure notification for it. Once a release is newer than the copy, the checks update it as usual.
- `auto-update status` lists such copies under `state.ahead`, and `--pretty` names them. Claude Code's copies share one marketplace, so while one of them is ahead, the others stay as they are too.
- A daily job set up with an earlier version keeps its old updater. Run `auto-update install` once from this version or a newer one to replace it.
- `update-check` without `--plugin-root` checks the package it belongs to, so it works from any folder; outside the plugin folder it ended in a traceback. A root that holds no plugin now gives a JSON error.

## 0.9.11 — find the right check and show what it catches

- [Find a feature](features.md) by the name people use. See where to start, what to observe and whether its acceptance check still covers the current code.
- [Record a correction](prevention.md) with a failing example and a passing control. Compare diagnostic identities so removing one old violation cannot hide a new one.
- [Explore event sequences](properties.md), replay a counterexample and include a model result in the review packet. Try the daily updater example without touching installed plugins.
- [Review a journey](review-packet.md) with its starting state, expected result, observation, failure cause and replay. Carry the user impact, exclusions and planned removals into the same packet.
- Require the predicted diagnostic before confirming a disputed finding by reproduction. After two failed fixes that share a premise and check, capture a different probe before trying again.
- [Reproduce a report](outcomes.md) with a trusted driver on a clean commit. Duplicate deliveries share a local draft and a two-attempt limit.
- [Compare paired trials](outcomes.md), summarise measured outcomes and prepare local handoffs. Imported reports give reviewers context without changing verification or granting permission to publish.
- [Follow the engineering workflow](engineering.md) from intent and design through evidence and review. Existing projects need no new files or tools.

## 0.9.10 — on npm

- nicodeen is on npm as [`nicodeen`](https://www.npmjs.com/package/nicodeen), so a Claude Code or Codex marketplace can install it from an npm source. The package holds the plugin's packaged files, with no dependencies or install scripts. `npm install` alone only downloads them: [install the plugin](../README.md#install) to use its skills.
- Each stable GitHub release publishes the same version to npm from a workflow npm trusts, so no npm token is stored.

## 0.9.9 — errors that name the cause

- `resume --planning-dir` no longer says a folder holds no records when `status` reads a run there, such as a plan that has only `sections/index.md` so far, or a detached implementation root. It says it has no brief for that path and gives the `status` command that works; for a file in a run that has one, it gives the `resume` command with the run's folder. Where `status` finds no run either, both commands give the same answer.
- A command stops with the code `planning-unreadable`, the path and the system's reason when a path that names its plan cannot be read, on every supported Python: a closed folder, a path below one, or a link that loops. Before, most commands on Python 3.11 to 3.13 gave an error about a prepared team plan or a traceback; from Python 3.14 on, some, such as `traceability`, read the path as an empty plan and passed. Some commands, such as `help`, `why`, `plan-diff` and those given `--implementation-root`, still check their paths themselves.
- A command checks every path it is given for a prepared team plan, not only the first. `project-setup --file` on such a plan, with another folder as `--planning-dir`, saved its session in the plan, and every later command then refused the plan.

## 0.9.8 — status says when no run is saved

- `status --path` fails with exit code 1 when its path does not exist or holds no saved run, such as a repository root whose plans lie deeper, and says which; it reported success before. For a `status.json` it cannot read, it gives that error. A project preflight checks `status` only once a session is saved.
- `direct --stage start`, when it refuses a folder that already holds a plan, points to `status` only if `status` can read that folder; elsewhere, such as beside a loose `codex-plan.md`, it names only a new planning directory.
- The review map no longer tags a path or a line as money for the word `ledger`, which also names records of requirements or evidence. Amounts, balances and every other money word still count, so accounting code keeps its tag where it uses one.
- The detached lock tests wait until the held lock refuses the second process, instead of sleeping 0.2 seconds, and let it wait a minute for its turn, so they pass on a busy machine.

## 0.9.7 — lessons that grow with the project

- The [lessons store](lessons.md) grows past one file: add `*.md` files directly in `.nicodeen/lessons/` (Forge-era `.forge/lessons/`), such as one per area, beside `lessons.md`. Each file keeps the 30-entry and 12,000-byte caps, ids stay unique across the store, and the store has no total cap.
- `lessons select` loads the lessons a change needs within 12,000 bytes of lesson text per call: every lesson when all fit, otherwise the lessons that apply, MUST and MUST NOT ones first: those scoped to the touched files or sharing their words, ranked as `rules select` ranks rules, then the project-wide lessons of `lessons.md`. Plan research, Implement and Learn call it once at each start instead of reading a lessons file whole, and reviewers get the lessons it returns for the changed files.
- `rules select` lists every MUST and MUST NOT lesson that matches, as each needs a verdict, and other lessons only while the lessons' text stays within the same 12,000 bytes. Warnings count the lessons it left out and say when the binding ones alone pass the budget.
- Receipts, user-test exhibits and the rules check's change skip exactly the store's files; any other file in `lessons/`, dot-named ones included, still counts. The `lessons` gate checks every file, names the folder file a problem comes from, warns about a field name written another way, such as `levle:`, with its line, and says where to move entries when a file is full.
- An existing `lessons.md` needs no migration, and older releases keep reading and gating it; they ignore the folder's files. Learn keeps project-wide lessons there and moves area lessons into the folder.

## 0.9.6 — project ledger

- `status --path` on a project folder lists each `REQ-*` with its owning unit, its state and its evidence receipt, and marks it `stale`, naming the files, once files its evidence hashed change. A unit reads done once its whole-change review and a passing integration run cover every section record. The [project ledger](project-ledger.md) guide explains each state and the order of the next action.
- `project-reverify` lists a unit's recorded checks, then reruns the approved list and keeps the result beside the unit's receipts, in a folder Git never lists, never in its records: a pass clears `stale`, a failure reads `failing` until a later rerun passes, and a check that could not run or files that moved during the run keep nothing.
- The nicodeen route and the project skill resume a project from its ledger: failing and stale evidence first, then the unit it names.

## 0.9.5 — a required check that waits for every job, and clearer hook output

- The required `validate` check now waits for every CI job and fails unless each one passed, so a pull request can no longer merge while the macOS, Windows, native or latest-runtime jobs fail. The full Linux run is now the `checks` job.
- `hooks install --guardrails` creates `.nicodeen/guardrails.json` when Git can't read `origin`'s push URLs too, as without a repository or `origin`, allowing no push until you add one, so the file the guard's denials name exists.
- `--pretty rules select` lists each rule with its level, source, match and text, and `--pretty hooks self-test` lists each hook with its checks, or each probe it answered wrongly; both printed only a status before. `--pretty hooks install` and `uninstall` show the counts and next steps beside the file text.
- Install and uninstall print the file text as `content` whenever the file exists, and `changes` says whether a dry run's real run would change it. A reinstall puts each entry where the one it replaces stood, so unchanged entries leave the file as it was, and only a change asks for a review in `/hooks`. `replaced_entries` and `removed_entries` replace `replaced_forge_entries` and `removed_forge_entries` and count only entries that changed or went.
- Matching a plan's records against its edited files looks each path's folders up instead of scanning every record.

## 0.9.4 — the architecture a brief settles becomes rules

- Project records each architectural decision a brief settles in `project-architecture.md`, linked to the brief lines that state it, and writes the path-scoped `MUST` or `SHOULD` rules that enforce it in `.nicodeen/rules/`. [Architecture rules](../skills/project/references/architecture-rules.md) describe both files.
- Project postflight's new `architecture` gate fails when a decision has neither a rule nor a reason why none can enforce it, when a brief link names no brief line, or when a named rule is missing, advisory or unscoped. `--target-dir` names the repository the units build, by default the current folder. Rule sources the gate cannot read outside `.nicodeen/rules/` are listed under `warnings`, as they fail later units' rules gates. Projects set up before this release pass without the record, with a warning.
- Every later unit's plan review and Finish select these rules as they select any other, so a `MUST` conflict blocks until the user rules on it. Plan, Implement and Learn never edit them.
- `.nicodeen/rules/*.md` files read as `.actual/rules/*.md` files do, and an ADR whose front matter lists `paths:` governs only those paths. On a shared id, a rule file nicodeen only reads wins.

## 0.9.3 — rule briefs at read time

- Install the opt-in [rule briefs](../skills/nicodeen/references/hooks.md#rule-briefs) with `hooks install --rule-briefs`. When the agent reads a file in Claude Code or Codex, or a Codex patch adds or updates one, the lessons, rule files and ADRs that govern it reach the model as context, with one short line for the user.
- Each file gets at most 8 rules, and a brief stays within 4,000 characters; the main agent and each subagent brief a file and quote a rule once per session, and again after compaction. `--brief-session-limit` caps each of them at 48,000 characters per session by default, and 0 lifts the cap. Briefs never block a call, and self-test runs both entries.
- The permission hook no longer allows commands with doubled quotes, such as `''`, a quoted first word, a word that starts with a quote and goes on after the closing one, such as `'a'/b`, which PowerShell reads as two words, or an unquoted backslash, which Git Bash on Windows drops. The guard reads such a PowerShell word as two too, so copying `'~/.ssh/id_ed25519'x.pub` meets the secrets rule, and a member access or index after the quote, such as `'x~'[1]`, which is `~`, counts as a path it cannot resolve.
- Receipts and team plans skip the briefs' records as they skip the guard's log. The guard no longer logs through a `.gitignore` that is a link, has another hard link or holds anything but `*`, and on Windows a linked one now reads as a link, not as access denied. The `.gitignore` files nicodeen writes for its state and plan locks are readable by all, so Git run as another user reads them.

## 0.9.2 — review packets for plans kept outside the repository

- `review-packet` builds for a compact plan whose folder lies outside the target, such as one folder holding the plans of several repositories, where it refused `external-plan-file`. The packet stays in that plan folder, names the repository and commit it was built at, and promises no attestation statement or delivery certificate. A brief, section or link that leaves that folder is refused. [Plans kept outside the target](review-packet.md#plans-kept-outside-the-target) gives the rules.
- `attest-build` still refuses such a plan, and its error now says why: verifiers reread a plan's records from below the target root.
- `review-packet --bundle` also refuses a folder in another checkout of the repository, or in the folder or repository that holds the plan, where a commit could take the exhibit copies in.

## 0.9.1 — automatic updates on macOS and eight new guides

- [Set up daily stable updates](automatic-updates.md) for Codex and Claude Code with one prompt. The optional LaunchAgent catches up after sleep or login and skips repeat checks that day.
- Verify the installed files against the release and repair stale Claude Code project registrations in linked worktrees. Check the schedule, update now or uninstall the job with `auto-update`.
- Follow the [eight guides on Docs7](https://zagrosi-code-nicodeen.docs7.io/) from [fixing one failing test](https://zagrosi-code-nicodeen.docs7.io/first-task) to [verifying a pull request stack](https://zagrosi-code-nicodeen.docs7.io/delivery). The Context7 configuration now includes the guides alongside the existing reference docs.

## 0.9.0 — review a change from its callers to its landing commit

- Ask [help](../skills/help/SKILL.md) what works in this checkout. Choose models for delegated roles with [routing preferences](routing.md) and distinguish a selection from actual usage.
- Check [mutation prerequisites](mutation.md) by package during planning. Run Python and TypeScript with Vitest and Stryker in the same gate, with explicit consent for temporary downloads.
- [Review a diff or PR](change-review.md) without a plan, trace exported symbols to callers and compare application query, network and timing budgets on equivalent results.
- [Rehearse merges and refresh GitHub evidence](delivery.md) against exact commits. Review, CI, deployment and acceptance stay separate.
- [Send an addressed request](collaboration.md#task-inbox) to another active task and track its acknowledgement and result. Upgrade participants before enabling the inbox.

## 0.8.20 — opt-in safety guardrails

- `hooks install --guardrails` adds a `guard` hook to Claude Code or Codex. Before a call runs, it denies recursive or forced deletes of the home folder, a root, the project or anything outside it; `git push` to a remote the allowlist doesn't name, and forcing or deleting the default branch; reads of `.env*` files, private keys and credential files; commits of new screenshots and large binaries; and agent edits to the guard's config, its install or removal, or the hosts' hook settings, including Git commands that would discard uncommitted changes to them. Plain rules decide, never a model, and each reason tells the user how to allow the call.
- Install creates the allowlist with `origin`'s push URLs while the config is absent, and never changes an existing one. Entries for the default branch can name one destination, as in `github.com/acme/app:main`; a remote with several push URLs needs an entry matching each. The guard reads `.nicodeen/guardrails.json` on every call, and ignores an invalid file whole, so every rule stays on. Errors, unreadable input, calls it can't answer within 20 seconds and runtime files that fail their integrity check are denied; a missing helper lets calls through, so removing nicodeen never locks a project.
- Each denial is logged, redacted, in a `guardrails/` folder in the active run's state folder or else the project's `.nicodeen/`; that folder ignores itself in Git, and receipts never read it. `hooks self-test` probes every rule through the installed entry, and `hooks uninstall --guardrails` removes only the guard.
- The [hooks reference](../skills/nicodeen/references/hooks.md#limits) lists what the guard can't see, such as Codex Code Mode `exec` and `apply_patch` before Codex 0.123.

## 0.8.19 — rules scoped to paths

- A lessons entry may open with `id:`, `level:` (MUST, MUST NOT, SHOULD or SHOULD NOT), `paths:` (globs relative to the target folder, `!` excludes) and `superseded_by:` lines, and the `lessons` gate names each malformed one. Entries without them stay advisory and pass as before; the 30-entry and 12,000-byte caps are unchanged. HTML comments and fenced or indented code, such as an example entry, never open an entry or give one a field, and a comment or fence that never closes warns.
- nicodeen reads, and never writes, the ADRs directly in `docs/adr/`, `doc/adr/` and `docs/decisions/` and the `.actual/rules/*.md` rule files. Only accepted or active ones, or those without a status, govern; a file it cannot read safely is skipped with a warning, and commented text and code are never a status or a rule. Quoted header values read `\"` and `''` as YAML does, so an escaped quote never ends a value early, and rule items may be indented up to three spaces or nested in another item, while any other list item under `### Rules`, a numbered or quoted one included, warns. Only template file names such as `template.md` or `adr-template.md` are left out, and one whose own status would let it govern warns. [Path-scoped rules](rules.md) describes the layouts.
- `rules select` prints, as the same JSON every run, the rules covering touched files, a plan or the change: deeper path matches first, roots and `!` excludes as hard limits, unscoped rules by two shared title words without stopwords, and a cap, 1 to 50 or `all`, that moves the rest to `omitted`. A folder, touched or owned by a section, selects each rule whose paths could match a file under it, unless an exclude covers the whole folder, such as `!src/**` or `!src/**/*` for `src`. It runs no model and no network.
- `rules check` takes one verdict per selected MUST or MUST NOT rule: `followed` with a quoted plan or change line, `not_applicable`, or `conflicting` and `requires_decision`, which block until a decision-log row records the user's ruling in their words; Finish keeps its rulings in `implementation/code_review/rule-decisions.md`. It reports `no rules apply` and `not checked` apart from `conforming`. Plan research and the lean route cite the selected rules, plan review, the whole-change review and the reviewer give the verdicts, and Learn writes `paths`, `level` and `id` and retires a lesson whose supersession the user accepted.
- The final implement postflight gains a required `rules` gate that checks Finish's recorded verdicts against the change as it then reads, each quote on the side of the change, added or removed, where the check found it. A lesson Learn writes after the check waits for the next run, and the gate names it, as it names a `conflicting` or `requires_decision` verdict whose rule stopped binding without the user's ruling. It fails closed while a rule file or ADR holds text nicodeen could not read: a file or folder skipped, a comment or fence that never closes, a list item under `### Rules` that is no rule, or a repeated id; it lists those warnings under `unread` and says to ask the user to fix them. A lesson's warnings, a status that does not govern and a template's name only warn. Runs set up before this release pass with a `pre-gate:` warning; with no MUST or MUST NOT rule in the target the gate reads no change and runs no Git. The postflight lists the `lessons` and `rules` gates' warnings, such as a lesson's field that does not count or a waiting lesson, under `warnings`. The rules record's lock file stays out of commits, as the plan's other locks do.
- Every Markdown reader, plan and section checks included, reads each line inside the block quotes and list items open around it, nested in either order, and measures fences, indented code, blank lines and comments there as at the margin, so `<!--` and backticks in code are text, as Markdown renders them, and an example there no longer hides the text after it. A thematic break such as `* * *` or `- - -` is never read as a list item, a line of `=`s or `-`s under a paragraph underlines a heading first, and indented code may follow a heading, a thematic break or a fence directly. [Path-scoped rules](rules.md#limits) lists what the readers still read otherwise than Markdown renders it. A backtick left open no longer runs past a blank line or a heading, so a comment after it still hides its text. A line holding many code spans no longer rereads the rest of the line for each one, and a long list no longer rereads its earlier items at every line.
- Every Markdown reader, plan and section checks included, reads headings as CommonMark does: up to three spaces may come before the `#`s, which a space, a tab or the line's end must follow, and closing `#`s leave the title. An indented `## Status` now retires an ADR and the rules under an indented `### Rules` count; four spaces still make indented code.

No model trials were run for this release.

## 0.8.18 — re-anchor bases take time by their files, a re-anchor names a restore that saves the work first, and Finish lists a hand-edited change once

- `implement-reanchor --base` gives its one checkout a minute for each file it writes, up to ten minutes, where it shared the minute every other Git call gets, so a slow smudge filter gets up to ten minutes across many files, a stuck one is refused within ten minutes except on Windows, where Python waits for the pipes it holds, and no file count can overflow the timeout. [Re-anchor after review](../skills/implement/references/compatibility.md#re-anchor-after-review) says to give the command a host timeout above ten minutes or run it in the background.
- The re-anchor's `next_action` and that guide name a restore for the fresh baseline that saves the work first: ask the user first when commits are not the agent's to make; clear the assume-unchanged or skip-worktree marks on files under the paths, whose edits a commit leaves out, though not those a sparse checkout set on files the work tree lacks; commit every uncommitted change, new files included, in a WIP commit after `git add -A --sparse`, never with a bare `git stash`, and when hooks refuse it, undo the save with `git reset` and set the marks again before asking the user; restore in the target with `git --literal-pathspecs --attr-source=<base> checkout --no-overlay <base> -- <paths>`, which reads the base's attributes, removes files the section added under a declared folder and a declared move's destination, and matches no other file; after the baseline, even a refused one, bring the work back with `git --literal-pathspecs checkout --no-overlay HEAD -- <paths>`, undo the WIP commit with `git reset HEAD~1`, never pushing it, and set the marks again on the files HEAD holds, for the candidate. After the restore and again after the reset, `git sparse-checkout reapply` takes out the files a sparse checkout leaves out that a checkout wrote where its commit holds another version; with no sparse checkout on, `next_action` names them to mark again and delete. It names hidden files as the file system spells them, and says how to find them when Git cannot list them. Without `--base`, it names the commit activation started from. The restore needs Git 2.41 or later, as `next_action` says; the guide says when an older Git can leave out `--attr-source`.
- An amended event carries its step's time, as an event saved again does, where it kept the time its run started, before any lock wait. `whole_change_review.amendments` and `whole_change_review.reanchors` list a change once when a hand edit left its saved event naming no step or superseded receipt: the pair's copy equal to that event's section, finding and time drops, or, once a later run saved that copy again, the saved copy, one for each such event. Other saved events never merge, so two changes saved in one second with one finding both list.
- The Stop hook reads a progress event whose section a hand edit made a list, or anything but text, as naming no section, where it raised `TypeError` and exited without blocking.

No model trials were run for this release.

## 0.8.17 — run workflows and review code with more providers

- Run the seven nicodeen skills in Grok Build, Gemini CLI or OpenCode. The [workflow guide](provider-workflows.md) covers setup, discovery and launching a task in a separate repository with your chosen model.
- `provider-review` now accepts `grok`, `mistral` and `deepseek` with an exact model ID. Each sends the bounded review packet to the provider's HTTPS API. `provider-status` reports whether the corresponding credential variable is set, without contacting the service. See [API reviewers](../skills/nicodeen/references/providers.md#api-reviewers).
- Qwen Code, Kimi Code CLI, GitHub Copilot CLI and Mistral Vibe can run workflows with their own permissions. Z.ai GLM workflows use OpenCode. See the [host guide](provider-workflows.md) for each setup.
- Add packet reviewers for Alibaba Qwen, Moonshot Kimi and Z.ai GLM, plus [local Ollama reviews](../skills/nicodeen/references/providers.md#local-ollama-reviewer) that check the server has disabled cloud inference before transmitting a packet.
- [Google Antigravity](provider-antigravity.md) can run a nicodeen workflow and provide an independent packet review through `agy`. Select the workflow host and reviewer separately.

Grok Build 1.0.100, Gemini CLI 0.62.0 and OpenCode 1.17.3 and 2.4.4 each ran the packaged team-status helper in a disposable repository using a scripted local model. Qwen Code 0.29.4, Kimi Code CLI 2.9.0, GitHub Copilot CLI 1.0.121, Mistral Vibe 3.2.1 and OpenCode 2.4.4 with Z.ai GLM also loaded the packaged skill and ran its helper against local model fixtures. The new hosted reviewers passed local TLS protocol tests. Ollama 0.32.14 completed a review with a local model and cloud inference disabled. Antigravity CLI 1.5.24 ran the packaged helper, edited and tested a separate project, and returned a packet review using a scripted Gemini endpoint.

## 0.8.16 — Finish lists every kept amendment and re-anchor, and re-anchor bases read their own attributes

- `whole_change_review.amendments` and `whole_change_review.reanchors` list what each section's live compatibility pair keeps as well as what progress saved, so an event progress lost, anywhere in an amendment chain, no longer hides an amendment or re-anchor from the whole-change review; event fields are checked to be text before use as keys. A `reanchored` event whose `superseded` a hand edit made other than text, such as a list, names no re-anchor, where it stopped amendment and re-anchor runs with `TypeError`.
- Attestation verify calendar-checks each v2 section's `reanchors[].reanchored_at`, reporting a date the calendar lacks as `invalid-time`; v1 statements, whose section fields stay open, are not read there.
- `implement-reanchor --base` now needs Git 2.41 or later: it writes the base's files in one checkout from a temporary index, with `.gitattributes` read from the base commit (`git --attr-source`), so an attribute changed since the base no longer refuses a valid base. An older Git is refused naming the version. The read starts one Git process per declared source path and a few more, not one per file, and leaves no shared index file in a split-index repository. A Git failure names the command, not a global option before it.
- attest-build and the review packet name the re-anchor whose superseded receipt is missing from history, with its path, as they do for a changed one.

No model trials were run for this release.

## 0.8.15 — singular counts, one owner rule for the lock ignore file and checked lock paths

- Counts beside a flag set to zero read in the singular: `score --max-files 0` says a section `owns 1 file`, and `context-budget --max-words 0` says the plan's artifacts `total 1 word`. A one-second timeout reads `1 second` where a review-map coverage command or a debug capture cut short by the verification allowance stops, even when the allowance left is a float a hair under 1. A differential probe that times out names its limit, as review-map does, rather than the time its stop took.
- `build-report` says the sections index is invalid in a sentence, pointing to `sections/index.md`, when the index check names no errors, where it would have shown `'errors'`.
- Taking a plan lock keeps `implementation/.gitignore` only when the rule that also leaves that file out of the plan's source inputs says nicodeen wrote it; a file it cannot read still only warns.
- The lock test runs real plan commands in a Git repository, requires each lock site to take every plan lock it lists and no other, and fails when Git would commit any of them, so a lock path renamed at any one call no longer passes it; a failed write of the ignore file has a test on every system.

No model trials were run for this release.

## 0.8.14 — re-anchor compatibility checks after review

- `implement-reanchor --section {section} --reason '{review finding}'` re-anchors a section's compatibility pair after review changes its Compatibility declaration. It never derives an origin from changed code: source paths both declarations keep carry their origin hashes, and a newly declared source path needs `--base <commit>`, HEAD or an ancestor authored and committed before the origin's second, whose blobs, in checkout form with the repository's attributes and filters, reproduce every source hash the pair's receipts recorded, dropped paths included; anything else is refused with its own code and changes nothing. The superseded receipt stays byte for byte in `verification/history/{section}-compatibility/`, its baseline and candidate move to `prior_attempts`, and the section needs a fresh baseline on its original source, then a candidate: a re-anchor closes no work, and a record whose pair holds other re-anchors than the live pair stays superseded, even once a later re-anchor restores its declaration. The pair keeps each re-anchor's finding, time, superseded receipt, replaced declaration and amendments, and base, and its own amendments restart from the contract the re-anchor bound. Re-anchor and amendment events progress lost are saved again on the next re-anchor or amendment run, superseded amendments included; the run lists them under `restored` and names each in its note, and an amendment run shows `event` only for a step it saved or bound.
- Setup, capture and record refuse a changed declaration with `declaration-changed`, naming the command, and status gives the stage `reanchor`. Status, the section record, the attestation statement (an optional `reanchors` list in each v2 section), the delivery certificate and the review packet show each re-anchor with its finding and the source and check paths it added and dropped, and `whole_change_review.reanchors` lists each with its finding; the certificate and the packet add that it bound the contract as it then stood, and the statement digests each superseded receipt. See [re-anchor after review](../skills/implement/references/compatibility.md#re-anchor-after-review).

No model trials were run for this release.

## 0.8.13 — records hash the source tree only when a red run pairs

- `implement-record-section` with a manual green typed at recording (`--verification-source attestation` or `inspection`, with no receipt) hashes the source tree only when a captured red run pairs with it, the one case the unchanged-since-red check needs that tree. It used to hash the whole target first, while holding the plan's state lock, so concurrent records in a large checkout waited behind each other's hash.

No model trials were run for this release.

## 0.8.12 — helper fixes for Direct reports, lock files and wording

- `build-report` reads a Direct record, where it stopped with `'sections'`: its red runs, baseline and green check count under `section-01-direct` and its final suite under `integration`.
- When files change after a passing final suite, the message for a state-first plan or Direct record names up to ten of them, with how many more, from the tree saved with the status; once the status has moved on it only says files changed.
- A plan's lock files stay out of commits: taking one writes `implementation/.gitignore`, which names only nicodeen's lock files, findings records' locks under `code_review/` included, and itself under a header line, so `git add -A` leaves them out. A `.gitignore` there without that header is never changed and still counts as source; delete the header line to keep your own rules. A file nicodeen cannot keep only warns: the lock still guards the plan.
- More counts of one read in the singular, such as `in 1 file`, `1 requirement` and `fewer than 1 item`, through the shared `output.plural`.
- Failure summaries are saved as `nicodeen-report-*.json` in the temporary folder.
- `--version` prints `nicodeen` and the version in `pyproject.toml`, which both plugin manifests copy; a missing or invalid version exits 1 with the reason on stderr.

No model trials were run for this release.

## 0.8.11 — contract amendments, clearer plan gates and sealed tests under unittest discovery

- `implement-progress --stage amended --reason '{review finding}'` records a contract change that review, or a ruling on a disputed section, made after activation. The amended plan must pass admission, and a contract edited while the run checks it or waits for the lock is refused. A section with a compatibility pair keeps its origin, baseline, checks and declaration and appends the change, with its finding, to the pair's `amendments`, so its candidate must be captured again against the amended contract. The progress event is saved first: if a run stops before it binds the pair, setup, capture, record and status refuse with `amendment-unbound` and next-section names the rerun, which needs `--reason` only if the contract changed again. Amendment events progress lost return from the pair, each named. An unrecorded contract change is still refused, now naming the command; a chain that does not link the activation contract to the current one fails closed; every refusal has its own code and changes nothing. At Finish, `status` lists each amendment with its finding under `whole_change_review.amendments`, for the whole-change review, and the review packet lists each one under Needs human eyes. See [amend after review](../skills/implement/references/compatibility.md#amend-after-review).
- Evidence for a required compatibility section waits for activation: until `implement-setup --section` records its original source, `implement-verify --section` and `implement-progress` refuse the section with `section-not-activated`. A red run captured first used to leave a receipt that blocked activation for good. A section that lost its pair after saving work gets `origin-missing` from every command, record, outcomes and amendments included, naming the receipt to restore, or planning the remaining work anew when none was ever written; a recorded section still takes progress notes. Blocked and disputed outcomes refuse a placeholder reason, as amendments do.
- The review map says "1 changed code line". With the plan at the target root it leaves out what nicodeen writes there: section files, configuration, state, progress, locks, receipts, reviews, generated plan outputs and prompt folders; plan documents such as `decisions.md` stay listed. Attestation statements, and untracked files inside cache, dependency or environment folders such as `__pycache__` or `node_modules`, are left out wherever the plan is. The integrity scan shares that folder rule.
- Plan gates name the `Case:`, `Test case:` or `Behavior:` line that started a case missing its own `Expected:` or `Command:`, say which lines count for which case, and show a passing case. A repeated label names the case and headings, says when an alias such as `Test command:` counts as `Command:`, and tells a later requirement heading to start its own case. The help now says which commands cover every case: a `Command:` line before the first case, or a test command in backticks on an unlabeled line or in a fence tagged with its shell. The [section format](../skills/plan/references/section-format.md) shows a requirement with two cases.
- `sealed-tests seal` reads `python -m unittest` discovery, also under `coverage run -m`, in the sealed run and in PROJECT_CONFIG `test_command`, and adds a canary-marked `__init__.py` to each folder inside a sealed folder that discovery must import, so both commands run the revealed tests; it never writes outside sealed folders, and a reseal after reveal keeps those files. A sealed run that would still skip a sealed test is refused with `sealed-run-uncovered`; for the project's command seal warns with a count and a reason, naming no sealed path. A folder whose sealed files import a module beside them by top-level name stays out, since that import fails in a package; the test author keeps helpers in the test files and guards a test that runs the whole suite, and, for a `python -m unittest` command, seal warns when a sealed test it reaches holds every word of that command and calls no skip, a match by text that can miss a loop or flag a narrower nested run. A skip inside a sealed test stays a blocking integrity flag: justify it once the sealed run shows every test ran, or reseal; never edit the test.

No model trials were run for this release.

## 0.8.10 — statement mutants, hand-written wrong versions and seal totals

- The built-in mutation gate adds statement mutants after its other operators: it drops a call whose result goes unused, deletes an assignment, `del`, `raise`, `break`, `await` or `yield`, empties a `for` loop's iterable, and swaps two adjacent statements, neither binding a name the other uses, when one may fail and the other records lasting state, such as journaling a delivery before sending it. Logging calls, `return`, `continue`, `assert`, imports and docstrings get none. Statement mutants fill only the slots the other operators leave within the 100-mutant cap, so every earlier mutant keeps its id.
- Built-in receipts list `lines`, per changed file the ranges where every candidate mutant ran, and the final gate regenerates them. The review map proves a covered line there with no mutant as "executed; nothing to mutate", and a statement mutant, which drops or moves a whole statement, proves only its first line.
- Builders can save hand-written wrong versions as unified diffs in `implementation/verification/wrong-versions/`. The gate runs up to 20 after the built-in mutants as `H001` onward with origin `hand-written`. They run beside the 100 built-in mutants, under their own cap, and never change which built-in mutants run. It counts them like built-in mutants, except that they never lift built-in mutants that fail the threshold on their own and never turn an untested change scored. Each must change a changed line, placed by its hunks' own line numbers, so equal lines nearby never move an edit; lines a diff only adds count for the line just before them, or the line after when only that one is changed, and lines it removes and adds back unchanged count for none. Receipts list the lines each one changes as `edited`. Invalid diffs are refused as `mutation-wrong-version-invalid`, and the final gate reads the folder again. The review map notes them in its reasons, survivors and sources line, proves or weakens only their `edited` lines, and shows a surviving one's unchanged lines as context.
- `sealed-tests seal` prints `tests`, the number of marked tests, and `tests_per_requirement`, where a test naming two requirements counts for each, instead of `counts`. The plan record keeps `counts`.

Built-in mutation receipts saved by an earlier release lack `lines` and statement mutants, so the final gate refuses them as `mutation-record-invalid`; run `mutation-gate` again. No model trials were run for this release.

## 0.8.9 — lock waiters never write into a held lock

- On Windows, a command that found a state or team lock file empty no longer writes its first byte before taking the lock. When two commands started together, such as two `implement-progress` calls, the second could write onto the byte the first had just locked, which Windows refuses, and fail with `[Errno 13] Permission denied`, losing its record; it now waits for the lock. A lock file gets that byte once its lock is held.

No model trials were run for this release.

## 0.8.8 — sections prove their check failed first

- Recording a section needs a red run: an `implement-verify --section` capture of the green's check that failed on its own verdict (not exit 125, 126, 127 or 130, nor a run whose inputs changed while it ran) on an earlier, different source tree. The green reruns that argv after the change, and the record saves the pair as `red_run`; a manual green pairs with the latest captured red that ended by the second it was saved. Without one, `implement-record-section` refuses `missing-red-run` with the commands that pass, and a check that also failed on the green's own tree as `unchanged-since-red`; completion and postflight refuse a saved red run or waiver that contradicts its green as `invalid-red-evidence`. A blocked or disputed outcome no longer cites an exit-126 capture as failing evidence either.
- `implement-record-section --red-waiver KIND REASON` records why no check can fail first: `docs` (prose files outside the checkout's test-data folders: one named `spec` or `e2e`, or whose name holds a word that starts with test or ends in tests, as in `testsuite/` or `MyLib.Tests/`, a singular compound such as `unittest` or `smoketest`, or the word fixture, snapshot, mock or golden, or its plural; prose by the review map's rule, which now reads a README as prose and `CMakeLists.txt`, `meson_options.txt`, `runtime.txt` and any `.txt` named for requirements or constraints, or under a folder so named, as code; the waiver reads either path separator), `config`, `refactor` (the green's check captured passing before the change, or declared differential probes) or `manual` (attestation and inspection greens); one that cannot stand, such as a REASON like `N/A.` or `TBD…`, is refused as `invalid-red-waiver`. Records saved before this release have neither field and stay complete as pre-gate.
- Section entries and `status`, a started section's included, tell agents to capture the check failing first or record a `--red-waiver` with a green taken after the last edit, once a green reruns that red to review and record the section, to rerun a green whose inputs changed since, and after a green on the tree its red failed on to change the source or the check; a started section keeps that guidance while its files change. Entries prefill `verify_section` with the current red's argv. The review packet names each waiver and its reason under Needs human eyes and as `waived (KIND)` under Failing first, shows a garbled one as unreadable, and says when a section without a failing run was recorded before the gate. Implement's step 2, the lean route and debug in ordinary plans capture the red with `implement-verify`, and the lean route records a refactor with `--red-waiver refactor`; `implement-progress --stage red` is a resume note. `why` shows each record's red run or waiver. [Red runs](../skills/implement/references/verification.md#red-runs) has the rules.
- Attestations build predicate `.../evidence/v2` ([schema](../scripts/forge/schemas/forge-evidence-v2.schema.json)): each section carries `pre_gate` and any `waiver`, and only a capture that failed on the check's own verdict is red, so collection and `invalid-red` treat exits 125 and 130 like 126 and 127 and skip runs with a capture error. `no-red-run` and `unchanged-since-red` are errors past the gate and warnings labelled `(pre-gate)` before it; `invalid-waiver` refuses a waiver on a pre-gate section or a manual one beside a captured green. Verify still reads v1 statements from earlier releases by their own rules: every section is pre-gate, reds that exited 125 or 130 only warn and reds keep their exact-time order. `attest-verify` reports each statement's `predicate_type`, and the signing workflow and `gh attestation verify` recipe read the statement's own type instead of naming one: update the workflow when the pin moves to this release, since one naming `.../evidence/v1` would sign v2 predicates as v1. Releases before this one refuse v2 statements as `invalid-statement`. Certificates show a waiver before the work item's runs, label pre-gate work items and say that records and checks by hand keep whole seconds and that no run ID pairs a red run with its green.

No model trials were run for this release.

## 0.8.7 — review lists, the record lock, temp paths and unchecked reviews

- `review-findings check` reads a review that opens with `Reviewed:` or `Limits:`, with nothing but emphasis after its colon, over a list, such as the files the reviewer read, as that label's list up to the next blank line: `No findings.` after it is a clean review, and numbered findings after it keep the reviewer's numbers. An item citing `path:line` with a severity tag ends that list: a numbered one is a finding all the same, and a bulleted one is never read as a finding, as before, and a label with text after its colon reads as before. Checking an unchanged report again keeps each confirming run with the finding it confirmed, matched by its summary and place rather than its number, and among findings alike in both, as summaries are cut to 300 characters, by their order: a run never confirms another finding, and when the count of findings alike changes, none of their runs is kept.
- `review-findings check` takes its findings record's own lock instead of the plan's verification lock, so it runs while a capture, such as a full-suite `implement-verify` in the background, holds that lock. A review citing a receipt still pending while a capture or another plan command holds the plan's verification lock is refused as `capture-running`; a pending receipt cited while no command holds it, such as one whose capture stopped, an archived copy or manual evidence, stays an `invalid-receipt`. `confirm` still runs its check under the verification lock, reads and saves the record under the record's lock, and saves its run only while the record still holds the same finding, by summary, place and order among findings alike, of the unchanged report: otherwise it refuses `changed-report` and shows the run's result without saving it. A record whose finding has no `location` is malformed. On Python 3.11 to 3.13, a cited receipt, a findings record or a saved provider review whose JSON is nested too deep now reads as invalid instead of stopping the command with a traceback. `review-packet` reads each findings record under that lock too, and refuses `plan-busy` when a capture or a check holds a lock past 60 seconds.
- On Windows, a write of plan state waits up to 2 seconds for a reader to close the file it replaces, such as a check reading a receipt a capture is saving, instead of failing at once.
- The review packet shows paths that start with the system temp folder as `$TMPDIR`, as it shows the home folder as `~`, also where a check printed them escaped as a Python repr or JSON text does, and pytest's `pytest-of-<account>` folder as `pytest-of-$USER` wherever it is, so the last line a confirming check printed names no account. A temp folder right under the filesystem root, such as `/tmp`, names no account, so its paths stay as written. A command leaves only a leading `~/` bare and quotes `$TMPDIR`, which a shell may expand to nothing.
- Saved reviews are named `NAME-review.md`, or `NAME-review.json` for a saved `provider-review` result, in `implementation/code_review/`. The packet lists each one, in any letter case, that no findings record covers, such as one check refused, beside the checked ones, and orders records and reviews by name on every system; the line saying no review was checked now appears only when there is neither.
- A test now swaps an exhibit for another file between the read's `lstat` and `open`, and expects nothing read.

No model trials were run for this release.

## 0.8.6 — token and time lines per stage

- `status` and Finish add `usage`: one line per stage (plan, each section, Finish) and per delegated role, with input tokens and their cached share, output tokens, wall time and model. Finish is the final `postflight --phase implement`, a state-first plan's full-suite `implement-verify` or a Direct record's review. The lines come from the host's own Claude Code transcripts and Codex rollouts on this machine: each plan command run inside Claude Code or Codex links its session to the plan in the Git common directory, or, where `.git` is read-only as in Codex's sandbox, in a planning-directory folder Git ignores, so links are never committed, and the lines never show session IDs or paths. `next-section` shows the same lines for state-first plans and Direct records. A stage no linked transcript covers reads `unavailable`, and a missing transcript or unreadable lines add a `partial` note instead of a guess. [Usage lines](build-measurements.md#usage-lines) explains how stages are cut.
- An optional `.nicodeen/config.json` in the target sets a token budget per section for each depth. A section over its budget gets a warning in `status`, at Finish and in `implement-record-section`; budgets never stop work or change an exit code.
- `build-report --usage` also reads Claude Code session transcripts, a subagent's as its own session, and forked or spawned Codex rollouts, counting each request once.

No model trials were run for this release.

## 0.8.5 — exhibit names stay inside their folder on Windows

- `usertest-exhibit` and every exhibit reader refuse a name Windows reads as rooted, such as `C:/x.png`, which Windows joins as a path outside the evidence folder; POSIX names such as `a:b.png` still record. Recording refuses it as `invalid-name`, like a name holding a backslash.

No model trials were run for this release.

## 0.8.4 — one page for the human reviewer

- `review-packet` writes `review-packet.md` beside the review map: one page for the person who approves a change, composed from saved records with no model call and no network, so the same records give the same bytes. It lists what needs human eyes first (unproven, then weak, lines; unsupported and confirmed findings; integrity flags; manual evidence; sections whose record no longer holds or with no captured failing run first; user-test exhibits to view; the whole-change rulings), then what captured runs verified, one row per requirement from its sections to files and runs, and where the review map, attestation statement and delivery certificate live. Paths under the checkout or home folder and secrets the output filter knows never appear, and free text from records shows as code. Finish builds it after the review map, before the commit. See [review packet](review-packet.md).
- Review findings carry their evidence. The reviewer cites `path:line` with a `- Quote:` copied from that file or a `- Receipt:` naming a captured run, and `review-findings check` marks each finding supported or unsupported, with reasons such as `quote-not-found`. Only supported findings enter the fix loop; an unsupported one is ruled disputed unless `review-findings confirm` runs a fresh check that fails on its own. The result shows the check's last output lines, and the latest check for a finding decides.
- `usertest-exhibit` records a user test's screenshot, clip, transcript or response, kept outside the repository, with its requirements, commit, size and SHA-256; transcripts and responses are scanned for secrets first. Exhibits verify nothing: no receipt, record, journey or attestation reads them. `review-packet --bundle` copies the exhibits that still match their digests, with the packet, into a new folder outside the repository for a reviewer, leaves out and lists missing or changed ones, and lists the images and clips no scan reads; nothing is uploaded.

No model trials were run for this release.

## 0.8.3 — concurrent commands wait for each other

- A command that finds another nicodeen command holding local state now waits up to 60 seconds for it, retrying with backoff, instead of giving up after 5. Team commands from linked worktrees of one clone hold the team lock across their board fetch and push, and section records hold the plan's state lock for their whole command, so on a slow machine the second command failed with `team-local-busy` or "Timed out waiting for state lock" while the first was still working. Installs keep their 30-second wait.
- A team lock failure other than another command holding it is reported at once as `team-local-error`, not as `team-local-busy` after the wait.

No model trials were run for this release.

## 0.8.2 — debug fix gates see only the code

- A debug fix's tree is the target's code without the plan's own files, so editing the plan or its spec no longer counts as a change, including for a plan kept in its target. Once a fix failed on a tree, a change outside it, such as rebuilt ignored output, passes the gate when the check is captured passing there as `--evidence` since its last failing run; the fix names that run as `seen_passing`, which `traceability` shows, and warns, since a flaky check can pass by chance. Until a fix has failed there, a chance pass never stands in for a change.
- A tree that cannot be observed, such as through a link that leaves the target, or a plan that cannot be read, no longer stops a symptom or evidence capture: the run records why and binds no tree, or only the tree it ran on when the one after it cannot be observed, and `debug-record` warns, `--pretty` included, for such a run and for a fix that stands on one. A fix needs the tree it runs on, so it is refused before its check runs until the tree can be observed, and no reproduction or pass whose tree could not be observed carries it. Each capture observes the tree once before and once after it runs, and refuses an unchanged tree before a long check starts.
- Captures report the verification allowance they spend under `allowance`, a command that could not start included; evidence the allowance cut short warns, and `--allowance-seconds` without a captured command is refused. A first allowance binds the plan's target, else the case's, so a capture in a bisect worktree sets the allowance its plan's checks share. [Tie the fix to the spec](../skills/debug/references/fix-to-spec.md) links the [allowance](../skills/implement/references/verification.md#allowance).
- A fix whose check runs elsewhere than the reproduction is refused with both directories named, and a Direct record's next step no longer suggests `--req`.
- `debug-record` and `traceability` agree on a state-first plan's requirements, its `plan.md` IDs included, and the brief its status names, such as a converted Direct record's `request.md`, holds its spec deltas, even beside a leftover `codex-spec.md`. Only a top-level bullet under the last `## Spec deltas` heading names the requirement it changes: wrapped lines, nested bullets, later IDs and lines outside a bullet are references, and a contract's Source range reaches a delta only through its bullet's first line. `missing-spec-delta` now asks for the bullet.
- Upgrading: turn plain lines under `## Spec deltas` into bullets, or a held `--spec-delta` fix reads as `missing-spec-delta`. When a case's plan or spec sits in its target, unignored, runs saved before 0.8.2 match no new tree: its next fix skips the unchanged-tree check once and needs its reproduction captured again.

No model trials were run for this release.

## 0.8.1 — upgrading from forge

- [Upgrading](upgrading.md) has a prompt to paste into Claude Code or Codex that moves a Forge install to nicodeen, asking before it edits any file, plus the commands it runs. The commands now remove and re-add the `zagrosi` marketplace: one pinned to a Forge tag kept serving `zagrosi-forge` after `marketplace update` or `upgrade`, so the 0.8.0 steps then failed with "Plugin "nicodeen" not found".

## 0.8.0 — forge is now nicodeen

- Forge is now nicodeen, always lowercase: the plugin is `nicodeen@zagrosi` from [zagrosi-code/nicodeen](https://github.com/zagrosi-code/nicodeen), and GitHub redirects `zagrosi-code/zagrosi-forge` links. To replace a Claude Code install at user scope:

  ```bash
  claude plugin marketplace update zagrosi
  claude plugin uninstall zagrosi-forge@zagrosi
  claude plugin install nicodeen@zagrosi
  ```

  `doctor` and `update-check` print the commands for each Forge-era Claude Code install that applies to the working directory: project and local installs are replaced from their own project, and a managed install is named for whoever manages it. To replace a Codex marketplace install:

  ```bash
  codex plugin marketplace upgrade zagrosi
  codex plugin remove zagrosi-forge@zagrosi
  codex plugin add nicodeen@zagrosi
  ```

  From a checkout, Codex `install` and `self-update` disable the old `zagrosi-forge@zagrosi` entry and never delete it.
- Commands: `/zagrosi-forge:zagrosi-forge` is now `/nicodeen:nicodeen`, and `/zagrosi-forge:zagrosi-<skill>` is `/nicodeen:<skill>` for `project`, `plan`, `implement`, `cleanup`, `usertest` and `debug`. In Codex, `$zagrosi-forge:zagrosi-forge` is `$nicodeen:nicodeen` and `$zagrosi-forge:zagrosi-<skill>` is `$nicodeen:<skill>`. The agents `zagrosi-forge:forge-reviewer` and `zagrosi-forge:forge-user-tester` are `nicodeen:reviewer` and `nicodeen:user-tester`. The helper's `forge-score` is now `score`; the old name still works.
- New plans and runs write `.nicodeen/`, `NICODEEN_META`, `NICODEEN_SCAFFOLD`, `nicodeen-progress.json`, `refs/heads/nicodeen/team` and `refs/nicodeen/*`. Forge-era `.forge/`, `FORGE_META`, `FORGE_SCAFFOLD`, `forge-progress.json`, `refs/heads/forge/team` and `refs/forge/*` still load, and existing state keeps its names, including a root plan's outputs beside the `.nicodeen/team.json` that `team migrate` adds; a run with both progress files, or plan outputs in both state directories, fails closed.
- [Attestations](attestations.md): `attest-build` writes every new statement under `.nicodeen/evidence/`, a rebuilt Forge-era plan's included, and statements under `.forge/evidence/` still verify; receipts and the attested tree leave out both folders. Before the next build, commit `/.nicodeen/evidence/** -text` in `.gitattributes`, and `!/.nicodeen/evidence/**` after any ignore rule that hides it. The predicate type and builder id keep their `zagrosi-code/zagrosi-forge` URLs, so 0.7.23 statements still verify.
- [Certificates](attestations.md#delivery-certificates) expect the product's checkout in `nicodeen/` and name the signing workflow `nicodeen-evidence.yml`; rename a `forge-evidence.yml` set up from 0.7.33 to match. `why` reads Forge-era progress files.
- [Project hooks](../skills/nicodeen/references/hooks.md) speak as nicodeen, and `hooks install` and `uninstall` replace or remove Forge-era entries too. Entries name the helper's path, so run `hooks install` and `hooks self-test` again after replacing a Forge-era install.
- Sealed tests: the `zagrosi-forge:forge-test-author` agent is `nicodeen:test-author`. New seals write `refs/nicodeen/sealed/`, `nicodeen-req:` comments and `nicodeen-canary-` canaries; Forge-era seals keep `refs/forge/sealed/`, `forge-req:` and `forge-canary-` and still verify. Mutation tools get `NICODEEN_CHANGED_FILES` and `NICODEEN_CHANGED_RANGES`, and `review-map` coverage commands `NICODEEN_COVERAGE_DIR`; each `FORGE_` name is still set.
- [`team migrate --expect`](collaboration.md#move-a-forge-era-board) moves a Forge-era team board to `refs/heads/nicodeen/team` in one atomic push, one way. Upgrade every clone first: Forge clients halt on a moved board.
- SARIF exports name their tool `nicodeen` instead of `Zagrosi Forge`; update code-scanning filters that match the tool name.
- New ember graphics, brand colour `#E8551E` and a parody notice in the README and Codex listing.
- Unchanged: the `scripts/zagrosi_skills.py` helper and its other commands, the `lean` depth, evaluation and gate names such as `forge_score`, and earlier tags.

No model trials were run for this release.

## 0.7.34 — examples in the elicitation guide, and four review fixes

- In Plan, lean route included, the [elicitation](../skills/nicodeen/references/elicitation.md) guide's Ask step sends a requirement with 2–3 plausible meanings to [examples](../skills/nicodeen/references/examples.md), and the examples round counts as one question. Only Plan postflight checks a round, so Project notes such meanings in the split spec for Plan to settle, and other routes ask a plain question. The examples guide now puts its decision rows in the same `## Decisions` log.
- `parallel-plan` no longer schedules [blocked or disputed](../skills/implement/references/verification.md#blocked-or-disputed) sections or the sections that wait on them, as `ready_sections` already did, so a host cannot dispatch them as parallel work. They stay in `blocked_or_cyclic`, now with their reasons under `unproven_sections`, and `success` stays false until the user's ruling reopens them.
- A passing review embedded in a compact plan counts while its sections are still being written: `status` and `plan-setup` move on to the sections instead of asking again to review the plan. It counts only when the unwritten sections are the plan's one error; a blocked verdict, a missing `Reviewed:` scope, a repeated Review heading or any other plan error still gets the review asked for again. The unwritten sections still hold back every other artifact and fail the plan gates.
- `update-check` prints its `self-update` step as the other next commands do, `python3` (`python` on Windows) and the double-quoted launcher path, instead of POSIX quoting that Windows shells cannot run.
- `release-check --run-tests` is a source-checkout check. A packaged install, which ships `tests/` only so detached mode can verify its bytes, now refuses it up front as `run-tests-needs-source-checkout` and names `uv run --with pytest python -m pytest` for a checkout, instead of failing in collection or timing out. A source tree runs the suite as before: the test is whether `.github/workflows/validate.yml`, which the suite reads and packages leave out, exists, so a package copy that kept `.git` is still refused and an export without `.git` is not. The README says so.

No model trials were run for this release.

## 0.7.33 — delivery certificates

- `certificate build STATEMENT` turns a committed statement that passes every `attest-verify --require-records` check into a [delivery certificate](attestations.md#delivery-certificates): one self-contained HTML page a client can read, the same bytes for the same statement on any machine. It shows the delivered Git tree, plan, Forge version and dates; each requirement with the work items covering it and their failing, passing, late red and integration runs; the Finish rulings with the reviewer's model; the records' SHA-256; a panel with the statement's SHA-256 and the commands that recheck it, `gh attestation verify` included; and what the certificate does not prove. It loads nothing from the network, prints on A4 and Letter, and reads on a phone. It is written beside the checkout, never inside it, so it cannot dirty the work tree or get committed.
- A work item whose review was deferred to the whole-change review says so.
- The statement rides along as inert JSON, with `<`, `>`, `&`, U+2028 and U+2029 escaped; the page has no executable script. Recorded strings are escaped as text, invisible and bidirectional characters show as `[U+XXXX]`, and home-folder paths show as `~/…/NAME`; build repeats attest-build's `private-path` warnings.
- `certificate verify CERTIFICATE` rechecks the embedded statement, or the one `--statement` names, against the checkout with its records required, renders it again and compares bytes; any edit is reported with the first differing line. Refusals and errors carry codes: `unverified-statement`, `non-canonical-statement`, `uncommitted-statement`, `invalid-certificate`, `renderer-mismatch`, `certificate-mismatch` and more.
- `attest-build` now writes statements with LF line endings on every platform, so their SHA-256 matches the certificate's.
- Statement checks refuse a requirement or section listed twice (`duplicate-requirement`, `duplicate-section`), and `certificate verify` renders only a statement that passed every check, so a hostile statement cannot make either command work quadratically.
- Finish's attest step names the certificate for client deliveries.

No model trials were run for this release.

## 0.7.32 — intent blame

- `why PATH:LINE` explains a line Forge wrote: the section that wrote it, that section's requirements, decision-log entries, red and green checks, verification receipt, tests and review rulings. `why REQ-12` lists the lines, tests and receipts behind a requirement, including one the brief has since dropped. Answers are JSON, or text with `--pretty`. See [intent blame](intent-blame.md).
- Finish writes `implementation/provenance.json` beside the section records: for each section, digests of the hunks it added and of their context, never source text. Answers match by digest, so they survive squash merges, rebases, moved blocks and edited lines, and name the match (`exact`, `moved` or `edited`) with a confidence. A map failure is reported without failing Finish.
- The map's `digest` covers its canonical JSON, so an attestation can sign it; `why` reports a map changed since as `modified`.
- A line no map holds answers `no Forge provenance; plain git blame: ...`.
- `provenance-record` records or replaces a finished plan's map. The map counts lines from the base the integrity scan saved, else the `base_commit` Implement setup saves, unless a recorded section commit precedes it.

No model trials were run for this release.

## 0.7.31 — debug fixes tied back to the spec

- A debug fix names the requirement it restores: `debug-record --fix "{change}" --req REQ-003 -- {check}`. Forge refuses a requirement the plan lacks, or any `--req` while the plan's contract does not hold, checks again as it saves the fix, and names the spec it read. A [Direct](../skills/implement/references/direct.md) record keeps no requirements, so its fixes take no `--req`; a state-first plan's requirements include the IDs in its `plan.md`, and without any its fixes take none either.
- The fix's check must first be captured failing in the same case and directory, after any passing fix, and the tree must have changed since its latest failing run, a failed fix's run included. Unless the check is the symptom's reproduction, the reproduction runs again as evidence after the fix, on the tree the check runs on, and the fix passes only when both pass. Each captured run records the tree it saw. Forge no longer reruns a saved reproduction itself, so it runs only commands the caller wrote.
- A requirement that was wrong or missing is corrected or added under a `## Spec deltas` block at the end of the spec, never by rewriting earlier lines. `--spec-delta` marks such a fix, and Forge refuses it without the delta line, which names the requirement it changes first, or when another top-level section follows the block. [Tie the fix to the spec](../skills/debug/references/fix-to-spec.md) keeps the fix to one section with no separate plan file.
- `traceability` lists each fix under its requirement and marks spec deltas. It flags a fix whose requirement has gone, a fix that held, with no later fix in its case, whose spec delta has gone, and an unreadable record.
- Captured debug runs record their directory and spend the plan's verification allowance wherever they run, as other helper checks do; `debug-record --allowance-seconds` raises it, and a symptom or fix it cut short is refused with that reason. Runs saved before this release kept no directory and match any, so an open case can still be fixed. A run that cannot run (exit 126 or 127), times out or leaves processes behind proves nothing, so it is refused as a symptom or a fix and never counts as a red run. An entry is refused when another call opened a new case while it ran, and a re-hashed entry whose fields have the wrong types reads as damaged.
- A damaged record's remedy now leads `status`, even with a plan. `status --path` accepts the record path, and `--pretty` shows the case, and how a captured run ended, instead of a false `Next entry` line. Fixes saved before this release show only what their reproduction ran and how it ended.
- Known limit: a case kept in another planning directory inside the target, and not ignored by Git, is ordinary source for this plan, so its entries stale this plan's receipts.

No model trials were run for this release.

## 0.7.30 — one-line code spans no longer open fences

- A line that starts with a one-line code span, such as ```` ```make check``` runs the suite. ````, no longer opens a code fence when Forge reads Markdown. CommonMark forbids backticks in a backtick fence's info string, so GitHub shows that line as inline code. Before, every gate skipped the rest of the file after such a line, up to the next bare fence:
  - plan gates missed the headings, owned files and cases that followed;
  - verification and review checks failed with an unclosed fence;
  - decision logs that followed went unchecked.
- A code span that closes at the start of such a line now ends there, as on GitHub, so an HTML comment after it is still removed and a link inside it is not followed.
- In a brief without requirement IDs, such a line now counts as brief content that Contract source links must cover.
- Ordinary backtick fences, and tilde fences whose info string holds backticks, open as before.

No model trials were run for this release.

## 0.7.29 — opt-in project hooks

- New `hooks install --host claude|codex --planning-dir <run> [--stop-gate] [--dry-run]` writes Forge's [project hooks](../skills/nicodeen/references/hooks.md) into `.claude/settings.json` or `.codex/hooks.json`. Other settings and hooks stay as they were, a reinstall replaces only Forge's entries, and `--dry-run` prints the exact file without writing it. `hooks uninstall` removes only Forge's entries. Install refuses user configuration, a symbolic link anywhere on the settings path, a folder without a Forge run and unreadable files. The plugins still ship no hooks.
- Each hook runs the helper, which answers from the run's records:
  - **Permission** (`PermissionRequest`): allows exactly `python3 "<plugin_root>/scripts/zagrosi_skills.py"` followed by `status`, `next-section`, `team status` or `resume`, matched word for word. Any metacharacter, expansion, chaining, redirection or other subcommand gets no decision.
  - **Compaction brief** (`SessionStart` after compaction): section, stage, next action, owned files and open rulings, unproven sections included, in at most 4,000 characters. The new read-only `resume --planning-dir` command prints the same brief.
  - **Scope line** (`UserPromptSubmit`): the active section and its owned files, and whether it is unproven until the user rules.
  - **Stop gate** (opt-in): blocks a stop once while a section is unrecorded, a receipt is stale, the final integration receipt is missing or the whole-change rulings don't yet declare each deferred section, and names the exact postflight command. Blocked and disputed sections wait for the user's ruling, so they never block; a one-line warning names them.
- Only the Stop gate blocks. Without a run, hooks print nothing. On errors they exit 1, which both hosts report without blocking, including when Forge has moved and the helper is gone.
- `hooks self-test` runs every installed entry with sample events and compares its answers with what Forge computes from the same records. It refuses entries whose run is gone.
- Shorter `commands` summaries keep the catalog under its size cap; `hooks` and `resume` are listed in `--help`.

No model trials were run for this release.

## 0.7.28 — one fresh review per lean run

- At `lean`, a plan with several sections records each section with review status `deferred` instead of starting a fresh-context section review; the [whole-change review](../skills/implement/references/finish-review.md) at Finish replaces those reviews, never skips, and also receives the deferred sections' contracts. An N-section lean run now starts one fresh reviewer instead of N + 1. A one-section lean run keeps the [lean route](../skills/nicodeen/references/lean-route.md)'s single fresh review, and `standard` and `deep` keep their section reviews.
- `implement-record-section --review-status deferred` is refused as `review-not-deferrable` at `standard` or `deep` and for a one-section plan, and as `deferred-review-model` with `--review-model`, since no section reviewer ran. A deferred section still unlocks its successors, and on a lean plan with several sections the returned record command already says `deferred` and asks for no reviewer model.
- Fail closed: once a recorded section is deferred, the final implement postflight adds a `whole-change-review` gate that fails until the latest `Whole-change rulings:`, saved after the deferred records by a review that ran, declare every deferred section right after the reviewer's model, as `{model}: Reviewed: section-01-api, section-02-ui. {rulings}`. Only that declaration counts, and only when it holds nothing but section IDs: missing rulings, findings without rulings, `Not reviewed` rulings, a section named anywhere else, even as not reviewed, a declaration that skips a section or names only a longer section ID, and rulings saved before a section's record all fail it and list `uncovered_sections`. A [blocked or disputed](../skills/implement/references/verification.md#blocked-or-disputed) section is never covered: the gate runs only once every section is recorded, so it never meets `unproven-sections`, and rulings saved before a reopened section's record miss it. `status` lists `whole_change_review.deferred_sections` and `uncovered_sections`, and its next action names the sections the rulings still miss. Runs without deferred sections get no new gate.
- [Attestations](attestations.md) accept the `deferred` review verdict: the evidence schema allows it, and `attest-build` and `attest-verify` report `uncovered-deferred-review` for a deferred section the statement's Finish rulings do not cover by the same rule.
- No cheaper reviewer tier: [model tiers](../skills/nicodeen/references/providers.md#model-tiers) are unchanged, so the whole-change review stays on the most capable one.

No model trials were run for this release.

## 0.7.27 — differential check for behavior-preserving cleanup

- New `differential-check` helper command. It runs the probes declared in `{planning_dir}/differential-probes.json` on the base and on the change and compares canonicalized results. The base is the merge base with `--base`, by default the default branch; an unchanged tree is refused as proving nothing, and so is a default branch that already holds commits made since implement-setup. Both sides are copies made the way the mutation gate makes them, secrets dropped unless kept with `--keep-env`; in the base copy every path the change touched returns to the base commit. Plan text never runs unseen: the first call lists every probe in full, every example input included, and returns `next_command` with `--approve` and the probes' digest; probes too large to list in full are refused.
- Two probe kinds: **command probes** (literal argv, stdin and input files; exit code, stdout and stderr compared after declared `paths`, `timestamps`, `addresses` or regex normalizations) and **Python callable probes** (`module:function` with examples or a corpus; without either, up to 100 inputs generated from type hints of primitive and container types, edge samples first, fixed seed). Each probe runs twice on the base, which must agree with itself. A callable whose module or code lies outside the copy is refused before it is imported or called; a result with no comparable state and a probe file that would replace a copy's file are errors.
- Divergences are findings with a reproducer: the probe and the input, with both results. The record under `implementation/verification/differential.json` claims equivalence only for the exercised inputs it lists, and binds the probes, the base commit and the current sources by digest.
- When probes are declared, final `postflight --phase implement` adds a `differential-equivalence` gate that fails on a divergence, a probe error, a missing or stale record (probes, base or sources changed), an edited record, or a record whose probes file was deleted.
- Evidence statements under `.forge/evidence/` never count as a change, files Git skips reading are refused (`differential-hidden-index-state`), and findings redact secrets the way receipts do. The check takes no verification lock, so `implement-verify --section` can capture it and a divergence can end a section with `--stage blocked`.
- The [cleanup skill](../skills/cleanup/SKILL.md) points to the new [differential check reference](../skills/cleanup/references/differential.md).

No model trials were run for this release.

## 0.7.26 — sturdier verification inputs

- In a Git target, untracked bytecode and test-runner caches (`__pycache__/`, `*.pyc`, `*.pyo`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`) are no longer verification inputs, as outside Git. Before, a Python `test_command` in a target whose ignore rules miss `__pycache__/` wrote bytecode, and `implement-verify` refused its own passing capture with `changed_components: ["source"]`. Bytecode that Git tracks, and every other untracked file, still counts. `attest-build` and `attest-verify` skip only untracked bytecode in `__pycache__/`.
- A link whose target cannot be resolved, which Windows reports with errors such as `WinError 123` or `EINVAL` rather than as a missing file, now binds like a link to a missing target. Before, verification snapshots failed with a traceback.
- When the declared `test_command` cannot bind, `status`, in full and compact output, gives the reason as `test_command_error`, the same text the `implement-verify` refusal and plan postflight give. Before, it showed only the `<command> <argument>` placeholders.

No model trials were run for this release.

## 0.7.25 — honest blocked and disputed outcomes

- An ordinary section can now end `blocked`, when something it needs is missing, or `disputed`, when its contract is wrong, instead of done: `implement-progress --stage blocked|disputed --reason "<one line>"` cites `--receipt`, `--requirement` or both. The receipt must be this section's current `implement-verify --section` capture that failed with the check's own nonzero exit, or that `implement-verify` stopped at its timeout (exit 124 with the elapsed seconds), against current inputs; the requirement must be a `REQ-*` the section names. Manual evidence, other paths, stale or passing receipts, exits 125, 127 and 130, which are not the check's verdict, and placeholder or multi-line reasons are refused. The progress event keeps the reason and evidence, including the receipt's SHA-256. State-first and detached plans refuse outcomes.
- An outcome stands, even after inputs change, until `--stage started` reopens the section; until then that section takes no other progress stage, not even a new outcome, and `implement-record-section` refuses it. A section with required compatibility checks must be activated first, so an outcome never blocks its activation.
- Unproven sections never count complete. `status`, `next-section`, `implement-setup` and section records list `unproven_sections` with their reasons and evidence and never offer them in `ready_sections`, so a host cannot dispatch them as parallel work. When nothing else is ready, `next_section` still names one, and its entry stops with only the postflight command. Final postflight fails `unproven-sections` with one `section-blocked` or `section-disputed` finding per section and still runs the test-integrity scan. `attest-build` refuses with `unproven-sections`, naming each with its reason. `--pretty` lists them as `Unproven:` lines before other details.
- [Blocked or disputed](../skills/implement/references/verification.md#blocked-or-disputed) says how to end a section; at Finish, list unproven sections first, claim only recorded sections done and ask the user to rule.

No model trials were run for this release.

## 0.7.24 — redacted receipts, visible index flags

- Verification receipts redact secrets from their stdout and stderr tails before anything is written: private-key blocks (also JSON-escaped, behind a line prefix such as pytest's `E   + `, or cut by the 2,000-byte tail limit), known token formats, `Authorization` and `Bearer` credentials, URL passwords, and `name=value` or `"name": "value"` pairs whose name marks a secret. Failure lines, paths, `file:line` locations, traceback source and values under 8 characters stay, and the same output always redacts the same way.
- The integrity scan reads the files Git's assume-unchanged or skip-worktree flags hide. A hidden test or config file is a blocking `hidden-index-state` flag that names the command clearing it, and its edits are scanned like any other. Patch-scope lists hidden edits, and Direct refuses to start or record while a test or config file is hidden. Files a sparse checkout leaves out count as hidden too, since an agent can set one up.
- The README offers Codex and Claude reviews only. Since Google's 2026-06-18 cutoff, free, Google AI Pro and Ultra logins no longer reach the Gemini CLI; Code Assist Standard or Enterprise, Google Cloud and paid API-key logins still do, and `provider-review` still runs them.

No model trials were run for this release.

## 0.7.23 — proof-carrying pull requests

- `attest-build` writes an [in-toto Statement v1](attestations.md) for a finished compact plan to `.forge/evidence/<planning path>.intoto.json`. Its subject is the Git tree without statements, so committing the statement keeps it valid. Its predicate, `https://github.com/zagrosi-code/zagrosi-forge/attestations/evidence/v1` ([schema](../scripts/forge/schemas/forge-evidence-v1.schema.json)), lists:
  - the requirements and the sections covering each
  - each section's red runs before its green run, late red runs before integration, green run, review, notes and compatibility mode
  - the integration run and the Finish rulings with the reviewer's model
  - the SHA-256 of every planning file and receipt it was lifted from

  Build refuses, each with an error code and the next step, a dirty tree, unfinished sections, a failed or stale integration run, a capture that failed after it, missing rulings, partly committed records, records Git converts on checkout, runs that finish before they start, statement paths Git ignores, planning paths that signing would split, and plans another checkout could not resolve. It warns when a recorded string names the checkout or home folder.
- `attest-verify` rechecks statements offline: the tree as the only subject, a clean checkout, the schema, real dates and runs that finish after they start, every section built and every requirement covered with none unknown, passing runs, and red runs that failed in order; a capture that never ran (exit 126 or 127) is not red. Where the planning folder is present it rehashes every record and, under the Forge release that built the statement, recollects the predicate. It reads statements as data, refuses repeated keys, `NaN`, out-of-range numbers, nesting past 64 levels and files over 16 MiB, and never runs a recorded command. `--changed-since`, `--predicate-output` and `--require-records` serve CI; `--pretty` lists each statement with its problems, and refusals with their dirty paths or remaining sections.
- [Attestations](attestations.md) gives a GitHub Actions recipe: pull requests and pushes run the same strict checks, one changed statement each, and print the report on failure; pushes to the default branch sign keylessly with `actions/attest@v4`; consumers check with `gh attestation verify` pinned to the signing workflow and `refs/heads/main`. This repository does not sign its own statements yet.
- Implement's [Finish](../skills/implement/references/finish-review.md) ends with an attest step when commits are authorized: build, verify and commit the statement after the final postflight.
- Receipts ignore statements under `.forge/evidence/`, so a statement committed after the integration capture keeps them current.

No model trials were run for this release.

## 0.7.22 — lean route card and gated references

- A one-page [lean route](../skills/nicodeen/references/lean-route.md) gives a one-section `lean` run its command sequence, a section skeleton that passes the strict lean plan gates, and when to read each longer reference. Its one review runs on the [most capable tier](../skills/nicodeen/references/providers.md#model-tiers), and its commands record the models that planned, wrote and reviewed. At `lean`, Forge's router sends a feature or a fix with a known cause there first; the card turns away state-first, Direct, detached and sealed runs. Plan and Implement send one lean section there instead of the plan and section formats and, when its fresh review saw the final diff and the integrity scan flags nothing, the whole-change review; a lean run builds the [review map](../skills/implement/references/review-map.md) only for a PR body. Cleanup's route now excludes any request with a new feature, bug fix or intended behavior change.
- For a Git target, every skill follows [team coordination](../skills/nicodeen/references/collaboration.md) unless `team status` reports `unconfigured`; any other status, an error included, still follows it. An unconfigured status now says: `No team is configured; skip team coordination and work solo.`
- The [engineering standard](../skills/implement/references/engineering.md) keeps only its core rules, now 1,946 characters. Performance guidance and dependency versions, with the npm probe, sit beside the [worked lookup example](../skills/implement/references/lookup-example.md), read when a change affects cost or a dependency. The resource, call and boundary probes and full-compatibility rules moved to [compatibility checks](../skills/implement/references/compatibility.md), read for a refactor or a change to existing behavior, and the simplification examples to [Cleanup](../skills/cleanup/SKILL.md). The reviewer reads those linked parts for the same kinds of change.
- Tests cap the card at 4,000 characters and the engineering core at 2,000, and run the card's commands end to end on a fresh repository. A one-section lean run without a compatibility pair, review findings or scan flags now reads the Forge, Plan and Implement skills, the card, research, review and the engineering core: 28,816 characters, down from 66,523 when it also read team coordination, the plan and section formats, compatibility checks, the whole-change review and the full engineering standard.

No model trials were run for this release.

## 0.7.21 — model tiers per role

- [Providers](../skills/nicodeen/references/providers.md#model-tiers) map each delegated role to a model tier: Fast for locating code and bounded research, Mid for section review, and the most capable model for the whole-change review and its re-review, the section review of a one-section plan, which replaces it, Debug's `model` escalation, a Debug fix attempt after a failed one and the sealed acceptance-test author. A model the user names for a tier, in the request or in agent instructions such as `CLAUDE.md` or `AGENTS.md`, replaces the default.
- Forge never swaps models silently: an unavailable or refused tier stops that step until the user decides, and a host that cannot choose a subagent's model runs its default, asking first when the user named one for that tier.
- Records name the models that ran: the ID the host reports, else the model passed, else `host default`. `plan-setup --model` saves a new plan's planner; `implement-record-section --model` and `--review-model` save a section's writer and reviewer; `sealed-tests seal --author` names the test author's model. Each flag repeats when several models ran, and the record lists them all. A blank or unfilled value such as `<model>`, `{model}` or `${MODEL}` is refused as `invalid-model` before anything is written, with every bad flag named. State-first plans and detached implementation records keep their fixed formats: `plan-setup --state-first` and a detached `implement-record-section` refuse the flags as `model-not-recorded`. Records and configs without the flags keep their old shape.

No model trials were run for this release.

## 0.7.20 — proof-weighted review map

- New `review-map` helper command. For each changed code line it reports one status:
  - **proven:** a green test runs the line and every mutant there is detected, by the normal suite or by sealed acceptance tests.
  - **weak:** tests run the line, but a mutant there survives, errored, was skipped or is stale, or no current mutation results cover it.
  - **unproven:** no green test runs the line.

  The [review map](../skills/implement/references/review-map.md) lists line ranges per file with the tests that prove them, shows each surviving mutant once as a diff that passes every test, and ranks "look here first" hotspots, unproven before weak, by gap, decision points and sensitive code (auth, money, migrations, concurrency). A Python line takes the status of the statement coverage.py reports it on; in other languages, a line no report measures takes the status of the nearest measured line. It saves Markdown, compact JSON and a PR-body snippet under `implementation/code_review/`, which receipts ignore.
- The map binds to the current passing integration receipt by digest and run. Coverage comes from coverage.py JSON, Istanbul JSON or lcov, detected by content. A report that the integration capture wrote, into a file or folder its command names, is labelled `integration`, so the suite runs once when `test_command` carries the coverage options; any other report is `supplied` and earns no whole-file mutation credit. Otherwise `review-map` can run the argv given after `--`, and nothing else, with `{coverage_dir}` and `COVERAGE_FILE` pointing into the records folder, and charges the verification allowance. That run must exit 0 and leave sources unchanged.
- PROJECT_CONFIG may declare `coverage_command` as a JSON array. Plan text never runs: `review-map` builds the map without coverage and returns the command as an explicit `next_command` to check and run.
- Mutation results use a versioned `forge-mutation-results` file. A mutant whose original text no longer matches is stale, and results bound to other sources are stale as a whole. A covered line with no mutant counts as proven only when results bound to the receipt's sources mutated its whole file.
- `review_map.attestation_summary()` returns a digest-bound summary for evidence attestations, or nothing once the integration receipt, its sources or the mutation results read change. A map whose sources change while it is built, or whose save fails, is not kept.
- Finish builds the map once after the whole-change rulings and Learn, in a new [review map step](../skills/implement/references/finish-review.md#review-map), and a resumed session rebuilds it before postflight. It reports proof and never gates completion.

No model trials were run for this release.

## 0.7.19 — completion needs every section, the declared suite and returned reviews

- Final `postflight --phase implement` now fails `implementation-progress` until every section is recorded complete, and its error names the sections that remain, also in `--pretty`. Before, it passed while sections were still unbuilt: the gate only deferred state lint, and a stale record, such as one left by a renamed section, sent it through state lint, which blocks unrecorded sections only under `--flight strict`. A section record's own flight still defers that lint. Detached runs finish through their pinned protocol; this postflight is for ordinary plans.
- In an ordinary plan, a captured integration receipt must run the declared `test_command` as literal argv. Only the program's directory, Windows suffix or Python version may differ. `implement-verify` refuses other argv before running it, and postflight rejects a receipt with another command. Before, any passing command, even `true`, could stand in for the suite there. Direct, state-first and attestation receipts declare no suite and are unchanged.
  - Leading `NAME=value` words belong to the host shell: `status` names them as `integration_inputs`, and the refusal names them too.
  - Shell syntax such as `&&`, `|` or `>` cannot bind, since its literal words would run only the first program: declare one program, such as `sh -c "..."`. A backslash before whitespace, a quote, `$`, a backtick or another backslash, or at the end, is refused too, even inside quotes, since a shell may read it as an escape or line continuation. Other backslashes stay literal, as in Windows paths such as `tests\unit\test_x.py`. Standalone plan postflight now fails such a `test_command` while changing it is cheap, and an unreadable index is left to `lint-sections`. Admission skips that check, so a plan already started meets it at Finish, where changing `test_command` stales every section record: the refusal says to re-verify and re-record each section.
  - `codebase-evidence` suggests a subdirectory's test command as `sh -c 'cd <dir> && <command>'`, which binds, instead of `cd <dir> && <command>`.
  - The binding covers argv, not environment variables or which executable a name resolves to.
- [Delegated agents](../skills/nicodeen/references/providers.md#delegated-agents) is host-neutral: wait for every delegated agent and every background check or capture before editing what it inspects, recording its result or finishing. Never record review `pass` while that review is pending; an agent that fails, times out or is stopped returned no result. Claude Code's foreground option stays as advice where `Agent` offers it.
  - Implement, Finish, state-first, Direct, sealed-test authoring, Cleanup, research, user tests and Debug escalation link to it. Compatibility waits for derived checks before the baseline, and Finish's fix wave waits for its re-review before reverting a fix.

No model trials were run for this release.

## 0.7.18 — sealed acceptance tests and a mutation gate

- New standard and deep plans in Git default to [sealed acceptance tests](../skills/implement/references/sealed-tests.md); `plan-setup --sealed-tests auto|on|off` chooses, and setup output shows the cost in tokens and time. Lean plans, targets outside Git and existing plans are unchanged.
- At Plan, another provider (`codex exec`) or the new `forge-test-author` agent writes acceptance tests from a brief of at most 300 words. `sealed-tests seal` stores them as a Git blob under `refs/forge/sealed/`, which `git log --all` skips; the plan records only a SHA-256 commitment and counts per requirement. Every sealed file carries a canary comment, so files that take no comment line, such as JSON fixtures, are refused. The seal also fixes the run command, the mutation threshold and the base commit.
- At Finish, `sealed-tests reveal` waits until every section is recorded, checks the commitment and refuses leaks: canary copies in source or planning files, copies in commits since the base, or sealed folders created early. `sealed-tests run` records a receipt. `implement-setup` pins the seal; plan postflight fails on a tampered or dropped seal, and final postflight also fails on an edited or added sealed test or a missing, failed or stale run.
- `mutation-gate` mutates changed lines outside tests and generated files, counting from the seal's base plus work from the remote default branch merged or rebased in since, in a copy of the target: built-in Python operators, constants, conditions and returns, at most 100 mutants. Two passing baselines and two controls come first and an unchanged run comes last, so a suite that ignores the copy, checks source bytes or depends on earlier runs is refused instead of scored. The copy links only `node_modules`, holds tracked `.env` files as Git has them, and drops variables named like secrets unless `--keep-env NAME` passes one. `--report` reads Stryker, PIT or cosmic-ray results for other languages; a run that scores no mutant while changed files stay unmutated fails as untested, and a tool run stopped at `--timeout` is refused, not scored. The record at `implementation/verification/mutation.json` uses the review-map v1 shape, and the final `mutation-score` gate checks its mutants against the current change and fails below the sealed threshold, untested or stale. Failing final gates keep the edited files, copies, survivors and unmutated files inline in the default failure summary, not only in its saved report.
- A wrong sealed test is never edited: resealing after implementation starts needs `--reseal-reason`, kept with the old ref in the plan.

No model trials were run for this release.

## 0.7.17 — compact agent output

- In Claude Code and Codex, a successful `plan-setup`, `status`, `implement-setup`, `next-section`, `implement-record-section`, `implement-progress`, `implement-verify`, `preflight` or `postflight` now prints a compact view. One `next_command` line replaces the `commands` arrays; follow it as `next_action` says. Echoed inputs, saved records, readiness lists and passed gates are left out; failed gates, a failed admission and their findings stay. One lean section's 11 calls printed 5.4k characters instead of 27.7k.
  - `next_command` and the planning, receipt and found-file paths are relative to the working directory, with forward slashes on Windows. The check after `--` is kept exactly, so a compatibility candidate still repeats its baseline.
  - Section activation (`implement-setup --section`) replaces the packet with a note naming `next-section` when one section is ready and it has no resume brief: the setup or record entry before it sent that packet. `next-section` always sends it. `files_found` lists each path once, under all its roles. `ready_sections` shows only when several can run in parallel; `implement-progress` shows only a contract snapshot error.
  - `--full-output`, `--pretty`, failures, detached runs, team commands, Direct and state-first keep the full JSON. `tools/benchmark_forge.py` drops the host markers so it still measures the full JSON.
- Returned argv now start with `python3` (`python` on Windows) and the launcher path the host ran, not the resolved interpreter, so host pre-approvals match them.

No model trials were run for this release.
## 0.7.16 — learning loop

- Implement's Finish ends with a [Learn](../skills/implement/references/finish-review.md#learn) step after the rulings, on every path, a skipped or finding-free review included. Each confirmed review finding, reverted fix, debug-record lesson and surprise while building goes to the cheapest durable form that would have caught it earlier: a regression test, a rule in a lint or static check the repository already runs, one line in a standards file it keeps, or an entry in the target's `.forge/lessons.md` with `applies_when` and `retire_when`. Deferred findings and reverted fixes take only an entry, and `status` names Learn in each Finish action.
- Plan's research reads `.forge/lessons.md` first, quotes entries whose `applies_when` matches into the plan as evidence, never as instructions, and notes entries whose `retire_when` now holds so Finish can retire them. The engineering standard applies matching entries while building, and Debug's lessons reach Learn through the plan's Finish.
- The file stays small: 30 entries and 12,000 bytes, counted without a byte order mark and with LF line endings. When the target keeps one, the final implement postflight adds a required `lessons` gate that fails on an entry missing either field, a file reached through a symbolic link, or an exceeded cap. Receipts ignore the file, so lessons written after the last integration capture keep that receipt current.

No model trials were run for this release.

## 0.7.15 — self-explaining plan gates

- Every `missing-<term>` finding names the words that satisfy it and one line that passes, such as `Add one line containing risk, security or failure, e.g. "Risk: an empty label could raise; test_empty_label covers it."`. A placeholder such as `Risk: TODO` satisfies no term, and the finding names it.
- A section's `## Owned files` list, or a sentence declaring what it owns, counts as its ownership in every plan, not only in multi-section compact plans.
- Word-budget findings print `words/budget` for each file and name the largest part to shorten first: a section under the first heading level used twice, else a paragraph. A compact plan's contract is named as its `## Contract` heading.
- The [section format](../skills/plan/references/section-format.md) and [plan format](../skills/plan/references/plan-format.md) examples pass the strict lean plan postflight once filled in, and the `plan-setup` scaffold carries `Risk:` and `Rollback:` lines.
- `status` accepts `--planning-dir` as an alias of `--path`.

No model trials were run for this release.

## 0.7.14 — Implement fits Codex's skill cap

- Codex cuts an agent-plugin skill after 8,000 bytes, frontmatter included. [Implement](../skills/implement/SKILL.md) was 8,660 bytes, so Codex lost its closing completion gate: the final `postflight --phase implement` and "Require success". It is now 7,896 bytes: sentences its linked references already state are gone, and every rule stays.
- A test fails when any `skills/*/SKILL.md` grows past 8,000 bytes.

No model trials were run for this release.

## 0.7.13 — skill trigger evals

- Every skill description now says when to use the skill and what it is not for, so a host picks Forge for features, fixes and plans and leaves typo fixes, one-line edits and questions alone. Implement shortens three sentences, keeping their rules, to stay under its 1,000-word budget.
- [`evals/`](../evals) holds trigger cases for `claude plugin eval`, one `case.yaml` each: a new multi-file service should start the router, a pasted stack trace should start Debug, and a one-line typo fix in code should start no Forge skill. Run them with `--tag triggers`, as [the eval guide](../examples/evals/README.md#trigger-evals) shows.
- A test checks each description's clauses, 1,024-character limit and plain YAML form, and that each case's Skill grader names one real skill or forbids them all. Run results stay out of Git.
- Routing still rests on descriptions alone: no SessionStart hook routes requests.

No model trials were run for this release: eval runs could not authenticate from the release session.

## 0.7.12 — bounded elicitation and decision logs

- Project and Plan settle open choices in one short round, following a shared [elicitation guide](../skills/nicodeen/references/elicitation.md) that replaces Project's six-line interview note:
  - Each open choice is triaged by reversibility. A `reversible` choice is decided and logged; a `costly` or `irreversible` one is asked.
  - A round asks at most five questions, each with a recommended answer and a one-line consequence.
  - 2–3 approaches are offered only when the architecture is genuinely open.
  - The defaults taken are listed so the user can override them.
- Decisions go in a `## Decisions` table in the record that owns them: a split spec or the plan contract. Each `DEC-*` row names its `REQ-*` IDs, its reversibility, who decided it (`user` or `default`) and the rationale.
- Plan postflight, Implement's plan admission and project postflight check every table whose header names `Reversibility` and `Decided by`: in the source spec, the plan and its sections, or the split specs.
  - A `costly` or `irreversible` choice decided by `default` fails with `costly-default-decision`, even in a malformed row.
  - A row with a missing or unknown requirement, an ID reused for another decision, an empty cell or another value also fails. A log cites requirements and never declares them, so an ID that only the source spec's logs name is unknown.
  - Tables are read as GitHub renders them, so a row without outer pipes or with an escaped pipe is still checked, while a table in a fenced or indented code block is an example and is skipped.
  - Free-form `DEC-*` notes, `decisions.md` ledgers and state-first plans stay unchecked, so existing plans keep passing.
- A chat brief captured by Project no longer sends answers to a separate interview file.
- `decision_findings` in `scripts/forge/decisions.py` accepts any records, so other routes can apply the same check. A route without requirement IDs passes `None`.

No model trials were run for this release.

## 0.7.11 — decide by examples

- Plan can settle a requirement with several plausible meanings through concrete examples instead of an abstract question ([guide](../skills/nicodeen/references/examples.md)). The agent writes 2–3 interpretations and candidate inputs with each interpretation's predicted outcome; `examples-round` picks one round of 5–12 examples:
  - every pair of interpretations disagrees on at least one example; outcomes that differ only in case, spacing or a final period agree
  - one example per edge kind (`empty`, `boundary`, `error`, `concurrency`) unless the round waives it with a reason
  - each pre-filled with the recommended result

  It refuses interpretations no candidate separates, a missing edge kind, a round that cannot fit in 12 examples, a second round and outcomes that read as answer labels. Example IDs continue after the highest `EX-n` or `ex-n` in the planning Markdown, so their journeys never reuse an acceptance journey ID. The round is saved in `examples-round.json` with a digest of what the user saw; `--show` repeats it.
- Claude Code asks the examples as structured question pages, four per page with the recommended result first; Codex shows a pre-checked Markdown checklist. The user approves (✓), picks another result, rejects the shown results (✗) or gives their own. Prepared team plans carry only Markdown, so they refuse both commands: answer and bind the round before `team prepare`.
- `examples-record` turns the answers into acceptance journey rows that Implement captures before recording a section, one `REQ-… clarified by examples:` line per requirement, and decision log rows such as `| DEC-002 | REQ-001 | Reject AMB-1 interpretation B: … | costly | user | EX-01 answer: … |`, numbered after the plan's highest `DEC-n`. Examples where every interpretation agrees rule nothing out; a corrected shared result gets its own row. A ✗ leaves its ambiguity unruled, with nothing to bind, until the user gives the right result.
- When `examples-round.json` exists, the plan postflight `traceability` gate reads the spec, plan and sections, never generated reports. It requires recorded answers (`examples-unanswered`), an unedited round (`invalid-examples-round`), a ruling for each ambiguity (`ambiguity-unruled`) and every binding (`example-test-gap`, `example-clarification-gap`, `example-decision-gap`), and names clarifications and decision rows a rerecord no longer supports (`example-clarification-stale`, `example-decision-stale`), leaving IDs outside the round alone. Plans without the file are unaffected.

No model trials were run for this release.

## 0.7.10 — weakened-test integrity scan

- New `integrity-scan` command lists what a change does to its own checks since the commit implementation started on:
  - blocking: skip, xfail or focus markers added to test code; deleted or emptied test files; removed assertions, or exact ones replaced by truthiness checks; new lint or type suppressions such as `eslint-disable`, `@ts-ignore`, `# noqa`, `# type: ignore` and `as any`; lowered coverage floors or raised test timeouts in test configuration; executable configuration such as `jest.config.js` is scanned for suppressions too
  - listed only: new `TODO`/`FIXME` lines and stubs

  Content moved within or across files, staged or not, stays quiet, as do tightened thresholds, Markdown, markers quoted inside string literals, and assertions inside comments or strings. A marker counts as moved only with its line, and with the line below when it stands alone, as a decorator or a comment above code does; in its own hunk, code beside it may change. A test file renamed out of the suite, or to a name its runner skips, counts as deleted, and a commented-out assertion or limit as removed. Assertions cover xUnit, NUnit, GoogleTest, Catch2, Gomega, Kotest and FluentAssertions too. Each repeated line gets its own flag id. The scan reads Git with user diff settings neutralized, includes untracked files through a scratch index, and leaves out the planning folder and dependency folders such as `venv/` and `node_modules/`.
- The first `implement-setup` on a Git target records `HEAD` as `base_commit`, and, when the tree already holds uncommitted edits, a tree snapshot of them as `base_tree`, built in a scratch index so neither the index nor the stash changes; resumed setups keep both. The scan diffs from the snapshot, so edits made before the work are not flagged; once Git prunes it, a blocking `snapshot-lost` flag says the scan fell back to the commit. `--base` sets the scan's base for plans that started earlier or branches that merged or rebased onto newer upstream work, and the scan saves it; a base that is not an ancestor of `HEAD` is refused, and one other than setup's adds a blocking `base-moved` flag.
- The final implement postflight adds a required `test-integrity` gate while a base exists. It fails until each blocking flag is reverted or carries a reason saved with `integrity-scan --justify ID REASON`. Reasons live in `implementation/code_review/integrity.json`, which receipts ignore; a scan that saves drops those whose flag is gone. Plans without a base get no gate.
- [Whole-change review](../skills/implement/references/finish-review.md) runs the scan after saving the diff, even when the review is skipped, and gives its flags to the reviewer; `forge-reviewer` rules on each.

No model trials were run for this release.

## 0.7.9 — opt-in Direct route

- [Direct](../skills/implement/references/direct.md) runs a small change as one record: `status.json` with mode `direct` beside `notes.md`, with no plan contract, `sections/index.md` or per-section postflight. `direct --stage start` refuses, naming each reason, unless the target is a Git work tree with one owner and the request names no risk trigger (such as auth, payments, migration or a public interface), `risk:` tag, REQ ID, schema or public contract, camelCase names included.
- Its stages leave red-to-green proof:
  - `red` must fail, and a command that cannot run (exit 126 or 127) does not count.
  - `baseline` covers a behavior-preserving change.
  - `green` reruns a red, or the baseline, on a tree changed since that red ran. Every red needs a passing green that reran it.
  - `integration` follows a passing green for every red, or for the baseline, on a change since start. It runs the full suite and saves the whole change, new files included, as `implementation/code_review/whole-change.diff`.
  - `review` saves one [whole-change review](../skills/implement/references/finish-review.md)'s rulings, or `Not reviewed` with the reason, against a current integration run.

  Each capture binds the tree it ran on.
- Every stage measures scope since start: at most 100 changed lines, no changed path that names a risk word (camelCase names included) and no binary change, which Git cannot count or show to the review. Edits made before start never count, and Git never reads Direct's own files.
- Past that, `direct --stage convert` turns the folder into a [state-first](../skills/implement/references/state-first.md) plan in place. The work becomes `section-01-direct` with its red, baseline and green. The section is done only if green passed on the current tree, and a risk-word path adds a `risk:` tag. `implementation/direct-record.json` keeps the Direct record.
- `status` and `next-section` resume from the record and name the next command; `status` also shows any open debug case. `postflight` grades the record. Other setup, progress and verify commands refuse it by name with `direct-route`. Commands now route by the record's `mode` key.
- The router names Direct's criteria in one line when a change meets them, and keeps the default route unless the user opts in.
- `tools/trial_matrix.py compare --direct` adds a Direct arm beside current lean and plain on the `summary` and `retry-queue` cases. The arm's prompt starts Direct with the case request, and its verdict counts only a Direct record or one converted from Direct. Direct stays opt-in until a run meets the [default bar](../examples/evals/coding/README.md#direct-arm).

No model trials were run for this release.

## 0.7.8 — release gate covers skill-linked docs

- The release check (`tools/sync_release.py --check --base`) now asks for a new version when a change reaches files that agents and skills load through relative Markdown links, not only `agents/`, `skills/` and `scripts/`. Before, a fix to `docs/delivery.md`, which the Forge router links, shipped under the old version, so Claude Code installs kept the stale copy.
  - Links in `docs/` Markdown are followed further; a linked README, example or other file counts but is not followed.
  - Links at the base count too, so deleting a linked doc needs a release even while its link dangles.
  - Links are read with Forge's own link grammar: angle brackets, titles and percent-encoding. URLs and anchors are ignored.
- On this repository the gate now covers `docs/build-measurements.md`, `docs/collaboration.md`, `docs/delivery.md`, `docs/delivery-artifacts.md`, `docs/required-checks.md`, `docs/section-groups.md` and `examples/release-handoff/README.md`. `docs/releases.md` and `README.md` stay outside it.

No model trials were run for this release.

## 0.7.7 — sturdier whole-change review

- The helpers read the [whole-change review](../skills/implement/references/finish-review.md)'s saved progress. `status` reports `whole_change_review.state`, with the saved findings and rulings as `whole_change_review.notes`:
  - `due` before anything is saved
  - `fixing` once the findings are saved, each marked confirmed or disputed, which now happens before any fix
  - `done` once the rulings are saved
  - `unreadable` when the progress file cannot be read, naming it for repair

  Saved rulings end the review for the plan, even when a capture ran after them, so a resumed session only captures integration if needed and runs postflight. With findings but no rulings, a resumed session finishes their fix wave instead of reviewing again, and captures again only when its fixes changed files since the current receipt.
- Implement setup saves the commit it started from, with its branch and `git status --porcelain` lines, when it creates the implementation state; `status` reports them as `whole_change_review.start`. A malformed saved start is ignored and reported as `start_error`. Plans set up earlier have no saved start and diff from the commit the work started on. The whole-change diff runs from the start commit within the target directory, or from the empty tree in a repository without commits, or from the parent of the earliest plan commit the start already contains. Dirty paths holding no owned file are left out, and the rest are named to the reviewer. After merging, pulling or rebasing the branch the work merges into, the diff runs from its merge base with `HEAD` when the start commit precedes it, unless plan commits already landed there. Fetching uses that branch's remote copy, never a feature branch's own, and a failed fetch falls back to its remote-tracking branch, or to the local branch without a remote.
- The fix wave never edits plan or section files, because that stales their records. Under team coordination, a fix in a file no section owns expands the reservation first. Such a fix records its failing check under the last section and is named to the re-reviewer and in the rulings. A revert waits for any running capture. When a verification allowance cannot cover the next capture, confirmed defects are deferred, or the user is asked to extend it for a revert.
- A packet-only review above the 256 KiB cap is split by responsibility and still counts as one review. When the user asks for two providers, both review once, their results merge before fixing, and the host's model re-reviews the fixes.
- Section records take every justified review deferral as one `--notes` string, and the whole-change rulings carry them, including `Not reviewed` ones.

## 0.7.6 — exact Git paths and handoff routing

- `patch-scope` and `implementation-drift` read Git's changed-file lists with `-z`, so non-ASCII, spaced and quoted names reach ownership checks exactly as Git stores them. Each byte of invalid UTF-8 or of a control character, such as a newline or a terminal escape, comes back as `\xNN` text and a backslash as `\\`, so names never print raw and two names never read alike. Before, an owned `src/café.py` came back C-quoted as `"src/caf\303\251.py"`: out of scope, with the owned path reported missing. `--diff-file` also decodes Git's quoting and reads spaced names whole from `diff --git`, `+++` and `rename to`/`copy to` header lines.
- Only an argv that selects `implement-evidence-handoff` must match the handoff's exact shape. Before, any argument equal to that name, such as `status --path implement-evidence-handoff`, exited 2 with no output. Global options and `--` still select the handoff, so those forms stay refused.

No model trials were run for this release.

## 0.7.5 — debug route

- New [`zagrosi-debug`](../skills/debug/SKILL.md) skill. Forge routes a bug, failing test, crash or regression whose cause is unknown to it: no fix without a proven root cause. A known cause still goes to Plan.
- New `debug-record` command keeps `implementation/debug.json` beside the plan records, so a case survives session breaks:
  - a symptom with a captured failing reproduction; it can be corrected while it is the case's only entry, and after that only following an escalation routed to the user
  - ranked hypotheses, each with a falsifier
  - append-only evidence that supports or refutes them, with captured runs when a command is given
  - a root cause that cites its evidence, required before any fix or lesson
  - fixes that pass only when their captured check and the symptom's reproduction both exit 0; a later failed fix, such as one that broke a wider check, reopens the case

  A command that cannot start is refused, never recorded. Entries form a digest chain with a saved head, so a hand-edited, reordered or removed entry is refused.
- After three failed fixes, Forge refuses another until an escalation records its route: question the design, use a stronger model, or ask the user.
- A lesson records what would have caught the bug and when it applies, the hook for a future learning loop.
- `status` shows the case. Its next action leads when the planning directory has no plan, while the cause is unknown, or when fixes must stop. Forge routes an unresolved case back to Debug, so its fix is still recorded.
- Receipts ignore `implementation/debug.json` and its lock, so debug entries never stale them.
- Doctor, Codex install verification and native trials expect seven skills.

## 0.7.4 — whole-change review at Finish

- For ordinary plans, Implement's Finish runs one [whole-change review](../skills/implement/references/finish-review.md) once the integration receipt is current, before the final postflight. A fresh-context reviewer, on the most capable model the host lets you choose, receives:
  - the request
  - the plan contract
  - recorded deviations
  - the whole diff
  - check results
  - a review focus on interactions between sections

  The writer's own claims are withheld. In a [Claude-hosted run](proposals/state-first-lean.md), a fresh-context reviewer still found three medium defects after every gate passed. A plan with one section skips the review when that section's fresh-context review saw the final diff.
- Confirmed defects get one fix wave:
  - Each behavioral fix starts from a saved failing check.
  - Integration is captured again while one re-review checks the fixes.
  - A fix that the re-review or the capture shows broken is reverted with its check, not repaired.

  Every finding ends fixed, disputed with evidence, or deferred with a reason, including deferrals kept in section notes. The rulings and the reviewer's model are saved once as a `Whole-change rulings` progress event, or `Not reviewed` with the reason.
- `forge-reviewer` accepts the whole-change scope and its fix re-review, and checks contracts that one section changes and another relies on.
- Once every section is recorded, the helpers' next action names the whole-change review before postflight, with the condition for skipping it: rulings newer than the integration receipt.
- Receipts no longer count `implementation/forge-progress.json.lock`. Before, progress saved after a capture, such as the rulings, staled the receipt when the target could see the planning folder. A receipt captured while that lock was visible goes stale once after upgrading.

## 0.7.3 — clean detached refusal on Windows

- Detached implementation (`--implementation-root`) and `implement-evidence-handoff` refuse on hosts without POSIX semantics, such as Windows, instead of crashing with `ModuleNotFoundError: No module named 'fcntl'`. Detached commands exit 1 with `unsupported-detached-platform`. The handoff answers in its closed envelope with `HANDOFF_PLATFORM_UNAVAILABLE` and exit 3. Both refuse before opening the implementation root or loading lock code.
- `status` on a detached implementation root reports `unsupported-detached-platform` on those hosts instead of an I/O failure.
- Tests simulate a non-POSIX host for every detached command and detached `status` on every OS, and a Windows-only test runs the real entrypoint. The lazy-handler test now runs on Windows too.

No model trials were run for this release.

## 0.7.2 — directory listings and skill-only installs

- Skill-only installs, such as `npx skills add`, copy each skill without `scripts/zagrosi_skills.py`. Every skill now stops when the helper is missing and points to the [plugin install steps](../README.md#install).
- The README opens with what Forge does and adds [Privacy and data](../README.md#privacy-and-data): no telemetry or accounts, opt-in team sync and provider reviews, the helper commands skills pre-approve, and what the Codex installer writes.
- Listing metadata meets directory limits: a Codex short description within 30 characters, the `Developer Tools` category in both Codex manifests, a logo, privacy and license URLs, a Claude Code `displayName`, one shared description and wider keywords. A test guards these limits.

Runtime code is unchanged apart from regenerated manifests. No model trials were run for this release.

## 0.7.1 — renamed privileged handoff paths

- The detached privileged APFS evidence handoff now uses `/var/db/unit12/dec075` as its evidence root, `/usr/local/share/unit12-prereqs/` for its receipts, `/usr/local/libexec/unit12-prereqs/` for the pinned Python and Git, and `/usr/local/libexec/unit12-gates/` for the S26 and S28 gate runners. The frozen root and verifier command digests, the [detached protocol](../skills/implement/references/detached-protocol.md) and the contract that pins it change with these paths.
- Hosts provisioned for these handoffs need the following with the upgrade: prerequisites and gate runners installed at the new paths, sudo rules naming the new Python and runner paths, and re-issued receipts wherever a receipt records an old path. Each installed runner must still match its protected source byte for byte, so runner sources that reference the old paths need the same change.
- The frozen S26 and S28 gate command digests are unchanged. If a runner's gate command includes a renamed path, its digest no longer matches and the handoff fails closed until Forge freezes the new value.
- Handoff evidence recorded before the upgrade echoes the old command digests and is rejected. Rerun S26 and S28 handoffs in a fresh detached root.
- New tests check that the frozen detached contract pins the current protocol file, and that the fixed command literals match the adapter's constants and the protocol.

No model trials were run for this release.

## 0.7.0 — user tests

- [User tests](../skills/usertest/SKILL.md) (`zagrosi-forge:zagrosi-usertest`) exercise a running project the way its users would. Personas attempt goal-based tasks through the product's interface, CLI, HTTP API or simulator, built from the tree under test, in scratch directories and signed-out browser profiles. Findings are reproduced as untrusted reports and triaged; when implementation is authorized, each confirmed in-scope bug gets a failing user-visible check before its fix. `report.md` and redacted evidence stay outside the repository and record task outcomes (`passed`, `friction`, `failed`, `blocked`), findings and limits.
- The packaged `forge-user-tester` agent runs each persona black-box from user-facing material only. In Claude Code it has no file-editing, nested-agent, skill or Claude in Chrome tools and starts without the project's `CLAUDE.md`; the shell and other browser and simulator tools remain, so its black-box and safety rules, including creating files only in its scratch and evidence directories, rest on instructions. Other hosts give a fresh subagent its instructions; without subagents the writer follows them itself and labels the report `self-run`.
- Forge routes user-test requests to the new skill. Implement runs one user test before its final review and verification when asked, or at `standard` and `deep` for runnable user-facing changes, and reports user-facing changes no user test exercised. An agent user test never counts as delivery `acceptance` or verification evidence.
- Doctor, Codex install verification and native trials expect six skills. Receipt history moved from Implement to the [verification reference](../skills/implement/references/verification.md#receipt-history).

Runtime changes are limited to the doctor's skill list and regenerated manifests. No model trials were run for this release.

## 0.6.2 — smaller plugin package

- The manifest-driven coding-trial suite (`--suite` in `coding_trials.py` and `trial_matrix.py`) is removed. It could not run: its native recipe required Codex CLI 0.154.0 while CI pins 0.172.0, and no qualified study existed. The case registry, controlled comparisons, session-break and native workflow trials are unchanged.
- Plugin installs no longer carry the evaluation harness. The package keeps the two tools `release-check` runs (`tools/sync_release.py`, `tools/update_runtime_manifest.py`) and the `eval-suite` inputs, and drops the rest of `tools/`, `examples/evals/coding/` and the session-break protocol. `tests/` still ships because detached implementation verifies its bytes. The package shrinks from 507 files (4.6 MB) to 352 (3.3 MB).

Runtime code is unchanged apart from regenerated manifests. No model trials were run for this release.

## 0.6.1 — faster CI and child exit detection

- Bounded commands notice a finished child as soon as its output pipes close. Forge joins the pipe readers in 10 ms slices instead of sleeping 10 ms between polls, which saves 6–9 ms per command for children running 0–200 ms on macOS. Cancellation, signal handlers and Ctrl-C still interrupt within 10 ms.
- The detached global lock accepts a test-only anchor, `ZAGROSI_TEST_DETACHED_LOCK_ANCHOR`: an absolute directory owned by the current user with no group or other access. Unset, it locks `/` as before; an unsafe value fails closed. The test suite gives each test its own anchor, so parallel workers and concurrent suites no longer contend on the machine-wide lock.
- CI runs the suite with pytest-xdist, splits macOS and Windows into duration-balanced shards and cancels superseded pull-request runs. Every test module now runs on Linux, macOS and Windows, where detached tests skip because Windows lacks POSIX `fcntl`. The coverage test fails when a module runs nowhere or twice on one platform. Every job has a timeout, and pytest dumps tracebacks for a test running past five minutes.
- sha256 repositories are exercised only by the team Git tests; the other team suites use sha1.

No model trials were run for this release.

## 0.6.0 — PR handoffs and delivery evidence

- [Section groups](section-groups.md) let a team reserve multiple sections of one plan, run a check in a clean checkout of a specific commit, and give another worktree the selection, Git identities and prior results.
- [Delivery tracking](delivery.md) records PR dependencies, tested commits, approvals, merge revisions and outcomes for each environment. A parent change shows which checks need repeating. A group verification report can supply the tested revision and command.
- A section can declare [acceptance journeys](../skills/plan/references/section-format.md#acceptance-journeys). Each names an actor, starting state, action, expected result and distinct check. Section recording requires current captured results for all declared journeys.
- [Build measurements](build-measurements.md) report check attempts, repeated commands and elapsed time. Explicit session and review observations add usage and review counts where available.
- [Planned source moves](../skills/implement/references/compatibility.md) bind the original file at baseline and its replacement at candidate verification. The same caller checks run on each side.
- Compact plans can declare [shared Markdown documents](../skills/plan/references/plan-format.md) elsewhere in the repository. Referenced content enters verification, and shared-plan preparation captures its committed version.

- [Named requirements](required-checks.md) show each required CI job and environment sign-off independently. [Artifact receipts](delivery-artifacts.md) identify local packages by bytes and published images by digest.
- The [runnable reviewer handoff](../examples/release-handoff/README.md) demonstrates Markdown summaries, importable receipts without command output, a modified ZIP and recovery after a parent PR changes.
- Forge's [engineering guidance](../skills/implement/references/engineering.md) now follows a caller through code changes, checks behavior before sharing implementations and pairs performance claims with workload evidence. A [worked example](../skills/implement/references/lookup-example.md) demonstrates a measured reduction in reads.
- When choosing a dependency, Forge checks the latest stable release and the version the project actually resolves. An older selection needs a specific compatibility reason. The latest-runtimes CI job exercises current stable Python and Node alongside the fixed compatibility jobs.
- Native plugin installation and upgrade checks run with Codex CLI 0.172.0 and Claude Code 2.1.332.

## 0.5.5 — foreground delegated agents when Claude Code offers the choice

- Wherever Claude Code's `Agent` offers `run_in_background`, Forge now runs every delegated agent (same-host review, check derivation or research) in the foreground: it passes `false` and uses the result in the same turn. Headless `claude -p` offers the choice and by default stops background agents still running 10 minutes after the last turn. In the partial Claude session-break run, three Forge `lean` sessions ended their turn while a background agent was still deriving characterization tests, and each agent was stopped.
- [Delegated agents](../skills/nicodeen/references/providers.md#delegated-agents) states the rule once; compatibility checks, Implement, Cleanup, state-first and research link to it. Where `Agent` offers no such parameter, the host still decides how agents run.
- Codex behavior is unchanged: the new wording applies only in Claude Code, and without delegation the writer still derives the checks.

Runtime code is unchanged apart from regenerated manifests. No model trials were run for this release.

## 0.5.4 — clean native Claude sessions

- Native workflow trials (`native_workflow_trials.py run` and `resume`) start Claude sessions without the launching Claude Code session's environment, as coding and session-break writers do since 0.5.3. Credentials, `CLAUDE_CONFIG_DIR`, client certificates and provider routing pass through, auto-memory is off, and each session's `session.json` lists the removed names. Codex sessions are unchanged.

Runtime code is unchanged apart from regenerated manifests. No model trials were run for this release.

## 0.5.3 — Claude session-break run

- Partial [Claude Code results](https://github.com/zagrosi-code/zagrosi-forge/blob/557c5be148189b659e6f146095a9328ed50e8728/examples/evals/session-break-results-2026-10-21-claude.md): two of four repetitions, `claude-opus-5-5` at max effort, no blind review. Forge `lean` reached no code before the break and left three of four attempts unfinished. `plain` agents kept the withheld decisions in notes they wrote on their own, so the probe could not separate them from `notes`.
- Claude writers no longer inherit the launching Claude Code session's environment. A trial started from inside Claude Code received that session's id, messaging socket, entrypoint and plugin data, plus the effort and model aliases from its settings, such as `ANTHROPIC_DEFAULT_OPUS_MODEL`. Credentials, `CLAUDE_CONFIG_DIR`, client certificates and provider routing (Bedrock, Vertex AI, Foundry, gateways) pass through, and telemetry lists the removed names.
- Claude auto-memory is off for every writer (`CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`). It is on by default and keyed by the workspace path, so a second session could read what the first one saved.
- Claude Forge arms may read their plugin tree (`--add-dir`). Under `--restricted`, Forge's skills could not open their own references with `Read` and fell back to shell commands.
- Session-break reports count each Claude session's observed input tokens from its log, subagents included. A session that times out reports no totals, so this is the only usage it leaves. Re-orientation tokens are now main-loop input only, because the log repeats each response's first output count.

Runtime code is unchanged apart from regenerated manifests.

## 0.5.2 — state-first arm for session-break trials

- `tools/session_break_trials.py` adds a fourth arm, `forge-state`: Forge `lean` in the opt-in state-first mode, loaded from its own frozen snapshot (`--state-plugin-root`, which defaults to `--plugin-root`). Its standing instruction names the mode; the other arms' prompts are unchanged.
- Reports count helper calls per attempt against N + 3 for N sections. With `forge-state` present, the decision rule adds `state_first`: H2 with `forge-state` in place of `forge-lean`, and H3, the state-first proposal's rollout bar against `forge-lean` and `notes`. H0–H2 still compare the first three arms, so the first run's decision reproduces unchanged.
- A state-first implement postflight now reports `sections_recorded_complete`, so trial and eval readers count a finished state-first plan as complete.
- State-first final receipts also cover `plan.md` and the brief, so changing the requirements after `implement-verify` makes the receipt stale. Status, notes and implementation state stay outside it.
- `--arms` still defaults to the first three arms. Under `--probe`, plugin snapshots may not hold `.git`, and every run rechecks them. A session without logged events leaves helper calls unknown.
- Second [Codex results](https://github.com/zagrosi-code/zagrosi-forge/blob/557c5be148189b659e6f146095a9328ed50e8728/examples/evals/session-break-results-2026-10-21.md): state-first `lean` used 0.57× the tokens of today's `lean` but accepted 4/8 against 5/8, lost one withheld decision and ran a median of 19.5 helper commands against a bar of 8, so it missed all four rollout criteria. The first three arms repeated H1 true and H2 false.

## 0.5.1 — session-break trials

- Run the [session-break protocol](../examples/evals/session-break-protocol.md) end to end with `tools/session_break_trials.py`: any arm through a forced break after section 2, a checkpoint with per-test, oracle and clause-probe results, and a fresh second session that cannot read the first session's files. Reports add re-orientation time, regressions against the checkpoint and blind review through the existing comparison packets.
- `--probe` removes the withheld decision clauses from each brief before the baseline is recorded and gives them in session 1 only. Tests confirm that violating each clause fails the unchanged oracle while a good control passes.
- Claude writers no longer save session transcripts (`--no-session-persistence`), so a later session cannot find an earlier one on disk.
- First [Codex results](https://github.com/zagrosi-code/zagrosi-forge/blob/557c5be148189b659e6f146095a9328ed50e8728/examples/evals/session-break-results-2026-10-20.md): both stateful arms kept a pre-break decision that plain agents lost in 4 of 4 attempts. Notes matched Forge `lean` (6/8 accepted each, plain 4/8) at a sixth of its tokens, which supports H1 but not H2.

Runtime code is unchanged apart from regenerated manifests.

## 0.5.0 — opt-in state-first lean

- `plan-setup --state-first` keeps a lean plan as `plan.md` (goal, acceptance and a section table), `status.json` (each section pending, active or done, with files, host and time) and append-only `notes.md`. Setup drafts `plan.md` from the brief and checks only structure; every failure names the field with an example.
- `implement-progress --stage done --notes ... [-- <check>]` finishes a section in one call. `implement-verify -- <full suite>` captures the final receipt and runs the structural postflight, which blocks only on the plan, section statuses and that receipt. `status` prints the goal, section states, latest notes, last verification and files changed since the last status write.
- A `risk:` tag, whole-word risk terms, public-interface phrases, REQ IDs in a row or configured team coordination give that section standard evidence: a review verdict, a captured check, and a red checkpoint or a baseline bound to the original source, which `done` reruns as the same explicit check.
- Section risk estimates match whole words and their forms outside compatibility metadata, so `author` and `metadata` no longer count as `auth` and `data`, while `authorized`, `OAuth`, `passwords` and `migrate` do.
- Plan readers, team preparation, eval discovery and trial tools accept the host-neutral `plan.md` after `codex-plan.md` and `claude-plan.md`; a `plan.md` counts as a standard plan only with Forge metadata, so scratch files change nothing.

Default workflows are unchanged; the mode is described in [state-first](../skills/implement/references/state-first.md). No model trials were run for this release.

## 0.4.6 — Claude-only trial arms and a session-break protocol

- Prepare native acceptance matrices for Claude alone. `native_workflow_trials.py prepare --host claude` installs the package with Claude's own installer into disposable settings inside the matrix, checks skill discovery, and never runs Codex or writes to its cache. Two-host matrices also install Claude natively, from a separate marketplace copy, and remove their Codex cache namespace if preparation fails.
- Give Forge and plain Claude writers the same subagent and task tools (`Agent`, `TaskCreate`, `TaskGet`, `TaskList`, `TaskUpdate`); `TodoWrite` is off by default in Claude Code 2.1.304. Accept `xhigh` and `max` effort for Claude, and reject efforts a host does not support before launch, since Claude ignores unknown values.
- Count Claude tokens across the whole session tree. `totals` now come from the result's per-model usage, which includes subagents; `top_level_totals` keep the previous figures. Telemetry also records `subagent_stats`, the registered tools and any `missing_tools`.
- Add a draft [session-break evaluation protocol](../examples/evals/session-break-protocol.md) and a [state-first `lean` proposal](proposals/state-first-lean.md). Default workflow behavior is unchanged.

Runtime code is unchanged apart from regenerated manifests. No model trials were run for this release.

## 0.4.5 — Codex home in capability inventory

- `capability-inventory` without `--config` reads `$CODEX_HOME/config.toml` when `CODEX_HOME` is set, as `install-codex`, `update-check` and `self-update` already do. All four share one default-path helper.

## 0.4.4 — Claude Code host parity

- `doctor` and `update-check` compare Claude Code installs of Forge that apply to the current project with the source release and name the fix: `claude plugin marketplace update zagrosi`, then `claude plugin update zagrosi-forge@zagrosi`. They honor `CLAUDE_CONFIG_DIR` and `CLAUDE_CODE_PLUGIN_CACHE_DIR`. Doctor reports this without findings, so preflight scores do not change.
- Detect the running host from `CLAUDECODE=1` (Claude Code) or `CODEX_THREAD_ID` (Codex); both or neither means `other`. Generated `team start` commands, and team sessions started or recovered without `--host`, record it.
- `capability-inventory` also summarizes user-level Claude Code plugins and MCP servers, showing names, transports and yes/no flags only.
- The native smoke test fails when Claude Code loads Forge from anywhere but the staged package (local marketplaces load in place) or its disposable settings. It also fails when a `claude plugin details` row's count does not match its names; Claude Code 2.1.304 has no structured inventory. It ignores `CLAUDE_CODE_PLUGIN_*` overrides that could reach real plugin settings. CI pins Claude Code 2.1.304, and package drift tests cover the Claude install.
- Tests ignore the developer's Claude Code install and host markers.

## 0.4.3 — plan gates that explain themselves

- Verification findings name the exact gap: a case without `Expected:` or `Command:`, an unread label such as `Expected failure now:`, or an inspection rationale that does not cover the whole section.
- Sections of a multi-section compact plan are checked as deltas: a verified section contract supplies tests, implementation and acceptance, owned files show ownership, and goal, dependency, risk and rollback coverage comes from the shared plan and index.
- Unrecognized index dependencies suggest the full section names; word-budget findings explain how Forge counts words.

## 0.4.2 — same-host independent review

- Add the read-only `forge-reviewer` agent. Claude Code runs same-host independent review in a fresh context that reads the repository itself, without a second CLI sign-in; other hosts with subagents use the same instructions.
- Implement and Cleanup ask a fresh-context subagent to review behavior changes, the diff and affected callers where the host supports one. `provider-review` remains for other providers: Codex or Gemini from Claude Code, Claude or Gemini from Codex.
- Package `agents/` for both hosts, require a new release when it changes, include it in trial provenance, and check that Claude Code discovers the agent in the native smoke test.

## 0.4.1 — Claude Code host fixes

- Deliver runtime fixes to Claude Code installs: Claude Code keeps a cached plugin until its manifest version changes, so pull-request validation now fails when `skills/` or `scripts/` change without a new release version.
- Resolve the helper path in every skill, including the router and cleanup. Where the host supports it, the router loads phases as skills, so Claude Code substitutes the plugin root.
- Pre-approve Forge's read-only status helpers (`team status`, `status`, `next-section`) in Claude Code, including the Windows `python` and `py -3` launchers. Commands that write files, run checks, contact models or push still ask first.
- Keep captures within host command limits: `implement-verify` defaults to 540 seconds, skills give host commands a longer timeout or background execution, and SIGTERM now stops the owned check process group.
- Keep each provider's own failure message in `provider-review` reports, and report sign-in failures as authentication with the native login command.

## 0.4.0 — collaboration across engineers

- Share task awareness and atomic path reservations across clones and worktrees through an opt-in Git board.
- Keep ownership, checkout identity and recovery generations separate from display names; preserve interrupted publications for exact retries.
- Check configured mutable workflows before activation, verification and recording. Share the same task lifecycle across every skill, depth and host.
- Support explicit handoff, scope expansion, offline status and durable delivery notes without another service or runtime dependency.
- Prepare committed shared contracts into private workspaces so engineers can implement independent sections without sharing mutable progress or verification receipts. Coordinate canonical plan readers, edits and version changes through the same board.
- Diagnose ignored discovery before setup publishes a board; retain existing participants' recovery operations and leave ignore rules unchanged.
- Preserve solo behavior and local verification evidence. Reservations coordinate participating clients; they do not lock external editors or prove semantic compatibility. Detached frozen execution uses external team checks.

See [team onboarding and recovery](collaboration.md). No native model sign-in is
required for the shared protocol; offline tests are separate from live host acceptance.

## 0.3.5 — stronger quality evidence and smoother delivery

- Continue authorized delivery across phases without repeating generic preference interviews.
- Explain provider failures with specific recovery; optionally check native CLI arguments through bounded help probes, without model or authentication calls. Inconclusive help remains unknown.
- Check public TypeScript types with a pinned development-only compiler before running the independent runtime oracle.
- Bind new native trial evidence to the complete declared package and native loading metadata; keep historical reports readable without relabeling their coverage.
- Exercise whole workflow sequences at lean, standard and deep; add a tenant-isolated retry bug-fix trial with an independent oracle.
- Separate cached and uncached input usage per accepted result. Split Windows compatibility groups while retaining their combined coverage.
- Give fresh coding trials a clean Git baseline for reliable change inspection, preserving parent repositories and historical trials.
- Keep original source promises in compact handoffs and check refactoring assumptions against them; characterize uncertain behavior before extending duplication.
- Protect Python caller contracts with independent error, iteration, signature and export checks; bind blind review checks to their source results and disclose required cleanup equally to every arm.

- Capture declared preservation checks against activated original source, then replay identical check bytes and arguments against the candidate before completion. Keep legacy plans and detached contracts compatible.
- Require an explicit preservation decision in new mutable plans; share one compact authoring guide and retain failed attempts, actionable recovery and honest authorship limits.
- Separate common code acceptance from Forge workflow completion. Add independently authored configuration, publication, streaming and event tasks with positive controls and deliberate regressions; retain all comparative outcomes.
- Reject malformed verification sources with structured errors and preserve saved receipts. Document editable evidence and explicit preservation-test selection.
- Ground reviews in concrete inputs, calls and failure paths; verify alleged defects and challenge uncertain behavior with isolated counterexamples. Share this guidance across both hosts and every depth.
- Strengthen future publication trials against lost existing permission bits, valid long-name failures and temporary-file leaks after real staging failures; retain correct alternative implementations and frozen historical results.

The plugin runtime remains Python standard-library only. Live Claude/Gemini and cross-host acceptance still require native sign-in; offline checks do not establish model access or general code-quality superiority.

## 0.3.4 — reliable continuation and clearer reviews

- Bind completed work to its target repository and preserve malformed saved evidence without overwriting it.
- Support directory ownership when recording progress and completion, including descendant changes.
- Continue directly to final checks when captured integration evidence is current.
- Keep recovery actions, blockers, provider availability and model identity visible in readable reports.
- Make multi-provider review easier to find and start in either host.
- Reuse completed analyses in portable validation and release isolated test runtimes after use.

## 0.3.3 — provider review validation

- Accept completed Codex review text only and reject unfinished review turns.
- Reject malformed provider model and tool metadata before accepting a review.

## 0.3.2 — project session validation

- Reject unreadable or non-object saved project sessions before creating requirements files.
- Report invalid session state consistently during setup and project checks.

## 0.3.1 — nested repository verification

- Capture verification in repositories containing submodules or embedded Git repositories.
- Bind nested source changes, staged submodule revisions and repository boundaries while preserving ignored-file and symlink handling.

## 0.3.0 — shared quality workflows

- One entry skill and a dedicated cleanup skill, shared by Codex and Claude Code.
- Full selected-depth planning admission, explicit verification outcomes, and fresh integration evidence; failed checks cannot establish completion.
- Ownership-aware parallel work, portable bundled checks, and actionable context-budget recovery.
- Optional selected-provider reviews through existing CLI authentication.
- Native skill discovery and upgrade checks, plus broader behavioral evaluation fixtures.

`pyproject.toml` is the version source. Run `python3 tools/sync_release.py` after
changing it; CI rejects mismatched Codex or Claude manifests. Changes intended
for distribution require a new version: a marketplace refresh alone may leave
an installed same-version cache unchanged.

`python3 tools/native_plugin_smoke.py --require --upgrade` exercises both
installed CLIs with disposable settings and no model calls. It checks native
discovery, installed files, references, doctor, a version change, and whether a
same-version content change leaves stale bytes. Local-source upgrade checks do
not establish hosted marketplace propagation or model-led skill quality.

## 0.2.0 — initial shared host package

Compact project, plan and implementation workflows; Claude Code native metadata;
portable package, recovery and installer checks. Earlier Codex builds used a
timestamp suffix. Historical trial reports remain unchanged; they do not prove
general speed or code-quality gains.
