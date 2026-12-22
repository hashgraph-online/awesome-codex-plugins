# Reporting a security issue

If a draft, name or credential might be exposed, keep it out of public reports.
Open a [GitHub issue](https://github.com/TimurMisharin/i-am-human/issues/new)
asking the maintainer for a private way to share details. Include only the
affected client and plugin version. Wait for a private channel before sharing
reproduction steps and use a made-up draft.

## What runs

The skill contains Markdown instructions and language guides. Your AI client
processes drafts under its own data settings. The plugin has no server,
credentials, telemetry or third-party runtime dependencies.

The optional Codex session hook prints a fixed reminder. Inspect the command
in the plugin’s `hooks.json` file and your shell startup files before approving it. Leave it
disabled if you only want the skill. The ChatGPT ZIP omits the hook.
