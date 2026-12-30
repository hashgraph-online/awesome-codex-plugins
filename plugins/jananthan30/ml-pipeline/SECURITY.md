# Security Policy

## Scope

The plugin includes instructions, Claude Code hooks, Python runtime guards and an optional
Codex CLI controller. The plugin installer registers a tagged checkout with the selected host.
The separate install-other-tools.sh copies files and appends the manual default to new host
instructions. The controller starts only on explicit invocation. No provider keys are stored by
the controller. Codex uses your existing CLI configuration and authentication.

Use a dedicated workspace and only data approved for your configured provider. Codex may send
prompts, file contents, tool output and plots to the provider. Treat the study directory, including
reports, transcripts, models and figures, as sensitive. Keep credentials and unrelated files out.
The writer uses the workspace-write sandbox and the reviewer uses read-only. They share access to
project files. Configured external tools may have their own permissions.

The Claude Code hooks store the user's gate approvals, with the first 160 characters of each
approving reply, in `ml_pipeline/.approvals.json`. The file stays local. Exclude it before sharing a study.

The checks defend against workflow mistakes. The training hook reads commands, the code in them, and the
scripts, notebooks and modules they name. It does not follow imports, `make` targets or git hooks, so training
code that was already in a project can run through one of those before Gate B. The checks also cannot isolate holdout data from code with access
to raw records or prove that an arbitrary callback loaded the selected model. For high-assurance
evaluation use a separately controlled holdout service. Never load serialized models from untrusted
sources. A deployment requires a separate decision and is outside the managed workflow.

With `--challenger`, independent proposal and judging calls use temporary working directories
and the read-only sandbox. The controller withholds the reviewer's proposal from the challenger.
It sends the task contract, baseline scores, trial summaries and current candidate description.
Keep identifying or sensitive data out of these records. The temporary working directory keeps the contexts separate.
The same access limits still apply. The judge receives both proposals in random order.

## One-command CSV studies

Running a CSV study explicitly delegates the four gate decisions to the selected
host. The CLI defaults to Codex. The plugin passes its own host explicitly.
Only use trusted local inputs with a clear prediction boundary. Local Python
operations fit the model. The review prompt includes field names, the reason each
column was left out, the objective, diagnostics and summaries. For a two-class target
it includes the share of the scored class and never the class name. The CSV itself is never attached by this worker.
The outer coding assistant may separately have workspace and tool access.

Each gate runs in a temporary directory. Codex uses a read-only sandbox,
ignores user configuration and rejects unexpected tool events. Claude Code uses
print mode with built-in tools and slash commands disabled, strict MCP
configuration, no settings sources and no session persistence. Both require
structured decisions. A failed review stops the run with no provider fallback.
These controls do not guarantee isolation from all host capabilities. Check
permission to share metadata and provider routing before use. Your CLI login,
plan limits and provider charges apply. A login check does not test model access.

Review the installer before use. It downloads a tagged Git checkout and uses uv
to resolve packages from the configured registry. Treat the local marketplace
as trusted executable code. Set ML_PIPELINE_SOURCE only for a trusted local
development tree. Keep this directory outside project folders.

Keep the output directory private. It can contain class names, example categories,
statistics, model artifacts and plots. The automatic feature screen cannot establish
what was knowable at a past prediction time. Supply the correct time and group keys,
remove post-outcome columns and inspect the final contract. A failed audit stops the
run. Preserve the audit trail and choose a fresh test cohort if a test was consumed.

## Reporting a Vulnerability

If you find a security issue (for example, a way this plugin's instructions could be abused
for prompt injection), please open a GitHub issue at
https://github.com/jananthan30/ml-pipeline/issues or use GitHub's private vulnerability
reporting on the repository. Reports are typically triaged within a week.

## Supported Versions

Only the latest release on `main` is supported.
