# Split a large branch into pull requests

The aim is a few pull requests that each do one thing, work without the later ones, and together end in exactly
what the branch holds. The person approves the steps before you build them and before anything is pushed.

## Agree on the steps

1. **Settle what the branch is.** Ask about uncommitted files. Run its checks: a branch that fails can't be split
   into steps that pass.
2. **Read the whole change** and draw up the steps, in this order where it fits:
   - moves and renames, with nothing else changed;
   - clean-up that the change needs;
   - new types, tables and interfaces that nothing uses yet;
   - behavior, one part at a time, each with its tests;
   - the switch that turns it on, then the removal of what it replaces.
3. **Show the list:** for each step its title, why it can land alone, its files, its size, and which step it
   builds on. Steps that don't need each other start from the base, side by side. Aim for 400 changed lines of
   code or fewer. If the change has one core that can't be cut, say so and offer a reading order instead.
4. Wait for a yes.

## Build them

Work in a folder of your own and leave the branch as it is. `BIG` is the branch, `origin/main` its base. Start where the
two part, or the last step would throw out what has landed on the base since.

```bash
git worktree add --no-track -b orders-1 ../orders-split "$(git merge-base origin/main BIG)"
cd ../orders-split
git checkout BIG -- src/money.ts tests/money.test.ts
git commit -m "feat(orders): format money"
git switch -c orders-2
```

- A deleted file needs `git rm`, a moved one `git mv` before anything in it changes.
- For part of a file, write the version that belongs to this step by hand, then check that it runs.
- The last step takes all that is left: `git read-tree -u --reset BIG`, then commit.
- Change nothing on the way. What you would do better goes into a note for the person.

## Prove it

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" --pretty pr split --target-dir "{target_dir}" \
  --base origin/main --whole BIG --step orders-1 --step orders-2 -- npm test
```

It merges the steps in order in a disposable checkout and tests each one there. It exits with 1 until nothing is
missing or extra and every step passes alone. When the tests take minutes, run it in the background and raise `--timeout`,
in seconds for each step. Each step starts with the packages that are installed now. An install in the copy leaves the
project's `node_modules` alone, but `pip install`, or a command that writes inside a package, such as `prisma generate`,
still changes the project's own. If the project itself is installed in its Python environment, a step can pass with a
later step's code: the report says so, and a check with an environment of its own, such as `uv run pytest`, settles it. Each line under a step is a lead: lines that a later step writes again, a
test that comes later than its code, a move with edits in it, a step that is still large. Settle it, or tell the person
why it stays.

## Hand them over

Show the report and one draft text per step, checked with `pr ready --base` and the branch it builds on. Say in each
text where it stands, such as “2 of 4, after #71”. Push and open them only after a yes, each against the branch before
it. Don't delete the large branch or close its pull request: that is the person's to do.

## When a step lands

After a merge commit, merge the base into the next step and point its pull request at the base. After a squash merge
Git sees the same lines twice, so tell it that they are in already. With `ONE` the step that landed, `TWO` the next
one and `SQUASH` the commit it became:

```bash
git switch TWO
git merge ONE
git merge SQUASH~1
git merge -s ours SQUASH
git merge origin/main
```

`-s ours` keeps your files and takes nothing from that commit, so name exactly the squashed one. Then
`git diff origin/main TWO` shows this step alone. Run its tests again. Nothing here rewrites what reviewers saw.
