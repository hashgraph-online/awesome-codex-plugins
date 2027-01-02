# pendulum-resume: reference

Detail for the pendulum-resume skill. SKILL.md says when to load each section; every rule here is as binding as one there.

## Resume

Run `pendulum resume <issue> --repo OWNER/NAME --json` (a Blocked notice, and `pendulum status --json`'s Blocked row as `command`, give it whole). As the user, it adds `pendulum:draft` if absent and removes it, then reads the go back. Relay its result (`pendulum-resume/1`): `from` and `to` (state and action), `writes`, and each `next` command with its why. A `to` of Waiting means an open Blocked-by dependency holds it: name each issue in `blockers.open` and `blockers.unseen`, the count it could not read, and say it starts by itself once they close, or on the last open one's PR once that is ready with passing checks. With `blockersUnread` set they could not be read, and nothing starts while they cannot: doctor's `issue dependencies` row names the fix.

- **Exit 0:** resumed (`outcome` `resumed`, or `already` when a go was on the timeline). `next` names `pendulum wait`; for a local Objective, `pendulum serve` when no serve of the repository runs on this machine, or `pendulum status <issue> --checkout <clone>` naming the clone one runs from.
- **Exit 1:** refused, nothing written; `refused` gives the `code` and reason: a stage still holds it (`lease`), its stage was lost (`lost`, `away`), a restart is pending, its PR is in the merge queue (`queue`), its Blocked notice says only a restart gets past it (`replan`, `none`), Pendulum's App id is unknown (`app`: ask the user for it, from the App's settings page), it has nothing to resume, the user cannot push, or it is no Objective (`not-objective`: someone took its Objective label off; pendulum-file's Start a draft puts it back). Offer its `next`; a restart only through pendulum-restart, which asks again. Never toggle the labels around a refusal.
- **Exit 2:** written, but the go is not read back yet: run the same command again; it writes only what is missing.

An Objective a person stopped in review goes back to that review: at the dispatcher's next tick its pull request is ready again and only what was pushed since the last review is reviewed. Until that tick `to` says Queued, `start work`. A work stage starts instead when the pull request conflicts, has an open review thread or a failing required check, when the issue was edited since the stop or got a Blocked-by dependency since the delivery, when a person made the pull request a draft, or when any of this could not be read. `pendulum run` before that tick starts the work stage.

On GitHub's web page alone, the same go by hand: add `pendulum:draft` if it is missing, wait until no stage runs and the PR is out of the merge queue (pendulum-stop), then remove it.

## Questions

Pendulum's Question notice on the issue starts with the marker `<!-- pendulum:<issue>:question:<stage>:<run>:<form> -->`, `<form>` saying where the answer goes. The latest notice since the issue's last `pendulum:question` label counts. A Question its PR asks often has no notice on the issue: its review request on the PR is the notice.

| Form | Asked | Answer |
| --- | --- | --- |
| `issue` | on the issue: before any code (the plan-time Question), or with no open PR | A comment on the issue. The Objective goes back to the queue at the dispatcher's next tick, on every route. Marking the PR ready would start its review and merge the part done so far. |
| `pr` | in the draft PR's body, as `QUESTION:` items | A comment on the issue or the PR (a review or a line comment works too), then the PR marked ready: the review job applies the answer, and with no answer since the Question the PR goes back to a Question rather than merging. |

A decision model reads whether the comments since the Question decide it. With no model (`decision_route` off, or `gateway` with no key), any comment resumes it. A resume instead reruns the worker with the answer unjudged and takes precedence over a ready mark beside it.

## A conflict's resolution

Pendulum keeps no merge for a person to accept. A conflict pass's merge is pushed to the PR's branch once it has both parents and no conflict marker, and the PR's checks and its review judge it. A Block that says a conflict was not resolved names the files; nothing of that merge was pushed, and a resume merges the default branch again. Where the branch's work is on no branch on GitHub yet (a new branch), the notice says so: in local mode it names the ref in the Objective's clone the work is kept under (`refs/pendulum-unpushed/...`), and the next work stage starts from it. `pendulum accept-merge <issue>` stays through 1.x and always exits 1 with `refused.code` `no-kept`, writing nothing; its `next` is the resume. A merge an older version kept may still be on GitHub as `refs/pendulum-kept/<issue>`: nothing uses it, the refusal names it when it is there, and `git push origin :refs/pendulum-kept/<issue>` removes it.
