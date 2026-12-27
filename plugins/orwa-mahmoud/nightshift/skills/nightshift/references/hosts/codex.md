# Start on Codex

Approvals are per launch, and unattended execution and sandbox scope are two separate choices. A
shift runs unattended under `-a never`. Codex's `workspace-write` sandbox protects `.git`, so a
contract that commits runs under it with `--add-dir .git`, which makes the project's git folder
writable too; anything outside the project, the network included, is refused. `-s
danger-full-access` lifts the sandbox. The guards remain the fence either way. A scheduled start
runs `codex exec -s workspace-write -c approval_policy=never --add-dir .git`, or
`codex exec -s danger-full-access` with `schedule.codexAccess` set to `full` in rules.json or
`ns schedule --access full`.

A live conversation is handed back with `codex resume <id>`. Codex SessionEnd (reason `other`) is
pause-recovery: closing, archiving, or an idle unload stands the watchman down and Start re-arms;
the punch list stays. A crash that never fires SessionEnd still revives. A resumable id — a UUID
or a long hex token — is passed to `codex exec resume`. A missing id, and a recorded identity that
cannot be resumed (a ChatGPT thread handle, a rollout path, or anything else that is not that
shape), starts a fresh session on the same punch list. The shift log says that session is new.
The unusable id is never passed to `codex exec resume`, and a conversation that is still live is
left alone.

The plan room closes on the owner's typed `$nightshift:plan-exit` or `$nightshift:start` (the `/`
spelling works too) as the first word of a message. Codex's `UserPromptSubmit` carries the prompt
about to be sent in `prompt`, and Codex keeps a `$` skill mention as the text typed; a skill the
model invokes is not a prompt and never reaches the hook. Codex runs a plugin hook only once it has
been reviewed and trusted, so until this one is, and on any surface that does not deliver the event,
`ns plan-exit` in a terminal is the exit.

## Persistent workspace

Nightshift is an engineering workflow for a persistent project workspace. If the resolved project
root is under `/workspace/scratch/`, stop before setup or shift work and give the OpenAI-native
redirect from the setup skill: open the project you want Nightshift to change in Codex (or connect
Codex to its GitHub repository), then mention Nightshift there. Never create durable-looking run
state in a disposable ChatGPT scratch workspace, and never claim those temporary files affect or
preserve the user's repository. A non-git project outside that explicit scratch path remains valid.
