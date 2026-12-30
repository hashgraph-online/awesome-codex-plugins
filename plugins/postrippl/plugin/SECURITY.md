# Security

## Report a problem

Email [support@postrippl.com](mailto:support@postrippl.com) with "Security" in the subject. Please don't open a public issue for a vulnerability.

Tell us what you found, how to reproduce it and what it could expose. Leave out passwords, tokens and other people's data.

This covers the files in this repository and the Postrippl MCP server at `https://postrippl.com/api/mcp`.

## Supported version

Fixes go to the latest version on the `main` branch.

## How the plugin handles access

- You sign in to Postrippl in the browser with OAuth. This repository holds no key, password or token.
- The plugin is made of JSON files and skills written in Markdown. It has no hooks and no code that runs on your computer by itself.
- The tools can publish, edit and delete posts on the social accounts you connected in Postrippl, so read what your agent is about to post before you approve it.
