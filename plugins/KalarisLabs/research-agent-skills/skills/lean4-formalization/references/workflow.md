# Lean 4 formalization: detail for steps 2-5

## Project setup (step 2)
Read `facts.yaml` keys `elan.install`, `mathlib.new_project`, `mathlib.cache` first; re-check at the source.
1. `lake --version` must work. If not, stop: the gate cannot run (build_gate.py exits 2).
2. New project with Mathlib: the `mathlib.new_project` command. Then `lake exe cache get`, then `lake build`.
3. Existing project: `lean-toolchain` must equal Mathlib's, or `import Mathlib` rebuilds everything.

## Statement first (step 3)
- Write every target as `theorem name : STATEMENT := by sorry` in `Statements.lean`, build it, and fix type errors
  before writing any proof. A statement that elaborates but is trivially true is the commonest failure.
- Statement faithfulness checklist (paste into the report, answer each yes/no/unknown):
  - Quantifiers and their order match the paper (`∀ ε > 0, ∃ δ > 0` is not `∃ δ, ∀ ε`).
  - Every hypothesis in the paper appears; none was added that could make the statement vacuous
    (contradictory hypotheses prove anything). List each hypothesis in the report.
  - Types: `Nat` subtraction truncates, `Nat` division floors, `Real` division by 0 is 0. Say which one is used.
  - Definitions are the standard Mathlib ones when they exist (search with Loogle, see "Finding lemmas").
- A human with domain knowledge must sign off on the statement. The gate only proves the formal statement,
  not that it says what the paper says.

## Finding lemmas (step 4)
- Search by name substring or by pattern with Loogle (`loogle.usage` in facts.yaml). Treat every name from memory
  as a guess: confirm with `#check NAME` in the project; a name that does not elaborate does not exist
  in the pinned Mathlib. Mathlib renames often (`mathlib.breakage`).
- Prefer `exact?`, `apply?`, `simp?`, `omega`, `decide`, `norm_num`, `linarith`, `ring` before hand proofs.
- Never silence a failing goal with `sorry`, `admit`, `axiom`, or `native_decide`. If stuck after three attempts on one
  goal, leave it as an explicit entry in the report's `open_goals` list (still failing the gate).

## Reading gate output (step 5)
| Output | Meaning | Fix |
|---|---|---|
| `build: FAIL` with `sorry_warnings` | Proof incomplete though Lake may exit 0 | Replace each sorry, rerun |
| `audit: FAIL` kind `axiom` | Source declares its own axiom | Remove it or report it as an assumption the paper makes explicitly |
| `axioms: FAIL` nonstandard `sorryAx` | A dependency uses sorry | Find it with `sorry_audit.py` on the dependency |
| `axioms: FAIL` `…native_decide.ax_N` | native_decide used | Replace with `decide`, `norm_num` or `simp` |
| `note: axiom check not run` | `--import-module` missing | Add the root module name |

## Autoformalization limits
A model-written formal statement can be well-typed and wrong. Round-trip check: translate the Lean statement back
to plain English from the code alone (no peeking at the original) and compare against the paper's wording. Differences
go in the report.
