# Required delivery checks and sign-offs

Declare the CI jobs and acceptance decisions a tracked PR needs. Each call replaces the list for its stage and
environment.

```sh
python3 scripts/zagrosi_skills.py delivery require --pr 42 --stage ci --name server --name migration
python3 scripts/zagrosi_skills.py delivery require --pr 42 --stage acceptance --environment uat --name Finance --name IAM
```

Record each result under its exact name, as [delivery evidence](delivery.md#record-what-happened) describes:

```sh
python3 scripts/zagrosi_skills.py delivery observe --pr 42 --stage ci --name server --outcome passed \
  --sha "$HEAD_SHA" --base-sha "$BASE_SHA" --ref refs/remotes/origin/feature --actor ci --source "$JOB_URL"
python3 scripts/zagrosi_skills.py delivery observe --pr 42 --stage acceptance --environment uat \
  --name Finance --outcome accepted --sha "$TESTED_SHA" --actor "Finance lead" --source "$DECISION_URL"
python3 scripts/zagrosi_skills.py delivery status --pr 42 --environment uat
```

`stages.ci.requirements` and `stages.acceptance.requirements` list every name with its actor, source, time and
commit. Here migration and IAM have none, so both stages read `missing`. A stage passes only when every name
does; otherwise it shows the worst of failed, stale, missing, pending and skipped. Evidence for another revision
reads `stale`, as does a PR check after the merge until CI checks the landing.

`delivery require --pr 42 --stage ci --clear` drops the list; for acceptance, add `--environment`.
`delivery status --history` keeps every record.
