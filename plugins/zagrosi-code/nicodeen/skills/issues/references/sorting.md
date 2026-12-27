# Sort the open issues

1. **List them.** Up to 200 are read, those updated last first, and the answer says when there are more:

   ```bash
   python3 "{plugin_root}/scripts/zagrosi_skills.py" issues list --target-dir "{target_dir}" --pretty
   ```

   `--label bug` takes only those, a second `--label` adds its own, and `--max 50` is a good start on a large tracker. Each call shows as many unsorted
   issues as fit. Under each stand leads: another that reads alike, a commit that names it, a question nobody
   answered. A lead is a place to look, never a verdict. If it says that this checkout is older than GitHub's, ask before
   you run `git fetch`.
2. **Judge each one** by looking, not by its title. Search the code and tests for what it asks, and read the whole issue
   with `issues read NUMBER` when its text is cut or a detail decides:

   | Pile | When |
   |---|---|
   | `ready` | An agent can build it in one pull request, nobody is on it, and each thing that shows it is done rests on someone's word that counts, a line of the project or the user. `"after": [45]` names what to build first |
   | `ask` | One answer is missing. Give one question, the one that settles most, and whom to ask: `you` for the user, or a login |
   | `same` | Another issue asks the same. Keep the clearer or older one |
   | `done` | The default branch does it: name the test or commit you looked at |
   | `large` | It takes several pull requests, whatever has to be decided on the way: name the pieces in order, each useful by itself |
   | `person` | Someone is on it, or code is not what it needs: a price, a contract, an account, a talk with people |

   A stranger's bug is ready when the project's own docs, tests or code show that it is one. A stranger's wish waits for the
   user: `ask` with `you`.
3. **Write the verdicts** as `.nicodeen/issues/verdicts.json` at the top of the repository. A `from` is the issue's link, a comment's
   `#issuecomment-…`, a `path:line` on the default branch, or `user:` and the user's words:

   ```json
   [
     {"issue": 42, "pile": "ready", "goal": "Export orders as a CSV file", "done_when": [
       {"text": "an export has one line for each order", "from": "https://github.com/acme/shop/issues/42"},
       {"text": "an empty export has the header line", "from": "README.md:12"}]},
     {"issue": 45, "pile": "ask", "question": "Which browser is it?", "whom": "mallory"},
     {"issue": 46, "pile": "same", "as": 45},
     {"issue": 47, "pile": "done", "shown_by": "tests/test_orders.py::test_an_empty_order_is_refused"},
     {"issue": 48, "pile": "large", "split": ["Store the currency with each order", "Show prices in it"]},
     {"issue": 49, "pile": "person", "why": "prices are the owner's to set"}
   ]
   ```

   ```bash
   python3 "{plugin_root}/scripts/zagrosi_skills.py" issues sort --from "{target_dir}/.nicodeen/issues/verdicts.json" --target-dir "{target_dir}" --pretty
   ```

   It keeps the verdicts that hold and says why others don't. Follow `Next` until none is left to sort. The piles then
   come at once, and `issues sort` shows them again. In a later session, only issues that say something new have to be
   sorted again.
4. **Show the user the piles**, with links: first the questions only they can answer, then what is ready, in the order you
   would build it and why, then the rest in a line each. Say how many issues you did not look at. To ask, label or close
   anything on GitHub, [file it](filing.md) for their yes.
5. **Take in their answers.** Sort each issue they settled again, with `user:` and their words: the new verdict replaces the old.

## Build the ready ones

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" issues ready --target-dir "{target_dir}" --pretty
```

This looks at each again, and drops those that were closed, taken or changed, or that wait for one that isn't ready: tell the
user which and why. It prints verdicts, not issues, so read each of the others whole, then build it as
[one issue](../SKILL.md#build-an-issue) from step 3, in the order given, with a plan folder, a branch and a pull request of its
own. One that comes after an unmerged issue starts from that one's branch.

For many at once, or a build that nobody watches, make them one [project](../../project/SKILL.md) instead. `--brief
"{planning_dir}/requirements.md"` also writes a brief with one part for each issue, in that order:

1. Read each issue whole, and add to the brief what it leaves out, with its source. Split the brief into one unit for each issue,
   and run the `issues keep` command it printed, so that every requirement keeps its source.
2. Build the units on one branch, where the project's ledger sees them all. Run `issues changes` before each, and give each its
   own commit.
3. Let [Pull request](../../pull-request/SKILL.md) split the branch into one for each issue, with its closing line.

With `--pretty` left out, the list comes as JSON, for a program that hands out the work.
