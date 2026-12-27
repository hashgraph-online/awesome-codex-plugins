# Upgrades and ports

**Upgrade a package or framework.** For npm and Python, follow [Packages](../../packages/SKILL.md):
`packages upgrade NAME` gives the steps, and each step that needs work in the code becomes a section with its own
checks before and after. For Cargo, Go and others, take the same steps by hand: the installed version from the lockfile,
the official notes of every major version in between, each breaking change with the lines here that it touches or "not
used here", one major version at a time, the lockfile written by the package manager.

**Upgrade a runtime.** Find every place that names its version: CI, images, manifests, version files. Raise them in one
change, and look first for packages that don't support the new one.

**Port to another language or framework.** Keep the old version runnable, record what it answers to real inputs,
errors, rounding, order and encoding included, and move one slice at a time. Remove old code once nothing calls it.

Verify the suite on the old version first, then the same commands on the new one, with new deprecation warnings
listed, never silenced. [Differential probes](../../cleanup/references/differential.md) run a command in any
language on both versions, but give both today's installed packages. So for an upgrade, check the base commit out
apart, install its own lockfile there, and run the same inputs through both.
