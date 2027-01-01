---
name: features
description: The short list of everything Nightshift can do. Read it first when asked whether or how Nightshift can do something, and before proposing to build it.
license: MIT
metadata:
  internal: true
---

Every feature of Nightshift, one entry each: a key, what it does and what it can be used for, and where its
details are.

**Use it in this order.**

1. Read the whole list and judge which features cover the question, or could when used another way. The
   owner's words are rarely the words used here, so go by what they want to reach.
2. Open the details of only those, at the pointers after the arrow, before you promise an option, a limit or a
   command. One pointer is often enough. Search nothing else: not the source, not another copy of the plugin.
3. Answer in the owner's words: what to do, in the app or by asking the agent, and what it does not do.
   Say "Nightshift does not have this" only after steps 1 and 2, name the closest feature, and only then
   talk about building it.

Reading and answering changes nothing. Do what the feature does only when the owner asks for it.

**Where details are.** The plugin folder is the one this skill was loaded from, two folders above
`skills/features/SKILL.md`; `$NIGHTSHIFT_PLUGIN_ROOT` below.

- `ns X --help` is `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" X --help`; on native Windows,
  `& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1" X --help`. `ns help` lists the commands, and `ns bind`
  prints the project's `.nightshift/` folder.
- `skill X` is the file `SKILL.md` of the folder X beside this skill, and `ref X` is the page X under
  `skills/nightshift/references/`.
- `setting X` is a key of `rules.json`, described in `config/nightshift-rules.schema.json` in the plugin folder.
- `docs X` is a page at `https://github.com/orwa-mahmoud/nightshift/blob/main/docs/X`. Use it when the network
  can be reached; the entry and the other pointers are enough without it.
- `app: X` is where the feature is in the app, which `ns ui` opens.

## Set up a project

- **setup** — Prepares a project: its records folder, the checks found for its stack, and every default on one
  screen, in at most four questions. Running it again shows the current values and changes only what is named.
  → skill setup, `ns setup-project --help`, docs setup.md
- **settings** — Every behaviour is a default the owner can change: guards, checks, budgets, recovery, receipts,
  agents. A value can hold for one shift, one waiting plan or the whole project. A shift copies every setting
  in force when it starts; a later project or profile change reaches it only when the owner applies it, except
  a new ban. → skill customize, `ns set-rule --help`, docs knobs.md, app: Settings
- **profiles** — Named sets of choices for the plan (plan item, contract, checks, skills, brainstorming,
  evidence, review) and for the shift (receipt, morning report, permissions, when checks run, what is kept
  from the agent). A project uses one and a plan can pick another; the plan keeps a copy, so a later
  change to the profile reaches new plans, and others only where the owner ticks it in Review, which shows
  what would change. Choosing a profile switches its skills on for
  the plan's Coordinator. Make your own to reuse the same way of working everywhere. → `ns catalog --help`, `ns profile-review --help`, ref profiles/, docs knobs.md, app: Settings
- **records-folder** — The project's records can be kept under another name or in another place, inside or outside
  the project, moved there whole, started fresh, or switched to a folder that already holds some.
  → `ns records-folder --help`, docs setup.md, app: the project's menu, Storage location
- **sharing** — Shares plans, decisions, receipts, catalogs and rules with a team through Git, by category or by
  file, and shows what is private, sensitive or names this computer before anything is shared. A password, key or token in
  shared records is replaced with `…` while a shift runs; older files that seem to hold one are listed, never
  with the value, and cleaned only when the owner names them. It never commits.
  → `ns share --help`, ref setup/sharing.md, docs setup.md, settings `takeOutSecrets`, `useOwnSecretList`, `alsoTakeOutSecrets`, `neverTakeOutSecrets`
- **out-of-git** — Takes named files out of Git with the owner. It first finds, from the remote as it is now,
  whether a commit that holds them was pushed; on a yes it takes them out of the commits never pushed, or only
  from now on. It never pushes. → ref setup/out-of-git.md, `ns untrack --help`, docs setup.md
- **several-repositories** — One shift can work across several repositories of a workspace, with a worktree and
  branch in each, items that name theirs, and checks per repository. → docs repositories.md, `ns work-target --help`
