# Bounded review records

## Minimum Files

Use an existing ledger or two local JSON files in a permitted evidence directory. For read-only work without such a location report in chat. The plan includes the original behavior and baseline result or a pointer to that record.

```json
{"base":"a1","author":"builder","mode":"repair","limit":5,"criteria":{"C1":"Keep stable order. Base a1 passed order-test, see run-12."}}
```

Each round represents one reviewed snapshot. Combine repository revisions and dirty diffs into one snapshot identifier for multi-repository work. Include the plan digest in the independent task record, outside the editable candidate.

```json
[{"round":1,"revision":"b2","reviewer":"peer","review_evidence":"review-27","checks":{"C1":{"status":"fail","revision":"b2","evidence":"run-13/order-test"}},"blockers":{"D1":"Equal keys reverse at sort:27, reproduced in run-13."}}]
```

## Bootstrap Steps

1. Choose `read-only` or explicitly authorized `repair`. Record the digest once before implementation with `shasum -a 256 plan.json` or equivalent. Retain the original plan, fixture and assertions separately.
2. Append consecutive reviews to the array. Include the same criterion IDs with `pass`, `fail`, `blocked` or `not-run`, and a result pointer or concrete reason. Use an empty object for no blockers. Each failed round needs a stable defect record. Cite unique versioned evidence per candidate and immutable review per round. Exclude surrounding whitespace. Self-checks and reruns are working notes, not additional independent rounds. A repair round needs a new candidate. Keep optional notes outside blockers. Preserve prior rounds independently.
3. Before each action check current authorization, elapsed time, and remaining budget. The offline checker only evaluates the recorded rounds. Never execute this result as a command.

## Validation

From the skill directory, supply absolute paths as needed.

```sh
python3 scripts/gate.py plan.json rounds.json --sha256 "$ORIGINAL_DIGEST" --head "$CURRENT_SNAPSHOT"
```

Exit 0 means the recorded checks support pass. Exit 1 means a repair iteration is possible within the remaining authority. Exit 2 stops the loop for findings, incomplete evidence, repeated failures, exhausted budget or invalid records. Independently inspect the referenced artifacts and reviewer identity before reporting completion.

## Do Not Include

Do not store credentials, raw private logs or personal records. A change of scope requires a new reviewed plan with an explicit link to the earlier outcome.
