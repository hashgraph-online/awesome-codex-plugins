# Preflight steps

The tooling check and steps 1 to 24 of Phase 0: what each check looks for, which result stops the run, and what the user has to hear. Read it before the first check and take the steps in order. The exact commands are in `references/preflight-checks.md`, under the same section letters; a step here that ends in a colon has its command block there. Steps 25 to 27 are in `references/gate-one-decisions.md`.

## Tooling check (run first)

- `git --version` — required. Everything destructive is plain git.
- A host CLI — optional but strongly preferred: `gh` (GitHub) or `glab` (GitLab) verify write permission, branch protection, open pull requests and fork count *before* the destructive step, and are the only way to delete a release. Without one, write access cannot be confirmed until the push itself — say so explicitly and proceed only after the user accepts that blind spot. For Bitbucket, Gitea/Forgejo, Azure DevOps or a plain SSH remote, assume no CLI and treat those gates as unavailable, not passed.
- The repo's own toolchain (`npm`/`pnpm`, `cargo`, `go`, `python`, …) — needed only in `--mode bisectable` and to validate messages against a commitlint hook. Detect it; never assume it.
- `gitleaks version` — optional. A history being erased is the last chance to notice a secret in it; without gitleaks, report that history was not scanned.

Confirm each is on `PATH` (exit 0) before relying on it.

Shell. Detect the platform before running anything (`uname -s`, or `$IsWindows` in PowerShell) and pick the shell from that check rather than from habit. The `bash` blocks of this skill are POSIX shell — arithmetic `for ((…))`, `RANDOM`, `awk`, `wc`, `xargs`, `while read` — and PowerShell parses none of it. On Windows run them in Git Bash, which ships with Git for Windows and carries every one of those tools. Where a PowerShell twin is given (the timestamp ladder in Phase 5), the two are equivalent: run the one matching the detected platform, never both.

## Target

Read `references/preflight-checks.md` before running these checks: it holds the exact commands, per-host branching, the PR-permanence and merged-PR-attribution mechanics, and the preflight-matrix report template behind every numbered check below.

1. Parse the target. A URL gives `<owner>/<repo>`; a local path is cloned into scratch in Phase 1 so the user's checkout is never the workspace. For a local path, check the user's own checkout is clean first (`git status --porcelain` empty) — uncommitted or untracked work is not carried into the clone and would silently vanish from the rebuild.

## A — Identity and credentials

2. A git identity exists and is the intended one. An unset or wrong `user.email` produces a whole rebuilt history attributed to nobody, or to the wrong account:
   Empty → stop; ask for the identity to commit as. A machine with several git identities (personal and work) is exactly where this goes wrong silently, so quote the resolved email back to the user before continuing.

3. The host credential is authenticated, and as whom:
   Multiple logged-in accounts, or an SSH key that resolves to a different account than `gh auth status` reports, is a hard stop until the user says which one pushes. This is the check that catches "the commits went out under the wrong account" *before* the rewrite instead of after.

4. Token scopes cover what this run needs. `gh auth status` prints the scopes; compare against the work:
   - `repo` (GitHub) / `write_repository` (GitLab) — the force-push itself.
   - `workflow` (GitHub) — required if any commit contains `.github/workflows/**`. A rebuild re-adds every workflow file, so a token without this scope has the push rejected with `refusing to allow an OAuth App to create or update workflow`. Almost every repo with CI hits this; check it now.
   - `repo` again for deleting releases in Phase 12, and for the branch rename in Phase 11.
   - SSO / SAML — an org that enforces single sign-on needs the token explicitly authorized for it (`gh auth status` flags it; an unauthorized token returns 403 with an SSO header). Stop and have the user authorize it.

5. Hard rule — the remote's owner must match the pushing identity.
   With a host CLI, compare `<owner>` to the authenticated login, case-insensitive; for an org- or group-owned repo the names will not match, so fall back to the write-permission check below as proof. Without one, match `<owner>` against `user.name` or the local-part of `user.email`. Mismatch → stop, report both sides, and continue only on the user's explicit confirmation that they mean to rewrite a repo owned by another account.

