# Building the navigation map

The six steps of Phase 2, in order. The result is reported in one screen, as `SKILL.md` says, before the split starts.

1. Inventory by area:
   ```bash
   git ls-files | awk -F/ '{print $1"/"$2}' | sort | uniq -c | sort -rn
   ```

2. Classify every path into: entry and bootstrap · dependency manifests and lockfiles · build and tooling config · core domain modules · adapters and integrations · UI · assets, i18n and media · tests · CI/CD · docs · legal and community files · generated or vendored.

3. Read the dependency direction. For every source file, extract what it imports from inside the repository, and build the edge list. This is the map's spine:
   ```bash
   # JS/TS
   git grep -nE "^\s*(import|export) .*from '\.|require\('\." -- '*.ts' '*.tsx' '*.js'
   # Rust
   git grep -nE '^\s*(use crate::|mod )' -- '*.rs'
   # Go
   git grep -nE '^\s*"<module-path>/' -- '*.go'
   # Python
   git grep -nE '^\s*(from|import) (\.|<package>)' -- '*.py'
   ```
   Then derive, and report:
   - leaves — files that import nothing internal. These can land first.
   - depth — longest path from a leaf to each file. Depth is the commit order.
   - cycles — mutually importing files. A cycle cannot be split; its members land in one commit, and the map names them so the split does not try.
   - fan-in hotspots — a file many others import. It lands early, and it defines a commit boundary.

4. Find the entry points and the wiring. The main, the app bootstrap, the plugin registration, the route table, the command registry. These are usually the *last* code commit, because they reference everything.

5. Find the honest seams for anything that is not a plain `feat`: a guard clause with its own test, a workaround with a comment naming a platform bug, an index or cache over an existing path, a formatting-only file. Those are honest `fix`, `perf`, `refactor` and `style` commits because the artifact is in the tree. Nothing else earns those types.

6. Map the test files to their subjects. A test that lands before the module it imports fails the suite at that commit and breaks the ladder. Every test path is bound to the path set it covers.
