# Code2Flow command reference

This file ships with the `design-os-code2flow` skill so an installed copy stays usable without the rest of the repository. Commands match `code2flow --help` from package version 0.4.2.

## Requirements

- Node.js 20 or later
- Google Chrome for `snapshot`, `run`, `login`, and `render` (Playwright drives the installed Chrome)
- A target that matches one of the three adapters below

## Adapters

Registered in detection order:

1. **Next.js App Router** — `app/` or `src/app/` with page files
2. **React Router** — `package.json` declares `react-router` or `react-router-dom`, and source contains `createBrowserRouter`, `<Routes>`, or `<Route>`
3. **Static HTML** — one or more `.html` files with an anchor `href`, and no root `package.json`

`scan` prints the adapter it chose. If none match, the CLI exits with `No compatible routes detected` and lists the three labels above.

## Install

```bash
npm i -g design-os-code2flow
code2flow --help
```

From a clone:

```bash
git clone https://github.com/jangtrinh/design-os-code2flow.git
cd design-os-code2flow
npm ci
npm run build
node dist/cli/index.js --help
```

Inside that clone before a global install, `npm run cli -- <command> <repo>` is equivalent.

## Commands

| Command | What it does |
| :--- | :--- |
| `code2flow scan <repo>` | Parse routes, screens, and transitions into `<repo>/.code2flow/graph.json` |
| `code2flow init <repo> [--no-skills]` | Add local config and agent guidance (idempotent) |
| `code2flow run <repo> [--url <server>\|--dev <cmd>] [--fail-on error\|warn\|info]` | Scan, capture, validate, lint, and export |
| `code2flow paths <repo> --from A --to B [--max 1..8] [--shell] [--json]` | Shortest source-evidenced paths |
| `code2flow paths <repo> --orphans\|--dead-ends` | Topology findings |
| `code2flow snapshot <repo> --url <devServer> [--storage-state file] [--concurrency 4] [--headed]` | Capture every screen |
| `code2flow login <repo> --url <devServer>` | Sign in once; `snapshot` and `run` reuse the session |
| `code2flow serve <repo> [--no-live]` | Open the canvas on `http://127.0.0.1:4317` |
| `code2flow export <repo> [--feature id]` | Self-contained HTML |
| `code2flow render <repo> [--png] [--pdf] [--feature id] [--story id] [--out dir] [--scale 2]` | PNG or PDF hand-outs |
| `code2flow stories scaffold <repo> <prd.md>` | Prompt pack for writing `code2flow.stories.json` from a PRD |
| `code2flow stories validate <repo>` | Check the story manifest against the graph |
| `code2flow lint <repo> [--json] [--fail-on error\|warn]` | The eight lint rules |
| `code2flow diff <repo> --from <graph.json\|repo> [--json] [--exit-code]` | What changed since an earlier scan |

`login` also accepts `--manual`, `--relogin`, `--email-env`, `--password-env`, `--path`, and `--success-url`. Scripted login reads credentials from the named environment variables.

## Typical sequence

```bash
code2flow init /path/to/repo
code2flow scan /path/to/repo
code2flow lint /path/to/repo
code2flow snapshot /path/to/repo --url http://127.0.0.1:3000
code2flow serve /path/to/repo
code2flow export /path/to/repo
```

Or one shot, when the app can start locally:

```bash
code2flow run /path/to/repo
code2flow run /path/to/repo --url http://127.0.0.1:3000
```

## Outputs

- `<repo>/.code2flow/graph.json` — screens, edges, counters
- `<repo>/.code2flow/route-samples.json` — concrete URLs for dynamic routes
- `<repo>/.code2flow/shots/` — captured frames after `snapshot` or `run`
- `<repo>/.code2flow/export/` — HTML from `export` or `run`
- `<repo>/code2flow.config.json` — optional config (`serverUrl`, `devCommand`, `routeExamples`, `features`)
- `<repo>/code2flow.stories.json` — optional story manifest

Add `.code2flow/` to the target repo's `.gitignore`.

## Lint rules

| Rule | Default severity | Meaning |
| :--- | :--- | :--- |
| `broken-link` | error | A literal href resolves to no route |
| `orphan-screen` | warn | No transition reaches the screen and it is not shell navigation |
| `needs-sample` | warn | Dynamic route with no concrete URL |
| `login-gated` | warn | Capture redirected to a sign-in page |
| `capture-failed` | warn | One or more captures failed |
| `dead-end` | info | No transition leaves the screen |
| `not-captured` | info | No screenshot for the route |
| `low-confidence` | info | Edge needs a human look |

`lint --fail-on` defaults to `error`. Exit `1` means findings at or above that threshold.

## Exit codes

- `0` — success, or lint found nothing at the fail threshold
- `1` — command error, or lint findings at or above `--fail-on`
- `2` — usage error, or `run`/`login` could not start (missing server URL, port already in use, malformed manifest)

## Limits

Use this on a Next.js App Router, React Router, or static HTML repo. The lint is a static reading of the graph and of capture results. Dynamic routes need concrete URLs in `code2flow.config.json`. Sign-in walls need `--storage-state` or `code2flow login`. `run` executes `devCommand` with a shell inside the target repo; read that command before running Code2Flow on a repo you did not write.

Repository docs (config, adapters, user guide) live in the Code2Flow clone and on [jangtrinh.github.io/design-os-code2flow](https://jangtrinh.github.io/design-os-code2flow/). They are not copied with this skill folder.
