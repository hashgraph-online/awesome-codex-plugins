# Start on native Windows

Use the PowerShell tool and native paths throughout. The host variables are
`$env:CLAUDE_PROJECT_DIR`, `$env:CODEX_PROJECT_DIR` and `$env:PLUGIN_ROOT`, with
`[Environment]::CurrentDirectory` as the Codex launch-cwd fallback. Every command runs through
`& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1" <verb>`, which starts the bundled core.

Do not route a native run through WSL or Git Bash. WSL is a separate Linux runtime and follows the
POSIX commands.