- **plain-folders** — Works without Git too: for documents, research or notes a finished item leaves its files and a
  receipt in place of a commit. → `ns work-target --help`, docs how-it-works.md
- **projects-list** — One list of all the owner's projects, which the app shows together. Finds the ones agents
  already worked in, adds, and removes with or without deleting the project's Nightshift files.
  → `ns projects --help`, docs app.md, app: Projects
- **person** — The owner's name, and the computer's, on every decision, review, plan and shift start, so a team's
  records say who did what. Sign what I do, off by default, is the same setting: turning it on uses the key they
  hold, or makes one then. → `ns person --help`, app: Settings

## Decide what to build

- **plans** — Work waits as named plans, any number at once, each with its own rules, checks, settings, agents and
  items. On a plan's page the contract is read and changed one section at a time: add, rename, move or delete a
  section, and write the opening. It is the person's own words alone: no heading in it changes a setting, who
  works, or what is checked. An item's form writes every part it can hold. Rename, duplicate or delete one, or start one as a shift. The plan of a review is named
  `Follow up - <the reviewed shift's name>` and takes what the same review adds later; going through the open
  decisions and snags of no one shift makes `Cleanup <date>`; a name the owner gives is used as given. → `ns plan --help`, `ns plan-new --help`,
  `ns plan-settings --help`, app: a project's Plans
- **plan-room** — Designs the work in a conversation where nothing can be built: options, edge cases, risks, order,
  and a discussion that survives closing the chat. It first looks at what earlier shifts decided, tried and
  rejected on the question. → skill plan, docs plan-room.md
- **move-items** — Moves or copies one item from a plan into another plan, with all its lines, or keeps it as a draft. `--from` may name a shift that runs or is paused. The same command writes an item's parts on a waiting plan or on such a shift.
  → `ns plan-item --help`
- **saved-items** — An item worth using again is saved once, for the owner in every project or for the team, and
  added to any plan later. It is an entry of the shifts catalog: save it there, then add it to a plan.
  → `ns catalog --help` (`new`, `save`, `use`), docs add-to-a-catalog.md, app: Catalogs
- **saved-contracts** — The rules above a plan's items (how to commit, which agents, what done means) can be the
  owner's own entry, and new plans start on it. The shipped one suggests one section, What done means. → `ns catalog --help` with catalog plan-contracts, ref plan/contracts/
- **catalogs** — Libraries of short text entries: ready shifts, evidence, checks per stack, edge cases, receipts,
  plan items, contracts, morning reports, profiles, priorities and tags. Copy, change, hide or add entries, for a
  team or for yourself. → `ns catalog-index --help`, `ns catalog --help`, docs knobs.md, app: Catalogs
- **ready-shifts** — Ready pieces of work, such as dependency upgrades, flaky tests, dead code, documentation
  drift, an SEO or accessibility pass, a security sweep, or following a pull request until it is ready.
  → `ns catalog-index`, docs shift-modes.md
- **hunt** — Turns "improve this project for 5 hours" into a shift from the ready ones, with an end time.
  → skill hunt, docs shift-modes.md
- **quality** — Surveys the project's quality debt and works it, after a review or directly. → skill quality
- **drafts-and-ideas** — Keeps known later work, and ideas not worked out yet, with priority, tags and what each
  waits for; puts chosen ones into a plan. → `ns draft --help`, app: a project's Drafts
- **import-issues** — Brings named GitHub issues in as drafts, quoted; never writes back. → skill import-issues
- **evidence** — An item can ask for proof to look at: screenshots, recordings, figures, comparisons. A missing file can block, be reported or be ignored.
  → ref evidence/catalog.md, docs evidence.md
- **estimate** — Sizes a plan in time and tokens from the project's own past receipts. → `ns shift-estimate --help`
- **plan-council** — Plans with several models in one place: each answers on its own or in turn, they comment on the
  plan and on proposals, and the owner decides. A proposal board collects, revises, compares and combines ideas
  before any of them changes the plan. → app: a plan's page, council and proposal board
- **plan-approval** — A plan's record says who proposed, approved, started and reviewed it, and at which revision.
  → `ns plan-record --help`, ref plan/approvals.md

## Run a shift

