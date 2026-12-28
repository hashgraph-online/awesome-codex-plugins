# Let a check hold it

`agent-ready --check` compares the project with `.nicodeen/agent-ready.json`, so commit that file first. It exits 1 and
says what got worse, and needs Python 3.11 and the whole Git history. Time one run: large repositories take a minute.

- New files count before Git knows them, so that a finish check sees them. A clean checkout in CI may therefore say
  something else than a work tree with stray files.
- Generated files count once the words of newer changes lead to them, so a change may fail over files that came in before
  it. Say so, and which commit brought them.
- A limit belongs to a name. It goes along when Git shows the file as renamed, so `git add` a moved one first. Any other
  long file counts as new. A deleted file's name keeps its limit until the next `--keep`.
- Where two branches ran `--keep`, the file may end in a merge conflict. Take one side whole, with
  `git checkout --ours .nicodeen/agent-ready.json`, and run `--keep`, which brings it up to date. Then write in again what
  was raised or added on the other side: `git show MERGE_HEAD:.nicodeen/agent-ready.json` has it.

## In CI

With GitHub Actions, add these steps to a job that runs on pull requests. For `VERSION` write the one in
`{plugin_root}/package.json`:

```yaml
- uses: actions/checkout@v7
  with:
    fetch-depth: 0
- run: git clone -q --depth 1 --branch vVERSION https://github.com/zagrosi-code/nicodeen "$RUNNER_TEMP/nicodeen"
- run: python3 "$RUNNER_TEMP/nicodeen/scripts/zagrosi_skills.py" agent-ready --check --pretty
```

Show the file before you add it. Without `fetch-depth: 0` the check stops and says so.

## As a finish check

A [finish check](../../guardrails/SKILL.md) runs before the agent can say "done". An install replaces the checks that are
there, so read their `--check` commands in `.claude/settings.json`, or `.codex/hooks.json`, and repeat each one. Put this
command after them, in single quotes. It finds the newest copy of nicodeen, so an update doesn't break it:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" hooks install --host claude --target-dir "{target_dir}" --dry-run \
  --check "npm test" \
  --check 'python3 "$(ls -t ~/.claude/plugins/cache/zagrosi/nicodeen/*/scripts/zagrosi_skills.py | head -1)" agent-ready --check --pretty'
```

In Codex write `--host codex` and `~/.codex`. On Windows put the command into a script and name that. Show what it would
install, run it without `--dry-run` once the user agrees, and prove it with `hooks self-test`. All checks together get
nine minutes, and the user waits for them after each change: leave this one to CI where it takes longer than their tests.
