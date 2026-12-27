---
name: design-os-code2flow
description: "Use when mapping a Next.js App Router, React Router, or static HTML codebase into a local user-flow canvas with Code2Flow: scan screens and transitions, capture frames, lint the graph, or answer path, orphan, and dead-end questions."
---

# DESIGN:OS Code2Flow (`design-os-code2flow`)

Code2Flow is a local CLI that turns a codebase into a user-flow map: screens, transitions, captured frames, and a lint on the graph. The command is `code2flow`. Package `design-os-code2flow` is version 0.4.2. Node 20 or later is required. The canvas is served on `http://127.0.0.1:4317`. The tool runs locally and uploads nothing.

Three adapters are registered today: **Next.js App Router**, **React Router**, and **static HTML**. Eight lint rules run on the graph: `orphan-screen`, `dead-end`, `not-captured`, `broken-link`, `low-confidence`, `needs-sample`, `login-gated`, and `capture-failed`. Twelve commands are available: `scan`, `init`, `run`, `paths`, `snapshot`, `login`, `serve`, `export`, `render`, `stories`, `lint`, and `diff`.

TanStack Router, Expo Router, SwiftUI, Flutter, and Jetpack Compose have no adapter in this version.

This skill folder is self-contained. Installing the skill copies only this directory. Full command flags live in [`reference.md`](reference.md) next to this file. The CLI itself is the `design-os-code2flow` package or a clone of this repository.

## When to Use

Activate this skill when the user asks to:

- Scan a Next.js App Router, React Router, or static HTML repo and list screens, transitions, and lint findings.
- Capture every screen against a local dev server and open the flow canvas.
- Answer how a user gets from screen A to screen B, which screens are orphans or dead ends, or what changed since an earlier scan.
- Scaffold or validate a story manifest against the scanned graph.

## Install and run the CLI

Confirm the binary before mapping a repo:

```bash
code2flow --help
```

If `code2flow` is missing, install the published package (Node 20+):

```bash
npm i -g design-os-code2flow
code2flow --help
```

`npx design-os-code2flow --help` also works. From a clone of `https://github.com/jangtrinh/design-os-code2flow`:

```bash
npm ci
npm run build
node dist/cli/index.js --help
```

The package `bin` is `dist/cli/index.js`. During development inside that clone, `npm run cli -- --help` runs the TypeScript entry through `tsx`.

## Core workflow

1. Read the target repo. Confirm it is Next.js App Router (`app/` or `src/app/`), React Router, or a static HTML folder with no `package.json`. For any other stack, stop and say so.
2. `code2flow init <repo>` — writes `code2flow.config.json`, adds `.code2flow/` to `.gitignore`, and copies agent guidance. Idempotent.
3. `code2flow scan <repo>` — writes `<repo>/.code2flow/graph.json`. Detection order is Next.js App Router, then React Router, then static HTML.
4. For a full map with captures: start the app locally (or let `run` start `devCommand`) and run `code2flow run <repo>` or `code2flow snapshot <repo> --url http://127.0.0.1:<port>`. Capture needs Google Chrome. Sign-in walls need `code2flow login <repo> --url <devServer>` or `--storage-state`.
5. `code2flow lint <repo>` prints the eight rules. `code2flow serve <repo>` opens the canvas on `127.0.0.1:4317`. `code2flow export <repo>` writes a self-contained HTML file.
6. Answer topology questions from the scan: `code2flow paths <repo> --from A --to B`, `--orphans`, or `--dead-ends`. Compare scans with `code2flow diff <repo> --from <graph.json|repo>`.

`code2flow --help` prints the same twelve commands. Flags, exit codes, and lint rules are in [`reference.md`](reference.md).

## Quality Bar

- Commands in this skill match `code2flow --help` and the repository README.
- `scan` names the adapter it chose. Unsupported stacks fail with `No compatible routes detected`.
- Dynamic routes without a concrete URL are `needs-sample` findings until `routeExamples` is set in `code2flow.config.json`.
- `.code2flow/` is generated output. Do not commit it. Screenshots from a login session may contain real account data; pass that reminder on.
- When this skill is used inside a clone of the Code2Flow repository, `python3 scripts/self_check.py` from the clone root checks repository files. That script lives in the clone.

## When NOT to use

- Backend services or CLIs with no screen or route graph.
- TanStack Router, Expo Router, SwiftUI, Flutter, Jetpack Compose, or Next.js Pages Router.
- Pixel-level contrast or typography inspection.
- Runtime profiling of database query latency.