- **start** — Starts a plan as a shift with a folder, branch and Git worktree of its own, here or in the background,
  or goes on with a paused one, also a teammate's. Several shifts can run at once. → skill start,
  `ns start-shift --help`, docs shift-lifecycle.md, app: a plan's Start
- **keeps-working** — A session cannot end while an item is open, unless the owner stops it or its time is up.
  → skill nightshift, docs how-it-works.md
- **recovery** — A watchman revives a shift after a crash, an outage or a usage limit that has reset, and continues
  the same conversation where it can. Work stops while the computer is off; after a restart, Start goes on with the
  shift where it was. → docs how-it-works.md, settings `watchMinutes`, `watchAfterUsageLimit`,
  `watchLimitMaxWaitHours`
- **stop-and-pause** — Stops a shift, or one of its agents, once the running command has finished or at once, and keeps
  everything for going on later. The item's time and tokens settle after.
  → skill stop, `ns stop-shift --help`, app: the shift's page
- **shift-items** — While a shift runs or is paused, its items are added, edited, moved to a draft or a waiting
  plan, and deleted, from its page or with `ns plan-item`. A done item keeps its record. Moving or deleting an
  item someone works on waits for confirmation (`--take-off`), which takes the agent off first. Each change is
  in the shift log and on the timeline, with who made it and when.
  → `ns plan-item --help`, docs app.md, app: the shift's page
- **deadline** — A shift can have a length or an end time, moved later while it runs. → `ns extend --help`,
  `ns plan-settings --help`
- **item-budgets** — Soft and hard limits in time or tokens, so that one stuck item does not take the whole shift.
  Off unless set. → ref shift/budgets.md, docs item-budgets.md
- **commit-and-push** — Chooses whether a shift commits and whether it pushes. As shipped it commits and does not push.
  → `ns plan-settings --help`, settings `shift.commit`, `shift.push`
- **bugs-on-the-way** — Chooses whether a shift fixes every bug it finds or only notes the ones outside its own work.
  As shipped it fixes them. → `ns plan-settings --help`, setting `shift.fixBugs`
- **checks** — The project's own test, lint and build commands run never, once at the end, after each item, or
  every few items or minutes. A plan's gates are a file of their own, `gates.md`: commands, plain words, or a
  command for one repository, written on the plan's page or by hand. → `ns plan-settings --help`, ref compose/gates-catalog.md
- **plan-warnings** — A plan's page and its start can warn that the plan has no gates or that an item has no
  evidence. Both are off until someone turns them on, for all their projects or for one. None keeps a shift from starting. →
  `ns set-rule planWarnings.noGates`, docs knobs.md, app: Settings, Shifts, and a project's settings
- **plan-at-a-glance** — A plan's page says above its items how they are worked (how many at once, in turn or
  waiting) and what it recommends, with a suggested model for every item on request. An item's card says what it
  waits for and what is missing. → app: a plan's page
- **contract-kept-in-mind** — Every agent of a shift is given the contract and the gates when its work begins, again
  after its conversation was compacted, and when the person changes one. On Antigravity they come with each
  item. → `ns punch-list --help`
- **contract-on-the-shift-page** — A shift's page shows its contract and its gates, with how often each changed. While
  the shift runs or is paused, both are changed there one section at a time, and who works it in its Settings.
  → app: the shift's page; in a conversation `shift.read-contract`, `shift.set-section`, `shift.set-gates`
- **change-history** — Every change to a shift's contract, gates and items is kept with its author, time and old and
  new text. → app: the shift's page, an item's Changes; `runtime/contract-history.jsonl`
- **guards** — Forbids commands, tools, folders, secrets in commits or a wrong commit e-mail during a shift, and
  chooses what it may do with sudo, containers, global packages, daemons and external services. It reads the
  commands and is no sandbox; `protectedDirs` keeps Git, not every edit, away from a folder.
  → settings `forbiddenCommands`, `toolDeny`, `protectedDirs`, `neverCommitPatterns`, `expectedEmail`, `elevation`
- **messages** — Sends a running shift a question or an instruction, answered in the same place.
  → `ns send-message --help`, app: the shift's page
- **own-steps** — Runs the owner's commands when a worktree is made or removed, copies private files into it, and
  runs a command, such as a notification, when a shift ends. → settings `shift.prepare`, `shift.teardown`,
  `shift.copyIn`, `notifyCommand`