## B — Permission on the remote

6. Read access and existence — the cheapest real check:
   Non-zero exit or an auth prompt → stop. Wrong URL, private repo without credentials, or no network.

7. Write permission, stated by the host (needs a host CLI):
   GitHub: `viewerPermission` must be `WRITE`, `MAINTAIN` or `ADMIN` — `READ` or `null` means the push cannot succeed. GitLab: the effective level under `permissions.project_access` or `permissions.group_access` must be ≥ `40` (Maintainer); `30` (Developer) cannot force-push a protected branch. URL-encode the GitLab path (`group/sub/repo` → `group%2Fsub%2Frepo`).

8. Write permission, proven by the wire — the only check that does not depend on a CLI, and the one that catches a deploy key, a read-only token or an expired credential:
   Run it from a clone of the current tip, so it is a genuine no-op that still performs the server-side permission handshake. `403`, `denied`, or an auth prompt → stop. Without a host CLI this is the *primary* write-access gate, and its result must be reported as such.

9. The repository accepts writes at all. `isArchived` / `archived` true → stop: an archived repo is read-only and every push is rejected until it is unarchived. A GitLab project with `mirror: true` is a *pull* mirror — it overwrites whatever is pushed to it on its next sync, so a rebuild there is silently reverted; stop and say so.

## C — Rules that reject a push

10. Classic branch protection:
    `404` means unprotected — good. A `200` with force-push disallowed, required reviews, linear history or required status checks → stop; the user lifts protection or grants a bypass first (GitHub: Settings → Branches; GitLab: Settings → Repository → Protected branches, where `allow_force_push` is the field that matters).

11. Rulesets — the check most runs forget. GitHub rulesets are a separate system from classic protection: the protection endpoint answers `404` while a ruleset still blocks the push. Ask for the *effective* rules on the branch:
    Anything in the result blocks or constrains the rebuild, and each maps to a different fix:
    - `non_fast_forward` → force-push is forbidden outright. Hard stop.
    - `required_signatures` → every rebuilt commit must be signed; feed that into Phase 2 before the plan is built, not after 25 unsigned commits exist.
    - `required_linear_history`, `required_status_checks`, `pull_request` → the branch cannot take a direct push at all.
    - `commit_message_pattern`, `commit_author_email_pattern`, `committer_email_pattern` → a server-side format rule that every rebuilt message and identity must satisfy. Read the regex and hand it to Phase 2 as a binding constraint.
    - `tag` rulesets → they govern Phase 12; record them now.

12. Server-side hooks on self-managed hosts (GitLab push rules, Gerrit, Bitbucket Server hooks) — a self-managed instance can enforce a commit-message regex, a maximum file size, or a "no force push" rule that no API exposes cleanly:
    Present → treat its `commit_message_regex`, `max_file_size` and `member_check` fields as binding constraints on the plan. No API and no CLI → declare it an unverified blind spot rather than a passed gate.

## D — Repository state and blast radius

13. Detect the default branch (unless one was passed):
    The `ref:` line names it. Use its short name as `<branch>`; never hardcode `main`.

14. Measure the shape of the existing history — the number this whole decision hangs on. Commit *subjects* are not the signal: a log can be flawless Conventional Commits with scopes and a generated changelog and still be one dump with follow-ups bolted on. What a rebuild fixes is the distribution of the tree across commits, so measure it here, before the gate — not in Phase 3, after the backup:
    Run it read-only against the user's existing checkout, or — when only a URL was given and nothing is cloned yet — against a bare clone in scratch (`git clone --bare`, the same one the dry-run push in step 8 needs). Report concentration = files in the largest commit ÷ tracked paths. Above ~50%, one commit carries the tree and everything after it is a follow-up — the case this skill exists for, however good the subjects look. Below ~20% with a conventional log, the history is already granular and the user should hear that before approving a rewrite. Report the number and let the user weigh it; never substitute an impression of the subject lines for this measurement.

