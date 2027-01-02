---
name: scope-gate
description: Clarify unclear outcomes and constrain changes to approved paths and environments.
---

# scope-gate

Record desired behavior, explicit allowed paths, forbidden paths, baseline diff and acceptance checks. Reject scope drift: before adding an unexpected path explain why and ask approval. Never delete unrelated files, reset existing changes or use force switches. After authorized implementation compare actual diff with scope and list unexpected changes as blockers.

## Optional private before/after evidence

For a trusted and explicitly approved development Git root, the owner may separately authorize the bundled POSIX-only `scripts/scope-baseline.py` before implementation. It fingerprints Git-visible dirty tracked and nonignored untracked file bytes and staged records, including preexisting dirty paths. Use an owner-only private directory outside the project; never commit, attach or transmit the baseline or file paths to an external model. Only run in a trusted checkout with trusted Git configuration, no concurrent mutation or secrets in scope. It is not a lock, proof of correct behavior or comprehensive filesystem monitor.

- Snapshot: `python3 -B /absolute/skill/scripts/scope-baseline.py snapshot --project /absolute/project --baseline /absolute/private-directory/before.json`.
- Compare: use the same command with `check` and literal `--allow relative/path` for each independently approved file. Preserve the baseline and existing changes; do not add paths to silence a finding.
- PASS_SCOPE_ONLY (0) means no observed net off-scope Git-visible dirty change, HOLD (10) means observed off-scope drift, INCOMPLETE (2) means unsupported OS or missing/unsafe/mismatched evidence. Ignored files, Git-hidden changes, transient changes, outside systems and concurrent attribution remain unverified. Require real behavior and regression tests separately.
- Ask the existing Code Reviewer and Regression Tester to inspect minimized evidence; do not create redundant specialist calls. If the baseline cannot be captured before work, report the gap rather than inventing a clean starting state.

## Optional local quality tools

Select a relevant installed, reviewed version only; no default downloads, hooks, CI runs, builds, network or model calls. See the public upstream integration catalog for installation and scope.
- Actionlint: static GitHub Actions YAML syntax/expression evidence; no workflow execution.
- Hadolint: static Dockerfile evidence; no Docker daemon, image builds, pulls or deploys.
- ast-grep: structural read-only search on approved source paths with explicit language/pattern; no rewrite, untrusted custom config or repository dump.
- Hyperfine: reproducible timing of safe synthetic commands approved separately; never execute unreviewed scripts or load tests. A synthetic microbenchmark is not production capacity.
- Vale: optional English copy suggestions only; bundled `vale/.vale.ini` and two local styles. No external style sync, edits or Persian/overall UX-quality claim. UX Writer and accessibility roles still own contextual copy review.

Reuse existing tests/security/database tooling instead of duplicating work. Report actual version, scoped input, result and limitations; unavailable tools are NOT RUN. Nothing in this skill grants execution or write permission.
