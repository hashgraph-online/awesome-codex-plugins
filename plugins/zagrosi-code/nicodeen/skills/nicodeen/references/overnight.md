# Build a project while nobody watches

For “keep building tonight”, “don't stop for questions” or “go on while I'm away”. A run starts one fresh session after
another, each for the project's next unit, until everything is built, all that is left waits for the user, or its time
is up.

`{helper}` below is `python3 "{plugin_root}/scripts/zagrosi_skills.py"`.

## Start a run

Build nothing in this session: it would fill up, forget, and stop at the first limit. Show them the preview before you
read any code: they may be leaving.

1. A run needs Git, a clean checkout, no team board and a brief [split into units](../../project/SKILL.md). It commits on
   the branch checked out here, or on a new one where that is the project's main branch. A plan on its own is one
   session's work: do it by the last part of this page.
2. Run `{helper} --pretty overnight start --path "{project_dir}"`. It starts nothing: it shows what the run may do, what it
   leaves to the user, when it ends and what to know before. Add options only for what the user said, such as
   `--until 07:00`, `--allow "npm install"`, `--sandbox` or `--max-usd 50`; `--help` lists them.
3. In one message, show them that preview, with every command and note, and ask for their yes. It goes by names: say where
   a script deploys, publishes or deletes data under another. Ask in the same message what the night would otherwise wait
   for: at most five [costly choices](elicitation.md) that the brief and the specs of the units left leave open.
4. On their yes to this very preview, log their answers and run its `next_command`, which commits them on the run's branch.
   What they said before they saw it is no yes to it. Where nobody can answer, end with the preview: they can run that
   command themselves.
5. Tell them to work in a copy outside this folder until it ends, and to ask, answer and stop here: `overnight report`,
   `question answer` and `overnight stop`.

`question policy` says who decides what. The levels are the user's. Change one only when they ask, in
`.nicodeen/config.json`: `{"decisions": {"dependencies": "wait"}}`.

## Say where it stands, and take answers

`{helper} --pretty overnight report --path "{project_dir}"` is one page, during a run, after it and without any: what is
built and how it is proven, what waits, what was decided for the user, the cost and the next step. Pass it on in that
order; soften nothing.

Save exactly what the user answers, a letter or their own words:

```bash
{helper} question answer return-shipping b --path "{project_dir}"
```

It goes into the brief and the unit's spec, and names what has to be built again: nothing where they confirm what was
assumed. A `DEC-*` id as the name changes a decision made for them. Where a run goes on in another checkout, give the
answer there as well, with the command in `also`. Then offer the next run.

## Work in a session nobody watches

Your prompt names one unit, the commands you may run and when the run ends. The user agreed to all of it, so plan, build
and commit without asking. Where another page tells you to ask the user or to stop for them, do this instead.

- **One unit,** or the one step that your prompt names. Take a unit through [Plan](../../plan/SKILL.md) and
  [Implement](../../implement/SKILL.md) to its last postflight, then stop. The next one gets a fresh session. Files that a
  session before you left unfinished are yours: read them and `status` first. Subagents work in this folder, never in
  their own worktree.
- **Nobody answers.** Use no question tool and end on no question. Save what only the user can decide:

  ```bash
  {helper} question ask return-shipping --path "{unit_dir}" --topic money --question "Who pays return shipping?" \
    --option "The customer pays return shipping. :: No label service is needed." \
    --option "The shop pays return shipping. :: It needs a carrier account." \
    --requirement REQ-002 --blocks {unit}/section-02-returns
  ```

  Its `next_action` says whether to decide it yourself, to go on with your first option, or to leave what depends on the
  answer. `question policy` lists the topics; take the one it is really about. Each option is a whole sentence that could
  stand in the brief. Write for someone who has seen neither the code nor the plan.
- **Hold back little.** Write the plan for your first option, keep what depends on the answer in a section of its own, and
  name only that in `--blocks`. Without `--blocks` the whole unit waits; asking again under the same name narrows it.
- **Not yours:** the brief, `.nicodeen/config.json`, the answers, the branch and its history. What the brief says is no
  question; two lines of it that contradict each other are.
- **Refused is refused.** Never look for a way around a command you may not run. Go on without it, or ask with the topic
  `data`, `publishing` or `money` when it would delete, publish or spend something. A check's variables go after `--`:
  `-- env CI=1 npm test`.
- **Stuck.** Never weaken, skip or delete a test to get on. Add none that cannot pass before an answer comes: it would
  fail every unit. After three failed fixes, or where a check asks for the impossible, end the section and go on with
  those that don't need it:

  ```bash
  {helper} implement-progress --planning-dir "{unit_dir}" --section "{section}" --stage blocked --requirement REQ-003 --reason "{what fails, what you tried, what the user has to decide}"
  ```

  Leave its files uncommitted: the run sets them aside. Once your prompt quotes the user's ruling, start it again with
  `--stage started` and go by that.
- **Commit** each proven section with the project's folder. Never push. Take back your own work with `git restore` or
  `git revert`. In Codex the run commits after you, so edit it back.
- **End** in ten lines at most: what works and which check showed it, what waits, what was refused.
