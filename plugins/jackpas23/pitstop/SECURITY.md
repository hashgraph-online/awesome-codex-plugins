# Security

## What pitstop can do

It types two things into a terminal: `/clear`, and one fixed line asking Claude
to follow a handoff. A task queue stores its run and notes in
`.pitstop/run.json`. `pitstop chat` uses a temporary private directory. The
direct Claude integration writes a bounded checkpoint under
`~/.local/state/pitstop/chat/` or `XDG_STATE_HOME` and reads recent token usage
metadata from Claude's own session transcript when `--auto` is enabled. It
makes no network requests, has no runtime dependencies and sends no telemetry.
The checkpoint may include your last request and assistant answer. Keep that
directory private. `PITSTOP_STATE_HOME` selects a separate location if needed.

The interesting part of its attack surface is that it sends keystrokes to a
terminal. Before it sends anything it requires the pane to be an ancestor of
the agent process, the agent to be alive and in the foreground process group,
and the prompt to be verifiably empty. It types the text, confirms that exact
string rendered, and only then sends Enter. A bug in any of those is worth
reporting.

Task prompts come from you and are shown to your agent. Pitstop does not
execute them, and treats them as text throughout. Direct integration hooks
exit without blocking Claude when Pitstop is unavailable. A manual `/compact`
is intercepted only with a verified pane and complete checkpoint. In-flight
auto-compaction stays under Claude Code's control. If a session exits during a
handoff, private state can remain; remove the corresponding directory when
the session is no longer running.

The repository's Actions use pinned commit hashes and minimal permissions.
Releases use PyPI Trusted Publishing, so no PyPI API token is stored in GitHub.

## Reporting

Use GitHub's private vulnerability reporting, under the Security tab of this
repository. That keeps the report between us until there is a fix.

Please include what an attacker would need to be able to do already, since
that is usually what decides whether something is a bug or the tool working.

If you would rather open a public issue because the impact is low, that is
fine too.

## Supported versions

The latest release. This is a young project and there are no backports.
