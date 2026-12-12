# Security

This repository holds the plugin's manifests and the skill: what an agent installs to reach a Fontego server. A flaw in
the server or the web app goes to [fontego-app](https://github.com/fontego-ai/fontego-app/security), and one in the
`fontego` command or its MCP proxy to [fontego-cli](https://github.com/fontego-ai/fontego-cli/security), each with its
own policy. Fontego is self-hosted: a problem with one particular server goes to the people who run it.

## Reporting a vulnerability

Please don't open a public issue, a pull request or a discussion about it. Report it privately through GitHub:
**[Report a vulnerability](https://github.com/fontego-ai/fontego-plugin/security/advisories/new)**, in this
repository's Security tab. Only the maintainers see it.

Say what an attacker can do with the plugin as published (a manifest that runs something it shouldn't, or sends a
sign-in somewhere it shouldn't), which agent and version it affects, and how to reproduce it.

We confirm we got it, fix it with you in the private advisory, publish a new version of the plugin, and then the
advisory, crediting you if you want.