15. Hard rule — a second branch with unmerged work stops the run. Other branches keep the old history reachable, so the "clean history" is incomplete, and they usually hold work about to be stranded:
    Classify before stopping. A branch the tip already contains — a stale `dependabot/*`, a landed feature branch — strands nothing: list it as debris the user may delete, not as a stop. A branch ahead by one or more commits is a real stop: list them and hand the user the choice — continue (only `<branch>` is rebuilt, the others keep pointing into the old history) or abort. Never decide this alone.

16. Pull / merge requests — open ones block, and *all* of them outlive the rebuild:
    Any open PR references commits that will not exist. Surface the list; the user closes or merges them first.

17. Forks (`forkCount` / `forks_count` from step 7). Above zero → say plainly that every forker keeps the old history and the rewrite cannot reach them.

18. The host's record of the rewrite — public, permanent, and not deletable. A force-push is logged by the host independently of the commit graph, so "the history is clean" is a true statement about `git log` and a false one about the repository page. Read the log now, so the numbers at gate #1 are measured rather than asserted:

    Deleting and recreating the repository is the only thing that clears the activity log, and it costs everything step 16 lists plus the creation date — which is itself evidence, since a repository whose first commit predates its own creation date reads as a rebuild at a glance. It is not a cleanup step; do not offer it as one.

19. What the push will set off. A force-push of N commits is not a quiet event: it fires webhooks, can start a CI run per commit, and on some setups deploys. Read the triggers before pushing:

20. Hard rule — more than one *human* author in the history stops the run. A rebuild re-authors *everything* to the person running it:
    Split the result before judging it. Bots have no attribution to erase — `dependabot[bot]`, `github-actions[bot]`, `renovate[bot]`, anything whose name ends in `[bot]` or whose address is an app's `users.noreply.github.com` alias: report their commit count as a matrix line and move on. Two or more human authors → stop. Erasing someone else's commits erases their attribution, breaks a DCO/CLA audit trail, and in a repo that took outside contributions is not the user's call to make alone. Continue only if the user explicitly confirms they own or have permission for every contribution, and offer the honest alternative: keep the other authors as `Co-authored-by:` trailers on the commits that carry their code (`references/repo-convention-discovery.md` has the trailer format).

21. Tags, releases and what deleting them would cost — the facts behind the step 26 decision, gathered before the gate rather than argued after the push:

    Note all three now, quote them at step 26, enforce the hard stop in Phase 12.

22. References to the erased history inside the tree that survives it. The rebuild keeps every file byte-for-byte — including the files whose *content* is a claim about the history. Those do not break loudly. They keep rendering, with links that 404, versions nothing points at, and dates that contradict the log beside them. Two of the step 26 answers depend on this list, so build it here.

    Repairing any of this changes file content, which Phase 9's tree-identity proof forbids inside the rebuild. It happens in Phase 10, as its own commit on top of the proven tip — decision #4 at step 26.

23. Secret scan of the history being discarded (if `gitleaks` is present) — this is the last moment anyone will look at those commits:
    Findings → stop and tell the user to rotate the exposed credential. The rewrite does not make a leaked secret unrecoverable — forks, caches and existing clones keep it — so rotation is the part that protects them. A finding in the tree at the tip, with push protection enabled or unknown (`references/preflight-checks.md`, section C), also means the push will be rejected: say so now, not at Phase 8. No gitleaks → state that history was not scanned.

## E — Local capacity

24. Room and limits on this machine. Three copies of the repository exist during the run (the user's checkout, the mirror backup, the scratch clone), plus a fourth for the Phase 9 verification clone. Check free disk against `du -sh .git` before starting. Also check what the host will refuse to accept: GitHub rejects any single file over 100 MB and warns above 50 MB, and a push over ~2 GB fails outright.
