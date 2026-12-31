# Preflight checks

Phase 0 in detail. Step numbers are those of `SKILL.md`; step 15, the confirmation gate, is there. Each failure is a hard stop, not a warning to push past, and everything here is read-only.

## Host CLI

| Host | CLI | Check it's present | Generic escape hatch |
|---|---|---|---|
| GitHub | `gh` | `gh --version` | `gh api <endpoint>` |
| GitLab (SaaS or self-managed) | `glab` | `glab --version` | `glab api <endpoint>` (`--hostname` for self-managed) |
| Bitbucket, Gitea/Forgejo, Azure DevOps, plain SSH remote | none assumed | — | the host's REST API over `curl` with a token, if the user supplies one |

## Steps 1 to 14

1. Parse the commit URL into a clone URL, an `owner/repo` path, and a SHA:

   | Host | URL shape | Notes |
   |---|---|---|
   | GitHub | `https://github.com/<owner>/<repo>/commit/<sha>` | also `/pull/<n>/commits/<sha>` — same commit, PR view |
   | GitLab | `https://<host>/<group>/<subgroup>/<repo>/-/commit/<sha>` | everything before `/-/` is the project path |
   | Bitbucket | `https://bitbucket.org/<workspace>/<repo>/commits/<sha>` | plural `commits` |
   | Gitea / Forgejo | `https://<host>/<owner>/<repo>/commit/<sha>` | self-hosted host varies |
   | Azure DevOps | `https://dev.azure.com/<org>/<project>/_git/<repo>/commit/<sha>` | may carry `?refName=` query |

   Strip query strings and fragments. The SHA in a URL is often abbreviated — resolve it to the full hash in step 4. A commit URL under a fork points at the fork, not the upstream: the repo path in the URL is the repo you are about to rewrite. Confirm with the user if the path is not the one they named.

2. Read access + existence — the cheapest real check:
   ```
   git ls-remote <clone-url>
   ```
   Non-zero exit or an auth prompt → stop. The URL is wrong, the repo is private and you're unauthenticated, or the network is down.

3. Fresh clone into a scratch directory — never the user's checkout:
   ```
   git clone <clone-url> <scratch>/<repo>-rewrite
   cd <scratch>/<repo>-rewrite
   ```

4. The commit exists, and this is the identity on it:
   ```
   git rev-parse <sha>^{commit}                                   # full SHA; fails if the commit isn't here
   git show -s --format='A: %an <%ae>%nC: %cn <%ce>%nD: %ad / %cd' <sha>
   ```
   Record the full SHA as `TARGET_SHA` and the old email as `OLD_EMAIL`. Show both lines to the user: the author and the committer are frequently *different* identities, and which ones are wrong decides the scope. A `fatal: bad object` here means the commit is not reachable from any fetched ref — it may live only in a PR ref or another fork; stop and ask rather than guessing.

5. Validate the replacement identity. An email with no `@`, a display name pasted into the email field, or a placeholder is a stop. If the user wants GitHub's private form, it is exactly `<id>+<login>@users.noreply.github.com`:
   ```
   gh api user -q '"\(.id)+\(.login)@users.noreply.github.com"'
   ```

6. Hard rule — the new email must belong to the user's account. This is the gate that decides whether the whole operation achieves anything: a host links a commit to a profile only when the author email is a *verified* address on that account (or its noreply form). Rewrite to an unverified address and the commit still shows an unlinked plain name — the rewrite burned the history for nothing.
   ```
   gh api user/emails -q '.[] | select(.verified) | .email'    # GitHub; needs the user:email scope
   glab api user                                               # GitLab — read `email`; /user/emails lists the rest
   ```
   `glab api` has no field-selection flag: it prints JSON, so read the field yourself rather than piping through a `jq` you haven't confirmed is installed. If the call 403s on scope (`gh auth refresh -s user:email` fixes it) or no CLI exists, declare the gate unavailable and tell the user to confirm the address by hand (GitHub: Settings → Emails; GitLab: Preferences → Emails). Not in the verified list → stop and report it; do not rewrite to an address the account does not own.

7. Hard rule — the repo owner must match your git identity. Rewriting someone else's repo is almost always a wrong clone URL or a colleague's project:
   ```
   git config user.name
   git config user.email
   gh api user -q .login                 # GitHub — the account that will actually push
   glab api user                         # GitLab — read `username`
   ```
   For an org- or group-owned repo the logins won't match by name — fall back to the write-permission check in step 10 as proof. With no host CLI, match `<owner>` against `git config user.name` or the local-part of `git config user.email`. Mismatch → stop and report it, naming the repo owner and the local identity side by side; proceed only on explicit user confirmation.

