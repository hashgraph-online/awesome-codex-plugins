# Node — a Node server, no React and no TypeScript

## Detect

`package.json` with no `tsconfig.json` beside it, no `react` dependency or devDependency, and a Node server signal: a dependency named `express`, `fastify`, `koa`, or `hono`, or a `start` script that runs `node`. Per top-level package directory. A React app belongs to the React stack. A directory with `tsconfig.json` belongs to TypeScript.

Match: stack

## Item gate

The project's `lint` and `test` scripts, where `package.json` defines them, run with the package manager its lockfile names, beside `package.json` or else at the workspace root: `npm run lint` and `npm test` for `package-lock.json` or no lockfile, `pnpm run lint` and `pnpm test` for `pnpm-lock.yaml`, `yarn lint` and `yarn test` for `yarn.lock`, and `bun run lint` and `bun run test` for `bun.lock` or `bun.lockb`. When no test script is defined and the package has Node's test runner files (`*.test.js` or `test/**/*.js`), run `node --test`.

## Site inspection

`node --test --experimental-test-coverage` when the item gate used `node --test`. Otherwise `c8` when the project depends on c8.

## Notes

The commands need Node.js and the project's package manager installed, with its dependencies installed. `bun test` runs Bun's own test runner, not the `test` script, so the gate uses `bun run test`.
