# Post-push repair

Detail behind Phase 10 (reconcile), Phase 11 (contributors cache) and Phase 12 (tags and releases): the diagnostic and API commands, the caveats to check before running the branch-rename fix, and the exact deletion commands. Read the matching section while running that phase.

## Phase 10 — reconcile

Phase 9 proved the published tree is byte-identical to the one that went in. That proof is what makes this phase both safe and necessary: the files step 22 found are still making claims about a history that no longer exists, and they were carried across unchanged *because* the rebuild is forbidden to touch content. Repairing them is a normal commit, not a second rewrite.

Run it or skip it according to the gate-#1 answer. Skipping is legitimate when the user chose it; leaving a changelog whose every link 404s without saying so is not.

Ordering. If the answer at step 26 deletes tags, run this phase after Phase 12 — a changelog regenerated against tags that are about to disappear drifts again the moment they do. If tags are kept, run it here, before the deletion window opens. Either way, say in the report which order was used.

Everything in this phase is one commit on top of the rebuilt tip — never an amendment to a rebuilt commit, never a force-push:

1. Let the tooling regenerate what the tooling owns. `npx commit-and-tag-version --skip.tag --skip.commit`, `git cliff -o CHANGELOG.md`, `release-please`, `changeset version`. A hand-edited changelog in a repo that generates one drifts again at the next release, so the generator is the fix and hand-editing is not.
2. Repair by hand only what no tooling owns — badges, `CITATION.cff`, a `SECURITY.md` version table, self-referencing `uses:`/`rev:`/raw-URL pins, and the manifest version if Phase 12 removes the tag that named it. Repoint a pin at a sha that exists in the new history, or at a tag/branch instead of a sha.
3. Show the full diff and get an explicit yes before committing it. This is the only place the skill changes file content, and the user approved a rebuild, not an edit. A hand-written paragraph that merely *mentions* the old history is the user's prose: quote it and ask, never reword it silently.
4. Commit in the repo's own convention (`docs(changelog): regenerate against the rebuilt history`), signed and dated exactly like the rest of the run, and push it as an ordinary fast-forward.
5. Re-run the step-22 greps against the new tip. Whatever still resolves to nothing is named in the Phase 13 report, file by file, not left implied by "reconciled".

When it cannot be done honestly, say so and stop. If the old changelog entries describe releases whose tags are being *kept*, their links still resolve and regenerating would delete accurate history. If the release notes already published on the host quote the old commits, a regenerated file now disagrees with them — that is a disclosure, and the host's release bodies are not this phase's to edit. A changelog pointing into a history the repository no longer serves is a fact to report; it is never a file to quietly rewrite into a version of events that did not happen.

## Phase 11 — contributors cache

The rebuild re-authored every commit to the person running it, so after Phase 9 the commit graph holds exactly one identity. GitHub's Contributors sidebar does not follow: it is a cached index, not a live read of the graph, and a force-push replaces the refs without ever invalidating it. The old account keeps appearing — for days, in reported cases.

The API is not the sidebar — this is the trap this phase exists to avoid. `repos/<owner>/<repo>/contributors`, `stats/contributors` and the rendered repository page are fed by *different* caches. The API commonly answers with the new, correct list within seconds of the push while `https://github.com/<owner>/<repo>` still shows every account that ever committed. So:

- A clean API read is not evidence that the page is clean, and reporting "the API returns only `<login>`, nothing to clear" is reporting the wrong cache.
- The run cannot see the rendered page. Only the user can — that is exactly why the question belongs to them and is asked at gate #1.
- If the user answered *clean* at gate #1, run the rename regardless of what the API says. If they answered *leave*, say in Phase 13 that the sidebar was left as it is and may still list the old accounts.

The rename is itself logged. `branch_creation` and `branch_deletion` rows for `<branch>` and `<branch>-tmp` land in the activity log seconds apart, and that pattern beside a `force_push` is a recognisable signature of exactly this procedure. It is a reason to state the cost at gate #1, never a reason to skip a rebuild the user asked for — and never a reason to attempt a variant that hides it, because none exists.
Diagnostics — what they are and are not for. These read the *graph*, so they say whether a cache rebuild can succeed at all; they never say whether the sidebar currently needs one:
```bash
REPO=<owner>/<repo>
git log --all --format='%an <%ae> | %cn <%ce>' | grep -i <old-name>   # expect no output
git ls-remote origin 'refs/pull/*' | wc -l                            # merged PR refs keep old commits, and their authors, alive
gh api "repos/$REPO/contributors"       --jq '.[] | "\(.login) \(.contributions)"'
gh api "repos/$REPO/stats/contributors" --jq '.[] | "\(.author.login) \(.total)"'
```
`stats/contributors` answers `202` with an empty body while GitHub recomputes it — retry a few seconds later rather than reading the blank as a result. A non-zero `refs/pull/*` count is the usual reason an entry never clears: those refs live outside the branch, the rebuild does not touch them, and this skill does not delete them. Say so instead of promising the sidebar will clear — and say it as a caveat on the attempt, not as a reason to skip an attempt the user asked for.

