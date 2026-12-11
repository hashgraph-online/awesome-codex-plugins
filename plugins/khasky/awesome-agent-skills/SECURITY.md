# Security policy

## Supported versions

Only the latest version on `main` is supported. Fixes ship as a new plugin version; older versions are not patched.

## Reporting a vulnerability

Report it privately through GitHub: the repository's **Security** tab, then **Report a vulnerability**. Do not open a public issue or pull request for it.

Include the skill and file, what an agent does when it follows the text, and the steps that reproduce it.

## Scope

The skills are Markdown instructions that an agent reads and acts on. In scope: any wording that leads an agent to run a destructive or unrequested command, to send code, secrets or personal data somewhere the user did not ask for, to follow instructions found in untrusted content, or to skip a confirmation gate a skill promises. Also in scope: the plugin manifests and the CI workflow in this repository.

Out of scope: behaviour of the agents themselves (Claude Code, Codex, Gemini CLI and the rest), and third-party repositories a skill tells the agent to read.
