# Security policy

webmcp-gate is an experimental project with a single maintainer. Security reports are welcome.

## Reporting a vulnerability

Please do not open a public issue for a vulnerability. Use GitHub's private reporting instead: open the **Security** tab of this repository and choose **Report a vulnerability**.

Include the version, what you did, what happened and what you expected. A minimal reproduction helps a lot.

Replies are best effort. There is no guaranteed response time.

## Supported versions

Only the latest release of the 0.x line gets fixes.

## Scope

In scope: the relay, the client, the protocol, the config trust mechanism and the `attach_file` allowlist.

Some limits are known and documented in [docs/security.md](docs/security.md), for example that a program running as the same user on the same computer is hard to stop, and that data returned by page tools reaches the AI service the agent uses. These are not vulnerabilities, but a better mitigation is welcome as a suggestion.
