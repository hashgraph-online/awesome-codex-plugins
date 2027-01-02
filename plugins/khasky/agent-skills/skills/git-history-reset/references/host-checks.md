# Host checks and scanner details

The per-host half of Phase 0, and the gitleaks detail Phase 2 needs. Step numbers are those of Phase 0 in `SKILL.md`; each failure is a hard stop there, not a warning to push past.

## Host CLI

| Host | CLI | Check it's present | Generic escape hatch |
|---|---|---|---|
| GitHub | `gh` | `gh --version` | `gh api <endpoint>` |
| GitLab (SaaS or self-managed) | `glab` | `glab --version` | `glab api <endpoint>` (`--hostname` for self-managed) |
| Bitbucket, Gitea/Forgejo, Azure DevOps, plain SSH remote | none assumed | — | the host's REST API over `curl` with a token, if the user supplies one |

## Phase 0, steps 6 to 9

6. Write / admin permission (needs a host CLI):
   ```
   gh repo view <owner>/<repo> --json viewerPermission,isFork,parent,forkCount
   glab api projects/<url-encoded-path>       # read permissions, forked_from_project, forks_count
   ```
   GitHub: `viewerPermission` must be `WRITE`, `MAINTAIN`, or `ADMIN`; `READ` / `null` → stop, you cannot push. GitLab: the effective `access_level` under `permissions.project_access` (or `permissions.group_access`) must be ≥ `40` (Maintainer) — `30` (Developer) cannot force-push a protected branch and usually cannot push to the default one. Note whether the repo is a fork (`isFork` / `forked_from_project`) — rewriting a fork's history is fine but doesn't touch the upstream; make sure that's what the user wants.

   Token scopes. `gh auth status` prints them. `repo` (GitHub) / `write_repository` (GitLab) covers the force-push itself. `workflow` (GitHub) is also required when the tree holds `.github/workflows/**`: the single commit re-adds every workflow file, and without the scope the push is rejected with `refusing to allow an OAuth App to create or update workflow`. Almost every repo with CI hits this, so check it now rather than at the push. An org that enforces SSO also needs the token authorized for it; a 403 carrying an SSO header means it is not.

   URL-encode the GitLab project path: `group/sub/repo` → `group%2Fsub%2Frepo`. Inside a checkout of that project, `glab api projects/:fullpath` substitutes it for you.

7. Branch protection (needs a host CLI) — force-push to a protected default branch will be *rejected at push time*, after the backup and squash are already done:
   ```
   gh api repos/<owner>/<repo>/branches/<branch>/protection
   glab api projects/<url-encoded-path>/protected_branches/<branch>
   ```
   A `200` with force-push disallowed, or required reviews / linear-history / status checks → stop and tell the user to lift protection or grant a bypass first (GitHub: Settings → Branches; GitLab: Settings → Repository → Protected branches, where `allow_force_push` is the field that matters). A `404` means the branch is unprotected — good.

   Push protection (secret scanning) is a separate rule that also rejects at push time, and the single commit presents the whole tree to it as new content:
   ```
   gh api repos/<owner>/<repo> --jq .security_and_analysis
   ```
   `secret_scanning_push_protection` reading `enabled` means a secret in the current tree will get the push rejected. The field is absent without admin rights, and an organization-level policy may not show in it: absent means unknown, never off. If the Phase 2 scan finds a secret in the tree at the tip, say upfront, before Phase 3, that the push will be rejected.

8. Open pull / merge requests (needs a host CLI) — they reference old commits and break on a wholesale rewrite. Both commands page at 30 rows by default, so get the full count first and treat a list that stops at its limit as truncated:
   ```
   gh api "search/issues?q=repo:<owner>/<repo>+is:pr+is:open&per_page=1" --jq .total_count
   gh pr list --repo <owner>/<repo> --state open --limit 200
   glab mr list --repo <owner>/<repo> --per-page 100      # open MRs; add --page N until a page comes back empty
   ```
   Any open PR/MR → surface the list, with its count against the total. Rows equal to the limit, or fewer rows than the total, mean the list is truncated: raise the limit or page on, and until then mark the output as truncated in the preflight rather than reporting it as the full set. The user should close or merge them first; proceeding will orphan their base commits.

9. Forks (from step 6 — `forkCount` on GitHub, `forks_count` on GitLab) — a rewrite cannot reach a fork; every forker keeps a full copy of the old history. If the count is above zero, say so plainly: this is not a way to make the old history unrecoverable.

## Phase 2 — gitleaks versions and install

`gitleaks directory .` scans the working tree instead and would miss committed-then-removed keys, which are exactly what a history rewrite is usually about. On gitleaks older than 8.19 the spelling is `gitleaks detect --source . --no-banner`; 8.19 renamed `detect` → `git` and `detect --no-git` → `directory`, keeping the old names working but hidden from `--help`.

Install: `winget install gitleaks` (Windows), `brew install gitleaks` (macOS/Linuxbrew), the distro package on Linux (`apt install gitleaks`, `pacman -S gitleaks`, `dnf install gitleaks`), or a release binary from the project's GitHub releases where the distro has none.