- **schedule** — Starts a plan, gives an agent a prompt, or cleans up at set times: once, daily, weekly, monthly or
  every few minutes, for one project or across them. The app runs them while it is open; the operating system can
  start a shift instead. → `ns schedule --help`, skill schedule, app: Schedules
- **product-evolution** — Researches the product's space and improves it, one opportunity at a time, until a set
  hour. → ref compose/shifts/product/standing-loop.md, skill hunt

## Who works

- **hosts** — Works on Claude Code, Codex, Cursor and Antigravity, and says which are installed and signed in, what
  each can do and its models. A CLI another program hides is named by its full path. → `ns hosts --help`, docs install.md, app: Agents
- **connections** — An agent can work on its subscription, any number of API keys, each with a name, or another
  provider, with models added by hand. What the app finds is added by itself; the page's button adds the
  rest. Keys stay in the system keychain. → `ns hosts --help`, app: Agents
- **custom-agents** — Any other command-line agent can build, review or judge items, started by a command the owner
  writes. It cannot be the Coordinator, and has no guards or recovery. → setting `agents.custom`,
  `ns start-agent --help`
- **who-does-what** — Sets the agent, model and effort of the Coordinator, Builder and Reviewer for a project, a
  plan or one item, and what takes over when one fails or runs out of usage. → `ns agents --help`, docs agents.md
- **tool-selection** — Starts the background agents of a shift on Claude Code or Codex with only the tools the owner
  lists, so that they carry less at every turn. Off unless turned on; the owner's MCP tools stay, and it is no guard.
  → setting `agents.toolSelection`, docs knobs.md, app: Settings
- **builders** — Several agents build items side by side, each in its own worktree; the Coordinator checks and merges.
  → ref shift/agents.md, docs agents.md
- **ask-an-agent** — Asks another agent one short question and prints its answer, without giving it an item.
  → `ns ask-agent --help`, docs agents.md
- **agents-noticed** — A shift's page shows every agent that works on it, also one a script or a command started,
  with the time and tokens of each model. → `ns record-agents --help`, docs agents.md
- **reviews** — Another agent or model reviews an item's work before it is merged, and its findings are followed
  until they are closed. → ref shift/agents.md, `ns review --help`
- **competitions** — Several candidates build the same item, and Judges, a vote or the owner pick the best, or
  combine parts. → `ns competition --help`, docs agents.md
- **characters** — Gives an agent a lasting way of working and its own skills, by default, per project, conversation,
  plan or item. → `ns character --help`, docs characters.md, app: Characters
- **skills-library** — Offers folders of `SKILL.md` skills to characters and agents, and customizes a copy of one.
  → `ns character --help` (`library`), docs characters.md, app: Characters
- **skill-import** — Copies a skill into the owner's own from an agent on this computer, a folder or a `SKILL.md`
  file, and gives chosen skills to one planning conversation, with any agent. The original stays as it is and
  nothing in it is run. → docs characters.md, docs plan-room.md, app: Characters, and a planning conversation's message
  box

## Decisions and questions

- **parked-decisions** — A question only the owner can answer is written down with the default the shift used, so
  work goes on. Each record says whether the person decided or the agent did, and names the agent by its program
  and model. Approve, reject, answer, put off or turn it into work of a plan, one or many at once. An answer
  given while the shift is open is carried out by that shift. A decision made in a chat, with or without a shift,
  is recorded with `ns decide record`.
  → `ns decide --help`, ref shift/park-and-draft.md, app: Decisions
- **ask-live** — Puts such a question on the owner's screen in the app, with any agent, or on their phone, with Claude
  Code and its Remote Control, and waits a set time before the default holds.
  → `ns ask-owner --help`, setting `askOwner`, docs knobs.md
- **snags** — Findings of every shift, each a file of its own, with how each was closed; an open one can become a draft.
  → `ns snag --help`, app: a project's Findings
- **signatures** — Decisions, approvals and plan changes can be signed with a key of the device, checked in any
  clone, disputed or required. Sign what I do, off by default, signs a person's click at once and a chat yes
  to the question the command prints (`ns sign-ask --answered`). The first key a computer sees for a person is trusted unless the project
  trusts only keys compared by hand. → `ns sign --help`, `ns sign-ask --help`, `ns verify --help`, `ns keys --help`, setting `signing`, app: Signatures
