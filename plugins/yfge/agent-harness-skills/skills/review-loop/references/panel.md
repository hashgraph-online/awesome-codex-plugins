# Compare alternatives or challenge a change

Use competition for a consequential design fork. Use adversarial review to find reproducible counterexamples to one design or change. Keep an ordinary review on the existing bounded path. Use independent sessions only when available and allowed. If independence is missing, report the gap. Never simulate a second opinion by inventing identities.

## Prepare

Freeze the goal, scope, base, allowed actions, budget and evaluation rules before work. Keep the plan and its original SHA-256 digest outside the candidate environment. Use stable identifiers for people or sessions. The checker normalizes identities and labels with Unicode NFKC and case folding for collision checks. Check other aliases independently to rule out self-review. Pin revisions including uncommitted changes. For multi-repository tasks use one identifier covering the whole set.

The following examples use synthetic records. Run the shell blocks in sequence from this skill directory. Replace the fixtures with observed data for actual work. The utility only reads files and prints JSON. It never invokes workers, runs submitted commands, edits a candidate or authorizes a release.

## Arena

1. Give two or more independent authors the same task, baseline and budget, each with a private worktree or output directory. Keep their submissions separate. Pick opaque labels before the run. Define mandatory checks and a small set of equally weighted, behaviorally anchored criteria. Use 0 for absent, 1 for partial and 2 for fully demonstrated.
2. Verify mandatory checks against each submitted revision. Remove author and model identities, branch names, metadata and rationale from judging copies. Give two or more independent judges the sanitized artifacts, rubric and alternate presentation orders from `brief`. Keep the original plan, ballot mapping, other judges' votes and ranking private. Prefer distinct model families when available and allowed. Record any loss of diversity. `brief` omits identities but cannot sanitize your labels or artifacts.
3. Attach immutable revision IDs to anonymous ballots after scoring. Keep one evidence file per candidate check bundle and per judge-candidate rationale. Require all planned submissions and ballots, even for a losing alternative. Record dropouts as missing. Review disagreements before considering any new comparison.

```sh
tool="$PWD/scripts/panel.py"
scratch=$(mktemp -d) && cd "$scratch" || exit 1
cat > plan.json <<'JSON'
{"base":"v0","candidates":{"K":"writer1","N":"writer2"},"judges":["j1","j2"],"hard":["stable"],"rubric":["readable"]}
JSON
digest=$(shasum -a 256 plan.json | cut -d' ' -f1)
python3 "$tool" brief plan.json --sha256 "$digest"
python3 - <<'PY'
from pathlib import Path
import json
candidates, votes = {}, {}
for name, score in [('K', 2), ('N', 1)]:
    revision = 'rev-' + name
    Path(name).write_text('Synthetic stable order check')
    candidates[name] = dict(revision=revision, checks={'stable': True}, evidence=name)
    for judge in ('j1', 'j2'):
        Path(judge + name).write_text('Synthetic rationale')
        votes.setdefault(judge, {})[name] = dict(revision=revision, scores={'readable': score},
                                                 evidence=judge + name)
Path('votes.json').write_text(json.dumps(dict(base='v0', candidates=candidates, votes=votes)))
PY
python3 "$tool" arena plan.json votes.json --sha256 "$digest"
```

A failed mandatory check excludes that candidate. An unrun mandatory check leaves the comparison incomplete. The tool requires each judge to pick the same sole leader among eligible entries. A tie, disagreement, dropout or absence of eligible candidates yields no selection. Read all submissions before acting on the recommendation. Record the selected revision, reasons, any borrowed changes and rejected alternatives. Revalidate the final integrated artifact with a fresh independent review against the original acceptance criteria.

## Interrogate

Freeze one head and specify the expected observation for each check. Give at least two independent reviewers clean copies of that snapshot, the same intent and distinct failure hypotheses. Ask them to check each criterion, record what they actually exercised and leave product files unchanged. An unavailable check is a blocked review. Keep one report for each reviewer, including reviews without findings.

For each finding capture the root cause ID, criterion, precise command, expected and actual observations, and an evidence path. Have someone other than the reporter or author independently replay the case on both base and head under matching conditions. Inspect commands before running them and stay within the granted scope. Compare normalized observations defined in advance. Pin `base_revision` and `head_revision` on each replay to the frozen base and head. Record normalized observations in `base` and `head`. Include identities, exact revisions and raw outputs in the replay artifact. Omit `replay` when unavailable.

```sh
cat > challenge.json <<'JSON'
{"base":"v0","head":"v1","author":"writer","reviewers":["one","two"],"checks":{"order":"a,b"}}
JSON
digest=$(shasum -a 256 challenge.json | cut -d' ' -f1)
for item in one two proof repeat; do echo "Synthetic $item" > "$item"; done
cat > reviews.json <<'JSON'
{"base":"v0","head":"v1","reports":{
  "one":{"head":"v1","status":"complete","checked":["order"],"evidence":"one","findings":[
    {"root":"tie-break","check":"order","command":"sort records","expected":"a,b","actual":"b,a","evidence":"proof",
     "replay":{"by":"peer","base_revision":"v0","head_revision":"v1","base":"a,b","head":"b,a","evidence":"repeat"}}]},
  "two":{"head":"v1","status":"complete","checked":["order"],"evidence":"two","findings":[]}
}}
JSON
python3 "$tool" interrogate challenge.json reviews.json --sha256 "$digest" --head v1 || test "$?" = 1
```

Here the independent rerun confirms the regression despite the second reviewer's empty list. Reconcile equivalent root IDs before aggregation and retain each reporter's evidence. Keep unavailable replays, different observations and baseline failures separate from confirmed regressions. A finding from one reviewer survives another's silence. Carry proven defects into the normal review as blockers. Leave unresolved material risks open.

## Interpret results

Exit 0 returns a brief, a proposed selection or a review with no verified findings. None constitutes final acceptance. Exit 1 leaves findings, gaps or selection questions. Exit 2 rejects malformed, stale or inconsistent records. Each evidence reference is a relative path beneath the results directory to a distinct file containing more than whitespace. The checker cannot establish identity, isolation, blinding or the truth of evidence. Inspect the artifacts independently before reporting.
