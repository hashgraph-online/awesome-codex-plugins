# Panel stages in phases

A stage agent cannot start agents, so a stage whose skill runs a panel (referees, readers, a defender) is carried
out in phases: the stage agent prepares, returns what must be started, the coordinator starts it, and a fresh
call of the stage agent goes on with the answers. Each phase below says what it does, what it returns to the
coordinator and what the next phase is told. `runs.py brief RUN --skill SKILL --phase N ...` puts the phase's text
into the stage brief under "This phase"; write no phase instructions of your own, and no `next-steps.md`: the
phase's return says it.

## manuscript-peer-review

### Phase 1

Do Steps 1 and 2 of the skill (the paper, the journal brief, the panel) and build the seats' workspaces and briefs
with `workspaces.py seats` (Step 3), with the literature search for the practitioner. Run nothing as a seat.
Return: each seat's name, workspace and brief path, the `--expect` files and the `--check` command for
`models.py run`, and the models chosen. The next phase is told: the seats ran, and where each one's record is.

### Phase 2

Every seat has answered. Check each seat's files (Step 4), merge them with `workspaces.py merge`, resolve prior
work, and build the defender with `workspaces.py defender`; build the argument map's workspace when the run asks
for it (Step 4b). Return: the defender's workspace and brief, the map reader's if any, and the merged findings'
path. The next phase is told: the defender ran, and where its record is.

### Phase 3

The defender has answered. Adjudicate (Step 5: `workspaces.py adjudicate`, the items, the decisions), write the
stage's findings and report (Step 7), check and finish the stage. Return: the stage's final message as the brief
asks.

## manuscript-story

### Phase 1

Do Step 1 (the direction and the readers) and the reading measures of Step 2, and prepare the panel:
`readers.py prepare` for the readers and `comprehension.py prepare` for the scientist from outside the field. Read
the reading copy's removed list. Return: each seat's name, workspace and brief path, with `--expect answer.md`
(the outside reader `--expect answer.json`). The next phase is told: the readers ran, and where each one's answer
is.

### Phase 2

Every reader has answered. Check the outside reader's answer (`comprehension.py check --owner none`, since the prose
stage has run, and the stops are this stage's to fix), put the panel's answers together, run the story tests, compare
with other papers, edit the story, fixing each stop, and pass the three gates (Steps 2 to 5), then write the findings
and report, check and finish the stage. Return: the stage's final message as the brief asks.

## manuscript-reference-check

### Phase 1

Do the reference scan, the claims file and the support check (the skill's steps up to the skeptic), and build the
skeptic's workspace and brief with `skeptic.py build`. Run nothing as the skeptic, and do not finish the stage: it
is not partial while its seat runs. Return: the skeptic's workspace and brief path, with `--expect` the answer file
`skeptic.py build` names. The next phase is told: the skeptic ran, and where its record is.

### Phase 2

The skeptic has answered. Apply its answers with `skeptic.py apply`, write the findings and report, check and
finish the stage. Return: the stage's final message as the brief asks.

## manuscript-prose-edit

### Phase 1

Edit the text as the skill says (the pass, the claim guard and the smell check), and save a copy of the current text
for the critic with its brief, as the skill's critic step says. Do not finish the stage. Return: the critic's
workspace and brief path. The next phase is told: the critic ran, and where its answer is.

### Phase 2

The critic has answered. Fix what it found, as the skill says, and either return a new critic's workspace for the
next round (the skill's stopping rule decides), the next phase told the same, or write the findings and report,
check and finish the stage. Return: the critic's workspace, or the stage's final message as the brief asks.

## manuscript-deslop

### Phase 1

Remove the patterns as the skill says, and save a copy of the current text for the critic with its brief. Do not
finish the stage. Return: the critic's workspace and brief path. The next phase is told: the critic ran, and where
its answer is.

### Phase 2

The critic has answered. Fix what it found, then either return a new critic's workspace for the next round, the next
phase told the same, or write the findings and report, check and finish the stage. Return: the critic's workspace,
or the stage's final message as the brief asks.