- **sync-to-repo** — Copies chosen records to the team's repository, for teammates who use another tool, or none: the
  decisions people approved, each with its owner and reason, and plans or receipts when the project's own
  instructions say so. It runs only when the owner asks, shows the list first, commits nothing, and refuses when the
  records are in the repository already. → skill sync-to-repo, ref sync/instructions.md, docs commands.md

## See and review the work

- **app** — All projects in one place in the browser, on this computer: plans, shifts, receipts, decisions, history,
  usage and settings, in six languages. → skill open, docs app.md
- **chat** — Conversations with any connected agent in the app: change agent, model or character in the middle,
  attach files and records, queue messages, quote, edit an earlier message, compact, and see how full it is. The
  agent can also use the app itself, within what it is allowed. A turn the agent refuses, such as a folder it
  has not been told to trust, says why and what to do. → docs app.md, app: Conversations
- **voice** — Speaks messages and hears answers. → app: Settings, Voice
- **delegations** — Lets an agent make chosen changes in the app without asking each time, for as long as the owner
  allows. → app: Delegations
- **punch list files** — Each plan and shift opens at a `README.md` that links its contract and one file per item, in
  order, and each item its receipt, so all of it can be read by following links. → docs shift-lifecycle.md
- **receipts** — One page per item: what was delivered, why, what was tried, what was checked and what was not, with
  time and tokens measured by the runtime. Its shape can be changed. → ref receipts/writing.md, docs receipts.md
- **review-items** — Comment on a finished item, ask a question, accept it, or send it back as new work.
  → `ns review --help`, app: the item's receipt
- **morning-report** — One short page when a shift ends, in the language, detail and sections chosen.
  → setting `handoff`, docs morning-receipt.md
- **status** — What is done, open, parked or stuck, and where a shift's time went.
  → skill status, `ns time-states --help`, app: the shift's Timeline
- **usage** — Time and tokens by project, shift, item, model and teammate. → docs receipts.md, app: Usage
- **computer-use** — The memory, processor and disk a shift takes, now and at its highest. → `ns computer-use --help`,
  docs app.md
- **floor** — Shows a shift as a 3D room, live or replayed at any moment. → docs app.md, app: Show on the floor
- **sample-projects** — Fills a folder with invented projects for trying the app. → `ns sample-projects --help`

## Keep and clean up

- **archive** — Files a finished shift whole and carries its open decisions, findings and unfinished work to the
  project. A paused shift can mark an open item already done, take that mark back, or be deleted after its name
  is typed. → skill archive, docs archive.md, app: Archive, `ns tick --help`, `ns delete-shift --help`
- **history** — Condenses old shifts into a summary and pages by subject that keep every decision and rejected option
  in force, by rules the owner can change. → skill organize-history, `ns history-rules --help`, app: History
- **free-space** — Shows what takes room and, after a yes, removes build output, logs, old records or merged
  worktrees. Old build output of finished shifts goes by itself. → skill history-cleanup, skill clean,
  `ns retain-history --help`, `ns release-worktrees --help`, app: a project's Health
- **find-old-work** — Searches every decision of the project, opens the conversation behind a record, and brings back a short
  excerpt of a shift's earlier session. → `ns conversation --help`, `ns recall --help`, app: Decisions

## Put things right

- **doctor** — Says what is wrong with a project, its hooks or its shift and the command that mends it; changes nothing.
  → skill doctor, `ns repair --help`, docs troubleshooting.md, app: a project's Health
- **reset-and-purge** — Reset clears a shift's confused runtime state and keeps its work; purge deletes the project's
  Nightshift folder. → skill reset, skill purge
- **migrate** — Brings a project of an earlier version to the current layout, after a preview.
  → `ns migrate-state --help`, docs migrate.md
- **support-bundle** — Writes a local file for a bug report with sensitive fields left out; never uploads it.
  → `ns export-support --help`
- **updates** — The app shows newer versions of itself and of the plugin in each agent, and installs them.
  → docs install.md, app: Settings, Updates
