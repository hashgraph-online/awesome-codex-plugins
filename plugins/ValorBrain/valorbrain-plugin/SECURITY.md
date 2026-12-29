# Security

## Report a vulnerability

Write to [valorbrain@valor.digital](mailto:valorbrain@valor.digital) with the problem, the steps to reproduce it and the impact. We reply within 2 business days. Please do not open a public issue for a vulnerability.

The same address is in [security.txt](https://valorbrain.si/.well-known/security.txt), and the state of our controls is on the [security page](https://valorbrain.si/security).

## What is in scope

- This repository: Markdown and JSON, with no hooks and no scripts. A skill that could make an agent leak data or act without the user's consent is a vulnerability.
- The server the plugin connects to, `mcpbrain.valor.digital`, and its sign-in.

Test with your own account. Do not try to read another workspace's data, and stop at the first proof if you reach it.

## Supported version

The latest release on `main`.
