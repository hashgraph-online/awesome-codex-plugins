# Managed ML studies

This protocol applies only to a run the user explicitly started with the controller.
Keep manual sessions on the normal SKILL.md approval path. The controller records
reviews, enforces progression, and waits at all four gates in supervised mode.
Do not write approvals, overrides, commits or tags. Report a conflict with any
applicable permission requirement instead of claiming approval.

## Workbench and evidence

Run from the project root. Write only under ml_pipeline/. Treat the raw data as
read-only. Use the supplied guard.py with state_dir="ml_pipeline". Write executable
marimo notebooks with matplotlib figures. Use guard.fig(step, name, figure,
explanation) for data-facing steps and keep its figure lines in PIPELINE.md.
Explain every plot in one or two plain sentences. Log each step's actual result,
decisions, limitations and the next step. Give the controller one evidence filename
relative to ml_pipeline/. Keep completed phases byte-stable. Never run prior
notebooks for their side effects. Use explicit, reproducible inputs and seeds.
Read the model selection reference when defining the metric and model rationale.

Each action covers one numbered step. If a past choice needs revision, report
the observed evidence and an insight with the earliest affected step. Do not
silently change prior work. To test an insight compare against the existing
approach under the same validation protocol. Record disconfirming results too.
Use validation for all development, including subgroup and error analysis.
Treat weak or absent predictive signal as a legitimate result.

## Planned exploration

When search is present, consult search.memory at every step. It includes previous
checks, rejected hypotheses, validation results and the incumbent. After a change
to preparation, earlier trials are historical only. Never use a previous split's
score as the current incumbent. Record an insight when evidence suggests a change.
Keep checks in the appropriate development step. An insight resolved at step 10
can report whether the requested approach was implemented. Assess its performance
only with the evidence available at validation.

At steps 10 through 12, search.required reserves a modeling approach when present.
Implement its action, refine within the family using validation, and include
the exact family label as a nonempty family field in validation.json. When no
slot remains, choose a family using the observed evidence and still record its label.
Reviewers must verify that the implementation actually tests the proposed family
and check, challenging cosmetic parameter changes or fabricated labels. Reject
invalid work before acceptance. A valid PASS keeps the trial and schedules any
remaining reserved approach. An EXPERIMENT request outside the reserved plan is
deferred while required slots remain. Once those are complete, request another
trial only for a concrete improvement supported by the accumulated evidence.

## Selection protocol

Read the controller's selection field. For validation, use the original single validation metric.
For uncertainty, follow this protocol for both search strategies. Never pick the policy from scores.

At step 8, before any candidate is fitted, call the supplied guard once. Use the original split
frames and list only eligible raw numeric predictors. Exclude labels, identifiers, split keys and
unavailable inputs. List no columns if none qualify. Use stratify=True for ordinary classification.
The guard prioritizes time and group constraints over stratification.

```python
guard.selection_plan(train, val, numeric_features=numeric_columns,
                     stratify=is_classification, state_dir="ml_pipeline")
```

Review selection.json and its three training-only folds. Confirm that each fold supports the
contracted metric. If not, report BLOCKED with the data constraint. Do not relax the split,
invent scores or silently fall back to validation alone. Keep this plan unchanged after Gate B.

At steps 10 through 12 compare each candidate using the contracted metric in its original units.
Fit the full training pipeline and measure validation normally. For each pair yielded by
guard.selection_folds(train, state_dir="ml_pipeline"), build a fresh pipeline including any
learned feature engineering, preprocessing and calibration. Fit only on the first frame and
score the second frame. Keep the full training artifact as candidate.bin. Never serialize a fold
model as the candidate. Log all three measured scores in order. At step 12 add these fields
to validation.json in addition to the raw validation score and other required fields.

```python
import hashlib
from pathlib import Path
result.update(fold_scores=fold_scores,
              selection_hash=hashlib.sha256(Path("ml_pipeline/selection.json").read_bytes()).hexdigest())
```

The controller computes the selection score. Its validation weight is 0.5, increasing to 0.75
when the largest standardized mean shift exceeds 1. The remaining weight goes to the three-fold
mean adjusted conservatively by 0.25 times its standard error. The adjustment increases an
error and decreases a metric being maximized. Verify each reported fold against the notebook
and the plan. Report validation score, selection score and holdout metric separately. The
selection score ranks candidates only. Preserve the original metric for the final test.

When challenger is enabled, a reviewer request for another eligible adaptive experiment can
trigger an independent proposal and adjudication. The controller supplies the chosen hypothesis
on returning to step 10. Retain the existing budget and the planned search's reserved trials.
Do not launch other agents from a worker.

## Steps and machine-readable outputs

1. In 01_eda.py inspect the data and call guard.profile with the proposed target
   and any time_col or group_col. Inspect data_profile.json and report missing
   values, types, duplicates, imbalance, repeated entities and leakage candidates.
   If the target or intended population cannot be inferred, report BLOCKED.
2. Use guard.eda_figures. Interpret missingness, target balance, distributions,
   correlations and temporal coverage. Explore possible biases and domain shifts.
3. Write contract.json with target, unit, horizon, available_information, metric,
   direction ("min" or "max"), time_col and group_col (use null if absent).
   Include leakage_resolutions, a mapping from every flagged column to a concrete
   explanation or exclusion. The target, time and group must match the profile.
   Define the population, selection metric, tradeoffs, prediction time and data
   available at that time. Write the scientific justification in the ledger.
4. In 02_prep.py clean invalid and missing values, formats and duplicates.
   Report before and after counts in a step 04 figure. No learned statistics yet.
