# Template — which projects or plans this profile is for

Plan item: recommended
Plan contract: recommended
Receipt: item
Morning report: recommended
Sudo: project
Containers: project
Global packages: project
Daemons: project
External services: project

## When to use

The projects or plans that should take the sections this profile names.

Every line is optional: take out the ones that should stay as the project has them. A profile can
also hold these lines, above the first section:

```text
Checks: languages/rust
Checks run: after each item
Commands it may not run: `git push`
Text it may not commit: `(api[_-]?key|secret|password)`
Folders Git never touches: `.aws .env`
```

Plan item, Plan contract, Receipt, Morning report and Checks name the key of one entry in its
catalog; Checks is an entry of the gates catalog. Checks run is `never`, `once, at the end`, `after each item`, `after every <n> items` or `every <n> minutes`.
A permission is `allow`, `deny`, or `project` to leave it to the project's own rules. The three
lines on what is kept from the agent add to what the project keeps already. A profile holds no
text of its own for a catalog entry it names, so a change to that entry reaches every profile
that names it.
