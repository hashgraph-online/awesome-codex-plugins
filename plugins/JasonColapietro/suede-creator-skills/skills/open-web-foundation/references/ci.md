# CI setup

The action runs on Node 24 inside the GitHub runner and leaves your job's Node version alone. It writes the report to the job summary and to `foundation-report/`. Pin a release tag or commit in place of `main` for a fixed version.

## Gate every pull request on the build

```yaml
name: Web foundations
on: pull_request
permissions:
  contents: read
jobs:
  foundations:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 22 }
      - run: npm ci && npm run build
      - uses: JasonColapietro/open-geo/skills/open-web-foundation@main
        with:
          dir: dist
          fail-on: critical
```

For a server-rendered app, start the production server in the background, wait for it, and pass `url: http://localhost:3000` in place of `dir`.

## Stop regressions

Commit a report from a good build and compare against it. The job fails when a check that passed in the baseline now fails.

```yaml
        with:
          dir: dist
          baseline: .foundation/baseline.json
          fail-on: none
```

Create the baseline with `foundation.mjs scan --dir dist --repo . --out .foundation`, then rename `report.json` to `baseline.json`. Refresh it when a change is intentional.

## Inputs

| Input | Use |
|---|---|
| `url` or `dir` | Live or preview URL, or a static build folder |
| `repo` | Source folder, the checkout by default |
| `origin` | Production origin when scanning a preview |
| `max-pages` | Pages to sample |
| `fail-on` | `none`, `critical` (default), `high`, `medium` or `low` |
| `min-score` | Lowest passing score |
| `baseline` | Earlier `report.json` |
| `out` | Report folder |

Outputs: `score` and `grade`. Exit code 1 means a gate failed. Exit code 2 means the scan could not run.
