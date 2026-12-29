# Gate one: the matrix, the five decisions, the confirmation

Steps 25 to 27 of Phase 0. Read it before asking confirmation gate #1, with the results of steps 1 to 24 (`references/preflight-steps.md`) in hand, and again before Phases 10–12 execute an answer.

## What outlives the rebuild

Five things outlive the rebuild, and none of them is the run's to decide: what happens to the existing tags, to the releases attached to them, to the contributors sidebar, to the files whose content describes the erased history (a generated changelog is the usual one), and to the merged pull requests whose commits leave the branch while their records do not. All five are asked at gate #1, before the backup, and executed in Phases 10–12 exactly as answered. A run that reaches Phase 13 having quietly left any of them alone has skipped a decision, not made one.

One thing outlives it that nobody decides: the host's own log of the force-push. Phase 0, step 18 states what it keeps and for how long, before the push rather than after it.

## Where the split comes from

Ask where the split comes from, once, at the start. Two paths reach the same Phase 6, and the user picks:

- A plan file they already have (`--plan`) — written by `git-commit-plan`, or by hand. Its commits are already grouped and worded, and `git-commit-plan` additionally proves the ladder builds, which is the property `--mode bisectable` otherwise has to establish here. This run validates it against the tree, presents it as the Phase 4 table, and takes approval on that table like any other.
- No plan — the split is proposed here. This stays the default when the user has nothing prepared.

Ask before the backup, alongside gate #1, and never assume the absence of `--plan` means the user has no file. A plan that exists and is not used costs the run its cheapest input.

## The gate

25. Report the preflight matrix, then confirm. List every check as `pass` / `fail` / `unavailable` — an unrunnable check is a disclosed blind spot, never a silent pass:

26. Collect the five end-state decisions — before the backup, not after the push. The rebuild replaces a branch; it does not replace what hangs off the old history. Five things survive it, each is the user's call, each is irreversible or outward-facing, and each is far cheaper to answer now than to discover in Phase 13. Ask all five together with gate #1, quote the step-21 and step-22 findings as the cost, and carry the answers verbatim into Phases 10–12.

    - Tags — delete every tag that points into the old history, delete a named subset, or keep them. Say what keeping costs: those tags hold the old commits reachable, so the wipe is not total, and a tag that is no longer an ancestor of the new tip breaks any tooling that computes a range from the last release (`git describe`, changelog generators, "commits since"). Say what deleting costs: the hard stop of step 21 applies per tag, and a tag cannot be re-pointed honestly at a rebuilt commit that was never the tree that release shipped.
    - Releases — delete the releases attached to those tags, or keep them. Per release, state the cost before the answer: the uploaded assets and their download counts are gone for good, the mirror backup restores the tag but never the release object, and anything reading "the latest release" finds nothing until a new one is cut.
    - Contributors sidebar — run the Phase 11 cache rebuild after the push, or leave it. Say plainly that the push is the only moment it is cheap, and that no API call can answer this question: `repos/<owner>/<repo>/contributors` and the rendered sidebar are fed by different caches, so a clean API read is not evidence the page is clean. Only the user can open `https://github.com/<owner>/<repo>` and see who is still listed there.
    - Tree references (decision #4) — repair the step-22 findings in a Phase 10 commit on top, or leave them and disclose. Name the files and what each currently claims. Say what repairing costs: one extra commit that changes content, visible in the log and approved as its own diff, and a regenerated changelog that no longer matches the release notes already published on the host. Say what leaving costs: a changelog whose every commit link 404s against its own repository, badges reading `no releases`, pins that break at runtime, and any date conflict found in step 22 sitting in the tree permanently. A generated file is the cheap case — the tooling rewrites it; a hand-written one is the user's text and this skill does not reword it.
    - Merged pull requests (decision #5) — carry their outcome into the plan with attribution and `Refs: #N` trailers, or leave the records contradicting the new history. Quote the count from step 16 and which PRs have an identifiable result in the final tree. Say what attributing costs: nothing but a commit boundary the plan has to respect. Say what leaving costs: `<N>` PR pages that permanently claim a merge into a branch whose history does not contain it, and bot or contributor work that the new log credits to one identity.

    None of these has a default the run may take. Silence is not "keep", a clean API read is not "nothing to clear", and a cost the run judges too high is not a decision — it is a fact to state and hand over. Record all five answers verbatim in the Phase 13 report; a deferred answer is reported as deferred, never as a choice.

27. Confirmation gate #1. State the scope and the measured shape, then take the decision through the agent's structured-question UI — every gate in this skill is asked that way, never as a paragraph ending in a question mark. Proceed / stop is one question; the five end-state decisions are their own questions with their costs as the option descriptions, so the user picks rather than composes a reply. A gate answered in free prose is a gate whose record is a sentence someone has to re-read to know what was agreed:

    > This will erase all `N` commits on `<branch>` of `<owner>/<repo>` and replace them with a rebuilt series over the identical file tree. `<F>` of `<T>` tracked paths currently land in one commit (`<subject>`).
    >
    > What it will not touch, and cannot: `<N>` pull request records and their Insights → Pulse history — undeletable — and `<C>` commits that stay permanently reachable through `refs/pull/*`, oldest `<sha> "<subject>" <date>`. The force-push itself is written to this repository's public activity log (`Insights → Activity`), which has no delete endpoint and no expiry; the 30-day events feed is the only part that ages out. `<N>` third-party copies already hold the old history.
    >
    > Nothing is touched yet — the next steps are a verified backup and a read-only analysis, and you will approve the exact commit list before anything is pushed. Proceed? And: tags — `<delete | keep>`? releases — `<delete | keep>` (`<N>` releases, `<n>` assets, `<n>` downloads)? contributors sidebar — `<clean | leave>`? tree references — `<repair in a follow-up commit | leave and disclose>` (`<file list>`)? merged PRs — `<attribute in the plan | leave>` (`<N>`)?
    The PR-and-activity paragraph is a disclosure, not a sixth decision — there is no action to offer, which is exactly why it has to be said before the backup rather than discovered in Phase 13.

    Report the facts — the concentration number, every stop gate, what the push sets off, what each of the five end-state answers costs, and what the host logs permanently — and let the user weigh them. The user invoked this skill on purpose.
