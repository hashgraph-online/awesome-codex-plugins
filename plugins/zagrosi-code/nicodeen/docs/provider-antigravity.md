# Run nicodeen with Google Antigravity CLI

Install Google's Antigravity CLI (`agy`), configure its model provider, and run `agy models` in the project: the
first column holds the slugs. Keep a complete nicodeen checkout or installation available, with Python 3.11+.
([CLI commands](https://antigravity.google/docs/cli/reference))

## Register the skills in a project

Set `plugin_root` to nicodeen's absolute path and `TARGET` to your project. Check for skills with the same
names, then link them all once ([skill discovery](https://antigravity.google/docs/skills?tab=cli)). The links
hold this machine's paths.

```sh
mkdir -p "$TARGET/.agents/skills"
ln -s "$plugin_root"/skills/* "$TARGET/.agents/skills/"
```

In Windows PowerShell, use directory junctions:

```powershell
$skills = New-Item -ItemType Directory -Force (Join-Path $TARGET '.agents/skills')
Get-ChildItem (Join-Path $plugin_root 'skills') -Directory | ForEach-Object {
    New-Item -ItemType Junction -Path (Join-Path $skills.FullName $_.Name) -Target $_.FullName
}
```

## Start a workflow

Set `AGY_MODEL` to your slug:

```sh
python3 "$plugin_root/scripts/run_workflow.py" antigravity --model "$AGY_MODEL" --target-dir "$TARGET" \
  "Plan and implement the change, then run the tests."
```

The launcher stops unless the project links to this package and `agy models` lists the slug, because Antigravity
would run an unknown one on its default model. It passes the project with `--add-dir`, and Antigravity's trust
and approval settings apply. `--dry-run` before the request previews the command offline. Antigravity may send
the first prompt to another model to title the session.

## Review a packet

Any project can use an Antigravity model as a reviewer, without registering skills. Put the question, diff and
test results in `packet.md` and set `AGY_REVIEW_MODEL`:

```sh
python3 "$plugin_root/scripts/zagrosi_skills.py" provider-review \
  --provider antigravity --model "$AGY_REVIEW_MODEL" \
  --input packet.md --output antigravity-review.json --pretty
```

The saved JSON holds the review, input digest and requested model. Antigravity doesn't confirm which model
answered, so nicodeen records the observed one as unreported. See
[packet options](../skills/nicodeen/references/providers.md#packet-and-execution) and
[headless mode](https://antigravity.google/docs/cli/headless/).
