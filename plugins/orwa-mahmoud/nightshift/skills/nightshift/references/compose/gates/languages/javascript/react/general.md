# React — react in package.json, no TypeScript

## Detect

`react` in `dependencies` or `devDependencies` of `package.json`, with no `tsconfig.json` beside it, per top-level package directory. A directory with `tsconfig.json` belongs to TypeScript.

Match: stack

## Item gate

The project's `lint` and `test` scripts, where `package.json` defines them, run with the package manager its lockfile names, beside `package.json` or else at the workspace root: `npm run lint` and `npm test` for `package-lock.json` or no lockfile, `pnpm run lint` and `pnpm test` for `pnpm-lock.yaml`, `yarn lint` and `yarn test` for `yarn.lock`, and `bun run lint` and `bun run test` for `bun.lock` or `bun.lockb`.

## Site inspection

Coverage from the project's test script, and `knip` when the project depends on knip.

## Notes

The commands need Node.js and the project's package manager installed, with its dependencies installed. The test script is the one that runs the component tests.