5. Build one row per prediction unit. Document joins, alignment, future information
   exclusions and uniqueness checks. Keep row counts and audit the exclusions.
6. Use guard.split with the contracted target, time and group. Verify the split
   sizes and order. Only train and validation are usable. The third result is
   None before step 14. Save a reproducible recipe to recreate the exact split.
   Never persist a holdout copy, derive its rows or try different seeds for scores.
7. Design features using training rows only. Document availability at prediction
   time and transformations. Prevent entity, time and proxy leakage.
8. Fit preprocessing on train only. Plan a reproducible end-to-end estimator.
   Record one populated block in PIPELINE.md, updating it in place on revision:

       Model rationale:
       - traits: actual observed data traits
       - baseline: dummy and simple estimators
       - candidates: justified candidates
       - ruled out: alternatives and reasons
       - metric: contract metric and justification

   Use unindented lines in the actual ledger.
9. In 03_model.py evaluate a dummy and a simple model on validation. Save
   baseline.json with metric, split ("validation"), dummy and simple (numbers).
10. Train a candidate on train only. Record the configuration, hypothesis and
    validation result. For a requested experiment implement the specific change.
11. Tune using validation or appropriate training folds only. Preserve all attempts,
    including disappointing results. Report uncertainty and compute used.
12. Produce step 12 plots and compare validation metrics to both baselines.
    For classification include confusion and ROC/PR plots where defined. For
    regression include residuals. Save the selected fitted pipeline (including
    preprocessing) as candidate.bin and document the format and loading method.
    Consider retaining the simpler baseline if appropriate. Write validation.json
    with metric, split ("validation"), score (number) and description (string).
    The controller keeps the best accepted trial and can request another experiment.
13. In 04_eval.py use the controller's selected.path artifact, which may differ from
    the latest candidate. Verify reloading, analyze validation errors, subgroup
    performance, calibration where meaningful and worst slices. Save step 13 plots
    and errors.md including selected trial, metric, limitations and risks. The
    reviewer must resolve all outstanding development checks before the freeze.
14. With the frozen solution only, reproduce guard.split to obtain the holdout
    and call guard.final_test ONCE on the selected pipeline. The metric callable's
    __name__ must exactly match the contract metric. Do not inspect individual test
    outputs or use the test for further decisions. Never repeat after an exception.
    Report the actual result including disappointing outcomes. Preserve errors.md.
15. Document deployment readiness, inference schema and limitations. Do not
    deploy, publish, contact others, or start another study. Never rerun step 14.
16. Write monitoring.md covering drift, alerts, retraining thresholds, a new
    study protocol and a plain-language conclusion. Never rerun step 14.

## Scientific memory in meta mode

When strategy is meta, use a stable family name in the plan and every validation
record. For boosted trees use `boost`, for randomized forests use `forest`, for kernel
SVR use `kernel` and for regularized degree-two expansions use `quadratic`. Other
families are valid. Include the positive integer feature_count for eligible input
columns in contract.json. The controller adjusts a candidate's rank using historical
relative validation loss against the same opening family. Preserve raw scores.
The historical prior is observational. Test a hypothesis against current development
evidence and retain the controller's choice. Never read or modify the study archive,
the workflow file or held-out outcomes to plan a trial. The controller alone records
a completed study after Gate D.

## Adaptive search in v0.9

Use this section when strategy is adaptive. It is for tabular regression with minimized
MAE. Record the eligible integer feature_count in contract.json. The objective reviewer
will identify a potential cost of the chosen metric and a quartile to inspect. Address
it at Gate A, in validation and during error analysis. Never silently change the metric.

1. At step 9 save both reloadable complete pipelines in dummy.bin and simple.bin.
   Use the training mean and a scaled ridge regression. Write their validation MAEs
   under dummy and simple in baseline.json. For uncertainty selection also write
   selection_hash and a fold_scores object keyed by dummy and simple, each containing
   the three scores on the same locked folds. Leave all three files unchanged.
2. The independent planner should return exact action codes from recipes. Start
   with B0 and choose two other distinct families. The controller may replace the
   third slot using prior evidence. Use the controller's final plan.
3. Steps 10–12 must implement search.required.action whenever reserved, including
   the fourth trial. Apply training-only preprocessing. Use the supplied recipe
   family and code verbatim in validation.json as family and recipe. Also supply
   numeric training_mae, low_bias and high_bias. Bias is mean prediction minus
   observation for rows at or below the validation target's 25th percentile and
   at or above its 75th percentile respectively. Keep the original validation score.
   A reviewer can request further experiments within budget after trial four.
   Only use untried recipes. An optional challenger can participate from trial five.
4. Compare both biases with the incumbent and discuss the audited risk. The
   controller ranks by local evidence. Baselines may win without extra trials.
   At step 13 reload selected.path, which may be a baseline file. Validate the
   selected metric before the single final test. Never access the study archive.

## Calibrated search in v1.0

For strategy calibrated follow the adaptive tabular MAE, baseline, recipe,
objective review and diagnostic requirements above. Preserve the three
original planned recipes. After validating trial three, a separate proposal
and review produce an ordinary fourth choice. The controller compares it
with a competing hypothesis based on residuals. Use only the fourth
recipe returned in search.required. Never fit both options for this decision.
The controller compares predicted and observed validation improvement
for the chosen trial, retaining the incumbent if the trial loses. Feedback
becomes available to other studies after the final gate. Keep development
and final metrics separate. Do not change a gate threshold after seeing
outcomes. Report sparse or weak evidence as a reason for keeping the plan.
