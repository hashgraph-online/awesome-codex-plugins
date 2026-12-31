# Start on Codex

Approvals are per launch, and unattended execution and sandbox scope are two separate choices. A
background or scheduled shift runs `codex exec -s workspace-write -c approval_policy=never
--add-dir .git`: it never asks, and the work target's git folder is writable so it can commit.
The project is put on the owner's projects list by Nightshift before the worker starts, so the
worker's `ns projects add` finds it already listed and writes nothing; the folder holding that
list, with the rest of Nightshift's user data, is not opened to the worker. Anything else outside
the project, the network included, is refused, so pushing, opening a pull request and installing packages fail
without full access. A sandbox the owner chose in their own Codex settings is kept instead, full
access included, and approvals are still `never`. One setting turns full access on for both:
`schedule.codexAccess` set to `full` in rules.json (or `ns schedule --access full` for one entry),
which runs `codex exec -s danger-full-access -c approval_policy=never`. The guards remain the
fence either way. Start needs the git folder as well, to make the shift's branch: a session opened
without the flag is refused before the plan moves, and the owner opens Codex again with
`codex --add-dir .git`.

In a conversation above `shift.freshSessionAboveTokens`, trusted Nightshift hooks show the owner the
fresh-session offer themselves, in the core's words. A typed `$nightshift:start` is turned back with
that offer before the model runs. After `start-shift` stops for the offer, the owner is shown the
same text. Nothing starts in that conversation until the owner sends Start again to stay, or starts
it in a new chat. Without trusted hooks, Start makes the offer as on every other host.

A live conversation is handed back with `codex resume <id>`. Codex SessionEnd (reason `other`) is
pause-recovery: closing, archiving, or an idle unload stands the watchman down and Start re-arms;
the punch list stays. A crash that never fires SessionEnd still revives.

## When an agent ends

Codex begins no turn when a command left running in the background ends. The watchman looks at the
agents every 15 seconds instead. When one ends while the Coordinator's turn is over, it wakes the
Coordinator's own chat with `codex queue`, and the message it puts there opens with
`[Nightshift watchman]`: it is the watchman's, never the owner's word. So run no `ns wait-agents`
there: end the turn, and the shift goes on in the same chat.

This needs the chat open in Codex and the watchman running. Before you end that turn, check the
watchman with `ns status`. When it is not running, or its state cannot be read and no hook said that it
runs outside the sandbox, tell the owner in one line that Codex will not wake this chat, and that a
message here goes on with the shift once the agents have ended.

## How a stopped shift comes back

The watchman takes these steps in order, and goes to the next only when the shift does not move:

1. The owner's own chat, where it is open in Codex: it is woken there. A chat that stays silent has
   the message taken back, so that nothing starts in it later.
2. The same chat, resumed in the background with `codex exec resume`.
3. A new session, which goes on from the shift's records.

Once another session has the shift, the shift log and a notice say which, why, with Codex's own answer,
and the command that opens it. A message in the first chat is then told the same, and that chat does no
work of the shift. To bring the shift back there, the owner stops it and starts it again in that chat.

## When Codex updates the plugin

Codex can replace the plugin while a shift runs. The watchman brings the core the new copy names and goes
on from it. Codex then holds the plugin's hooks until the owner trusts them again, in `/hooks` or the
app's **Review hooks**: a session started before that works without the gate, the guards and live receipts,
and the watchman tells the owner so. Trusting them is the owner's alone.

## The sandbox

The watchman that Start launches runs inside Codex's sandbox, where Codex cannot be started again,
and `start-watchman` warns of it. Codex runs hooks outside the sandbox, so the hook of that same
command starts a watchman there in its place and says so in the conversation. When it does not say
so, no hook answers, and nothing brings the shift back after a crash: the owner types
`$nightshift:start` then, or runs `ns start-watchman --host codex` in the project from a terminal of
their own.

A command inside the sandbox cannot see a process outside it. Status and Doctor then say that the
watchman cannot be checked, and when it last woke. Stop leaves it to the stop-work order, which it
obeys within 15 seconds. None of that means that the watchman is gone.

A revived session is launched with the same unattended access as a background or scheduled one.
`codex exec resume` takes no `-s` or `--add-dir`, so the sandbox and the writable git folder go
as config words instead (`sandbox_mode` and `sandbox_workspace_write.writable_roots`): in the
`workspace-write` sandbox the git folder stays writable and the revived session can commit.

A resumable id — a UUID or a long hex token — is passed to `codex exec resume`, in the folder that
conversation was started in. A missing id, and a recorded identity that cannot be resumed (a ChatGPT
thread handle, a rollout path, or anything else that is not that shape), starts a fresh session on
the same punch list. The shift log says that session is new. The unusable id is never passed to
`codex exec resume`, and a conversation that is still live is left alone.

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