8. Decide the scope, and count what it costs. Both numbers go in the confirmation gate.
   ```
   git log --all --format='%H %ae %ce' | grep -c '<OLD_EMAIL>'      # commits carrying the old identity
   git log --all --format='%ae%n%ce' | sort -u                       # every identity in the repo
   git rev-list --all --count                                        # total commits, for the after-check
   ```
   - `--scope commit` → the rewrite set is `TARGET_SHA` alone.
   - `--scope identity` → the rewrite set is every commit above. If that count is greater than one and the user asked for `commit`, show the number and ask — leaving nine of ten bad commits in place is rarely the intent.

9. Blast radius — how many hashes change. Every descendant of the earliest rewritten commit is re-hashed, and that number, not the number of bad commits, is what the user is actually agreeing to:
   ```
   git branch -a --contains <earliest-rewritten-sha>                       # branches affected
   git tag --contains <earliest-rewritten-sha>                             # tags that move — or go stale
   git rev-list --count --ancestry-path <earliest-rewritten-sha>..<branch> # descendants, per branch
   ```
   `--ancestry-path` is what makes the third command exact: without it the range also counts side-branch commits merged in later, which keep their hashes. The count excludes the commit itself — add 1. Run it for each branch from the first command; a rewritten commit on a branch not in that list is impossible, so that list is the complete push set. State the result as `N of M commits change hash`.

10. Write / admin permission (needs a host CLI):
    ```
    gh repo view <owner>/<repo> --json viewerPermission,isFork,forkCount
    glab api projects/<url-encoded-path>        # read permissions, forked_from_project, forks_count
    ```
    GitHub: `viewerPermission` must be `WRITE`, `MAINTAIN`, or `ADMIN`; `READ` / `null` → stop, you cannot push. GitLab: the effective `access_level` under `permissions.project_access` (or `permissions.group_access`) must be ≥ `40` (Maintainer) — `30` (Developer) cannot force-push a protected branch. URL-encode the GitLab path: `group/sub/repo` → `group%2Fsub%2Frepo`.

    Token scopes. `gh auth status` prints them. `repo` (GitHub) / `write_repository` (GitLab) covers the force-push itself. `workflow` (GitHub) is also required when any commit in the rewrite set touches `.github/workflows/**`: every such commit is pushed again as a new object, and without the scope the push is rejected with `refusing to allow an OAuth App to create or update workflow`. Check it now, not at the push. An org that enforces SSO also needs the token authorized for it; a 403 carrying an SSO header means it is not.

11. Branch protection (needs a host CLI) — a force-push to a protected branch is *rejected at push time*, after the rewrite is already done:
    ```
    gh api repos/<owner>/<repo>/branches/<branch>/protection
    glab api projects/<url-encoded-path>/protected_branches/<branch>
    ```
    A `200` with force-push disallowed → stop; the user lifts protection or grants a bypass first (GitHub: Settings → Branches; GitLab: Settings → Repository → Protected branches, field `allow_force_push`). A `404` means unprotected — good.

    Push protection (secret scanning) is a separate rule that also rejects at push time, and every rewritten commit reaches the host as a new object:
    ```
    gh api repos/<owner>/<repo> --jq .security_and_analysis
    ```
    `secret_scanning_push_protection` reading `enabled` means a secret anywhere in the rewritten range gets the push rejected. The field is absent without admin rights, and an organization-level policy may not show in it: absent means unknown, never off. This skill runs no scan of its own; when `gitleaks` is on `PATH`, run `gitleaks git .` over the clone, and if it finds a secret in the rewrite range say upfront that the push will be rejected. Without `gitleaks`, say the range was not scanned.

12. Open pull / merge requests (needs a host CLI) — they reference the old hashes and break. Both commands page at 30 rows by default, so get the full count first and treat a list that stops at its limit as truncated:
    ```
    gh api "search/issues?q=repo:<owner>/<repo>+is:pr+is:open&per_page=1" --jq .total_count
    gh pr list --repo <owner>/<repo> --state open --limit 200
    glab mr list --repo <owner>/<repo> --per-page 100      # open MRs; add --page N until a page comes back empty
    ```
    Any open PR/MR whose commits are in the blast radius → surface the list, with its count against the total; the user closes or merges them first. Rows equal to the limit, or fewer rows than the total, mean the list is truncated: raise the limit or page on, and until then mark the output as truncated rather than reporting it as the full set.

13. Signatures — a rewrite invalidates every signature it touches, because the signature covers the identity headers:
    ```
    git log --format='%h %G?' <earliest-rewritten-sha>~1..HEAD      # G good, U untrusted, N none, B bad
    ```
    Any `G`/`U` in range → tell the user those commits come out unsigned (`filter-repo` strips the dead signature; `filter-branch` keeps it and the host then renders "Unverified"). Re-signing means re-committing with `-S` afterwards and is not part of this skill.

14. Forks and other clones (fork count from step 10). A rewrite cannot reach either. Say both plainly: every forker keeps the old identity, and any other machine with a clone will push the old history straight back unless it is reset — the exact command lands in the Phase 7 report.
