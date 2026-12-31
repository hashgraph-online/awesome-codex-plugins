# Security policy

playsector manages browser profiles that hold live sign-ins, so security reports are welcome and taken seriously.

## Reporting a vulnerability

Report privately through GitHub: open the repository's **Security** tab and choose **Report a vulnerability**. Do not open a public issue for a vulnerability. Include the version (`sessions.py --version`), your OS and browser, and steps to reproduce. Never include real cookies, storage-state files or profile contents. Reproduce with a throwaway session instead.

## Supported versions

Fixes go into the latest release. Update by replacing the skill folder or by updating the plugin. Your sessions are kept.

## Scope

In scope are flaws in the helper (`skills/playsector/scripts/sessions.py`) or the skill instructions that could expose a session's credentials, a storage-state file or the DevTools endpoint. Examples are writing credentials where other users or git can reach them, connecting to a non-loopback endpoint, acting on a browser that is not the session's own, or instructions that lead an agent to print secrets.

Known limits of the design are documented in the [security model](skills/playsector/references/security.md). One of them is that the DevTools protocol has no authentication, so local processes can drive a running session.
