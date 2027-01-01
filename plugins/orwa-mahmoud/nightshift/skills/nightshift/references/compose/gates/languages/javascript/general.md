# JavaScript — package.json with a lint or test script, no tsconfig.json

## Detect

`package.json` that defines a `lint` or `test` script, with no `tsconfig.json` beside it, per
top-level package directory. npm's placeholder test script
(`echo "Error: no test specified" && exit 1`) is not a test script. A directory with both files
belongs to the TypeScript stack.

Match: stack

## Item gate

The project's own `lint` and `test` scripts, where `package.json` defines them, run with the package
manager its lockfile names, found beside `package.json` or else at the workspace root:
`npm run lint` + `npm test` for `package-lock.json` or no lockfile, `pnpm run lint` + `pnpm test`
for `pnpm-lock.yaml`, `yarn lint` + `yarn test` for `yarn.lock`, and `bun run lint` +
`bun run test` for `bun.lock` or `bun.lockb`.

## Site inspection

coverage delta, `knip` dead-code sweep

## Notes

The commands need Node.js and the project's package manager installed, with its dependencies
installed. `bun test` runs Bun's own test runner, not the `test` script, so the gate uses
`bun run test`.

Node and React stacks under this one match a Node server and a React app that are not TypeScript.
