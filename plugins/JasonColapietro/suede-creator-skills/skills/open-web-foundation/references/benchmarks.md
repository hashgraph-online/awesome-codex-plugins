# Framework benchmarks

Run on 24 December 2026. Each row starts from a new starter project, applies the matching recipe from `recipes/`, adds an about page, rebuilds for production and scans again. Scores use only the checks measured in both runs.

| Stack | Scanned as | Shared checks | Before | After | Fixed |
|---|---|---|---|---|---|
| Next.js 16.5.3 | `next start` | 32 | 73 (C) | 91 (A) | 11 |
| Astro 7.5.3 | static build | 25 | 61 (D) | 91 (A) | 11 |
| Vite 8.4.6 with React | static build | 25 | 58 (F) | 91 (A) | 12 |

CI and tests were left out of these projects on purpose, so both checks still fail in every "after" column. The Nuxt, SvelteKit, WordPress and static HTML recipes follow each platform's documented conventions and are next in line for the same run.
