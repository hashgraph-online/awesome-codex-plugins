# Spring-clean recommendation checker

Normal-user read-only Python 3.6+ standard-library helper plus Git. It runs from the workspace source, without deployment, services, state writes or working-directory dependency. Policy is authoritative in [config/agents.json](../../../config/agents.json); initialization and completion provenance stay in its selected task.

Run from the selected repository root, using an available compatible Python:

```bash
python3 -B automation/scripts/spring-clean/status.py
python3 -B automation/scripts/spring-clean/status.py --json
python3 -B automation/scripts/spring-clean/status.py --as-of YYYY-MM-DD
```

--repo PATH selects a repository; otherwise Git discovers the repository containing the script without assuming its depth. --config PATH selects a repository-relative or absolute regular policy file inside it. Missing, duplicate, malformed, unsupported or unsafe policy/state is an unknown/error result rather than fallback defaults. Ask before installing a missing interpreter; record unavailability and evaluate the calendar from the task/policy when possible. Toolkit is not required for this checker or tracking.

## Initialization and completion

A new task contains tracking_started and tracking_record for verified setup, plus null last_completed and completion_record. Setup initializes tracking without claiming cleanup. The calendar anchor is the verified setup date until actual cleanup; word tracking uses the original commit adding the distinct initialization record. Before that commit, including an unborn repository, the baseline is pending and volume unknown while calendar evaluation remains available. Do not force a commit merely for measurement.

After verified cleanup, last_completed and completion_record become the active anchors; retain initialization provenance. Existing two-field completed-cleanup tasks remain supported without rewriting their baselines. Only verified cleanup may advance completion. Retain the original lookup path across record consolidation and repair human-facing links separately. Missing/shallow history is uncertainty, never zero change or permission to substitute a baseline.

## Measurement and output

The metric compares the active record's original Git tree with current Git-eligible Markdown and local Perform prompt/gloss/notes text, including staged, unstaged and untracked changes. Reverted changes count zero. Whitespace/case and common link destinations outside code are normalized; visible labels and code remain. Exact moves cancel, including unique whole-document swaps and relocation chains whose starting path disappeared or now contains entirely different words. An existing path that still shares words with its previous content remains eligible for in-place comparison. Edited renames use Git mapping when available. Exact spans of at least 32 normalized words can cancel across a split into a new Markdown path. Only words removed from another document can offset additions. The checker may match across isolated retained words between removed passages, while counting those words as additions in the new path. Competing matches leave overlapping words counted. Short matches and heavily edited moves can still count. The only eligible local/ document is local/README.md. Ignored evidence, symlink contents and binary/non-UTF-8 inputs are excluded.

Human/JSON output reports due/not_due/unknown, reasons, calendar checkpoint, baseline kind/status/commit and word counts/percentage. baseline_kind distinguishes setup from cleanup; last_completed remains null before the first real cleanup. Existing completed-state fields retain their meaning. Valid results, including unknown history, exit 0; invalid policy/state or Git failure exits 2 with bounded diagnostics. Calendar and word triggers are independent. Treat the word metric as a review heuristic, not a quality score.

The helper performs no network, hooks, external diff drivers, payload scans, configuration changes or cache/index writes. Git optional locks are disabled; use -B as above. It prints no document text, credentials or Git stderr. No installation, timer, popup or automatic cleanup is implied. Known ended evidence dependencies may justify earlier review independently of the metric, but planning never resets tracking.
