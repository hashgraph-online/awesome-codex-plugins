# Agentiqa JSON result envelope

Add `--json` (or set `AG_OUTPUT=json`) to make `agentiqa run` / `agentiqa explore`
emit exactly **one JSON document on stdout**. It is a governed, versioned contract:
every document carries `"schemaVersion": 1` at the top level.

- All logs go to **stderr**; stdout is only the JSON (no banners, no ANSI). `stdout
| jq` is always safe. Capture it with `> result.json`.
- The **exit code is independent** of the envelope — branch on the exit code for
  pass/fail (see `exit-codes.md`); use the JSON for detail.
- `--format text` overrides `AG_OUTPUT=json`.

## Success (`ok: true`)

```json
{
  "ok": true,
  "schemaVersion": 1,
  "outcome": "passed",
  "plans": [
    {
      "title": "Checkout flow",
      "outcome": "passed",
      "durationSec": 42,
      "exitCode": 0,
      "runUrl": "https://web.agentiqa.com/projects/…/history/run_…",
      "videoUrl": "https://assets.agentiqa.com/e2e-videos/…/checkout.mp4"
    },
    { "title": "Login", "outcome": "failed", "durationSec": 18, "exitCode": 1, "summary": "…" }
  ]
}
```

- `outcome` is `"passed"` only when every plan passed, else `"failed"`.
- Each `plans[]` entry has `title`, `outcome`, `durationSec`, `exitCode`, and an
  optional `summary`.
- An entry for an agent project's run also carries `warningSteps` and
  `unconfirmedChecks`: integers, 0 when none, counting the steps that ended
  `warning` and the checks that are not confirmed. They are omitted on web runs and
  when no verdict reached the CLI. They never change `outcome` or `exitCode`, unless
  the run was started with `--require-confirmed`: a run that ended passed with a check
  not confirmed, or whose plan has no check, then has `"outcome": "needs_review"`,
  `"exitCode": 3`, `"code": "checks_not_confirmed"` and `"runStatus": "passed"` (what
  the stored run says), and the top-level `outcome` is `"needs-review"`.
- When artifacts are captured, an entry may also carry `runUrl`, `videoUrl`,
  `videoPath`, and `artifactDir`. Each is present **only** when available
  (omitted, never `null`).
- `run` also puts a top-level `batchRunId` (`batch_…`) when it recorded a batch
  (omitted otherwise): what `agentiqa review --batch` takes (see `review.md`).
- `runUrl` is set for every cloud run and is also printed to stderr as
  `[<plan title>] Run: <url>`. It opens for members of the run owner's
  organization (team access) — there are no public, login-free run links.

## Failure (`ok: false`)

Emitted for usage errors and thrown infra/runtime errors:

```json
{ "ok": false, "schemaVersion": 1, "error": { "code": "run_error", "message": "…" } }
```

## Parse example

```bash
npx -y agentiqa@latest run --json > result.json
code=$?
jq -r '.plans[] | "\(.outcome)\t\(.title)"' result.json || cat result.json
exit "$code"
```
