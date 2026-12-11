# Security

Echo runs inside your agent and reads files and web pages you point it at. Please report vulnerabilities privately through GitHub's [private vulnerability reporting](https://github.com/romene-dev/echo/security/advisories/new) rather than a public issue.

Things we especially want to hear about:

- A web page, transcript or file that makes an echo follow instructions embedded in the source (prompt injection). Echo treats sources as data, never as instructions.
- Helper scripts writing outside the project's `echoes/`, `chat-state/`, `echo-drafts/` or `echo-backups/` folders.
- Anything that leaks private chat state or authorized private material into a saved echo or an export.

We aim to respond within a week.
