# Start on Claude Code

The owner configures permissions directly in Claude Code. Nightshift never writes permission
modes or allowlists and never adds bypass flags during recovery. Set `recovery.launchScope` to
`host-default` to recover using that independent host configuration; this does not promise the
original session's permission mode. The shipped recorded-scope choice refuses when it cannot
restore a supported restricted scope. A prompt or denial can require the owner's attention.
A live conversation is handed back with `claude --resume <id>` for a
terminal, or `vscode://anthropic.claude-code/open?session=<id>` for the IDE; `claude agents --json`
lists ids. Claude Code records clean session ends and Esc, and its watchman stands down for either
rather than resuming.

The plan room closes on the owner's typed `/nightshift:plan-exit` or `/nightshift:start`. Claude Code
fires `UserPromptExpansion` for a command the owner types, with `command_name` (`nightshift:plan-exit`),
`command_source` (`plugin`) and the typed line in `prompt`; the hook removes the marker before the
command expands. A typed command does not fire `UserPromptSubmit`, and a skill Claude invokes through
the Skill tool fires neither event, so the model cannot close the room. `ns plan-exit` in a terminal
is the other exit.

## Phone questions

A phone ping reaches the owner only while the session is connected to Remote Control and "Push
when Claude decides" is on. Do these two things once, in Setup or Customize, in the turn that turns
`askOwner.enabled` on, or when the owner asks to set up phone questions or their phone, or after
Start printed `warn ask-owner-phone`.

1. The owner turning phone questions on is their request for pushes: set
   `"agentPushNotifEnabled": true` in `.claude/settings.local.json` in the folder Claude Code was
   opened in, where it reads project settings (not the workspace or a shift worktree when those
   differ), creating the file as `{}` first when it is missing. When Git does not ignore that file,
   say so in one line and leave the ignore rules to the owner. Keep a copy in memory, or in a temp
   file outside the project's `.claude`, and leave no backup file behind. Change that one key and
   keep every other byte, then check the file is still a JSON object and put the copy back when it
   is not. Leave a file that does not parse before the edit alone. After a failed check, a file
   that does not parse, or a refused write, say so and name the `/config` toggle that does the
   same: "Push when Claude decides". Set no other key.
2. Remote Control for every session is a user setting: `remoteControlAtStartup` in Claude Code's
   user settings (`$CLAUDE_CONFIG_DIR/settings.json`, else `~/.claude/settings.json`). When it is
   `true`, say so and ask nothing. Otherwise ask this one question, once: "Phone questions reach you only
   while a session is connected to Remote Control. Turn it on for all your Claude Code sessions?
   Every session in every project will then show up in the Claude app on your phone."
   - **Yes:** set that one key to `true` the way step 1 edits a settings file: create the file as
     `{}` when it is missing, keep every other byte, and put the copy back if the result is not a
     JSON object with the key `true`. It takes effect in the next session the owner starts;
     `/remote-control` connects this one now. When the edit fails, say so and name the `/config`
     toggle "Enable Remote Control for all sessions". With `DISABLE_TELEMETRY` or `DO_NOT_TRACK`
     set in the owner's environment, Claude Code ignores the setting until the owner turns the
     `/config` toggle "Enable Remote Control for all sessions" on by hand: say so after a yes.
   - **No:** change nothing. Say that `/remote-control` connects one session and `claude --rc`
     starts one connected, and that Start will remind them. Do not ask again unless the owner
     raises it; asking Customize to set up the phone raises it.

A session the watchman revives is headless and is never connected, so its questions are parked at
once. When the owner turns `askOwner.enabled` off, change nothing: say in one line that pushes
and Remote Control are still set, and that `/config` turns them off.
