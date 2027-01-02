# Merge a branch and settle its conflicts

The aim is a result that does what both sides wanted, not a file without markers. A line that gets lost here shows up
nowhere: no conflict, no diff that anyone reads, often no failing test.

## Before you merge

1. **Start clean and current.** Commit what is open, or set it aside after asking. Then `git fetch` and name the remote's
   branch, since a local `main` may be weeks old. In a fork, that is `upstream/main`.
2. **See what is coming.** This changes nothing:

   ```bash
   python3 "{plugin_root}/scripts/zagrosi_skills.py" --pretty pr conflicts --target-dir "{target_dir}" --base origin/main
   ```

   It names all that Git will stop over in what is committed, with both versions and the commits behind them. *No clash
   for Git* lists what merges by itself and still breaks, such as a call to a function that the other side renamed.
3. **Read why.** Open those commits and their pull requests. Say for each clash, in a line, what either side wanted.
4. **Merge the way the project does,** but stop before the commit: `git merge --no-commit origin/main`, unless its rules
   or the user say rebase. Where `Next:` puts a `-c` into that command, keep it: without it Git breaks off halfway or
   loses one side's work.

## Settle each clash

- Write the version that does both. A guard that one side added stays, a rename goes through to the lines the other
  side wrote, and a line that one side deleted on purpose stays away.
- If both can't hold, such as two prices or two behaviors for one button, stop and ask the user, with both versions
  and who wrote them. Never pick one quietly.
- Never take a whole file with `--ours` or `--theirs`; in a rebase the two swap sides.
- **Deleted on one side, changed on the other:** find where the code went and make the change there. If it is gone for
  good, ask.
- **Only formatted on one side:** keep the other side's code and run the formatter over it.
- **Lock files and others that a tool writes:** settle what they are made from, take the base's version and run the tool
  on it. Without one it would update every package.
- **Two migrations with one number or one predecessor:** the one that has run anywhere keeps it; the other follows.
- **A folder that went two ways, a file in the way, two files for one name:** Git marks no file for these. Move each file
  that is `still at the old place` to where its neighbours went, or, if they parted, to those it belongs with. Where a
  file has its name there already, join both or find another name; a plain `mv` would write over it.
- Change nothing else on the way. `git merge --abort` and `git rebase --abort` bring back the start.

## Check before you commit

`git add` the files you settled, by name, and run the command again without `--base`. It reads what the commit
would take, and names the files that you edited after adding them:

| It says | Do |
|---|---|
| `gone` | Put it back, or say why neither side needs it now |
| `back, though … had removed it` | Take it out, unless the other side still uses it |
| `stands 2 times`, `has both versions` | Keep one |
| `1 } missing`, `can't be read any more` | Read where both blocks end: Git shows a last line they share, such as `}` or `break;`, only once |
| `is out`, `another version`, `its old name` | One side's change to a whole file: take it over, or ask |
| `Still at the old place` | Move the file, or tell the user why it stays |
| `Still as Git left it` | Git merged over a clash: hold the file against both sides and join them |
| `written in the merge, on neither side` | Fine if you wrote it to join both; tell the user |
| `Changed in the merge`, `Put together by hand` | Read it once more |
| `uses`, `calls` or `imports` | Change that line to what is there now |

Then build, and run the tests that both sides came with, not only yours. Commit, and name in the message what you chose
where both could not stay. Push only as far as the user asked.

## Rebase, cherry-pick, and merges that are done

- **Rebase and cherry-pick:** run it at every stop, then `git -c core.editor=true rebase --continue`, which opens no
  editor. Once a rebase is through, hold the branch against where it stood with `--before "@{1}"`, or its old commit
  from `git reflog`. It then needs a force push: ask first, and use `--force-with-lease`.
- **A finished merge:** `--commit MERGE`, with `--base BRANCH` if it was squashed.
- **Several agents' branches:** merge them one at a time, with this check and the tests after each. The second branch
  has never seen the first.
