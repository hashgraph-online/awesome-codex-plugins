# Computer workspace overview

> This overview is for people getting oriented. Keep future updates concise and practical. Put detailed procedures, operating rules, and host facts in their owning documents.

## What it is

A computer workspace is a private Git knowledgebase for administering one computer with Codex. It keeps current settings, decisions, unfinished work, and installation instructions together across chats. `~/Agents` is the suggested location. Use the [computer workspace recipe](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/guides/computer_workspace/computer_workspace_recipe.md) to create or update one.

## Keep a personal scratchpad

Consider keeping a `TODO.txt` at the workspace root for quick to-dos, draft prompts to paste into Codex, and active topics. You can jot down the titles and session IDs of chats you want to resume. The setup recipe includes a Git ignore rule for this scratchpad. Codex edits it only when you explicitly ask. Keep follow-ups the workspace needs to track over time in `tasks/`.

## Start a task

- Open a Codex chat in the workspace. Describe the outcome you want, any constraints, and what you have already tried. Codex uses the workspace records for context and checks current facts as needed.
- For work that benefits from a plan, enter `/plan`. Review the proposed steps and settle important choices, then switch to Default mode in the same chat and ask Codex to implement the agreed plan. Approve system changes before they happen.
- After substantial code or automation changes, consider `$la-review:loupe` if the review plugin is available. Use it only with authorization to disclose the review material to every available provider. Reviewers may inspect material beyond the selected diff. See the [Loupe data and trust boundary](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/loupe.md#data-and-trust-boundary).
- Decide which verified findings to address, optionally using `$toolkit:perform loupe-fixes` in Plan mode if Toolkit is available. Apply the agreed fixes in Default mode and rerun the relevant checks.
- Finish in the same chat. In Default mode, `$toolkit:perform wrap-up` can check completion, update records, and handle approved cleanup, commits, and pushes when the workspace action is configured.

## Find the records

- Start with the root `README.md` for links to the records this workspace has. `AGENTS.md` gives Codex its operating rules.
- Use the installation entry in `README.md` to find the machine's setup instructions or a pending handoff to an external document. Check `paths/README.md` for important locations and how they are managed or backed up.
- Find host facts and constraints in `system/overview.md` and the linked system notes.
- When present, `software/` records application settings and preferences. `config/` holds settings owned by the workspace.
- Look in `automation/` for any helpers managed by the workspace and their deployment records. The optional Codex daemon login starter belongs with its verified deployment record.
- Find unfinished work and recurring checks in `tasks/`. Find decisions and completed work in `history/`.
- Read the tracked `local/README.md` for the evidence policy. Logs, snapshots, and other retained evidence in task bundles under `local/` are ignored by Git.
- When adding a record, start with the README for its top-level directory. The guides in `history/`, `tasks/`, `automation/` and `local/` link to reusable starters.

## Day-to-day work and upkeep

Ask Codex directly or use the corresponding action if Toolkit and the workspace actions are configured. The task index lists the checks available in the workspace.

- Use `$toolkit:perform list-tasks` in Default mode to report pending and recurring work.
- Use `$toolkit:perform reboot-checks` in Default mode after a reboot or fresh login to perform pending startup or session checks and record the results.
- Use `$toolkit:perform spring-clean` in Plan mode to plan a cleanup review.
- Use `$toolkit:perform software-updates` in Plan mode to plan updates when software update tracking is configured.

If you publish the repository, use the agreed private destination. Check `paths/README.md` for backup coverage of ignored evidence and documents stored outside the repository.
