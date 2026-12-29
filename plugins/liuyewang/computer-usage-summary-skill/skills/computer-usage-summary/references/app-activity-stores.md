# App-name-only buckets and app-local activity records

## When this applies

A foreground app's window title is always just the app's own name (agent orchestrators, dashboards, launchers). ActivityWatch then records one bucket (matter = the app name) and the ledger cannot tell which inner project the minutes belonged to. Do not invent inner attribution from titles.

## Rules

- Only when the user asks (e.g. 「看看具体是什么项目」): read the app's own local records. Reading conversation bodies / prompts / replies is NOT included in a blanket yes — read metadata only (task/item titles, timestamps, counts).
- Open SQLite read-only: `sqlite3 "file:<path>?mode=ro" "..."`; never write, never copy the db into the repo or a report.
- Convert stored timestamps to the review timezone before grouping by local day. Stores mix formats: UTC text (`2026-12-23 04:30`), ISO with `Z`, epoch milliseconds as float text.
- Report per-day project counts + the covered time range and name the store that was read. Task counts × task duration is not wall time (tasks run in parallel) — say 「任务数 / 任务时长累计」, never present it as minutes worked.
- A project-level split from such a record is a new data source; the approved v1.6.0 path is the opt-in `orca_tasks` config (`enabled` + `db`, read-only `mode=ro`) in `summary_core/orca.py`: task titles only map to `project_terms` keywords (never written to reports), Orca foreground seconds intersect completed task windows, and unmatched time and uncovered time stay in the `Orca（数字CEO）` bucket and are never assigned to a project (v1.8.0). `orca_tasks.show_tasks: true` is the only way task titles reach output: a local daily-review section and JSON array, never the Feishu sheet. Do not extend attribution to other apps.
- If the user says the app is a cross-cutting tool (manages all projects, not a project itself), keep one standalone project label for it rather than splitting its minutes across projects.

## Observed store layout on macOS (verify paths before use)

Desktop agent orchestrator (Orca):

- `~/Library/Application Support/orca/orchestration.db`
  - `tasks(id, run_id, parent_id, task_title, display_name, spec, status, deps, result, created_at, completed_at)` — the skill reads only `task_title`/`display_name`/`created_at`/`completed_at` (never `spec`/`result`). `created_at` is UTC text `YYYY-MM-DD HH:MM:SS`, `completed_at` ISO `...Z`. Group with `date(created_at,'+8 hours')`; classify by keyword in `task_title`/`display_name`.
  - `dispatch_contexts(id, task_id, status, failure_count, dispatched_at, completed_at, …)` — one row per dispatched worker; `worker_dispatches(delivery_id/ dispatch_id, state, stage, start_options)` — `start_options` is JSON with `agent`, `launch.effective/requested.agent|model`, and `worktree` (`id:…::<path>`, `path:<dir>`, `current`, `new-child`); `worker_dock_facts(dispatch_id, model, state)` — the worker's model id when recorded. The skill reads only `agent`, `model`, `worktree` and timestamps from these tables (never `spec`/`result`).
  - `runs(id, objective, created_at)` — one row per initiative (objective = initiative name).
- `~/Library/Application Support/orca/agent-session-domain.db` (large): `journal_items` holds 100k+ rows and ~180 distinct `session_id`; use only `count(*)` / min-max `turn_completed_at` (epoch ms) as corroboration — do not dump content.
- `~/.orca/` holds hooks, bot credentials and google tokens — not needed for activity breakdown.

Codex (optional `codex_tasks`, v1.10.0):

- `~/.codex/state_5.sqlite` → `threads(id, title, cwd, source, created_at, updated_at, tokens_used, …)` — only `id`, `title`, `cwd`, `source` are read.
- `~/.codex/thread_history_*.sqlite` → `thread_turns(thread_id, turn_id, status, started_at, completed_at, duration_ms, …)` — only `thread_id`, `status`, `started_at`, `completed_at` (epoch seconds). `thread_items`/`item_json` (prompt or response text) are never read. `codex_tasks.history` can pin the file; otherwise the newest sibling is used.
- `projects(id, name)` + `project_roots(project_id, position, path)` — Codex's own project folders; used only as a fallback label when no `project_terms` hit matches the cwd (loose name match, else the Codex project name).
- `source` is plain text (`vscode`, `cli`, `exec`) or JSON-ish (`{"subagent":{"other":"guardian"}}`, `{"subagent":{"thread_spawn":…}}`). Guardian and other subagent threads are excluded from the numbers and reported in `excluded`; threads whose `cwd` is under `/orca/` or `/.orca/`, or whose title starts with the Orca worker prompt, count as Orca work instead of Codex.
- Wall time is the sum of turn durations (started_at → completed_at) and parallel threads overlap. A turn without `completed_at` (`inProgress`) adds zero wall seconds; `interrupted` is counted separately.
- Orca's ActivityWatch window title is literally `Orca`; a row where Orca is the top app is an app-name-only bucket.
- Orca only has tasks from the moment the user started dispatching work; earlier foreground time with zero tasks is setup/trial, say so instead of calling it work.