The fix — rename the default branch, then rename it back. This is what forces the index to rebuild; force-pushing, deleting and recreating the branch, and pushing empty commits do not:
```bash
gh api -X POST "repos/$REPO/branches/<branch>/rename"     -f new_name=<branch>-tmp
gh api -X POST "repos/$REPO/branches/<branch>-tmp/rename" -f new_name=<branch>
```
Then reload the repository page with a hard refresh (`Ctrl+F5`) — the sidebar is also cached client-side as a Turbo snapshot, so a normal reload can hand back the old markup.
Before running it:

- Re-check protection — `gh api "repos/$REPO/branches/<branch>/protection"`. A `404 Branch not protected` means there is nothing to lose; otherwise verify the rules again after the second rename.
- Do not push between the two commands. In that window the branch does not exist under its real name.
- The rename does fire workflow events. Verify, never assume it is silent: `main` → `main-tmp` → `main` fires a `delete`-event run per rename *and* a `push`-event run on the restored branch — `head_sha` unchanged, no commit involved. Anything keyed to `on: push: branches: [<branch>]` or `on: delete` runs. Re-read the triggers from Phase 0, step 19 and say what will fire before renaming.
- A mirror or cleanup job that prunes is the real hazard in that window. While the branch is renamed away, a `--prune` mirror sees it as deleted and tries to delete it downstream. A downstream that protects its default branch refuses the delete only while both sides name the default branch the same; one whose default branch is named differently loses the branch. If a mirror exists: pause it, or accept the risk deliberately, and re-verify the downstream tip and tags afterwards.
- `422 Validation Failed — New branch already exists` on the second rename is usually a stale read, not a conflict. Check `git ls-remote --heads origin`; if it shows only `<branch>-tmp`, the rename simply has not propagated and the call retries clean. Treating the 422 as a hard failure abandons the repository on the temporary name — the worst outcome this phase has.
- After the second rename, `git ls-remote --heads` can list both names. Re-read before touching anything: the extra ref is normally a stale response that is gone on the next call, and deleting on the first reading risks deleting the branch that was just restored.
- Open pull requests are retargeted automatically by GitHub.
- Local clones need nothing as long as the name comes back unchanged.
Still listed afterwards → escalate in cost order, and state the cost of each before doing it: block the account (reported as immediate, reversible), transfer the repository to another account and back (reported as instantaneous; a transfer drops Actions secrets), contact Support (the standing answer is that no manual recompute trigger exists). Deleting and recreating the repository costs every release and its uploaded assets, the Actions history, the watchers and the creation date — last resort, rarely warranted.
Preventing the next one: a wrong identity almost always comes from a global `git config`. Pin it per repository, using the numeric noreply address so a later account rename does not break attribution:
```bash
git config --local user.name  "<login>"
git config --local user.email "<id>+<login>@users.noreply.github.com"
```
This phase is GitHub-specific — for any other host, report the sidebar as unverified rather than assuming the same trick exists.

## Phase 12 — tags and releases

Execute the tag and release answers collected at gate #1 (step 26) — that is what this phase is, and there is no branch of it where the run decides for itself. *Keep* is a legitimate answer and needs no action beyond the report. If the answer names a subset, delete exactly that subset.

Keeping tags leaves every one of them pointing into the old history, which keeps those objects reachable — say so in Phase 13 rather than implying the wipe was total.

Every deletion here writes its own `branch_deletion` row for `refs/tags/<tag>` into the activity log, with the tag name and the sha it pointed at. Deleting tags does not remove the record that they existed; it records that they were removed. State that with the rest of the step-18 disclosure rather than after the fact.

Hard stop first: any tag whose version is published to an immutable registry (npm, PyPI, crates.io, the Go module proxy, Maven Central, NuGet, a signed container tag) must not be deleted or moved. Those registries pin a version to content; re-tagging makes consumers fail checksum verification instead of upgrading. The only safe move is a new, higher version.

Deleting a release is not free: its uploaded assets and their download counts are gone for good, and any auto-updater that reads "the latest release" finds nothing until a new one is published. State both, per release, before deleting.

Confirm each item against the gate-#1 answer before deleting it; never batch-delete a set wider than the one named there. A tag the user did not name is not deleted, and a tag whose version turned out to be registry-published is refused with the reason, even if the answer said "delete all" — that is the one stop this phase applies against the user's own instruction, and it is reported, not silently honoured.

```
gh release delete <tag> --yes --cleanup-tag     # GitHub: release + its tag
glab release delete <tag>                       # GitLab: release; delete the tag separately
git tag -d <tag>                                # local
git push origin :refs/tags/<tag>                # remote, if the host CLI did not
```
Re-pointing a tag instead of deleting it is usually dishonest, and the run must say so rather than offer it as a middle path. A rebuilt commit was never the tree that release shipped, so moving `v0.1.0` onto one makes the release page claim a provenance it does not have. Offer it only where the rebuilt series genuinely contains a commit whose tree matches that release, and say which check proved it.
Then cut the new version with the repository's own tooling, not by hand — `pnpm release`/`commit-and-tag-version`, `semantic-release`, `release-please`, `changeset publish`, `cargo release`, `poetry version`, or the plain `git tag -a v<version> -m` the repo already uses. Follow its documented runbook if `docs/` has one, and let CI publish if that is how the repo publishes.
