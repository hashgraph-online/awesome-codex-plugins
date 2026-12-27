# Choosing and filling a template

Read before step 2 of the procedure.

| Situation | Template (name as listed by the OSF API; re-check `facts.yaml` key `osf.schemas.current`) |
|---|---|
| New confirmatory study, data not yet collected | OSF Preregistration |
| Existing/secondary dataset | Secondary Data Preregistration (state foreknowledge honestly) |
| Journal Stage 1 registered report | Registered Report Protocol Preregistration (plus journal's own Stage 1 rules) |
| Short form wanted | Template from AsPredicted.org |
| Interviews / qualitative | Qualitative Preregistration |
| Systematic review | Generalized Systematic Review Registration (also PROSPERO if health) |
| Anything else | Open-Ended Registration |

OSF Preregistration page headings (read from the schema endpoint 2026-12-22): Overview, Research Design,
Sampling, Variables, Analysis Plan, Other. Fill the draft on osf.io; this skill prepares text and compares
it later. It does not submit anything.

Quality bar per section (write each as a testable sentence a stranger could execute):

| Section | Must contain | Typical gap |
|---|---|---|
| Hypotheses | Directional, one per line, numbered | "We explore whether" |
| Sampling | Target N, stopping rule, power/precision basis (use `statistical-power`) | "as many as possible" |
| Exclusions | Rules fixed before seeing data (attention checks, outliers by a named rule) | "outliers removed" |
| Variables | Exact measures/scoring, manipulated and measured | scale names without version |
| Analysis plan | Model, test, alpha, multiplicity handling, covariates, missing-data rule | test unnamed |
| Deviations | Stated reaction when assumptions fail (fallback test) | none |

Mark each hypothesis confirmatory; anything not preregistered is reported as exploratory.
